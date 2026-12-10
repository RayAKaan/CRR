"""Tenant-scoped derived network intelligence (CP57-CP59).

Rules encoded here:
- derived observations come ONLY from actual records of the same tenant — never
  fabricated, never cross-tenant aggregated;
- evidence classes are kept distinct (synthetic/estimate/declared/reported/
  verified/unresolved) and are never combined into one metric;
- each observation carries quantity basis, scope and time;
- knowledge feedback happens ONLY via reviewed corrections — never auto-publish;
- planned quantities never imply actual yield.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from datetime import UTC, datetime
from enum import StrEnum
from typing import Any

from crr.domain.errors import DomainError


class EvidenceClass(StrEnum):
    SYNTHETIC = "SYNTHETIC"
    ESTIMATE = "ESTIMATE"
    DECLARED = "DECLARED"
    REPORTED = "REPORTED"
    VERIFIED = "VERIFIED"
    UNRESOLVED = "UNRESOLVED"


@dataclass(frozen=True, slots=True)
class NetworkObservation:
    """One tenant-scoped derived observation with explicit evidence class."""

    tenant_id: str
    observation_id: str
    kind: str  # e.g. MATERIAL_FLOW, EXCEPTION_COUNT, VERIFICATION_OUTCOME
    evidence_class: EvidenceClass
    quantity_basis: str  # what the number is a count/sum of
    scope: str  # records included
    observed_at: datetime
    value: dict[str, Any]
    cross_tenant: bool = False

    def __post_init__(self) -> None:
        if self.cross_tenant:
            raise DomainError("Cross-tenant aggregation is never authorized.")
        if not self.tenant_id or not self.quantity_basis or not self.scope:
            raise DomainError("Observations require tenant, quantity basis and scope.")


def derive_observations(
    *,
    tenant_id: str,
    records: Iterable[dict[str, Any]],
    kind: str,
) -> list[NetworkObservation]:
    """Derive observations from ACTUAL records of one tenant only.

    `records` must be the tenant's own canonical records (already authorized for
    this tenant); anything else is refused. Evidence class is taken from each
    record's own label — never upgraded by derivation.
    """
    observations: list[NetworkObservation] = []
    now = datetime.now(UTC)
    for i, record in enumerate(records):
        record_tenant = record.get("tenant_id")
        if record_tenant != tenant_id:
            raise DomainError("Record does not belong to this tenant; cross-tenant use refused.")
        evidence = record.get("evidence_class", "UNRESOLVED")
        try:
            evidence_class = EvidenceClass(evidence)
        except ValueError:
            evidence_class = EvidenceClass.UNRESOLVED
        observations.append(
            NetworkObservation(
                tenant_id=tenant_id,
                observation_id=f"{kind}-{tenant_id}-{i}",
                kind=kind,
                evidence_class=evidence_class,
                quantity_basis=str(record.get("quantity_basis", "unspecified")),
                scope=str(record.get("scope", "single record")),
                observed_at=now,
                value=dict(record.get("value", {})),
            )
        )
    return observations


def aggregate_by_evidence_class(
    observations: Iterable[NetworkObservation],
) -> dict[str, dict[str, Any]]:
    """Group observations by evidence class; classes are never merged into one metric."""
    grouped: dict[str, dict[str, Any]] = {}
    for obs in observations:
        entry = grouped.setdefault(
            obs.evidence_class.value,
            {"count": 0, "kinds": set(), "quantity_bases": set()},
        )
        entry["count"] += 1
        entry["kinds"].add(obs.kind)
        entry["quantity_bases"].add(obs.quantity_basis)
    for entry in grouped.values():
        entry["kinds"] = sorted(entry["kinds"])
        entry["quantity_bases"] = sorted(entry["quantity_bases"])
    return grouped


def feedback_correction(
    *, tenant_id: str, observation_id: str, corrected_value: dict[str, Any], reviewer: str
) -> dict[str, Any]:
    """Knowledge feedback only via reviewed corrections; never auto-published."""
    if not reviewer:
        raise DomainError("A reviewed correction requires a named reviewer.")
    return {
        "status": "PENDING_REVIEW",
        "tenant_id": tenant_id,
        "observation_id": observation_id,
        "corrected_value": corrected_value,
        "reviewer": reviewer,
        "auto_published": False,
    }
