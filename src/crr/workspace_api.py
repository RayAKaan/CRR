"""MD008-C — minimal browser CRR Workspace on the shared assessment service.

Synthetic-demo-only browser UI (server-rendered HTML, no new framework) that shares
the MVP-7 assessment service: dataset selection, synthetic data entry, execution
(resource-first / demand-first) and inspection with route visualization, economic
transparency, blocker / unrealized-opportunity UX, and JSON/CSV export.

Every page carries an unmistakable SYNTHETIC DEMO banner. The workspace performs no
commercial transactions and no canonical state mutations beyond explicitly entered
synthetic demo records in the caller's own tenant (provenance-marked
``CRR_WORKSPACE_SYNTHETIC_DEMO``). All queries are tenant-filtered; assessment runs
reuse the read-only engine from ``crr.assessment_api``.
"""

from __future__ import annotations

import csv
import html
import io
import json
import urllib.parse
from datetime import UTC, datetime, timedelta
from decimal import Decimal, InvalidOperation
from hashlib import sha256
from typing import Annotated, Any
from uuid import uuid4

from fastapi import APIRouter, Depends, Request
from fastapi.responses import HTMLResponse, RedirectResponse, Response
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from crr.agreement_model import Agreement
from crr.assessment_api import (
    _load_capabilities,
    _load_transformations,
    _result_data,
)
from crr.capability_model import Capability
from crr.demand_model import Demand
from crr.domain.assessment import (
    AssessmentLimits,
    EconomicAssumptions,
    EconomicPerspectiveChoice,
    FixedCost,
    PerUnitCost,
    assess_demand_first,
    assess_resource_first,
)
from crr.domain.economics import Money
from crr.domain.errors import DomainError
from crr.execution_model import Execution
from crr.execution_operation_model import ExecutionOperation
from crr.genesis_model import (
    DecisionReceipt,
    DiscoverySession,
    IndustrialIntent,
    InvestigationBudget,
    LearningEpisode,
    OpportunityHypothesis,
    OpportunityProgramme,
    ValueRecord,
)
from crr.genesis_service import GenesisError as GenesisDomainErrorAlias
from crr.knowledge_model import KnowledgeEntry
from crr.models import Actor, APIKey, Location, Resource, ResourceState
from crr.offer_model import Offer
from crr.opportunity_model import Opportunity
from crr.qualification_model import Qualification
from crr.reservation_api import _domain as _domain_reservation
from crr.reservation_model import Reservation as ReservationRecord
from crr.routing_api import _domain_demand, _domain_state
from crr.transaction_model import Transaction
from crr.transformation_model import Transformation
from crr.verification_model import VerificationRecord
from crr.workflow_api import compute_freshness
from crr.workspace_run_model import WorkspaceRun  # noqa: F401 - registers the table for create_all

router = APIRouter()

COOKIE = "crr_ws"
BANNER = (
    "SYNTHETIC DEMO WORKSPACE — synthetic data only. Results are deterministic "
    "computations over synthetic records: not real-world validation, not a quotation, "
    "and no authorization of any physical, financial or commercial action."
)
DISCLAIMER = (
    "Ranking covers only feasible candidates with fully comparable economics and no "
    "mandatory unknowns; it is not network-wide optimization. Partial economics are "
    "disclosed, never ranked. UNKNOWN blocks. Assessments are read-only observations."
)
FORBIDDEN_CLAIMS = (
    "guaranteed savings",
    "best possible route",
    "fully compliant",
    "verified supplier",
    "ready for shipment",
    "ai-certified",
    "zero-risk",
    "zero risk",
)
MAX_STORED_RUNS = 50


def _api():
    from crr import api

    return api


def _esc(value: Any) -> str:
    return html.escape(str(value), quote=True)


async def _form(request: Request) -> dict[str, str]:
    """Parse a browser form POST without extra dependencies (urlencoded or JSON)."""
    body = await request.body()
    content_type = request.headers.get("content-type", "")
    if "application/json" in content_type:
        data = json.loads(body.decode("utf-8") or "{}")
        if not isinstance(data, dict):
            raise DomainError("JSON body must be an object.")
        return {str(k): str(v) for k, v in data.items()}
    parsed = urllib.parse.parse_qs(body.decode("utf-8"), keep_blank_values=True)
    return {k: v[-1] for k, v in parsed.items()}


def _bool_field(form: dict[str, str], key: str, default: bool) -> bool:
    """Checkbox semantics: present (any value) means checked; absent means default."""
    if key not in form:
        return default
    return form[key].lower() not in ("", "0", "false", "off", "unchecked")


def _page(title: str, body: str, *, status_code: int = 200, mobile: bool = False) -> HTMLResponse:
    viewport = (
        '<meta name="viewport" content="width=device-width, initial-scale=1">' if mobile else ""
    )
    return HTMLResponse(
        f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">{viewport}
<title>CRR Workspace (synthetic demo) — {_esc(title)}</title>
<style>
 body {{ font-family: system-ui, sans-serif; margin: 0; background: #f6f7f9; color: #1c2330; }}
 .banner {{ background: #7a1f1f; color: #fff; padding: 8px 16px; font-weight: 600; }}
 nav {{ background: #1c2330; padding: 8px 16px; }}
 nav a {{ color: #cfe3ff; margin-right: 14px; text-decoration: none; }}
 main {{ padding: 16px 24px; max-width: 1100px; }}
 table {{ border-collapse: collapse; background: #fff; margin: 8px 0;
  display: block; overflow-x: auto; max-width: 100%; }}
 th, td {{ border: 1px solid #d4d9e0; padding: 4px 8px; font-size: 13px; text-align: left; }}
 th {{ background: #eceff3; }}
 .card {{ background: #fff; border: 1px solid #d4d9e0; border-radius: 6px;
  padding: 12px 16px; margin: 10px 0; }}
 .feasible {{ color: #146c2e; font-weight: 600; }}
 .infeasible {{ color: #a12020; font-weight: 600; }}
 .unknown {{ color: #8a6100; font-weight: 600; }}
 .muted {{ color: #5b6472; font-size: 12px; }}
 form label {{ display: block; margin: 6px 0 2px; font-size: 13px; }}
 input, select {{ padding: 3px 6px; font-size: 13px; }}
 button {{ padding: 5px 12px; margin-top: 8px; }}
 pre {{ background: #eceff3; padding: 8px; overflow-x: auto; font-size: 12px; }}
</style></head><body>
<div class="banner">{_esc(BANNER)}</div>
<nav><a href="/workspace">Dashboard</a>
<a href="/workspace/datasets">Datasets</a>
<a href="/workspace/enter">Enter synthetic data</a><a href="/workspace/run">Run assessment</a>
<a href="/workspace/coordination">Coordination</a><a href="/workspace/knowledge">Knowledge</a>
<a href="/workspace/qualifications">Qualifications</a><a href="/workspace/logout">Sign out</a></nav>
<main><h1>{_esc(title)}</h1>{body}</main></body></html>""",
        status_code=status_code,
    )


def _workspace_principal(request: Request, session: Session):
    """Cookie-based session over the same API-key store; tenant + scope enforced."""
    raw = request.cookies.get(COOKIE)
    if not raw:
        return None
    key = session.scalar(
        select(APIKey).where(
            APIKey.secret_hash == sha256(raw.encode("utf-8")).hexdigest(),
            APIKey.revoked.is_(False),
        )
    )
    if key is None:
        return None
    actor = session.scalar(
        select(Actor).where(
            Actor.id == key.actor_id,
            Actor.organization_id == key.organization_id,
            Actor.active.is_(True),
        )
    )
    if actor is None:
        return None
    from crr.security import key_is_usable

    if not key_is_usable(key):
        return None
    principal = _api().Principal(key.organization_id, key.actor_id, key.scopes)
    if "assessments:compute" not in principal.scopes and "admin:*" not in principal.scopes:
        return None
    return principal


def _session_dependency():
    return _api().db_session


def _require(request: Request, session: Session):
    principal = _workspace_principal(request, session)
    if principal is None:
        return None, RedirectResponse("/workspace/login", status_code=303)
    return principal, None


def _save_run(
    session: Session,
    principal,
    *,
    data: dict[str, Any],
    mode: str,
    subject_id: str | None,
    now: datetime,
) -> str:
    """Persist a saved assessment run durably (append-only, tenant-scoped).

    Reuses the application's PostgreSQL/SQLite persistence rather than
    process-local state, so a saved run and its report survive a restart.
    """
    run_id = uuid4().hex[:16]
    session.add(
        WorkspaceRun(
            id=run_id,
            organization_id=principal.organization_id,
            created_by=principal.actor_id,
            mode=mode,
            subject_id=subject_id,
            payload=data,
            created_at=now,
        )
    )
    # keep a bounded history per tenant (oldest evicted beyond MAX_STORED_RUNS)
    stale_ids = session.scalars(
        select(WorkspaceRun.id)
        .where(WorkspaceRun.organization_id == principal.organization_id)
        .order_by(WorkspaceRun.created_at.desc())
        .offset(MAX_STORED_RUNS)
    ).all()
    for stale in stale_ids:
        session.delete(session.get(WorkspaceRun, stale))
    session.commit()
    return run_id


def _get_run(session: Session, principal, run_id: str) -> dict[str, Any] | None:
    """Tenant-scoped load of a saved run, in the historical dict shape."""
    row = session.scalar(
        select(WorkspaceRun).where(
            WorkspaceRun.organization_id == principal.organization_id,
            WorkspaceRun.id == run_id,
        )
    )
    if row is None:
        return None
    return {
        "data": row.payload,
        "created_at": row.created_at.isoformat(),
        "organization_id": row.organization_id,
        "mode": row.mode,
        "subject_id": row.subject_id,
    }


def _demo_location(session: Session, org_id: str, actor_id: str) -> str:
    row = session.scalar(select(Location).where(Location.organization_id == org_id))
    if row is not None:
        return row.id
    now = datetime.now(UTC)
    location_id = f"loc_{org_id}_demo"
    session.add(
        Location(
            id=location_id,
            organization_id=org_id,
            name="Synthetic demo yard",
            address=None,
            latitude=None,
            longitude=None,
            jurisdiction="SA-RYD",
            provenance={"source_type": "CRR_WORKSPACE_SYNTHETIC_DEMO"},
            created_at=now,
        )
    )
    return location_id


# --- Preset synthetic datasets A-H (selection) ------------------------------------
#
# Eight spec-driven synthetic datasets. Each record is demo-only; every write is
# provenance-marked CRR_WORKSPACE_SYNTHETIC_DEMO. Expected outcomes are asserted in
# tests/test_workspace_api.py and documented in docs/programme/MD008_DEMO_ENVIRONMENTS.md.

PRESET_DATASETS: dict[str, dict[str, Any]] = {
    "A_hdpe_pellet": {
        "label": "Dataset A — HDPE offcut: direct + transformation routes (synthetic)",
        "description": "One HDPE offcut state with a reservation, two demands (direct offcut, "
        "pellet via transformation), one capability. Expect FEASIBLE direct + transformation "
        "candidates and a ranked comparison.",
        "records": [
            {
                "type": "state",
                "state_id": "rst_{org}_hdpe",
                "resource_id": "res_{org}_hdpe",
                "state_type": "HDPE_OFFCUT",
                "quantity": "100.000",
                "quality": {"melt_flow_index": "0.8"},
            },
            {
                "type": "reservation",
                "rsv_id": "rsv_{org}_hdpe",
                "state_id": "rst_{org}_hdpe",
                "value": "30.000",
                "unit": "t",
            },
            {
                "type": "demand",
                "demand_id": "dem_{org}_direct",
                "required_state": "HDPE_OFFCUT",
                "min": "10.000",
                "target": "20.000",
                "max": "30.000",
                "price": "100",
            },
            {
                "type": "demand",
                "demand_id": "dem_{org}_pellet",
                "required_state": "HDPE_PELLET",
                "min": "10.000",
                "target": "20.000",
                "max": "30.000",
                "price": "260",
            },
            {
                "type": "processing",
                "cap_id": "cap_{org}_A",
                "tr_id": "tr_{org}_A",
                "input_state": "HDPE_OFFCUT",
                "output_state": "HDPE_PELLET",
                "yield_target": "0.80",
                "cost": "50",
            },
        ],
    },
    "B_aluminum_contrast": {
        "label": "Dataset B — aluminum scrap vs incompatible demand (synthetic)",
        "description": "One aluminum scrap state and one HDPE demand. Expect an INFEASIBLE "
        "candidate with a MATERIAL_OR_STATE_INCOMPATIBLE blocker (unrealized opportunity).",
        "records": [
            {
                "type": "state",
                "state_id": "rst_{org}_alu",
                "resource_id": "res_{org}_alu",
                "state_type": "ALUMINUM_SCRAP",
                "quantity": "15.000",
            },
            {
                "type": "demand",
                "demand_id": "dem_{org}_hdpeB",
                "required_state": "HDPE_OFFCUT",
                "min": "5.000",
                "target": "10.000",
                "max": "20.000",
                "price": "100",
            },
        ],
    },
    "C_quantity_shortfall": {
        "label": "Dataset C — quantity shortfall blocker (synthetic)",
        "description": "Available quantity below the demand minimum. Expect INFEASIBLE with a "
        "quantified QUANTITY_SHORTFALL blocker.",
        "records": [
            {
                "type": "state",
                "state_id": "rst_{org}_c",
                "resource_id": "res_{org}_c",
                "state_type": "HDPE_OFFCUT",
                "quantity": "25.000",
            },
            {
                "type": "reservation",
                "rsv_id": "rsv_{org}_c",
                "state_id": "rst_{org}_c",
                "value": "10.000",
                "unit": "t",
            },
            {
                "type": "demand",
                "demand_id": "dem_{org}_c",
                "required_state": "HDPE_OFFCUT",
                "min": "30.000",
                "target": "30.000",
                "max": "30.000",
                "price": "100",
            },
        ],
    },
    "D_fully_reserved": {
        "label": "Dataset D — fully reserved state (synthetic)",
        "description": "Reservation equals the full quantity. Expect available_quantity 0 and "
        "quantity-shortfall blockers on every candidate.",
        "records": [
            {
                "type": "state",
                "state_id": "rst_{org}_d",
                "resource_id": "res_{org}_d",
                "state_type": "HDPE_OFFCUT",
                "quantity": "10.000",
            },
            {
                "type": "reservation",
                "rsv_id": "rsv_{org}_d",
                "state_id": "rst_{org}_d",
                "value": "10.000",
                "unit": "t",
            },
            {
                "type": "demand",
                "demand_id": "dem_{org}_d",
                "required_state": "HDPE_OFFCUT",
                "min": "5.000",
                "target": "5.000",
                "max": "8.000",
                "price": "100",
            },
        ],
    },
    "E_mixed_unit_reservation": {
        "label": "Dataset E — mixed-unit reservation fails closed (synthetic)",
        "description": "An ACTIVE reservation in kg against a tonne state cannot be subtracted "
        "safely. Expect AVAILABILITY_UNKNOWN (fail-closed), never a guessed number.",
        "records": [
            {
                "type": "state",
                "state_id": "rst_{org}_e",
                "resource_id": "res_{org}_e",
                "state_type": "HDPE_OFFCUT",
                "quantity": "10.000",
            },
            {
                "type": "reservation",
                "rsv_id": "rsv_{org}_e",
                "state_id": "rst_{org}_e",
                "value": "5000",
                "unit": "kg",
            },
            {
                "type": "demand",
                "demand_id": "dem_{org}_e",
                "required_state": "HDPE_OFFCUT",
                "min": "5.000",
                "target": "5.000",
                "max": "8.000",
                "price": "100",
            },
        ],
    },
    "F_partial_economics": {
        "label": "Dataset F — omitted applicable economics disclosed as PARTIAL (synthetic)",
        "description": "Feasible route, but the caller omits an applicable cost component. "
        "Expect economics status PARTIAL with disclosed not_included and NO ranking.",
        "records": [
            {
                "type": "state",
                "state_id": "rst_{org}_f",
                "resource_id": "res_{org}_f",
                "state_type": "HDPE_OFFCUT",
                "quantity": "50.000",
            },
            {
                "type": "demand",
                "demand_id": "dem_{org}_f",
                "required_state": "HDPE_OFFCUT",
                "min": "10.000",
                "target": "20.000",
                "max": "30.000",
                "price": "100",
            },
        ],
    },
    "G_mandatory_unknown": {
        "label": "Dataset G — mandatory quality unknown blocks ranking (synthetic)",
        "description": "Demand requires a quality key the state does not carry. Expect FEASIBLE "
        "candidate with mandatory_unknowns, excluded from ranking.",
        "records": [
            {
                "type": "state",
                "state_id": "rst_{org}_g",
                "resource_id": "res_{org}_g",
                "state_type": "HDPE_OFFCUT",
                "quantity": "50.000",
                "quality": {"melt_flow_index": "0.8"},
            },
            {
                "type": "demand",
                "demand_id": "dem_{org}_g",
                "required_state": "HDPE_OFFCUT",
                "min": "10.000",
                "target": "20.000",
                "max": "30.000",
                "price": "100",
                "quality_requirements": {
                    "required_keys": ["melt_flow_index", "density_certificate"]
                },
            },
        ],
    },
    "H_multi_demand_ranking": {
        "label": "Dataset H — multi-demand ranking with yield economics (synthetic)",
        "description": "Several priced demands over one state plus a transformation; yield "
        "changes required input, so ranking must reflect per-output-unit economics.",
        "records": [
            {
                "type": "state",
                "state_id": "rst_{org}_h",
                "resource_id": "res_{org}_h",
                "state_type": "HDPE_OFFCUT",
                "quantity": "200.000",
                "quality": {"melt_flow_index": "0.8"},
            },
            {
                "type": "demand",
                "demand_id": "dem_{org}_h1",
                "required_state": "HDPE_OFFCUT",
                "min": "10.000",
                "target": "20.000",
                "max": "30.000",
                "price": "100",
            },
            {
                "type": "demand",
                "demand_id": "dem_{org}_h2",
                "required_state": "HDPE_OFFCUT",
                "min": "40.000",
                "target": "50.000",
                "max": "60.000",
                "price": "115",
            },
            {
                "type": "demand",
                "demand_id": "dem_{org}_h3",
                "required_state": "HDPE_PELLET",
                "min": "10.000",
                "target": "20.000",
                "max": "30.000",
                "price": "260",
            },
            {
                "type": "processing",
                "cap_id": "cap_{org}_H",
                "tr_id": "tr_{org}_H",
                "input_state": "HDPE_OFFCUT",
                "output_state": "HDPE_PELLET",
                "yield_target": "0.80",
                "cost": "50",
            },
        ],
    },
}


def _seed_preset(session: Session, org_id: str, key: str) -> list[str]:
    """Idempotently load a preset synthetic dataset into the caller's demo tenant."""
    now = datetime.now(UTC)
    later = now + timedelta(hours=24)
    actor_id = f"act_{org_id}"
    location_id = _demo_location(session, org_id, actor_id)
    prov = {
        "source_type": "CRR_WORKSPACE_SYNTHETIC_DEMO",
        "dataset": key,
        "note": "synthetic demo fixture; not a verified real-world record",
    }
    created: list[str] = []
    reg = "CRR-UNITS-0.1"

    def fmt(value: str) -> str:
        return value.replace("{org}", org_id)

    for record in PRESET_DATASETS[key]["records"]:
        kind = record["type"]
        if kind == "state":
            state_id, resource_id = fmt(record["state_id"]), fmt(record["resource_id"])
            if session.get(ResourceState, state_id) is None:
                if session.get(Resource, resource_id) is None:
                    session.add(
                        Resource(
                            id=resource_id,
                            organization_id=org_id,
                            resource_type=record["state_type"],
                            description="synthetic demo resource",
                            version=1,
                            created_by=actor_id,
                            provenance=prov,
                            created_at=now,
                        )
                    )
                    created.append(resource_id)
                session.add(
                    ResourceState(
                        id=state_id,
                        organization_id=org_id,
                        resource_id=resource_id,
                        resource_version=1,
                        state_type=record["state_type"],
                        quantity_value=record["quantity"],
                        unit="t",
                        unit_registry_version=reg,
                        location_id=location_id,
                        effective_at=now,
                        recorded_at=now,
                        created_by=actor_id,
                        provenance=prov,
                        quality=record.get("quality", {}),
                        physical_properties={},
                        predecessor_state_ids=[],
                    )
                )
                created.append(state_id)
        elif kind == "demand":
            demand_id = fmt(record["demand_id"])
            if session.get(Demand, demand_id) is None:
                session.add(
                    Demand(
                        id=demand_id,
                        organization_id=org_id,
                        required_state=record["required_state"],
                        quantity_min_value=Decimal(record["min"]),
                        quantity_target_value=Decimal(record["target"]),
                        quantity_max_value=Decimal(record["max"]),
                        remaining_quantity_value=Decimal(record["target"]),
                        unit="t",
                        unit_registry_version=reg,
                        status="ACTIVE",
                        location_constraints={},
                        timing_start=now - timedelta(hours=1),
                        timing_end=later,
                        quality_requirements=record.get("quality_requirements", {}),
                        pricing_constraints=(
                            {"price_per_unit": {"value": record["price"], "currency": "SAR"}}
                            if record.get("price")
                            else {}
                        ),
                        certifications=[],
                        regulatory_constraints={},
                        substitutions=[],
                        recurrence={},
                        version=1,
                        created_by=actor_id,
                        provenance=prov,
                        created_at=now,
                        updated_at=now,
                    )
                )
                created.append(demand_id)
        elif kind == "reservation":
            rsv_id = fmt(record["rsv_id"])
            if session.get(ReservationRecord, rsv_id) is None:
                state_id = fmt(record["state_id"])
                session.add(
                    ReservationRecord(
                        id=rsv_id,
                        organization_id=org_id,
                        agreement_id="agr_synthetic_demo",
                        resource_id=session.scalar(
                            select(ResourceState.resource_id).where(
                                ResourceState.id == state_id,
                                ResourceState.organization_id == org_id,
                            )
                        ),
                        resource_state_id=state_id,
                        resource_version=1,
                        quantity_value=Decimal(record["value"]),
                        quantity_unit=record.get("unit", "t"),
                        unit_registry_version=reg,
                        status=record.get("status", "ACTIVE"),
                        expires_at=later,
                        version=1,
                        created_by=actor_id,
                        created_at=now - timedelta(hours=1),
                        updated_at=now - timedelta(hours=1),
                        provenance=prov,
                    )
                )
                created.append(rsv_id)
        elif kind == "processing":
            cap_id, tr_id = fmt(record["cap_id"]), fmt(record["tr_id"])
            if session.get(Capability, cap_id) is None:
                y = Decimal(record["yield_target"])
                session.add(
                    Capability(
                        id=cap_id,
                        organization_id=org_id,
                        accepted_inputs=[{"state_type": record["input_state"]}],
                        output_specifications={"state_type": record["output_state"]},
                        transformation_ids=[tr_id],
                        capacity_value=Decimal("200"),
                        unit="t",
                        unit_registry_version=reg,
                        minimum_batch_value=None,
                        location_id=location_id,
                        operating_window_start=now - timedelta(hours=2),
                        operating_window_end=later + timedelta(hours=2),
                        processing_cost={
                            "per_input_unit": {"value": record["cost"], "currency": "SAR"}
                        },
                        certifications=[],
                        regulatory_constraints={},
                        status="ACTIVE",
                        version=1,
                        created_by=actor_id,
                        provenance=prov,
                        created_at=now,
                        updated_at=now,
                    )
                )
                session.add(
                    Transformation(
                        id=tr_id,
                        organization_id=org_id,
                        input_specifications=[{"state_type": record["input_state"]}],
                        output_specifications=[{"state_type": record["output_state"]}],
                        yield_min_value=y * Decimal("0.875"),
                        yield_target_value=y,
                        yield_max_value=min(y * Decimal("1.125"), Decimal("1")),
                        loss_residuals=[],
                        duration_seconds=3600,
                        capacity_value=Decimal("200"),
                        unit="t",
                        unit_registry_version=reg,
                        cost_metadata={},
                        quality_effects={},
                        regulatory_requirements={},
                        eligible_capability_ids=[cap_id],
                        eligible_location_ids=[location_id],
                        status="ACTIVE",
                        version=1,
                        created_by=actor_id,
                        provenance=prov,
                        created_at=now,
                        updated_at=now,
                    )
                )
                created.extend([cap_id, tr_id])
    return created


# --- Auth pages ------------------------------------------------------------------


_DESTINATIONS = {
    "network_en": "/workspace/network",
    "network_ar": "/workspace/network?ar=1",
    "offer": "/workspace/paths",
    "need": "/workspace/market",
}


def _entry(destination="", ar=False, status=200):
    def t(en, arabic):
        return arabic if ar else en

    hint = t(
        "Use the workspace key your administrator gave you. No AI service key is needed.",
        "استخدم مفتاح مساحة العمل الذي أعطاك إياه المسؤول. لا تحتاج إلى مفتاح لخدمة ذكاء اصطناعي.",
    )
    notice = t(
        "SYNTHETIC DEMO · Sample data only. No real transactions.",
        "عرض تجريبي ببيانات افتراضية فقط. لا توجد معاملات فعلية.",
    )
    title = t("Operator sign in", "تسجيل دخول المشغل")
    error = ""
    if status != 200:
        message = t(
            "Check your workspace key or contact your administrator.",
            "تحقق من مفتاح مساحة العمل أو تواصل مع المسؤول.",
        )
        error = f'<p role="alert">{message}</p>'
    return HTMLResponse(
        f"""<!doctype html>
<html lang="{t("en", "ar")}" dir="{t("ltr", "rtl")}"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title} · CRR by Nazmak</title>
<style>
body {{background:#faf6ed;color:#102e30;font:1rem/1.55 system-ui;margin:0}}
main {{max-width:25rem;margin:10vh auto;padding:1.5rem}}
input,button {{display:block;box-sizing:border-box;width:100%;font:inherit;
padding:.7rem;border:1px solid #426362;border-radius:.5rem;margin:.5rem 0 1rem}}
button {{background:#104d49;color:white;cursor:pointer}}
[role=alert] {{color:#96351b}}
</style></head><body><main><strong>CRR by Nazmak</strong>
<h1>{title}</h1>
<p>{hint}</p>
{error}
<form method="post" action="/workspace/login">
<input type="hidden" name="destination" value="{_esc(destination)}">
<input type="hidden" name="ar" value="{int(ar)}">
<label>{t("Workspace key", "مفتاح مساحة العمل")}
<input name="api_key" dir="ltr" type="password" required></label>
<button>{t("Sign in", "تسجيل الدخول")}</button></form>
<small>{notice}</small>
</main></body></html>""",
        status_code=status,
        headers={
            "Cache-Control": "no-store",
            "Content-Security-Policy": "default-src 'none'; style-src 'unsafe-inline'; "
            "form-action 'self'; base-uri 'none'; frame-ancestors 'none'",
        },
    )


@router.get("/workspace/login", response_class=HTMLResponse)
def login_page(request: Request):
    start = request.query_params.get("start")
    ar = request.query_params.get("ar") == "1"
    target = ""
    if getattr(request.app.state, "network_plans", {}):
        if start in ("offer", "need"):
            target = start
        elif request.query_params.get("network") == "1":
            target = "network_ar" if ar else "network_en"
    return _entry(target, ar)


@router.post("/workspace/login")
async def login_post(
    request: Request,
    session: Annotated[Session, Depends(_session_dependency())],
):
    try:
        form = await _form(request)
    except (DomainError, ValueError, RecursionError):
        return _entry(status=400)
    target = form.get("destination", "")
    if target not in _DESTINATIONS or not getattr(request.app.state, "network_plans", {}):
        target = ""
    ar = form.get("ar") == "1" or target == "network_ar"
    api_key = form.get("api_key", "")
    key = session.scalar(
        select(APIKey).where(
            APIKey.secret_hash == sha256(api_key.encode("utf-8")).hexdigest(),
            APIKey.revoked.is_(False),
        )
    )
    if key is None:
        return _entry(target, ar, 401)
    from crr.security import key_is_usable

    if not key_is_usable(key):
        return _entry(target, ar, 401)
    actor = session.scalar(
        select(Actor).where(
            Actor.id == key.actor_id,
            Actor.organization_id == key.organization_id,
            Actor.active.is_(True),
        )
    )
    if actor is None or ("assessments:compute" not in key.scopes and "admin:*" not in key.scopes):
        return _entry(target, ar, 403)
    location = _DESTINATIONS.get(target, "/workspace")
    response = RedirectResponse(location, status_code=303)
    # CP41 (MD014): HttpOnly + SameSite=Lax always; Secure when the request is
    # HTTPS (or explicitly forced via CRR_COOKIE_SECURE=1 behind a TLS proxy).
    import os as _os

    secure = request.url.scheme == "https" or _os.getenv("CRR_COOKIE_SECURE", "").lower() in (
        "1",
        "true",
        "yes",
    )
    response.set_cookie(
        COOKIE, api_key, httponly=True, samesite="lax", secure=secure, path="/", max_age=8 * 3600
    )
    return response


@router.get("/workspace/logout")
def logout():
    response = RedirectResponse("/workspace/login", status_code=303)
    response.delete_cookie(COOKIE, path="/")
    return response


# --- Dashboard / datasets --------------------------------------------------------


@router.get("/workspace", response_class=HTMLResponse)
def dashboard(request: Request, session: Annotated[Session, Depends(_session_dependency())]):
    principal, redirect = _require(request, session)
    if redirect is not None:
        return redirect
    states = session.scalars(
        select(ResourceState)
        .where(ResourceState.organization_id == principal.organization_id)
        .order_by(ResourceState.id)
    ).all()
    demands = session.scalars(
        select(Demand)
        .where(Demand.organization_id == principal.organization_id, Demand.status == "ACTIVE")
        .order_by(Demand.id)
    ).all()
    caps = session.scalars(
        select(Capability)
        .where(
            Capability.organization_id == principal.organization_id, Capability.status == "ACTIVE"
        )
        .order_by(Capability.id)
    ).all()
    state_rows = "".join(
        f"<tr><td>{_esc(s.id)}</td><td>{_esc(s.state_type)}</td>"
        f"<td>{_esc(s.quantity_value)} {_esc(s.unit)}</td>"
        f"<td>{_esc((s.provenance or {}).get('source_type', ''))}</td></tr>"
        for s in states
    )
    demand_rows = "".join(
        f"<tr><td>{_esc(d.id)}</td><td>{_esc(d.required_state)}</td>"
        f"<td>{_esc(d.quantity_target_value)} {_esc(d.unit)}</td></tr>"
        for d in demands
    )
    cap_rows = "".join(
        f"<tr><td>{_esc(c.id)}</td><td>{_esc(c.output_specifications)}</td></tr>" for c in caps
    )
    choices = ""
    if getattr(request.app.state, "network_plans", {}):
        choices = """<div class="card"><h2>Start a review</h2>
        <a href="/workspace/paths">I have a resource</a> ·
        <a href="/workspace/market">I need an input</a> ·
        <a href="/workspace/network">Improve my network</a></div>"""
    body = f"""{choices}
<div class="card"><h2>Demo tenant: {_esc(principal.organization_id)}</h2>
<p class="muted">All records below are synthetic demo records in your own tenant.</p></div>
<div class="card"><h2>Resource states</h2>
<table><tr><th>id</th><th>state type</th><th>quantity</th><th>provenance</th></tr>
{state_rows or NO_ROWS4}</table></div>
<div class="card"><h2>Demands</h2>
<table><tr><th>id</th><th>required state</th><th>target</th></tr>
{demand_rows or '<tr><td colspan="3">none yet</td></tr>'}</table></div>
<div class="card"><h2>Processing capabilities</h2>
<table><tr><th>id</th><th>output</th></tr>
{cap_rows or '<tr><td colspan="2">none yet</td></tr>'}</table></div>
<div class="card"><p>Next: <a href="/workspace/datasets">select a dataset</a>,
<a href="/workspace/enter">enter synthetic data</a>, or
<a href="/workspace/run">run an assessment</a>.</p></div>"""
    if (
        getattr(request.app.state, "catalogue_development_tenant", None)
        == getattr(request.app.state, "verification_development_tenant", None)
        == principal.organization_id
    ):
        body = '<p><a href="/workspace/recipients">Compare recipient quotes</a></p>' + body
        if "admin:*" in principal.scopes or {
            "demands:read",
            "qualifications:read",
            "knowledge:read",
        }.issubset(principal.scopes):
            body = (
                """<div class="card"><h2>Check a material lot</h2>
            <p><a href="/workspace/sources">Industrial sources</a> ·
            <a href="/workspace/recipients/find">Find recipients</a></p></div>"""
                + body
            )
    return _page("Dashboard", body)


@router.get("/workspace/coordination", response_class=HTMLResponse)
def coordination_page(
    request: Request, session: Annotated[Session, Depends(_session_dependency())]
):
    """MD013 CP02: workspace visibility of freshness, workflow and evidence records.

    Read-only, session-authed, tenant-scoped. Shows each opportunity's recomputed
    freshness verdict, workflow object counts, and the planned/reported/verified
    distinction across execution operations and verification records. Nothing here
    mutates canonical state or authorizes anything.
    """
    principal, redirect = _require(request, session)
    if redirect is not None:
        return redirect
    org = principal.organization_id
    opportunities = session.scalars(
        select(Opportunity).where(Opportunity.organization_id == org).order_by(Opportunity.id)
    ).all()
    registry = request.app.state.unit_registry
    rows = []
    for opp in opportunities:
        freshness = compute_freshness(session, org, registry, opp)
        offers = session.scalars(
            select(Offer).where(Offer.organization_id == org, Offer.opportunity_id == opp.id)
        ).all()
        offer_ids = [o.id for o in offers]
        agreements = (
            session.scalars(
                select(Agreement).where(
                    Agreement.organization_id == org, Agreement.offer_id.in_(offer_ids)
                )
            ).all()
            if offer_ids
            else []
        )
        agreement_ids = [a.id for a in agreements]
        reservations = (
            session.scalars(
                select(ReservationRecord).where(
                    ReservationRecord.organization_id == org,
                    ReservationRecord.agreement_id.in_(agreement_ids),
                )
            ).all()
            if agreement_ids
            else []
        )
        transactions = session.scalars(
            select(Transaction).where(
                Transaction.organization_id == org, Transaction.opportunity_id == opp.id
            )
        ).all()
        execution_rows = (
            session.scalars(
                select(Execution).where(
                    Execution.organization_id == org, Execution.agreement_id.in_(agreement_ids)
                )
            ).all()
            if agreement_ids
            else []
        )
        execution_ids = [e.id for e in execution_rows]
        operations = (
            session.scalars(
                select(ExecutionOperation).where(
                    ExecutionOperation.organization_id == org,
                    ExecutionOperation.execution_id.in_(execution_ids),
                )
            ).all()
            if execution_ids
            else []
        )
        subjects = set(execution_ids) | {o.id for o in operations} | {t.id for t in transactions}
        verifications = (
            session.scalars(
                select(VerificationRecord).where(
                    VerificationRecord.organization_id == org,
                    VerificationRecord.event_subject_id.in_(subjects),
                )
            ).all()
            if subjects
            else []
        )
        planned = sum(1 for o in operations if o.mode == "PLANNED")
        reported = sum(1 for o in operations if o.mode == "REPORTED")
        verdict = freshness["verdict"]
        verdict_color = "#1a7f37" if verdict == "FRESH" else "#b42318"
        rows.append(
            "<tr>"
            f"<td>{_esc(opp.id)}</td>"
            f"<td>{_esc(opp.status)}</td>"
            f'<td style="color:{verdict_color};font-weight:600">{verdict}</td>'
            f"<td>{len(offers)} / {len(agreements)} / {len(reservations)} / "
            f"{len(transactions)} / {len(execution_rows)}</td>"
            f"<td>{planned} planned / {reported} reported</td>"
            f"<td>{len(verifications)} verification record(s)</td>"
            f"<td>{_esc(opp.valid_until.isoformat())}</td>"
            "</tr>"
        )
    body = f"""
<div class="card"><h2>Coordination status (read-only, advisory)</h2>
<p class="muted">Freshness is recomputed deterministically from current canonical state.
FRESH is not a commercial commitment. Counts: offers / agreements / reservations /
transactions / executions. Operations are shown as planned vs reported; verification
records are determinations, distinct from both. Synthetic demo tenant:
{_esc(org)}</p>
<table><tr><th>opportunity</th><th>status</th><th>freshness</th><th>offers/agrmts/reserv/tx/exec</th>
<th>operations</th><th>verification</th><th>valid until</th></tr>
{"".join(rows) or '<tr><td colspan="7">no opportunities yet</td></tr>'}</table></div>
<div class="card"><p><a href="/workspace">back to dashboard</a></p></div>"""
    return _page("Coordination status", body)


@router.get("/workspace/datasets", response_class=HTMLResponse)
def datasets_page(request: Request, session: Annotated[Session, Depends(_session_dependency())]):
    principal, redirect = _require(request, session)
    if redirect is not None:
        return redirect
    rows = "".join(
        f"<tr><td>{_esc(key)}</td><td>{_esc(spec['label'])}</td>"
        f"<td>{_esc(spec['description'])}</td>"
        f"<td><form method='post' action='/workspace/datasets/{_esc(key)}/load'>"
        f"<button type='submit'>Load into my demo tenant</button></form></td></tr>"
        for key, spec in PRESET_DATASETS.items()
    )
    body = f"""
<div class="card"><h2>Preset synthetic datasets</h2>
<p class="muted">Loading is idempotent and writes only into your own tenant, with
provenance source <code>CRR_WORKSPACE_SYNTHETIC_DEMO</code>.</p>
<table><tr><th>key</th><th>label</th><th>contents</th><th></th></tr>{rows}</table></div>"""
    return _page("Datasets", body)


@router.post("/workspace/datasets/{key}/load")
def load_dataset(
    key: str,
    request: Request,
    session: Annotated[Session, Depends(_session_dependency())],
):
    principal, redirect = _require(request, session)
    if redirect is not None:
        return redirect
    if key not in PRESET_DATASETS:
        return _page("Unknown dataset", "<p>No such preset dataset.</p>", status_code=404)
    try:
        created = _seed_preset(session, principal.organization_id, key)
        session.commit()
    except (IntegrityError, DomainError, InvalidOperation) as exc:
        session.rollback()
        return _page("Dataset load failed", f"<p>Safe error: {_esc(exc)}</p>", status_code=400)
    body = (
        f"<div class='card'><h2>Loaded {_esc(key)}</h2>"
        f"<p>Created/ensured: {_esc(', '.join(created) or 'already present')}</p>"
        f"<p><a href='/workspace/run'>Run an assessment</a></p></div>"
    )
    return _page("Dataset loaded", body)


# --- Synthetic data entry --------------------------------------------------------


@router.get("/workspace/enter", response_class=HTMLResponse)
def enter_page(request: Request, session: Annotated[Session, Depends(_session_dependency())]):
    principal, redirect = _require(request, session)
    if redirect is not None:
        return redirect
    body = """
<div class="card"><h2>Add synthetic resource state</h2>
<form method="post" action="/workspace/enter/state">
<label>state id <input name="state_id" required></label>
<label>resource id <input name="resource_id" required></label>
<label>state type <input name="state_type" value="HDPE_OFFCUT" required></label>
<label>quantity <input name="quantity" value="100.000" required></label>
<label>unit <select name="unit"><option>t</option><option>kg</option><option>g</option></select>
</label>
<button type="submit">Add state</button></form></div>
<div class="card"><h2>Add synthetic demand</h2>
<form method="post" action="/workspace/enter/demand">
<label>demand id <input name="demand_id" required></label>
<label>required state <input name="required_state" value="HDPE_OFFCUT" required></label>
<label>min <input name="minimum" value="10.000"></label>
<label>target <input name="target" value="20.000"></label>
<label>max <input name="maximum" value="30.000"></label>
<label>unit <select name="unit"><option>t</option><option>kg</option><option>g</option></select>
</label>
<label>price per unit (optional) <input name="price" value="100"></label>
<label>currency <input name="currency" value="SAR" size="4"></label>
<button type="submit">Add demand</button></form></div>
<div class="card"><h2>Add synthetic processing capability + transformation</h2>
<form method="post" action="/workspace/enter/processing">
<label>capability id <input name="capability_id" required></label>
<label>transformation id <input name="transformation_id" required></label>
<label>input state <input name="input_state" value="HDPE_OFFCUT"></label>
<label>output state <input name="output_state" value="HDPE_PELLET"></label>
<label>yield target <input name="yield_target" value="0.80"></label>
<label>processing cost per input unit <input name="processing_cost" value="50"></label>
<label>currency <input name="currency" value="SAR" size="4"></label>
<button type="submit">Add capability</button></form></div>"""
    return _page("Enter synthetic data", body)


def _prov() -> dict:
    return {
        "source_type": "CRR_WORKSPACE_SYNTHETIC_DEMO",
        "note": "synthetic demo record entered in the browser workspace; not a verified record",
    }


def _decimal(value: str, field: str) -> Decimal:
    try:
        return Decimal(value)
    except InvalidOperation as exc:
        raise DomainError(f"{field} is not a valid decimal number.") from exc


@router.post("/workspace/enter/state")
async def enter_state(
    request: Request,
    session: Annotated[Session, Depends(_session_dependency())],
):
    principal, redirect = _require(request, session)
    if redirect is not None:
        return redirect
    now = datetime.now(UTC)
    try:
        form = await _form(request)
        state_id = form.get("state_id", "").strip()
        resource_id = form.get("resource_id", "").strip()
        state_type = form.get("state_type", "").strip()
        quantity = form.get("quantity", "").strip()
        unit = form.get("unit", "t").strip()
        value = _decimal(quantity, "quantity")
        if value <= 0:
            raise DomainError("quantity must be positive.")
        location_id = _demo_location(session, principal.organization_id, principal.actor_id)
        if session.get(Resource, resource_id) is None:
            session.add(
                Resource(
                    id=resource_id,
                    organization_id=principal.organization_id,
                    resource_type=state_type,
                    description="synthetic demo resource",
                    version=1,
                    created_by=principal.actor_id,
                    provenance=_prov(),
                    created_at=now,
                )
            )
        session.add(
            ResourceState(
                id=state_id,
                organization_id=principal.organization_id,
                resource_id=resource_id,
                resource_version=1,
                state_type=state_type,
                quantity_value=str(value),
                unit=unit,
                unit_registry_version=request.app.state.unit_registry.version,
                location_id=location_id,
                effective_at=now,
                recorded_at=now,
                created_by=principal.actor_id,
                provenance=_prov(),
                quality={},
                physical_properties={},
                predecessor_state_ids=[],
            )
        )
        session.commit()
    except (DomainError, IntegrityError) as exc:
        session.rollback()
        return _page("Entry failed", f"<p>Safe error: {_esc(exc)}</p>", status_code=400)
    return RedirectResponse("/workspace", status_code=303)


@router.post("/workspace/enter/demand")
async def enter_demand(
    request: Request,
    session: Annotated[Session, Depends(_session_dependency())],
):
    principal, redirect = _require(request, session)
    if redirect is not None:
        return redirect
    now = datetime.now(UTC)
    try:
        form = await _form(request)
        demand_id = form.get("demand_id", "").strip()
        required_state = form.get("required_state", "").strip()
        minimum = form.get("minimum", "").strip()
        target = form.get("target", "").strip()
        maximum = form.get("maximum", "").strip()
        unit = form.get("unit", "t").strip()
        price = form.get("price", "").strip()
        currency = form.get("currency", "SAR").strip() or "SAR"
        qmin, qtarget, qmax = (
            _decimal(minimum, "min"),
            _decimal(target, "target"),
            _decimal(maximum, "max"),
        )
        if not (0 < qmin <= qtarget <= qmax):
            raise DomainError("require 0 < min <= target <= max.")
        pricing = (
            {"price_per_unit": {"value": str(_decimal(price, "price")), "currency": currency}}
            if price.strip()
            else {}
        )
        session.add(
            Demand(
                id=demand_id,
                organization_id=principal.organization_id,
                required_state=required_state,
                quantity_min_value=qmin,
                quantity_target_value=qtarget,
                quantity_max_value=qmax,
                remaining_quantity_value=qtarget,
                unit=unit,
                unit_registry_version=request.app.state.unit_registry.version,
                status="ACTIVE",
                location_constraints={},
                timing_start=now - timedelta(hours=1),
                timing_end=now + timedelta(hours=24),
                quality_requirements={},
                pricing_constraints=pricing,
                certifications=[],
                regulatory_constraints={},
                substitutions=[],
                recurrence={},
                version=1,
                created_by=principal.actor_id,
                provenance=_prov(),
                created_at=now,
                updated_at=now,
            )
        )
        session.commit()
    except (DomainError, IntegrityError) as exc:
        session.rollback()
        return _page("Entry failed", f"<p>Safe error: {_esc(exc)}</p>", status_code=400)
    return RedirectResponse("/workspace", status_code=303)


@router.post("/workspace/enter/processing")
async def enter_processing(
    request: Request,
    session: Annotated[Session, Depends(_session_dependency())],
):
    principal, redirect = _require(request, session)
    if redirect is not None:
        return redirect
    now = datetime.now(UTC)
    later = now + timedelta(hours=24)
    try:
        form = await _form(request)
        capability_id = form.get("capability_id", "").strip()
        transformation_id = form.get("transformation_id", "").strip()
        input_state = form.get("input_state", "").strip()
        output_state = form.get("output_state", "").strip()
        yield_target = form.get("yield_target", "").strip()
        processing_cost = form.get("processing_cost", "").strip()
        currency = form.get("currency", "SAR").strip() or "SAR"
        y = _decimal(yield_target, "yield target")
        if not (Decimal("0") < y <= Decimal("1")):
            raise DomainError("yield target must be in (0, 1].")
        cost = _decimal(processing_cost, "processing cost")
        location_id = _demo_location(session, principal.organization_id, principal.actor_id)
        session.add(
            Capability(
                id=capability_id,
                organization_id=principal.organization_id,
                accepted_inputs=[{"state_type": input_state}],
                output_specifications={"state_type": output_state},
                transformation_ids=[transformation_id],
                capacity_value=Decimal("200"),
                unit="t",
                unit_registry_version=request.app.state.unit_registry.version,
                minimum_batch_value=None,
                location_id=location_id,
                operating_window_start=now - timedelta(hours=2),
                operating_window_end=later + timedelta(hours=2),
                processing_cost={"per_input_unit": {"value": str(cost), "currency": currency}},
                certifications=[],
                regulatory_constraints={},
                status="ACTIVE",
                version=1,
                created_by=principal.actor_id,
                provenance=_prov(),
                created_at=now,
                updated_at=now,
            )
        )
        session.add(
            Transformation(
                id=transformation_id,
                organization_id=principal.organization_id,
                input_specifications=[{"state_type": input_state}],
                output_specifications=[{"state_type": output_state}],
                yield_min_value=y * Decimal("0.875"),
                yield_target_value=y,
                yield_max_value=min(y * Decimal("1.125"), Decimal("1")),
                loss_residuals=[],
                duration_seconds=3600,
                capacity_value=Decimal("200"),
                unit="t",
                unit_registry_version=request.app.state.unit_registry.version,
                cost_metadata={},
                quality_effects={},
                regulatory_requirements={},
                eligible_capability_ids=[capability_id],
                eligible_location_ids=[location_id],
                status="ACTIVE",
                version=1,
                created_by=principal.actor_id,
                provenance=_prov(),
                created_at=now,
                updated_at=now,
            )
        )
        session.commit()
    except (DomainError, IntegrityError) as exc:
        session.rollback()
        return _page("Entry failed", f"<p>Safe error: {_esc(exc)}</p>", status_code=400)
    return RedirectResponse("/workspace", status_code=303)


# --- Execution (shares the assessment service) ------------------------------------


@router.get("/workspace/run", response_class=HTMLResponse)
def run_page(request: Request, session: Annotated[Session, Depends(_session_dependency())]):
    principal, redirect = _require(request, session)
    if redirect is not None:
        return redirect
    states = session.scalars(
        select(ResourceState)
        .where(ResourceState.organization_id == principal.organization_id)
        .order_by(ResourceState.id)
    ).all()
    demands = session.scalars(
        select(Demand)
        .where(Demand.organization_id == principal.organization_id, Demand.status == "ACTIVE")
        .order_by(Demand.id)
    ).all()
    state_opts = "".join(
        f"<option value='{_esc(s.id)}'>{_esc(s.id)} ({_esc(s.state_type)})</option>" for s in states
    )
    demand_opts = "".join(
        f"<option value='{_esc(d.id)}'>{_esc(d.id)} ({_esc(d.required_state)})</option>"
        for d in demands
    )
    body = f"""
<div class="card"><h2>Run assessment (read-only)</h2>
<form method="post" action="/workspace/run">
<label>mode <select name="mode">
<option value="resource_first">resource-first (what can this resource serve?)</option>
<option value="demand_first">demand-first (which current resources could serve it?)</option>
</select></label>
<label>resource state <select name="resource_state_id">{state_opts}</select></label>
<label>demand <select name="demand_id">{demand_opts}</select></label>
<h3>Economics assumptions (disclosed, exact)</h3>
<label>currency <input name="currency" value="SAR" size="4"></label>
<label>perspective <select name="perspective"><option>BUYER</option>
<option>SUPPLIER</option></select></label>
<label>transport cost per unit <input name="transport" value="5"></label>
<label>transport unit <input name="transport_unit" value="t" size="3"></label>
<label>transport applicable <input type="checkbox" name="transport_applicable" checked></label>
<label>fixed cost label <input name="fixed_label" value="handling"></label>
<label>fixed cost value <input name="fixed_value" value="100"></label>
<label>fixed costs applicable <input type="checkbox" name="fixed_applicable" checked></label>
<button type="submit">Run assessment</button></form>
<p class="muted">{_esc(DISCLAIMER)}</p></div>"""
    return _page("Run assessment", body)


@router.post("/workspace/run")
async def run_post(
    request: Request,
    session: Annotated[Session, Depends(_session_dependency())],
):
    principal, redirect = _require(request, session)
    if redirect is not None:
        return redirect
    try:
        form = await _form(request)
    except (DomainError, ValueError) as exc:
        return _page("Run failed", f"<p>Safe error: {_esc(exc)}</p>", status_code=400)
    mode = form.get("mode", "resource_first")
    resource_state_id = form.get("resource_state_id", "")
    demand_id = form.get("demand_id", "")
    currency = (form.get("currency", "SAR") or "SAR").strip() or "SAR"
    perspective = form.get("perspective", "BUYER")
    transport = form.get("transport", "").strip()
    transport_unit = (form.get("transport_unit", "t") or "t").strip() or "t"
    transport_applicable = _bool_field(form, "transport_applicable", True)
    fixed_label = form.get("fixed_label", "")
    fixed_value = form.get("fixed_value", "").strip()
    fixed_applicable = _bool_field(form, "fixed_applicable", True)
    registry = request.app.state.unit_registry
    now = datetime.now(UTC)
    limits = AssessmentLimits()
    try:
        economics = EconomicAssumptions(
            currency=currency.strip()[:3].upper() or "SAR",
            perspective=EconomicPerspectiveChoice(perspective),
            transport_cost_per_unit=(
                PerUnitCost(_decimal(transport, "transport"), currency, transport_unit)
                if transport.strip()
                else None
            ),
            fixed_costs=(
                (
                    FixedCost(
                        fixed_label.strip() or "fixed",
                        Money(_decimal(fixed_value, "fixed value"), currency),
                    ),
                )
                if fixed_value.strip()
                else ()
            ),
            transport_applicable=transport_applicable,
            fixed_costs_applicable=fixed_applicable,
        )
    except (DomainError, InvalidOperation, ValueError) as exc:
        return _page("Run failed", f"<p>Safe error: {_esc(exc)}</p>", status_code=400)

    reservation_rows = session.scalars(
        select(ReservationRecord).where(
            ReservationRecord.organization_id == principal.organization_id
        )
    ).all()
    reservations_by_state = {}
    for row in reservation_rows:
        reservations_by_state.setdefault(row.resource_state_id, []).append(_domain_reservation(row))
    capabilities = _load_capabilities(session, principal.organization_id, limits.max_capabilities)
    transformations = _load_transformations(
        session, principal.organization_id, limits.max_transformations
    )

    if mode == "resource_first":
        state_row = session.scalar(
            select(ResourceState).where(
                ResourceState.id == resource_state_id,
                ResourceState.organization_id == principal.organization_id,
            )
        )
        if state_row is None:
            return _page(
                "Run failed", "<p>ResourceState not found in your tenant.</p>", status_code=404
            )
        source = _domain_state(state_row)
        available_demands = session.scalar(
            select(Demand.organization_id)
            .where(Demand.organization_id == principal.organization_id, Demand.status == "ACTIVE")
            .limit(1)
        )
        from sqlalchemy import func

        available_demands = session.scalar(
            select(func.count())
            .select_from(Demand)
            .where(Demand.organization_id == principal.organization_id, Demand.status == "ACTIVE")
        )
        demand_rows = session.scalars(
            select(Demand)
            .where(Demand.organization_id == principal.organization_id, Demand.status == "ACTIVE")
            .order_by(Demand.id)
            .limit(limits.max_demands)
        ).all()
        demands = [_domain_demand(item) for item in demand_rows]
        result = assess_resource_first(
            source=source,
            demands=demands,
            capabilities=capabilities,
            transformations=transformations,
            reservations=reservations_by_state.get(source.id, []),
            unit_registry=registry,
            limits=limits,
            economics=economics,
            now=now,
        )
        records_available, records_scanned = available_demands, len(demands)
    elif mode == "demand_first":
        demand_row = session.scalar(
            select(Demand).where(
                Demand.id == demand_id,
                Demand.organization_id == principal.organization_id,
            )
        )
        if demand_row is None:
            return _page("Run failed", "<p>Demand not found in your tenant.</p>", status_code=404)
        demand = _domain_demand(demand_row)
        from sqlalchemy import func

        available_sources = session.scalar(
            select(func.count())
            .select_from(ResourceState)
            .join(
                Resource,
                (Resource.id == ResourceState.resource_id)
                & (Resource.organization_id == ResourceState.organization_id),
            )
            .where(
                Resource.organization_id == principal.organization_id,
                Resource.version == ResourceState.resource_version,
            )
        )
        state_rows = session.scalars(
            select(ResourceState)
            .join(
                Resource,
                (Resource.id == ResourceState.resource_id)
                & (Resource.organization_id == ResourceState.organization_id),
            )
            .where(
                Resource.organization_id == principal.organization_id,
                Resource.version == ResourceState.resource_version,
            )
            .order_by(ResourceState.id)
            .limit(limits.max_sources)
        ).all()
        sources = [
            (_domain_state(row), reservations_by_state.get(row.id, [])) for row in state_rows
        ]
        result = assess_demand_first(
            sources=sources,
            demand=demand,
            capabilities=capabilities,
            transformations=transformations,
            unit_registry=registry,
            limits=limits,
            economics=economics,
            now=now,
        )
        records_available, records_scanned = available_sources, len(sources)
    else:
        return _page("Run failed", "<p>Unknown mode.</p>", status_code=400)

    data = _result_data(
        result, records_available=records_available, records_scanned=records_scanned
    )
    data["provenance"] = {
        **data["provenance"],
        "economics_perspective": economics.perspective.value,
        "workspace": "CRR_WORKSPACE_SYNTHETIC_DEMO",
        "mode": mode,
        "records_available_for_consideration": records_available,
        "records_scanned": records_scanned,
    }
    run_id = _save_run(
        session,
        principal,
        data=data,
        mode=mode,
        subject_id=resource_state_id if mode == "resource_first" else demand_id,
        now=now,
    )
    return RedirectResponse(f"/workspace/runs/{run_id}", status_code=303)


# --- Inspection: results, route visualization, economics, blockers, export --------


NO_ROWS4 = '<tr><td colspan="4">none yet — load a dataset or enter data</td></tr>'


def _available(c: dict[str, Any]) -> str:
    qty = c.get("available_quantity")
    if not qty:
        return "unknown"
    return f"{_esc(qty.get('value', 'unknown'))} {_esc(qty.get('unit', ''))}"


def _status_class(status: str) -> str:
    return {
        "FEASIBLE": "feasible",
        "INFEASIBLE": "infeasible",
    }.get(status, "unknown")


def _route_svg(candidate: dict[str, Any]) -> str:
    """Inline SVG route visualization: source -> [transformation] -> demand."""
    kind = candidate.get("route_kind", "DIRECT")
    status = candidate.get("status", "")
    color = {"FEASIBLE": "#146c2e", "INFEASIBLE": "#a12020"}.get(status, "#8a6100")
    src = _esc(candidate.get("source_resource_state_id", "?"))
    tgt = _esc(candidate.get("target_demand_id", "?"))
    mid = ""
    if kind == "TRANSFORMATION":
        cap = _esc(candidate.get("provenance", {}).get("capability_id", "capability"))
        tr = _esc(candidate.get("provenance", {}).get("transformation_id", "transformation"))
        mid = f"""
<rect x="330" y="20" width="180" height="60" rx="6" fill="#eef4ff" stroke="{color}"/>
<text x="420" y="45" text-anchor="middle" font-size="12">transformation</text>
<text x="420" y="62" text-anchor="middle" font-size="11">{tr} via {cap}</text>
<line x1="210" y1="50" x2="330" y2="50" stroke="{color}" stroke-width="2" marker-end="url(#a)"/>
<line x1="510" y1="50" x2="620" y2="50" stroke="{color}" stroke-width="2" marker-end="url(#a)"/>"""
        end_x = "620"
    else:
        mid = f"""
<line x1="210" y1="50" x2="620" y2="50" stroke="{color}" stroke-width="2" marker-end="url(#a)"/>"""
        end_x = "620"
    rank = candidate.get("rank")
    rank_text = f"rank #{rank}" if rank else "not ranked"
    return f"""<svg width="820" height="100" viewBox="0 0 820 100" xmlns="http://www.w3.org/2000/svg">
<defs><marker id="a" markerWidth="8" markerHeight="8" refX="6" refY="3" orient="auto">
<path d="M0,0 L6,3 L0,6 z" fill="{color}"/></marker></defs>
<rect x="10" y="20" width="200" height="60" rx="6" fill="#f0f7f0" stroke="{color}"/>
<text x="110" y="45" text-anchor="middle" font-size="12">resource state</text>
<text x="110" y="62" text-anchor="middle" font-size="11">{src}</text>
{mid}
<rect x="{end_x}" y="20" width="190" height="60" rx="6" fill="#fdf3f3" stroke="{color}"/>
<text x="{int(end_x) + 95}" y="45" text-anchor="middle" font-size="12">demand</text>
<text x="{int(end_x) + 95}" y="62" text-anchor="middle" font-size="11">{tgt}</text>
<text x="410" y="95" text-anchor="middle" font-size="11" fill="{color}">
{_esc(kind)} · {_esc(status)} · {_esc(rank_text)}</text>
</svg>"""


@router.get("/workspace/runs/{run_id}", response_class=HTMLResponse)
def run_results(
    run_id: str, request: Request, session: Annotated[Session, Depends(_session_dependency())]
):
    principal, redirect = _require(request, session)
    if redirect is not None:
        return redirect
    run = _get_run(session, principal, run_id)
    if run is None or run["organization_id"] != principal.organization_id:
        return _page(
            "Run not found",
            "<p>No such run in your tenant.</p>",
            status_code=404,
        )
    data = run["data"]
    comp = data["completeness"]
    prov = data["provenance"]
    cand_rows = []
    for c in data["candidates"]:
        eco = c.get("economics") or {}
        eco_bits = []
        if eco.get("status"):
            eco_bits.append(f"economics: <b>{_esc(eco['status'])}</b>")
        if eco.get("per_output_unit"):
            eco_bits.append(
                f"per output unit: {_esc(eco['per_output_unit'])} {_esc(eco.get('currency', ''))}"
            )
        if eco.get("total"):
            eco_bits.append(
                f"total: {_esc(eco['total']['amount'])} {_esc(eco['total']['currency'])}"
            )
        for item in eco.get("not_included") or []:
            eco_bits.append(f"not included: {_esc(item)}")
        for item in eco.get("missing") or []:
            eco_bits.append(f"missing: {_esc(item)}")
        for item in eco.get("reasons") or []:
            eco_bits.append(f"reason: {_esc(item)}")
        blockers = "; ".join(
            f"{_esc(b['category'])}: {_esc(b['message'])}" for b in c.get("blockers", [])
        )
        unknowns = "; ".join(_esc(u) for u in c.get("mandatory_unknowns") or [])
        cand_rows.append(
            "<tr>"
            f"<td>{_esc(c['route_kind'])}</td>"
            f"<td>{_esc(c['source_resource_state_id'])}</td>"
            f"<td>{_esc(c['target_demand_id'])}</td>"
            f"<td class='{_status_class(c['status'])}'>{_esc(c['status'])}</td>"
            f"<td>{_esc(c.get('rank') if c.get('rank') is not None else '—')}</td>"
            f"<td>{_available(c)}</td>"
            f"<td>{'<br>'.join(eco_bits) or '—'}</td>"
            f"<td>{blockers or '—'}</td>"
            f"<td>{unknowns or '—'}</td>"
            f"<td>{_route_svg(c)}</td>"
            "</tr>"
        )
    ranking = data["ranking"]
    rank_rows = (
        "".join(
            f"<tr><td>{_esc(e['rank'])}</td><td>{_esc(e['candidate_id'])}</td>"
            f"<td>{_esc(e['per_output_unit'])}</td>"
            f"<td>{_esc(e['total']['amount'])} {_esc(e['total']['currency'])}</td></tr>"
            for e in ranking["ordered"]
        )
        or "<tr><td colspan='4'>no ranked candidates (see disclosed statuses above)</td></tr>"
    )
    blocker_rows = (
        "".join(
            f"<tr><td>{_esc(b['category'])}</td><td>{_esc(b['code'])}</td>"
            f"<td>{_esc(b['message'])}</td>"
            f"<td>{_esc(b.get('quantified_requirement') or '')}</td></tr>"
            for b in data["blockers"]
        )
        or "<tr><td colspan='4'>no blockers</td></tr>"
    )
    excluded = ", ".join(ranking["excluded_candidate_ids"]) or "none"
    prov_items = "".join(
        f"<tr><td>{_esc(k)}</td><td><pre>{_esc(json.dumps(v, default=str))}</pre></td></tr>"
        for k, v in prov.items()
    )
    trunc = "yes — see records_available vs records_scanned" if comp["truncated"] else "no"
    body = f"""
<div class="card"><h2>Run {run_id} — {_esc(data["direction"])}</h2>
<p class="muted">subject {_esc(data["subject_id"])} · evaluated {_esc(data["evaluated_at"])} ·
mode {_esc(run["mode"])}</p>
<p><a href="/workspace/runs/{run_id}/export.json">Export JSON</a> ·
<a href="/workspace/runs/{run_id}/export.csv">Export CSV</a></p></div>
<div class="card"><h3>Ranking (disclosed basis: {_esc(ranking["basis"])})</h3>
<p class="muted">{_esc(ranking["note"])}</p>
<table><tr><th>rank</th><th>candidate</th><th>per output unit</th><th>total</th></tr>
{rank_rows}</table>
<p class="muted">excluded from ranking: {_esc(excluded)}</p></div>
<div class="card"><h3>Candidates with route visualization</h3>
<table><tr><th>route</th><th>source</th><th>demand</th><th>status</th><th>rank</th>
<th>available</th><th>economics (transparent)</th><th>blockers</th>
<th>mandatory unknowns</th><th>route</th></tr>
{"".join(cand_rows)}</table></div>
<div class="card"><h3>Blockers and unrealized opportunities</h3>
<table><tr><th>category</th><th>code</th><th>message</th><th>quantified</th></tr>
{blocker_rows}</table></div>
<div class="card"><h3>Completeness</h3>
<p>truncated: {trunc} · evaluated routes: {_esc(comp["evaluated_routes"])} ·
returned: {_esc(comp["returned_results"])}</p></div>
<div class="card"><h3>Provenance</h3>
<table><tr><th>key</th><th>value</th></tr>{prov_items}</table>
<p class="muted">{_esc(DISCLAIMER)}</p></div>"""
    return _page(f"Run {run_id}", body)


@router.get("/workspace/runs/{run_id}/export.json")
def run_export_json(
    run_id: str, request: Request, session: Annotated[Session, Depends(_session_dependency())]
):
    principal, redirect = _require(request, session)
    if redirect is not None:
        return redirect
    run = _get_run(session, principal, run_id)
    if run is None or run["organization_id"] != principal.organization_id:
        return Response(
            json.dumps(
                {"error": {"code": "NOT_FOUND", "message": "Run not found in your tenant."}}
            ),
            status_code=404,
            media_type="application/json",
        )
    payload = {
        "data": run["data"],
        "meta": {
            "workspace": "CRR_WORKSPACE_SYNTHETIC_DEMO",
            "synthetic_demo": True,
            "created_at": run["created_at"],
            "disclaimer": DISCLAIMER,
        },
    }
    return Response(
        json.dumps(payload, indent=2, default=str),
        media_type="application/json",
        headers={"Content-Disposition": f'attachment; filename="crr-run-{run_id}.json"'},
    )


@router.get("/workspace/runs/{run_id}/export.csv")
def run_export_csv(
    run_id: str, request: Request, session: Annotated[Session, Depends(_session_dependency())]
):
    principal, redirect = _require(request, session)
    if redirect is not None:
        return redirect
    run = _get_run(session, principal, run_id)
    if run is None or run["organization_id"] != principal.organization_id:
        return Response("run not found in your tenant", status_code=404)
    data = run["data"]
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(
        [
            "candidate_id",
            "route_kind",
            "source_resource_state_id",
            "target_demand_id",
            "status",
            "rank",
            "economics_status",
            "per_output_unit",
            "total_value",
            "total_currency",
            "not_included",
            "missing",
            "blockers",
            "mandatory_unknowns",
        ]
    )
    for c in data["candidates"]:
        eco = c.get("economics") or {}
        writer.writerow(
            [
                c.get("id", ""),
                c.get("route_kind", ""),
                c.get("source_resource_state_id", ""),
                c.get("target_demand_id", ""),
                c.get("status", ""),
                c.get("rank", ""),
                eco.get("status", ""),
                json.dumps(eco.get("per_output_unit"), default=str)
                if eco.get("per_output_unit")
                else "",
                (eco.get("total") or {}).get("amount", ""),
                (eco.get("total") or {}).get("currency", ""),
                "; ".join(eco.get("not_included") or []),
                "; ".join(eco.get("missing") or []),
                "; ".join(f"{b['category']}: {b['message']}" for b in c.get("blockers", [])),
                "; ".join(c.get("mandatory_unknowns") or []),
            ]
        )
    return Response(
        buffer.getvalue(),
        media_type="text/csv",
        headers={
            "Content-Disposition": f'attachment; filename="crr-run-{run_id}.csv"',
            "X-CRR-Synthetic-Demo": "true",
        },
    )


@router.get("/workspace/knowledge", response_class=HTMLResponse)
def knowledge_page(request: Request, session: Annotated[Session, Depends(_session_dependency())]):
    """MD018 G02: functional industrial-knowledge view (session-authed, tenant-scoped)."""
    principal, redirect = _require(request, session)
    if redirect is not None:
        return redirect
    from crr.knowledge_model import EvidenceRecord, KnowledgeEntry

    entries = session.scalars(
        select(KnowledgeEntry)
        .where(KnowledgeEntry.organization_id == principal.organization_id)
        .order_by(KnowledgeEntry.kind, KnowledgeEntry.entry_id, KnowledgeEntry.revision.desc())
        .limit(200)
    ).all()
    rows = "".join(
        "<tr><td>{}</td><td>{}</td><td>{}</td><td>rev {}</td>"
        "<td><b>{}</b></td><td>{}</td><td>{}</td></tr>".format(
            _esc(e.entry_id),
            _esc(e.kind),
            _esc(e.title or ""),
            e.revision,
            _esc(e.state),
            _esc("yes" if e.state == "QUALIFIED_WITHIN_SCOPE" else "NO"),
            _esc(e.family or ""),
        )
        for e in entries
    )
    evs = session.scalars(
        select(EvidenceRecord)
        .where(EvidenceRecord.organization_id == principal.organization_id)
        .order_by(EvidenceRecord.id)
        .limit(200)
    ).all()
    ev_rows = "".join(
        "<tr><td>{}</td><td>{}</td><td>{}</td><td>{}</td><td>{}</td><td>{}</td></tr>".format(
            _esc(v.id),
            _esc(v.evidence_kind),
            _esc(v.title or ""),
            _esc(v.state),
            _esc(v.method or ""),
            _esc(v.review_status),
        )
        for v in evs
    )
    body = f"""
<div class="card"><h2>Industrial knowledge entries (tenant)</h2>
<p class="muted">Only <b>QUALIFIED_WITHIN_SCOPE</b> entries may act as authoritative constraints.
SYNTHETIC entries are demo-only and never authorize anything.</p>
<table><tr><th>entry</th><th>kind</th><th>title</th><th>rev</th><th>state</th><th>authoritative?</th><th>family</th></tr>
{rows or '<tr><td colspan="7">none yet</td></tr>'}</table></div>
<div class="card"><h2>Evidence records (tenant)</h2>
<p class="muted">A document's existence is not the truth of its claims; review status and reuse
permissions govern applicability.</p>
<table><tr><th>id</th><th>kind</th><th>title</th><th>state</th><th>method</th><th>review</th></tr>
{ev_rows or '<tr><td colspan="6">none yet</td></tr>'}</table></div>"""
    return _page("Industrial knowledge", body)


@router.get("/workspace/qualifications", response_class=HTMLResponse)
def qualifications_page(
    request: Request, session: Annotated[Session, Depends(_session_dependency())]
):
    """MD018 G03: functional qualification-capital view with requirement-level results."""
    principal, redirect = _require(request, session)
    if redirect is not None:
        return redirect
    from crr.qualification_model import (
        Qualification,
        QualificationGapAssessment,
        QualificationReview,
    )

    quals = session.scalars(
        select(Qualification)
        .where(Qualification.organization_id == principal.organization_id)
        .order_by(Qualification.id)
    ).all()
    q_rows = ""
    for q in quals:
        scope = q.scope or {}
        reviews = session.scalars(
            select(QualificationReview).where(
                QualificationReview.organization_id == principal.organization_id,
                QualificationReview.qualification_id == q.id,
            )
        ).all()
        rev_txt = (
            "; ".join(f"{_esc(r.decision)} by {_esc(r.reviewer_actor_id)}" for r in reviews)
            or "none"
        )
        q_rows += (
            "<tr><td>{}</td><td><b>{}</b></td><td>{}</td><td>{}</td>"
            "<td>{}</td><td>{}</td></tr>".format(
                _esc(q.id),
                _esc(q.status),
                _esc(str(scope.get("application", ""))),
                _esc(str(scope.get("material_grade", ""))),
                _esc(str(scope.get("supplier_site", ""))),
                rev_txt,
            )
        )
    gaps = session.scalars(
        select(QualificationGapAssessment)
        .where(QualificationGapAssessment.organization_id == principal.organization_id)
        .order_by(QualificationGapAssessment.created_at.desc())
        .limit(50)
    ).all()
    gap_rows = ""
    for g in gaps:
        outcomes = {}
        for r in g.requirement_results or []:
            outcomes[r["outcome"]] = outcomes.get(r["outcome"], 0) + 1
        gap_rows += (
            "<tr><td>{}</td><td>{}</td><td>{}</td><td>{}</td><td>{}</td><td>{}</td></tr>".format(
                _esc(g.id),
                _esc(g.session_id),
                _esc(json.dumps(outcomes) if outcomes else "{}"),
                len(g.investigation_actions or []),
                len(g.suppressed_redundant or []),
                _esc(g.knowledge_revision),
            )
        )
    body = f"""
<div class="card"><h2>Qualifications (scope-specific; approval never transfers)</h2>
<table><tr><th>id</th><th>status</th><th>application</th><th>grade</th><th>site</th><th>reviews</th></tr>
{q_rows or '<tr><td colspan="6">none yet</td></tr>'}</table></div>
<div class="card"><h2>Qualification gap assessments (derived, attributable)</h2>
<table><tr><th>id</th><th>session</th><th>outcomes</th><th>actions</th><th>suppressed</th><th>rev</th></tr>
{gap_rows or '<tr><td colspan="6">none yet</td></tr>'}</table></div>"""
    return _page("Qualification capital", body)


# ---------------------------------------------------------------------------
# MD018 G09: localized, accessible, role-specific workspace pages
# ---------------------------------------------------------------------------


def _locale_of(request: Request, principal) -> str:
    """Locale from ?lang= / Accept-Language, normalized; default en. The
    principal's stored preference wins when present."""
    from crr.workspace_i18n import normalize_locale

    q = request.query_params.get("lang")
    if q:
        return normalize_locale(q)
    accept = request.headers.get("accept-language", "")
    for part in accept.split(","):
        tag = part.split(";")[0].strip()
        if normalize_locale(tag) == "ar":
            return "ar"
        if tag:
            return normalize_locale(tag)
    return "en"


@router.get("/workspace/i18n/{locale}", response_class=HTMLResponse)
def localized_dashboard(
    request: Request,
    locale: str,
    session: Annotated[Session, Depends(_session_dependency())],
):
    """G09: role-specific navigation + Arabic/English localization + a11y shell.

    The rendered nav contains ONLY links the principal's role may use;
    unauthorized links are never rendered. The page carries lang/dir, a skip
    link, landmarks and aria labels. Unknown locale falls back to English.
    """
    from crr.workspace_i18n import (
        normalize_locale,
        page_shell,
        role_for_scopes,
        translate,
    )

    principal, redirect = _require(request, session)
    if redirect is not None:
        return redirect
    # explicit path locale wins; otherwise ?lang= / Accept-Language
    loc = normalize_locale(locale)
    if loc == "en" and request.query_params.get("lang"):
        loc = normalize_locale(request.query_params["lang"])
    role = role_for_scopes(principal.scopes)
    role_label = translate(
        {"VIEWER": "role.viewer", "ANALYST": "role.analyst", "ORG_ADMIN": "role.admin"}[role], loc
    )
    body = f"""
<div class="card"><h2>{_esc(translate("app.name", loc))} — {_esc(principal.organization_id)}</h2>
<p class="muted">{_esc(role_label)} · lang={loc} · dir={"rtl" if loc == "ar" else "ltr"}</p>
<p class="muted">{_esc(translate("app.banner", loc))}</p></div>
<div class="card"><h2>{_esc(translate("nav.dashboard", loc))}</h2>
<table><caption>{_esc(translate("nav.dashboard", loc))}</caption>
<tr><th scope="col">tenant</th><th scope="col">role</th><th scope="col">locale</th></tr>
<tr><td>{_esc(principal.organization_id)}</td><td>{_esc(role_label)}</td><td>{loc}</td></tr></table></div>
<p><a href="/workspace/i18n/{"ar" if loc == "en" else "en"}">
{"English" if loc == "ar" else "العربية"}</a></p>"""
    return HTMLResponse(
        page_shell(title_key="workspace.dashboard.title", body=body, locale=loc, role=role),
        status_code=200,
    )


@router.get("/v1/i18n/catalogue")
def i18n_catalogue(request: Request):
    """G09: expose the translation catalogue (read-only, both locales)."""
    from crr.workspace_i18n import CATALOGUE, LOCALES

    return {"locales": list(LOCALES), "catalogue": CATALOGUE}


# ---------------------------------------------------------------------------
# MD018-FINAL Section 8: complete Workspace section surface (17 areas)
# ---------------------------------------------------------------------------

WORKSPACE_SECTIONS: dict[str, str] = {
    "today": "Today",
    "genesis": "Genesis",
    "objectives": "Objectives",
    "resources": "Resources",
    "demand": "Demand",
    "capabilities": "Capabilities",
    "possibilities": "Possibilities",
    "investigations": "Investigations",
    "monitoring": "Monitoring",
    "qualifications": "Qualifications",
    "decisions": "Decisions",
    "commercial": "Commercial",
    "execution": "Execution",
    "evidence": "Evidence",
    "value": "Value",
    "developer": "Developer",
    "administration": "Administration",
}

# role -> allowed sections (role-specific navigation; fail-closed)
SECTION_ROLES: dict[str, frozenset[str]] = {
    "VIEWER": frozenset(
        {"today", "resources", "demand", "capabilities", "possibilities", "evidence", "monitoring"}
    ),
    "ANALYST": frozenset(
        {
            "today",
            "genesis",
            "objectives",
            "resources",
            "demand",
            "capabilities",
            "possibilities",
            "investigations",
            "qualifications",
            "decisions",
            "evidence",
            "value",
            "monitoring",
        }
    ),
    "ORG_ADMIN": frozenset(WORKSPACE_SECTIONS),
}


@router.get("/workspace/sections", response_class=HTMLResponse)
def workspace_sections(
    request: Request, session: Annotated[Session, Depends(_session_dependency())]
):
    """Section index: lists only the sections the principal's role may use."""
    from crr.workspace_i18n import normalize_locale, page_shell, role_for_scopes

    principal, redirect = _require(request, session)
    if redirect is not None:
        return redirect
    loc = normalize_locale(request.query_params.get("lang") or "en")
    role = role_for_scopes(principal.scopes)
    allowed = SECTION_ROLES.get(role, SECTION_ROLES["VIEWER"])
    rows = "".join(
        f'<tr><td><a href="/workspace/section/{name}">{_esc(title)}</a></td>'
        f"<td>{_esc(role)}</td></tr>"
        for name, title in WORKSPACE_SECTIONS.items()
        if name in allowed
    )
    body = f"""
<div class="card"><h2>Workspace sections</h2>
<p class="muted">Role <strong>{_esc(role)}</strong> — {_esc(principal.organization_id)}.
Only sections authorized for this role are listed.</p>
<table><caption>Authorized workspace sections</caption>
<tr><th scope="col">Section</th><th scope="col">Role</th></tr>{rows}</table></div>"""
    return HTMLResponse(
        page_shell(title_key="nav.dashboard", body=body, locale=loc, role=role), status_code=200
    )


@router.get("/workspace/section/{section}", response_class=HTMLResponse)
def workspace_section(
    request: Request,
    section: str,
    session: Annotated[Session, Depends(_session_dependency())],
):
    """One coherent page per workspace area, fed by real tenant data where the
    area has a backing API; unauthorized sections 404 (fail-closed)."""
    from crr.workspace_i18n import normalize_locale, page_shell, role_for_scopes

    principal, redirect = _require(request, session)
    if redirect is not None:
        return redirect
    if section not in WORKSPACE_SECTIONS:
        return HTMLResponse("not found", status_code=404)
    role = role_for_scopes(principal.scopes)
    if section not in SECTION_ROLES.get(role, SECTION_ROLES["VIEWER"]):
        return HTMLResponse("not found", status_code=404)  # no existence leak
    loc = normalize_locale(request.query_params.get("lang") or "en")
    org = principal.organization_id
    body = ""
    if section == "today":
        runs = session.scalars(
            select(ResourceState).where(ResourceState.organization_id == org)
        ).all()
        body = (
            f'<div class="card"><h2>Today</h2><p class="muted">{len(runs)} resource states, '
            f"tenant {_esc(org)}.</p></div>"
        )
    elif section == "genesis":
        sess = session.scalars(
            select(DiscoverySession).where(DiscoverySession.organization_id == org)
        ).all()
        rows = (
            "".join(f"<tr><td>{_esc(s.id)}</td><td>{_esc(s.status)}</td></tr>" for s in sess)
            or '<tr><td colspan="2">none yet</td></tr>'
        )
        body = (
            '<div class="card"><h2>Genesis</h2><table><caption>Discovery sessions</caption>'
            f'<tr><th scope="col">session</th><th scope="col">status</th></tr>{rows}</table>'
            '<p><a href="/v1/genesis/sessions">API list</a></p></div>'
        )
    elif section == "objectives":
        intents = session.scalars(
            select(IndustrialIntent).where(IndustrialIntent.organization_id == org)
        ).all()
        rows = (
            "".join(f"<tr><td>{_esc(i.id)}</td><td>{_esc(i.status)}</td></tr>" for i in intents)
            or '<tr><td colspan="2">none yet</td></tr>'
        )
        body = (
            '<div class="card"><h2>Objectives</h2><table><caption>Industrial intents</caption>'
            f'<tr><th scope="col">id</th><th scope="col">status</th></tr>{rows}</table></div>'
        )
    elif section == "resources":
        rows = (
            "".join(
                f"<tr><td>{_esc(s.id)}</td><td>{_esc(s.state_type)}</td>"
                f"<td>{_esc(s.quantity_value)} {_esc(s.unit)}</td></tr>"
                for s in session.scalars(
                    select(ResourceState).where(ResourceState.organization_id == org)
                ).all()
            )
            or '<tr><td colspan="3">none yet</td></tr>'
        )
        body = (
            '<div class="card"><h2>Resources</h2><table><caption>Resource states</caption>'
            '<tr><th scope="col">id</th><th scope="col">type</th><th scope="col">qty</th></tr>'
            f"{rows}</table></div>"
        )
    elif section == "demand":
        rows = (
            "".join(
                f"<tr><td>{_esc(d.id)}</td><td>{_esc(d.required_state)}</td>"
                f"<td>{_esc(d.quantity_target_value)} {_esc(d.unit)}</td>"
                f"<td>{_esc(d.status)}</td></tr>"
                for d in session.scalars(select(Demand).where(Demand.organization_id == org)).all()
            )
            or '<tr><td colspan="4">none yet</td></tr>'
        )
        body = (
            '<div class="card"><h2>Demand</h2><table><caption>Demands</caption>'
            '<tr><th scope="col">id</th><th scope="col">state</th><th scope="col">target</th>'
            f'<th scope="col">status</th></tr>{rows}</table></div>'
        )
    elif section == "capabilities":
        rows = (
            "".join(
                f"<tr><td>{_esc(c.id)}</td><td>{_esc(c.status)}</td></tr>"
                for c in session.scalars(
                    select(Capability).where(Capability.organization_id == org)
                ).all()
            )
            or '<tr><td colspan="2">none yet</td></tr>'
        )
        body = (
            '<div class="card"><h2>Capabilities</h2><table><caption>Capabilities</caption>'
            f'<tr><th scope="col">id</th><th scope="col">status</th></tr>{rows}</table></div>'
        )
    elif section == "possibilities":
        hyps = session.scalars(
            select(OpportunityHypothesis).where(OpportunityHypothesis.organization_id == org)
        ).all()
        rows = (
            "".join(f"<tr><td>{_esc(h.id)}</td><td>{_esc(h.status)}</td></tr>" for h in hyps)
            or '<tr><td colspan="2">none yet</td></tr>'
        )
        body = (
            '<div class="card"><h2>Possibilities</h2><table><caption>Hypotheses</caption>'
            f'<tr><th scope="col">id</th><th scope="col">status</th></tr>{rows}</table></div>'
        )
    elif section == "investigations":
        buds = session.scalars(
            select(InvestigationBudget).where(InvestigationBudget.organization_id == org)
        ).all()
        rows = (
            "".join(
                f"<tr><td>{_esc(b.id)}</td><td>{_esc(b.status)}</td>"
                f"<td>{_esc(b.total_amount)}</td></tr>"
                for b in buds
            )
            or '<tr><td colspan="3">none yet</td></tr>'
        )
        body = (
            '<div class="card"><h2>Investigations</h2><table><caption>Budgets</caption>'
            '<tr><th scope="col">id</th><th scope="col">status</th><th scope="col">total</th></tr>'
            f"{rows}</table></div>"
        )
    elif section == "qualifications":
        quals = session.scalars(
            select(Qualification).where(Qualification.organization_id == org)
        ).all()
        rows = (
            "".join(f"<tr><td>{_esc(q.id)}</td><td>{_esc(q.status)}</td></tr>" for q in quals)
            or '<tr><td colspan="2">none yet</td></tr>'
        )
        body = (
            '<div class="card"><h2>Qualifications</h2><table><caption>Qualifications</caption>'
            f'<tr><th scope="col">id</th><th scope="col">status</th></tr>{rows}</table></div>'
        )
    elif section == "decisions":
        receipts = session.scalars(
            select(DecisionReceipt).where(DecisionReceipt.organization_id == org)
        ).all()
        rows = (
            "".join(f"<tr><td>{_esc(x.id)}</td><td>{_esc(x.decision)}</td></tr>" for x in receipts)
            or '<tr><td colspan="2">none yet</td></tr>'
        )
        body = (
            '<div class="card"><h2>Decisions</h2><table><caption>Receipts</caption>'
            f'<tr><th scope="col">id</th><th scope="col">decision</th></tr>{rows}</table></div>'
        )
    elif section in ("commercial", "execution"):
        body = (
            f'<div class="card"><h2>{_esc(WORKSPACE_SECTIONS[section])}</h2>'
            '<p class="muted">Held transformed-contract workflows (B1–B6) remain '
            "BLOCKED_DECISION — this area renders read-only synthetic views only; "
            "no held canonical semantics are adopted.</p></div>"
        )
    elif section == "evidence":
        entries = session.scalars(
            select(KnowledgeEntry).where(KnowledgeEntry.organization_id == org)
        ).all()
        rows = (
            "".join(
                f"<tr><td>{_esc(e.record_id)}</td><td>{_esc(e.state)}</td></tr>" for e in entries
            )
            or '<tr><td colspan="2">none yet</td></tr>'
        )
        body = (
            '<div class="card"><h2>Evidence</h2><table><caption>Knowledge entries</caption>'
            f'<tr><th scope="col">record</th><th scope="col">state</th></tr>{rows}</table></div>'
        )
    elif section == "value":
        vals = session.scalars(select(ValueRecord).where(ValueRecord.organization_id == org)).all()
        rows = (
            "".join(
                f"<tr><td>{_esc(v.id)}</td><td>{_esc(v.stage)}</td><td>{_esc(v.amount)}</td></tr>"
                for v in vals
            )
            or '<tr><td colspan="3">none yet</td></tr>'
        )
        body = (
            '<div class="card"><h2>Value</h2><p class="muted">Stages are distinct and never '
            "merged.</p><table><caption>Value ledger</caption>"
            '<tr><th scope="col">id</th><th scope="col">stage</th><th scope="col">amount</th></tr>'
            f"{rows}</table></div>"
        )
    elif section == "monitoring":
        eps = session.scalars(
            select(LearningEpisode).where(LearningEpisode.organization_id == org)
        ).all()
        rows = (
            "".join(
                f"<tr><td>{_esc(e.id)}</td><td>{_esc(e.stopping_reason)}</td></tr>" for e in eps
            )
            or '<tr><td colspan="2">none yet</td></tr>'
        )
        body = (
            '<div class="card"><h2>Monitoring</h2><p class="muted">Event-driven monitoring '
            "over persisted episodes; UNKNOWN never triggers (fail-closed).</p>"
            "<table><caption>Learning episodes</caption>"
            f'<tr><th scope="col">episode</th><th scope="col">stopping reason</th></tr>{rows}'
            "</table></div>"
        )
    elif section == "developer":
        body = (
            '<div class="card"><h2>Developer</h2><p>OpenAPI schema: '
            '<a href="/openapi.json">/openapi.json</a> · docs: <a href="/docs">/docs</a> · '
            'i18n catalogue: <a href="/v1/i18n/catalogue">/v1/i18n/catalogue</a> · '
            "verification package: <code>local-verification/</code></p></div>"
        )
    else:  # administration
        keys = session.scalars(select(APIKey).where(APIKey.organization_id == org)).all()
        rows = (
            "".join(
                f"<tr><td>{_esc(k.id)}</td><td>{_esc(','.join(k.scopes))}</td>"
                f"<td>{'revoked' if k.revoked else 'active'}</td></tr>"
                for k in keys
            )
            or '<tr><td colspan="3">none</td></tr>'
        )
        body = (
            '<div class="card"><h2>Administration</h2><table><caption>API keys</caption>'
            '<tr><th scope="col">id</th><th scope="col">scopes</th><th scope="col">state</th></tr>'
            f"{rows}</table></div>"
        )
    body = body + _controls_html(section, role)
    ok = request.query_params.get("ok")
    if ok:
        body = f'<div class="card"><p>{_esc(ok)}</p></div>' + body
    return HTMLResponse(
        page_shell(
            title_key="nav.dashboard",
            body=body,
            locale=loc,
            role=role,
        ),
        status_code=200,
    )


# ---------------------------------------------------------------------------
# MD018-FINAL-CLOSURE FC06: real working controls per workspace section.
# Every one of the 17 sections supports its real user job through a server-side
# authorized action — not navigation-only. Navigation is not authz: every POST
# re-checks the role server-side. Held sections (commercial/execution, B1–B6)
# keep their explicit BLOCKED_DECISION notice instead of fake controls.
# ---------------------------------------------------------------------------

# min role required to use each control: VIEWER may not mutate anything.
ROLE_LEVEL = {"VIEWER": 0, "ANALYST": 1, "ORG_ADMIN": 2}

SECTION_ACTIONS: dict[str, list[dict]] = {
    "today": [
        {
            "action": "run_latest",
            "label": "Run discovery on latest active session",
            "min_role": "ANALYST",
            "fields": [],
        },
    ],
    "genesis": [
        {
            "action": "create_session",
            "label": "Create discovery session",
            "min_role": "ANALYST",
            "fields": [
                ("session_id", "Session id"),
                ("objective_text", "Objective text"),
                ("mode", "Mode (8 allowed)"),
            ],
        },
        {
            "action": "run_session",
            "label": "Run session",
            "min_role": "ANALYST",
            "fields": [("session_id", "Session id")],
        },
    ],
    "objectives": [
        {
            "action": "create_intent",
            "label": "Create industrial intent",
            "min_role": "ANALYST",
            "fields": [
                ("intent_id", "Intent id"),
                ("objective_text", "Objective"),
                ("currency", "Currency"),
            ],
        },
    ],
    "resources": [
        {
            "action": "enter_state",
            "label": "Enter resource state",
            "min_role": "ANALYST",
            "fields": [
                ("state_id", "State id"),
                ("resource_id", "Resource id"),
                ("state_type", "State type"),
                ("quantity", "Quantity"),
                ("unit", "Unit"),
            ],
        },
    ],
    "demand": [
        {
            "action": "enter_demand",
            "label": "Enter demand",
            "min_role": "ANALYST",
            "fields": [
                ("demand_id", "Demand id"),
                ("required_state", "Required state"),
                ("quantity", "Target quantity"),
                ("unit", "Unit"),
            ],
        },
    ],
    "capabilities": [
        {
            "action": "enter_capability",
            "label": "Register processing capability",
            "min_role": "ANALYST",
            "fields": [
                ("capability_id", "Capability id"),
                ("accepted_input", "Accepted input state"),
                ("output_state", "Output state"),
                ("capacity", "Capacity"),
                ("unit", "Unit"),
            ],
        },
    ],
    "possibilities": [
        {
            "action": "run_latest",
            "label": "Evaluate hypotheses (run latest session)",
            "min_role": "ANALYST",
            "fields": [],
        },
    ],
    "investigations": [
        {
            "action": "create_budget",
            "label": "Open investigation budget",
            "min_role": "ANALYST",
            "fields": [
                ("budget_id", "Budget id"),
                ("total_amount", "Total amount"),
                ("currency", "Currency"),
            ],
        },
        {
            "action": "reserve",
            "label": "Reserve budget",
            "min_role": "ANALYST",
            "fields": [
                ("budget_id", "Budget id"),
                ("amount", "Amount"),
                ("idempotency_key", "Idempotency key"),
            ],
        },
    ],
    "monitoring": [
        {
            "action": "add_watch",
            "label": "Declare monitoring watch on intent",
            "min_role": "ANALYST",
            "fields": [
                ("intent_id", "Intent id"),
                ("field", "Field"),
                ("condition", "Condition (> < =)"),
                ("threshold", "Threshold"),
            ],
        },
    ],
    "qualifications": [
        {
            "action": "open",
            "label": "Open qualification (DRAFT, human review required)",
            "min_role": "ANALYST",
            "fields": [("qualification_id", "Qualification id"), ("scope", "Scope (JSON)")],
        },
    ],
    "decisions": [
        {
            "action": "issue_receipt",
            "label": "Issue human decision receipt",
            "min_role": "ORG_ADMIN",
            "fields": [
                ("programme_id", "Programme id"),
                ("decision", "Decision"),
                ("rationale", "Rationale"),
            ],
        },
    ],
    "evidence": [
        {
            "action": "add_entry",
            "label": "Add knowledge entry (DRAFT)",
            "min_role": "ANALYST",
            "fields": [
                ("entry_id", "Entry id"),
                ("kind", "Kind"),
                ("title", "Title"),
                ("claim", "Claim"),
            ],
        },
    ],
    "value": [
        {
            "action": "export_csv",
            "label": "Export value ledger CSV",
            "min_role": "VIEWER",
            "fields": [],
            "export": "csv",
        },
    ],
    "developer": [
        {
            "action": "check_api",
            "label": "Check OpenAPI surface server-side",
            "min_role": "VIEWER",
            "fields": [],
        },
    ],
    "administration": [
        {
            "action": "revoke_key",
            "label": "Revoke API key",
            "min_role": "ORG_ADMIN",
            "fields": [("key_id", "Key id")],
        },
    ],
    # commercial / execution: held decisions B1–B6 — no fake controls, the
    # BLOCKED_DECISION notice in the page IS the correct control surface.
}


def _controls_html(section: str, role: str) -> str:
    """Render real, working controls (forms) for a section for this role."""
    actions = SECTION_ACTIONS.get(section, [])
    if not actions:
        return ""
    level = ROLE_LEVEL.get(role, 0)
    out = ['<div class="card"><h2>Actions</h2>']
    for a in actions:
        if level < ROLE_LEVEL.get(a["min_role"], 2):
            continue
        fields = "".join(
            f'<label>{_esc(label)}<input name="{name}" required></label>'
            for name, label in a["fields"]
        )
        out.append(
            f'<form method="post" '
            f'action="/workspace/section/{_esc(section)}/do/{_esc(a["action"])}">'
            f'{fields}<button type="submit">{_esc(a["label"])}</button></form>'
        )
    out.append("</div>")
    return "".join(out)


def _latest_active_session(session: Session, org: str) -> DiscoverySession | None:
    return session.scalar(
        select(DiscoverySession)
        .where(
            DiscoverySession.organization_id == org,
            DiscoverySession.status.in_(("ACTIVE", "PAUSED")),
        )
        .order_by(DiscoverySession.created_at.desc())
    )


@router.post("/workspace/section/{section}/do/{action}")
async def workspace_section_action(
    request: Request,
    section: str,
    action: str,
    session: Annotated[Session, Depends(_session_dependency())],
):
    """Server-side authorized section action. Navigation is not authz: the
    role is re-derived from the session and checked here, per action."""
    from crr import genesis_service as gs
    from crr import knowledge_service, qualification_service
    from crr.workspace_i18n import role_for_scopes

    principal, redirect = _require(request, session)
    if redirect is not None:
        return redirect
    if section not in WORKSPACE_SECTIONS:
        return HTMLResponse("not found", status_code=404)
    role = role_for_scopes(principal.scopes)
    if section not in SECTION_ROLES.get(role, SECTION_ROLES["VIEWER"]):
        return HTMLResponse("not found", status_code=404)  # no existence leak
    spec = next((a for a in SECTION_ACTIONS.get(section, []) if a["action"] == action), None)
    if spec is None:
        return HTMLResponse("not found", status_code=404)
    if ROLE_LEVEL.get(role, 0) < ROLE_LEVEL.get(spec["min_role"], 2):
        return _page(
            "Forbidden",
            "<p>Role may not perform this action (server-side authorization, not navigation).</p>",
            status_code=403,
        )
    org = principal.organization_id
    actor = principal.actor_id
    now = datetime.now(UTC)
    form = await _form(request)
    msg = "OK"
    try:
        if section == "today" and action == "run_latest":
            row = _latest_active_session(session, org)
            if row is None:
                raise DomainError("no active session; create one in Genesis first.")
            gs.run_discovery(
                session, session_row=row, registry=request.app.state.unit_registry, now=now
            )
            msg = f"ran session {row.id}"
        elif section == "genesis" and action == "create_session":
            sid = form.get("session_id", "").strip()
            mode = gs.validate_session_mode(form.get("mode", "EXPLORE") or "EXPLORE")
            objective = gs.compile_objective(
                objective_text=form.get("objective_text", "").strip(),
                economic_perspective="BUYER",
                currency="SAR",
                time_horizon_days=90,
                scope={},
                hard_constraints={},
                bounds={},
                investigation_budget={},
            )
            session.add(
                DiscoverySession(
                    id=sid,
                    organization_id=org,
                    intent_id=None,
                    objective=objective,
                    bounds={},
                    knowledge_revision=objective.get("knowledge_revision", ""),
                    status="ACTIVE",
                    mode=mode,
                    state={"created_from": "workspace", "runs": 0},
                    coverage_disclosure={"disclosure": "No run executed yet."},
                    created_by=actor,
                    provenance=gs.GENESIS_PROVENANCE,
                    created_at=now,
                    updated_at=now,
                )
            )
            msg = f"created session {sid} (mode {mode})"
        elif section == "genesis" and action == "run_session":
            row = session.scalar(
                select(DiscoverySession).where(
                    DiscoverySession.organization_id == org,
                    DiscoverySession.id == form.get("session_id", "").strip(),
                )
            )
            if row is None or row.status not in ("ACTIVE", "PAUSED"):
                raise DomainError("session not found or not runnable.")
            gs.run_discovery(
                session, session_row=row, registry=request.app.state.unit_registry, now=now
            )
            msg = f"ran session {row.id}"
        elif section == "objectives" and action == "create_intent":
            iid = form.get("intent_id", "").strip()
            session.add(
                IndustrialIntent(
                    id=iid,
                    organization_id=org,
                    objective_text=form.get("objective_text", "").strip(),
                    economic_perspective="BUYER",
                    currency=(form.get("currency", "SAR") or "SAR")[:3],
                    time_horizon_days=90,
                    scope={},
                    hard_constraints={},
                    investigation_budget={},
                    data_permissions={},
                    status="ACTIVE",
                    version=1,
                    valid_from=now,
                    valid_until=None,
                    created_by=actor,
                    provenance=_prov(),
                    created_at=now,
                    updated_at=now,
                )
            )
            msg = f"created intent {iid}"
        elif section == "resources" and action == "enter_state":
            value = _decimal(form.get("quantity", ""), "quantity")
            if value <= 0:
                raise DomainError("quantity must be positive.")
            rid = form.get("resource_id", "").strip()
            stype = form.get("state_type", "").strip()
            loc = _demo_location(session, org, actor)
            if (
                session.scalar(
                    select(Resource).where(Resource.organization_id == org, Resource.id == rid)
                )
                is None
            ):
                session.add(
                    Resource(
                        id=rid,
                        organization_id=org,
                        resource_type=stype,
                        description="synthetic workspace resource",
                        version=1,
                        created_by=actor,
                        provenance=_prov(),
                        created_at=now,
                    )
                )
            session.add(
                ResourceState(
                    id=form.get("state_id", "").strip(),
                    organization_id=org,
                    resource_id=rid,
                    resource_version=1,
                    state_type=stype,
                    quantity_value=str(value),
                    unit=form.get("unit", "t") or "t",
                    unit_registry_version=request.app.state.unit_registry.version,
                    location_id=loc,
                    effective_at=now,
                    recorded_at=now,
                    created_by=actor,
                    provenance=_prov(),
                    quality={},
                    physical_properties={},
                    predecessor_state_ids=[],
                )
            )
            msg = "resource state recorded"
        elif section == "demand" and action == "enter_demand":
            value = _decimal(form.get("quantity", ""), "quantity")
            if value <= 0:
                raise DomainError("quantity must be positive.")
            session.add(
                Demand(
                    id=form.get("demand_id", "").strip(),
                    organization_id=org,
                    required_state=form.get("required_state", "").strip(),
                    quantity_min_value=value,
                    quantity_target_value=value,
                    quantity_max_value=value,
                    remaining_quantity_value=value,
                    unit=form.get("unit", "t") or "t",
                    unit_registry_version=request.app.state.unit_registry.version,
                    status="ACTIVE",
                    location_constraints={},
                    timing_start=now,
                    timing_end=now + timedelta(days=90),
                    quality_requirements={},
                    pricing_constraints={},
                    certifications=[],
                    regulatory_constraints={},
                    substitutions=[],
                    recurrence={},
                    version=1,
                    created_by=actor,
                    provenance=_prov(),
                    created_at=now,
                    updated_at=now,
                )
            )
            msg = "demand recorded"
        elif section == "capabilities" and action == "enter_capability":
            cap = _decimal(form.get("capacity", ""), "capacity")
            if cap <= 0:
                raise DomainError("capacity must be positive.")
            session.add(
                Capability(
                    id=form.get("capability_id", "").strip(),
                    organization_id=org,
                    accepted_inputs=[{"state_type": form.get("accepted_input", "").strip()}],
                    output_specifications={"state_type": form.get("output_state", "").strip()},
                    transformation_ids=[],
                    capacity_value=cap,
                    unit=form.get("unit", "t") or "t",
                    unit_registry_version=request.app.state.unit_registry.version,
                    minimum_batch_value=None,
                    status="ACTIVE",
                    created_by=actor,
                    provenance=_prov(),
                    created_at=now,
                    updated_at=now,
                )
            )
            msg = "capability registered"
        elif section == "possibilities" and action == "run_latest":
            row = _latest_active_session(session, org)
            if row is None:
                raise DomainError("no active session; create one in Genesis first.")
            gs.run_discovery(
                session, session_row=row, registry=request.app.state.unit_registry, now=now
            )
            msg = f"hypotheses evaluated for {row.id}"
        elif section == "investigations" and action == "create_budget":
            gs.open_budget(
                session,
                org=org,
                actor=actor,
                budget_id=form.get("budget_id", "").strip(),
                currency=(form.get("currency", "SAR") or "SAR")[:3],
                total_amount=form.get("total_amount", "0"),
                session_id=None,
                now=now,
            )
            msg = "budget opened"
        elif section == "investigations" and action == "reserve":
            bid = form.get("budget_id", "").strip()
            b = session.scalar(
                select(InvestigationBudget).where(
                    InvestigationBudget.organization_id == org, InvestigationBudget.id == bid
                )
            )
            if b is None:
                raise DomainError("budget not found.")
            gs.reserve(
                session,
                org=org,
                actor=actor,
                budget_id=bid,
                amount=form.get("amount", ""),
                currency=b.currency,
                idempotency_key=form.get("idempotency_key", "").strip() or "",
                action_id=None,
                operation="workspace_reserve",
                request_digest="workspace-form",
                now=now,
            )
            msg = f"reserved on {bid}"
        elif section == "monitoring" and action == "add_watch":
            intent = session.scalar(
                select(IndustrialIntent).where(
                    IndustrialIntent.organization_id == org,
                    IndustrialIntent.id == form.get("intent_id", "").strip(),
                )
            )
            if intent is None:
                raise DomainError("intent not found.")
            scope = dict(intent.scope or {})
            watches = list(scope.get("monitoring_watches", []))
            watches.append(
                {
                    "field": form.get("field", "").strip(),
                    "condition": form.get("condition", ">").strip() or ">",
                    "threshold": form.get("threshold", "").strip(),
                    "declared_by": actor,
                    "declared_at": now.isoformat(),
                }
            )
            scope["monitoring_watches"] = watches
            intent.scope = scope
            intent.updated_at = now
            msg = "declared watch persisted (fail-closed on UNKNOWN fields)"
        elif section == "qualifications" and action == "open":
            import json as _json

            scope = _json.loads(form.get("scope", "{}") or "{}")
            qualification_service.create_qualification(
                session,
                org=org,
                actor=actor,
                id_=form.get("qualification_id", "").strip(),
                scope=scope,
                now=now,
            )
            msg = "qualification opened as DRAFT (human review required)"
        elif section == "decisions" and action == "issue_receipt":
            prog = session.scalar(
                select(OpportunityProgramme).where(
                    OpportunityProgramme.organization_id == org,
                    OpportunityProgramme.id == form.get("programme_id", "").strip(),
                )
            )
            if prog is None:
                raise DomainError("programme not found.")
            session.add(
                DecisionReceipt(
                    id=f"rcpt_{form.get('programme_id', '').strip()}_{actor}",
                    organization_id=org,
                    session_id=prog.session_id,
                    programme_id=prog.id,
                    decision=(form.get("decision", "").strip() or "REJECTED")[:24],
                    applicable_knowledge_revision=prog.knowledge_revision or "",
                    approver_actor_id=actor,  # human actor only; AI never approves
                    rationale=form.get("rationale", "").strip(),
                    provenance={**_prov(), "human_receipt": True},
                    created_at=now,
                    updated_at=now,
                )
            )
            msg = "human decision receipt issued"
        elif section == "evidence" and action == "add_entry":
            kind = (form.get("kind", "PROPERTY") or "PROPERTY").strip()
            knowledge_service.create_entry(
                session,
                org=org,
                actor=actor,
                entry_id=form.get("entry_id", "").strip(),
                kind=kind,
                state="SYNTHETIC",  # workspace evidence is always synthetic-labeled
                title=form.get("title", "").strip(),
                content={
                    "claim": form.get("claim", "").strip(),
                    "synthetic": True,
                    "source_type": "WORKSPACE_FORM",
                },
                now=now,
            )
            msg = "knowledge entry added as SYNTHETIC (review-gated)"
        elif section == "value" and action == "export_csv":
            import csv as _csv
            import io as _io

            buf = _io.StringIO()
            w = _csv.writer(buf)
            w.writerow(["id", "stage", "amount", "currency", "created_at"])
            for v in session.scalars(
                select(ValueRecord).where(ValueRecord.organization_id == org)
            ).all():
                w.writerow([v.id, v.stage, v.amount, v.currency, v.created_at.isoformat()])
            session.commit()
            return Response(
                buf.getvalue(),
                media_type="text/csv",
                headers={"Content-Disposition": "attachment; filename=value-ledger.csv"},
            )
        elif section == "developer" and action == "check_api":
            schema = request.app.openapi()
            msg = f"OpenAPI OK: {len(schema.get('paths', {}))} paths"
        elif section == "administration" and action == "revoke_key":
            key = session.scalar(
                select(APIKey).where(
                    APIKey.organization_id == org, APIKey.id == form.get("key_id", "").strip()
                )
            )
            if key is None:
                raise DomainError("key not found.")
            key.revoked = True
            msg = f"revoked key {key.id}"
        else:
            return HTMLResponse("not found", status_code=404)
        session.commit()
    except (DomainError, GenesisDomainErrorAlias, ValueError, KeyError) as exc:
        session.rollback()
        return _page("Action failed", f"<p>Safe error: {_esc(exc)}</p>", status_code=400)
    except IntegrityError as exc:
        session.rollback()
        return _page("Action failed", f"<p>Safe error: {_esc(exc.orig)}</p>", status_code=400)
    return RedirectResponse(f"/workspace/section/{section}?ok={_esc(msg)}", status_code=303)
