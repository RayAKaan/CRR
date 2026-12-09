"""Tenant-scoped synthetic catalogue APIs with no operational effects."""

from collections.abc import Callable
from datetime import UTC, datetime
from typing import Annotated
from uuid import uuid4

from fastapi import APIRouter, Depends, Request, Response
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from crr.api import Principal, _envelope, _fail, db_session, scope_required
from crr.capability_model import Capability
from crr.catalogue_model import CatalogueBinding, CatalogueDefinition
from crr.catalogue_schemas import (
    BindingInput,
    ComparisonInput,
    DefinitionInput,
    DefinitionKind,
    Identifier,
    Revision,
    RevisionRef,
    TargetKind,
    TransformationInput,
)
from crr.demand_model import Demand
from crr.domain.errors import DomainError
from crr.domain.quantity import Quantity
from crr.models import OutboxEvent, Resource, ResourceState

router = APIRouter(prefix="/v1/catalogue")
TARGETS = {
    "resource-state": (ResourceState, CatalogueBinding.resource_state_id, "resources"),
    "demand": (Demand, CatalogueBinding.demand_id, "demands"),
    "capability": (Capability, CatalogueBinding.capability_id, "capabilities"),
}


def _tenant(request: Request, principal: Principal) -> str:
    if principal.organization_id != request.app.state.catalogue_development_tenant:
        _fail(request, 404, "NOT_FOUND", "NOT_FOUND", "Catalogue is unavailable.")
    return principal.organization_id


def _object_scope(request: Request, principal: Principal, kind: TargetKind, action: str) -> None:
    if f"{TARGETS[kind][2]}:{action}" not in principal.scopes and "admin:*" not in principal.scopes:
        _fail(request, 403, "SCOPE_REQUIRED", "AUTHORIZATION", "Required target scope is missing.")


def _current_revision(
    session: Session, tenant: str, kind: TargetKind, target_id: str, *, lock: bool = False
) -> int | None:
    model = TARGETS[kind][0]
    query = select(model).where(model.organization_id == tenant, model.id == target_id)
    if lock and model is not ResourceState:
        query = query.with_for_update(read=True)
    target = session.scalar(query)
    if target is None:
        return None
    if isinstance(target, ResourceState):
        head = select(Resource.version).where(
            Resource.organization_id == tenant, Resource.id == target.resource_id
        )
        revision = session.scalar(head.with_for_update(read=True) if lock else head)
        return target.resource_version if revision == target.resource_version else None
    return target.version


def _binding(session: Session, tenant: str, kind: TargetKind, target_id: str, revision: int):
    return session.scalar(
        select(CatalogueBinding).where(
            CatalogueBinding.organization_id == tenant,
            TARGETS[kind][1] == target_id,
            CatalogueBinding.target_revision == revision,
        )
    )


def _definition(session: Session, tenant: str, kind: DefinitionKind, ref: RevisionRef):
    return session.get(CatalogueDefinition, (tenant, kind, ref.id, ref.revision))


def _require_definition(
    session: Session, request: Request, tenant: str, kind: DefinitionKind, ref: RevisionRef
) -> None:
    if _definition(session, tenant, kind, ref) is None:
        _fail(
            request, 404, "NOT_FOUND", "NOT_FOUND", "Catalogue definition revision is unavailable."
        )


def _definition_data(row: CatalogueDefinition) -> dict:
    return {
        "id": row.definition_id,
        "revision": row.revision,
        "kind": row.kind,
        "specification": row.specification,
        "created_by": row.created_by,
        "created_at": row.created_at.isoformat(),
    }


def _binding_data(row: CatalogueBinding, kind: TargetKind, target_id: str) -> dict:
    return {
        "target_kind": kind,
        "target": {"id": target_id, "revision": row.target_revision},
        "material": {"id": row.material_id, "revision": row.material_revision},
        "quality": {"id": row.quality_id, "revision": row.quality_revision}
        if row.quality_id
        else None,
        "created_by": row.created_by,
        "created_at": row.created_at.isoformat(),
        "qualification": "UNKNOWN",
    }


def _commit_immutable(
    session: Session,
    request: Request,
    response: Response,
    principal: Principal,
    row,
    find: Callable,
    serialize: Callable,
    expected: dict,
    event_type: str,
):
    def replay(prior):
        data = serialize(prior)
        if prior.created_by != principal.actor_id or any(
            data.get(key) != value for key, value in expected.items()
        ):
            _fail(
                request,
                409,
                "CATALOGUE_REVISION_EXISTS",
                "DOMAIN_CONFLICT",
                "An immutable record already occupies this revision.",
            )
        response.status_code = 200
        return _envelope(request, data)

    prior = find()
    if prior is not None:
        return replay(prior)
    session.add(row)
    session.add(
        OutboxEvent(
            id=f"evt_{uuid4().hex}",
            event_type=event_type,
            event_version=1,
            aggregate_type=type(row).__name__,
            aggregate_id=row.record_id if isinstance(row, CatalogueDefinition) else row.id,
            aggregate_version=1,
            organization_id=principal.organization_id,
            actor_id=principal.actor_id,
            occurred_at=row.created_at,
            correlation_id=request.state.request_id[:80],
            payload=expected,
            provenance={"source_type": "SYNTHETIC_CATALOGUE"},
            schema_version="0.1",
        )
    )
    try:
        session.commit()
    except IntegrityError:
        session.rollback()
        prior = find()
        if prior is not None:
            return replay(prior)
        _fail(
            request,
            409,
            "CATALOGUE_CONFLICT",
            "DOMAIN_CONFLICT",
            "Catalogue write conflicted with its referenced records.",
        )
    except SQLAlchemyError:
        session.rollback()
        _fail(
            request, 503, "DATABASE_UNAVAILABLE", "DATABASE_FAILURE", "Database operation failed."
        )
    return _envelope(request, serialize(row))


@router.put("/definitions/{definition_id}/{revision}", status_code=201)
def put_definition(
    definition_id: Identifier,
    revision: Revision,
    body: DefinitionInput,
    request: Request,
    response: Response,
    session: Annotated[Session, Depends(db_session)],
    principal: Annotated[Principal, Depends(scope_required("catalogue:write"))],
):
    tenant = _tenant(request, principal)
    row = CatalogueDefinition(
        organization_id=tenant,
        kind=body.kind,
        definition_id=definition_id,
        revision=revision,
        record_id=f"cat_{uuid4().hex}",
        specification=body.specification.model_dump(mode="json"),
        created_by=principal.actor_id,
        created_at=datetime.now(UTC),
    )
    return _commit_immutable(
        session,
        request,
        response,
        principal,
        row,
        lambda: session.get(CatalogueDefinition, (tenant, body.kind, definition_id, revision)),
        _definition_data,
        body.model_dump(mode="json") | {"id": definition_id, "revision": revision},
        "catalogue.definition.recorded",
    )


@router.get("/definitions/{kind}/{definition_id}/{revision}")
def get_definition(
    kind: DefinitionKind,
    definition_id: Identifier,
    revision: Revision,
    request: Request,
    session: Annotated[Session, Depends(db_session)],
    principal: Annotated[Principal, Depends(scope_required("catalogue:read"))],
):
    row = _definition(
        session, _tenant(request, principal), kind, RevisionRef(id=definition_id, revision=revision)
    )
    if row is None:
        _fail(
            request, 404, "NOT_FOUND", "NOT_FOUND", "Catalogue definition revision is unavailable."
        )
    return _envelope(request, _definition_data(row))


@router.put("/bindings/{kind}/{target_id}/{revision}", status_code=201)
def put_binding(
    kind: TargetKind,
    target_id: Identifier,
    revision: Revision,
    body: BindingInput,
    request: Request,
    response: Response,
    session: Annotated[Session, Depends(db_session)],
    principal: Annotated[Principal, Depends(scope_required("catalogue:write"))],
):
    tenant = _tenant(request, principal)
    _object_scope(request, principal, kind, "write")
    existing = _binding(session, tenant, kind, target_id, revision)
    if existing is None:
        if _current_revision(session, tenant, kind, target_id, lock=True) != revision:
            _fail(
                request,
                409,
                "CATALOGUE_TARGET_UNAVAILABLE",
                "DOMAIN_CONFLICT",
                "The target revision is unavailable or no longer current.",
            )
        _require_definition(session, request, tenant, "material", body.material)
        if body.quality is not None:
            _require_definition(session, request, tenant, "quality", body.quality)
    row = CatalogueBinding(
        id=f"cbn_{uuid4().hex}",
        organization_id=tenant,
        target_revision=revision,
        material_id=body.material.id,
        material_revision=body.material.revision,
        quality_id=body.quality.id if body.quality else None,
        quality_revision=body.quality.revision if body.quality else None,
        created_by=principal.actor_id,
        created_at=datetime.now(UTC),
        **{TARGETS[kind][1].key: target_id},
    )
    expected = body.model_dump(mode="json") | {
        "target_kind": kind,
        "target": {"id": target_id, "revision": revision},
    }
    return _commit_immutable(
        session,
        request,
        response,
        principal,
        row,
        lambda: _binding(session, tenant, kind, target_id, revision),
        lambda item: _binding_data(item, kind, target_id),
        expected,
        "catalogue.binding.recorded",
    )


@router.get("/bindings/{kind}/{target_id}/{revision}")
def get_binding(
    kind: TargetKind,
    target_id: Identifier,
    revision: Revision,
    request: Request,
    session: Annotated[Session, Depends(db_session)],
    principal: Annotated[Principal, Depends(scope_required("catalogue:read"))],
):
    tenant = _tenant(request, principal)
    _object_scope(request, principal, kind, "read")
    row = _binding(session, tenant, kind, target_id, revision)
    if row is None:
        return _envelope(request, {"outcome": "UNKNOWN", "reason": "BINDING_UNAVAILABLE"})
    return _envelope(request, _binding_data(row, kind, target_id))


@router.post("/compare")
def compare(
    body: ComparisonInput,
    request: Request,
    session: Annotated[Session, Depends(db_session)],
    principal: Annotated[Principal, Depends(scope_required("catalogue:read"))],
):
    tenant = _tenant(request, principal)
    targets = [("resource-state", body.source), ("demand", body.demand)]
    if body.capability is not None:
        targets.append(("capability", body.capability))
    for kind, _ in targets:
        _object_scope(request, principal, kind, "read")
    reasons = []
    references = []
    for kind, ref in targets:
        if _current_revision(session, tenant, kind, ref.id, lock=True) != ref.revision:
            reasons.append({"target_kind": kind, "reason": "REVISION_UNAVAILABLE"})
            continue
        binding = _binding(session, tenant, kind, ref.id, ref.revision)
        if binding is None:
            reasons.append({"target_kind": kind, "reason": "BINDING_UNAVAILABLE"})
        elif binding.quality_id is None:
            reasons.append({"target_kind": kind, "reason": "QUALITY_UNSPECIFIED"})
        else:
            references.append(
                (
                    binding.material_id,
                    binding.material_revision,
                    binding.quality_id,
                    binding.quality_revision,
                )
            )
    outcome = "UNKNOWN" if reasons else "MATCH" if len(set(references)) == 1 else "MISMATCH"
    return _envelope(
        request,
        {
            "outcome": outcome,
            "basis": "DECLARED_REFERENCES",
            "qualification": "UNKNOWN",
            "reasons": reasons,
        },
    )


@router.post("/transformation-basis")
def transformation_basis(
    body: TransformationInput,
    request: Request,
    session: Annotated[Session, Depends(db_session)],
    principal: Annotated[Principal, Depends(scope_required("catalogue:read"))],
):
    tenant = _tenant(request, principal)
    for leg in (*body.inputs, *body.expected_outputs):
        _require_definition(session, request, tenant, "material", leg.material)
        try:
            quantity = Quantity(
                leg.quantity.value, leg.quantity.unit, leg.quantity.unit_registry_version
            )
            if quantity.value <= 0:
                raise DomainError("Declared transformation leg amounts must be positive.")
            request.app.state.unit_registry.validate(quantity)
        except DomainError as exc:
            _fail(request, 422, exc.code, "VALIDATION_FAILURE", str(exc))
    return _envelope(
        request,
        body.model_dump(mode="json")
        | {
            "basis": "SYNTHETIC_DECLARATION",
            "actual_outputs": None,
            "outcome": "UNKNOWN",
        },
    )
