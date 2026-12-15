"""MD018 G02 — knowledge API schemas."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

KnowledgeState = Literal[
    "SYNTHETIC",
    "SOURCE_RECORDED",
    "RESEARCHED_UNQUALIFIED",
    "UNDER_REVIEW",
    "QUALIFIED_WITHIN_SCOPE",
    "SUPERSEDED",
    "REJECTED",
]

KnowledgeKind = Literal[
    "MATERIAL", "PROPERTY", "APPLICATION", "TRANSFORMATION_SPEC", "RESEARCH_SOURCE"
]


class KnowledgeEntryInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    entry_id: str = Field(min_length=1, max_length=80)
    kind: KnowledgeKind
    title: str = Field(default="", max_length=250)
    state: KnowledgeState = "SYNTHETIC"
    content: dict[str, Any] = Field(default_factory=dict)
    family: str | None = Field(default=None, max_length=120)
    subfamily: str | None = Field(default=None, max_length=120)
    grade: str | None = Field(default=None, max_length=120)
    physical_form: str | None = Field(default=None, max_length=120)
    material_condition: str | None = Field(default=None, max_length=120)
    source_identity: str | None = Field(default=None, max_length=250)
    source_revision: str | None = Field(default=None, max_length=80)
    access_date: str | None = Field(default=None, max_length=20)
    review_status: str = Field(default="UNREVIEWED", max_length=32)
    reuse_permissions: dict[str, Any] = Field(default_factory=dict)
    applicability: dict[str, Any] = Field(default_factory=dict)
    supersedes_record_id: str | None = Field(default=None, max_length=80)
    platform: bool = Field(default=False, description="admit as platform research knowledge")


class EvidenceInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str = Field(min_length=1, max_length=80)
    evidence_kind: Literal[
        "TECHNICAL_DATA_SHEET",
        "CERTIFICATE_OF_ANALYSIS",
        "LAB_REPORT",
        "SUPPLIER_DECLARATION",
        "PROCESS_OBSERVATION",
        "PRODUCTION_TRIAL_RESULT",
        "INSPECTION_FINDING",
        "REGULATORY_SOURCE",
        "EXPERT_ASSESSMENT",
        "REVIEWED_NEGATIVE_FINDING",
    ]
    state: KnowledgeState = "SOURCE_RECORDED"
    title: str = Field(default="", max_length=250)
    knowledge_record_id: str | None = Field(default=None, max_length=80)
    material_record_id: str | None = Field(default=None, max_length=80)
    sample_identity: str | None = Field(default=None, max_length=120)
    batch_scope: dict[str, Any] = Field(default_factory=dict)
    issuing_organization: str | None = Field(default=None, max_length=120)
    observation_date: str | None = Field(default=None, max_length=20)
    method: str | None = Field(default=None, max_length=120)
    method_revision: str | None = Field(default=None, max_length=80)
    test_conditions: dict[str, Any] = Field(default_factory=dict)
    uncertainty: dict[str, Any] = Field(default_factory=dict)
    claims: dict[str, Any] = Field(default_factory=dict)
    applicability: dict[str, Any] = Field(default_factory=dict)
    review_status: str = Field(default="UNREVIEWED", max_length=32)
    reuse_permissions: dict[str, Any] = Field(default_factory=dict)
    source_document: dict[str, Any] = Field(default_factory=dict)


class KnowledgeSearchInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    kind: KnowledgeKind | None = None
    state: KnowledgeState | None = None
    family: str | None = Field(default=None, max_length=120)
    grade: str | None = Field(default=None, max_length=120)
    physical_form: str | None = Field(default=None, max_length=120)
    q: str | None = Field(default=None, max_length=120)
    limit: int = Field(default=50, ge=1, le=500)
    offset: int = Field(default=0, ge=0)
