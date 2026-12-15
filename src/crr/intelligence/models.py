"""Versioned model registry and artifact/supply-chain pins (CP06, CP10).

Every model is registered with its artifact identity (repo + immutable revision +
per-file digests where recorded), license evidence, backend, precision and
calibration status. A proposed ID is not an admission: admission requires the
CP06 checks. Apache-2.0 upstream is evidence, not a substitute for per-artifact
rights review. Vega capabilities are never attributed to Classic checkpoints.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any

from crr.domain.errors import DomainError
from crr.intelligence.errors import TaskUnsupportedError


class ModelKind(StrEnum):
    LAYA_CLASSIC_ENGLISH = "LAYA_CLASSIC_ENGLISH"
    LAYA_CLASSIC_MULTILINGUAL = "LAYA_CLASSIC_MULTILINGUAL"
    LAYA_TYPED_DECISIONS = "LAYA_TYPED_DECISIONS"
    LAYA_VEGA_0_8B = "LAYA_VEGA_0_8B"
    LAYA_VEGA_4B = "LAYA_VEGA_4B"
    CUSTOM_FINETUNED = "CUSTOM_FINETUNED"
    TYPESAFE_JEV_HOSTED = "TYPESAFE_JEV_HOSTED"
    DETERMINISTIC_FALLBACK = "DETERMINISTIC_FALLBACK"
    OTHER_PROVIDER = "OTHER_PROVIDER"


class ModelStatus(StrEnum):
    PROPOSED = "PROPOSED"  # registered identity, not admitted
    ADMITTED_DEV = "ADMITTED_DEV"  # artifact checks passed; dev/synthetic use only
    QUALIFIED_SYNTHETIC = "QUALIFIED_SYNTHETIC"  # synthetic qualification only
    SUSPENDED = "SUSPENDED"
    REJECTED = "REJECTED"  # e.g. incompatible checkpoint for the declared task


@dataclass(frozen=True, slots=True)
class ArtifactPin:
    """Supply-chain pin for one model artifact (CP06)."""

    source_repo: str
    revision: str  # immutable commit SHA / HF revision
    file_digests: dict[str, str] = field(default_factory=dict)  # path -> sha256
    license_id: str = ""
    license_evidence: str = ""  # where the license declaration was observed
    backend: str = ""  # declared inference backend
    precision: str = ""  # e.g. bf16/fp32
    weight_format: str = "safetensors"  # safe weight formats only
    executable_code_reviewed: bool = False  # no unreviewed remote executable code
    accessed_on: str = "2026-12-10"

    def __post_init__(self) -> None:
        if not self.source_repo or not self.revision:
            raise DomainError("Artifact pin requires a source repo and immutable revision.")
        if self.weight_format not in ("safetensors", "gguf"):
            raise DomainError("Only safe weight formats (safetensors/gguf) are admitted.")


@dataclass(frozen=True, slots=True)
class ModelSpec:
    """One versioned model/provider registration."""

    model_id: str
    version: int
    kind: ModelKind
    status: ModelStatus
    provider_id: str
    supported_tasks: frozenset[str]
    languages: frozenset[str]
    artifact: ArtifactPin | None
    calibration_status: str = "UNCALIBRATED"
    notes: str = ""

    def __post_init__(self) -> None:
        if not self.model_id or self.version < 1:
            raise DomainError("Model requires an ID and a positive version.")
        if self.status is ModelStatus.ADMITTED_DEV and self.artifact is None:
            raise DomainError("An admitted model requires an artifact pin.")

    def supports(self, task_id: str) -> bool:
        return task_id in self.supported_tasks

    def metadata(self) -> dict[str, Any]:
        return {
            "model_id": self.model_id,
            "version": self.version,
            "kind": self.kind.value,
            "status": self.status.value,
            "provider_id": self.provider_id,
            "supported_tasks": sorted(self.supported_tasks),
            "languages": sorted(self.languages),
            "artifact": None
            if self.artifact is None
            else {
                "source_repo": self.artifact.source_repo,
                "revision": self.artifact.revision,
                "file_digests": dict(self.artifact.file_digests),
                "license_id": self.artifact.license_id,
                "license_evidence": self.artifact.license_evidence,
                "backend": self.artifact.backend,
                "precision": self.artifact.precision,
                "weight_format": self.artifact.weight_format,
                "executable_code_reviewed": self.artifact.executable_code_reviewed,
                "accessed_on": self.artifact.accessed_on,
            },
            "calibration_status": self.calibration_status,
            "notes": self.notes,
        }


class ModelRegistry:
    """Versioned model registry."""

    def __init__(self) -> None:
        self._models: dict[tuple[str, int], ModelSpec] = {}

    def register(self, spec: ModelSpec) -> None:
        key = (spec.model_id, spec.version)
        if key in self._models:
            raise DomainError(f"Model {spec.model_id!r} v{spec.version} already registered.")
        self._models[key] = spec

    def get(self, model_id: str, version: int | None = None) -> ModelSpec:
        if version is not None:
            spec = self._models.get((model_id, version))
            if spec is None:
                raise TaskUnsupportedError(f"Unknown model {model_id!r} v{version}.")
            return spec
        candidates = [s for (mid, _), s in self._models.items() if mid == model_id]
        if not candidates:
            raise TaskUnsupportedError(f"Unknown model {model_id!r}.")
        return max(candidates, key=lambda s: s.version)

    def require_usable(self, model_id: str, task_id: str) -> ModelSpec:
        spec = self.get(model_id)
        if spec.status in (ModelStatus.REJECTED, ModelStatus.SUSPENDED):
            raise TaskUnsupportedError(
                f"Model {model_id!r} is {spec.status.value}; it cannot serve task {task_id!r}."
            )
        if not spec.supports(task_id):
            raise TaskUnsupportedError(
                f"Model {model_id!r} explicitly does not support task {task_id!r} "
                "(capability is declared per model; absent capabilities are never emulated)."
            )
        return spec

    def list_all(self) -> list:
        return list(self._models.values())

    def list_metadata(self) -> list[dict[str, Any]]:
        return [
            spec.metadata()
            for spec in sorted(self._models.values(), key=lambda s: (s.model_id, s.version))
        ]
