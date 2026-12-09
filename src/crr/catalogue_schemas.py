"""Versioned inputs for the synthetic material catalogue."""

from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from crr.schemas import QuantityInput

Identifier = Annotated[str, StringConstraints(pattern=r"^[a-zA-Z0-9][a-zA-Z0-9_.-]{0,79}$")]
Revision = Annotated[int, Field(ge=1, le=2_147_483_647)]
Label = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)]
DefinitionKind = Literal["material", "quality"]
TargetKind = Literal["resource-state", "demand", "capability"]


class CatalogueInput(BaseModel):
    model_config = ConfigDict(extra="forbid")


class MaterialSpecification(CatalogueInput):
    family: Label
    material_class: Label
    form: Label
    condition: Label | None = None


class QualitySpecification(CatalogueInput):
    grade: Label
    measurement_method: Label | None = None
    contamination_specification: Label | None = None
    evidence_requirements: list[Label] = Field(default_factory=list, max_length=16)


class MaterialDefinitionInput(CatalogueInput):
    kind: Literal["material"]
    specification: MaterialSpecification


class QualityDefinitionInput(CatalogueInput):
    kind: Literal["quality"]
    specification: QualitySpecification


DefinitionInput = Annotated[
    MaterialDefinitionInput | QualityDefinitionInput, Field(discriminator="kind")
]


class RevisionRef(CatalogueInput):
    id: Identifier
    revision: Revision = Field(strict=True)


class BindingInput(CatalogueInput):
    material: RevisionRef
    quality: RevisionRef | None = None


class ComparisonInput(CatalogueInput):
    source: RevisionRef
    demand: RevisionRef
    capability: RevisionRef | None = None


class TransformationLeg(CatalogueInput):
    material: RevisionRef
    quantity: QuantityInput


class TransformationInput(CatalogueInput):
    inputs: list[TransformationLeg] = Field(min_length=1, max_length=16)
    expected_outputs: list[TransformationLeg] = Field(min_length=1, max_length=16)
