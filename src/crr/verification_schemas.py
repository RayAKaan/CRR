"""Typed inputs for synthetic verification; all amounts use the exact v1 encoding."""

from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from crr.catalogue_schemas import Identifier
from crr.schemas import QuantityInput

Revision = Annotated[int, Field(ge=1, le=2_147_483_647)]
Reason = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=240)]
RecordKind = Literal["exhibit", "admission", "claim", "determination", "reconciliation"]


class VerificationInput(BaseModel):
    model_config = ConfigDict(extra="forbid")


class RevisionRef(VerificationInput):
    id: Identifier
    revision: Revision = Field(strict=True)


class ExhibitInput(VerificationInput):
    kind: Literal["exhibit"]
    report_id: Identifier
    synthetic_text: str = Field(min_length=1, max_length=2048)
    source: Reason


class AdmissionInput(VerificationInput):
    kind: Literal["admission"]
    exhibit: RevisionRef
    decision: Literal["ADMITTED", "REJECTED"]
    reason: Reason


class ClaimInput(VerificationInput):
    kind: Literal["claim"]
    report_id: Identifier
    quantity: QuantityInput
    supporting: list[RevisionRef] = Field(min_length=1, max_length=16)
    contradicting: list[RevisionRef] = Field(default_factory=list, max_length=16)
    rationale: Reason


class DeterminationInput(VerificationInput):
    kind: Literal["determination"]
    claim: RevisionRef
    verified: QuantityInput
    rejected: QuantityInput
    disputed: QuantityInput
    rationale: Reason


class ReconciliationInput(VerificationInput):
    kind: Literal["reconciliation"]
    determination: RevisionRef
    rationale: Reason


VerificationWrite = Annotated[
    ExhibitInput | AdmissionInput | ClaimInput | DeterminationInput | ReconciliationInput,
    Field(discriminator="kind"),
]
