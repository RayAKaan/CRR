"""Synthetic record dependencies and exact, non-authorizing reconciliation."""

from hashlib import sha256

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from crr.domain.errors import DomainError
from crr.domain.quantity import Quantity, UnitRegistry, sum_exact_decimals
from crr.execution_model import Execution
from crr.execution_operation_model import ExecutionOperation
from crr.schemas import QuantityInput
from crr.verification_model import VerificationRecord
from crr.verification_schemas import (
    AdmissionInput,
    ClaimInput,
    DeterminationInput,
    ExhibitInput,
    ReconciliationInput,
    RevisionRef,
    VerificationWrite,
)


class RecordUnavailable(DomainError):
    """A scoped record cannot be found."""


class RecordStale(DomainError):
    """A dependency no longer represents the current synthetic revision."""


class IndependenceRequired(DomainError):
    """Claimant and synthetic verifier roles must be separated."""


def _bounded(quantity: Quantity) -> None:
    parts = quantity.value.as_tuple()
    if not isinstance(parts.exponent, int) or len(parts.digits) > 128 or abs(parts.exponent) > 128:
        raise DomainError("The amount exceeds the synthetic arithmetic limits.")


class VerificationLedger:
    def __init__(self, session: Session, tenant: str, registry: UnitRegistry):
        self.session = session
        self.tenant = tenant
        self.registry = registry

    def find(self, kind: str, record_id: str, revision: int) -> VerificationRecord | None:
        return self.session.get(VerificationRecord, (self.tenant, kind, record_id, revision))

    def require(self, kind: str, ref: RevisionRef) -> VerificationRecord:
        row = self.find(kind, ref.id, ref.revision)
        if row is None:
            raise RecordUnavailable("The referenced synthetic revision is unavailable.")
        return row

    def latest_revision(self, kind: str, record_id: str) -> int | None:
        return self.session.scalar(
            select(func.max(VerificationRecord.revision)).where(
                VerificationRecord.organization_id == self.tenant,
                VerificationRecord.kind == kind,
                VerificationRecord.record_id == record_id,
            )
        )

    def report(self, report_id: str, *, lock: bool = False) -> ExecutionOperation:
        report = self.session.scalar(
            select(ExecutionOperation).where(
                ExecutionOperation.organization_id == self.tenant,
                ExecutionOperation.id == report_id,
                ExecutionOperation.mode == "REPORTED",
            )
        )
        if report is None:
            raise RecordUnavailable("The attributed execution report is unavailable.")
        if lock:
            # Existing execution report/correction commands already take this aggregate lock.
            self.session.scalar(
                select(Execution.id)
                .where(
                    Execution.organization_id == self.tenant, Execution.id == report.execution_id
                )
                .with_for_update()
            )
        successor = self.session.scalar(
            select(ExecutionOperation.id).where(
                ExecutionOperation.organization_id == self.tenant,
                ExecutionOperation.supersedes_operation_id == report_id,
            )
        )
        if successor is not None:
            raise RecordStale("The execution report has been superseded.")
        return report

    def report_id(self, body: VerificationWrite) -> str:
        if isinstance(body, (ExhibitInput, ClaimInput)):
            return body.report_id
        if isinstance(body, AdmissionInput):
            return self.require("exhibit", body.exhibit).report_id
        if isinstance(body, DeterminationInput):
            return self.require("claim", body.claim).report_id
        return self.require("determination", body.determination).report_id

    def previous(
        self,
        record_id: str,
        revision: int,
        body: VerificationWrite,
        report: ExecutionOperation,
        actor_id: str,
    ) -> int | None:
        if isinstance(body, AdmissionInput):
            if (record_id, revision) != (body.exhibit.id, body.exhibit.revision):
                raise DomainError("The admission address must match its exact exhibit revision.")
            return None
        if isinstance(body, (DeterminationInput, ReconciliationInput)):
            subject_id = (
                body.claim.id if isinstance(body, DeterminationInput) else body.determination.id
            )
            if record_id != subject_id:
                raise DomainError("The synthetic decision address must match its subject.")
        latest = self.latest_revision(body.kind, record_id)
        if revision != (latest or 0) + 1:
            raise RecordStale("The next synthetic revision must extend the current predecessor.")
        if latest is not None:
            prior = self.find(body.kind, record_id, latest)
            assert prior is not None
            if prior.report_id not in {report.id, report.supersedes_operation_id}:
                raise DomainError("A correction must retain its report or directly supersede it.")
            if isinstance(body, (ExhibitInput, ClaimInput)) and prior.created_by != actor_id:
                raise IndependenceRequired("Only the original author may correct this declaration.")
        return latest

    def _current(self, kind: str, ref: RevisionRef) -> VerificationRecord:
        row = self.require(kind, ref)
        if self.latest_revision(kind, ref.id) != ref.revision:
            raise RecordStale("A referenced synthetic revision has been superseded.")
        return row

    def _exhibits(self, claim: ClaimInput, report_id: str) -> list[VerificationRecord]:
        refs = claim.supporting + claim.contradicting
        if len({(ref.id, ref.revision) for ref in refs}) != len(refs):
            raise DomainError("Exhibit references must be distinct across the claim.")
        exhibits = []
        for ref in refs:
            exhibit = self._current("exhibit", ref)
            admitted = self.require("admission", ref)
            if exhibit.report_id != report_id or admitted.result["decision"] != "ADMITTED":
                raise DomainError("Each exhibit must be admitted for the exact claim report.")
            exhibits.append(exhibit)
        return exhibits

    def _report_quantity(self, report: ExecutionOperation) -> Quantity:
        if (
            report.quantity_value is None
            or report.quantity_unit is None
            or report.unit_registry_version is None
        ):
            raise DomainError("The report does not provide a measured amount.")
        amount = Quantity(report.quantity_value, report.quantity_unit, report.unit_registry_version)
        _bounded(amount)
        self.registry.validate(amount)
        return amount

    def _in_report_unit(self, supplied: QuantityInput, report_amount: Quantity) -> Quantity:
        parsed = Quantity(supplied.value, supplied.unit, supplied.unit_registry_version)
        _bounded(parsed)
        return self.registry.convert(parsed, report_amount.unit)

    def result(self, body: VerificationWrite, report: ExecutionOperation, actor_id: str) -> dict:
        if isinstance(body, ExhibitInput):
            content = body.synthetic_text.encode()
            return {
                "sha256": sha256(content).hexdigest(),
                "bytes": len(content),
                "source": body.source,
            }
        execution_owner = self.session.scalar(
            select(Execution.created_by).where(
                Execution.organization_id == self.tenant, Execution.id == report.execution_id
            )
        )
        operational_actors = {report.actor_id, execution_owner}
        if isinstance(body, AdmissionInput):
            exhibit = self._current("exhibit", body.exhibit)
            if exhibit.created_by == actor_id or actor_id in operational_actors:
                raise IndependenceRequired(
                    "The submitter and report author cannot admit this exhibit."
                )
            return body.model_dump(mode="json", exclude={"kind"})

        report_amount = self._report_quantity(report)
        if isinstance(body, ClaimInput):
            self._exhibits(body, report.id)
            claimed = self._in_report_unit(body.quantity, report_amount)
            if not 0 < claimed.value <= report_amount.value:
                raise DomainError(
                    "Claim quantity must be positive and within the reported quantity."
                )
            return {
                "quantity": str(claimed.value),
                "unit": claimed.unit,
                "unit_registry_version": claimed.unit_registry_version,
            }

        determination = body
        if isinstance(body, ReconciliationInput):
            determination_row = self._current("determination", body.determination)
            determination = DeterminationInput.model_validate(determination_row.request_body)
        claim_row = self._current("claim", determination.claim)
        claim = ClaimInput.model_validate(claim_row.request_body)
        exhibits = self._exhibits(claim, report.id)
        if actor_id in operational_actors | {
            claim_row.created_by,
            *(row.created_by for row in exhibits),
        }:
            raise IndependenceRequired(
                "This record requires a synthetic reviewer independent of the inputs."
            )

        verified, rejected, disputed = (
            self._in_report_unit(amount, report_amount).value
            for amount in (determination.verified, determination.rejected, determination.disputed)
        )
        claimed = self._in_report_unit(claim.quantity, report_amount).value
        accounted = sum_exact_decimals((verified, rejected, disputed))
        if accounted > claimed:
            raise DomainError("Determination quantities exceed the exact claim amount.")
        if claim.contradicting and disputed == 0:
            raise DomainError("Conflicting evidence requires an explicit disputed amount.")
        unresolved = sum_exact_decimals((claimed, accounted.copy_negate()))
        result = {
            "unit": report_amount.unit,
            "unit_registry_version": report_amount.unit_registry_version,
            "reported": str(report_amount.value),
            "claimed": str(claimed),
            "verified": str(verified),
            "rejected": str(rejected),
            "disputed": str(disputed),
            "unresolved": str(unresolved),
            "outcome": "DISPUTED" if disputed else "PARTIAL" if unresolved else "DETERMINED",
        }
        if isinstance(body, ReconciliationInput):
            unclaimed = sum_exact_decimals((report_amount.value, claimed.copy_negate()))
            residual = sum_exact_decimals((unclaimed, disputed, unresolved))
            result |= {"unclaimed": str(unclaimed), "open_residual": str(residual)}
        return result

    def current(self, row: VerificationRecord) -> bool:
        try:
            report = self.report(row.report_id)
            if row.kind == "admission":
                self._current("exhibit", RevisionRef(id=row.record_id, revision=row.revision))
                return True
            self._current(row.kind, RevisionRef(id=row.record_id, revision=row.revision))
            if row.kind == "claim":
                self._exhibits(ClaimInput.model_validate(row.request_body), report.id)
            elif row.kind == "determination":
                body = DeterminationInput.model_validate(row.request_body)
                if not self.current(self.require("claim", body.claim)):
                    return False
            elif row.kind == "reconciliation":
                reconcile = ReconciliationInput.model_validate(row.request_body)
                if not self.current(self.require("determination", reconcile.determination)):
                    return False
        except DomainError:
            return False
        return True
