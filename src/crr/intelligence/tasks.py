"""Versioned task registry for the Jev intelligence subsystem (CP09, CP24-CP29).

Tasks are the only way intelligence is requested: there is no arbitrary-prompt
endpoint. Each task has a version, an explicit lifecycle, an input contract, an
output schema, a risk class, and explicit provider/model support. Synthetic
qualification NEVER equals production qualification.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum
from typing import Any

from crr.domain.errors import DomainError
from crr.intelligence.errors import TaskNotQualifiedError, TaskUnsupportedError


class TaskLifecycle(StrEnum):
    DRAFT = "DRAFT"
    EVALUATED = "EVALUATED"  # evaluated on synthetic/frozen data only
    QUALIFIED = "QUALIFIED"  # qualified for the declared (synthetic/dev) scope only
    SUSPENDED = "SUSPENDED"
    RETIRED = "RETIRED"


class RiskClass(StrEnum):
    LOW = "LOW"  # advisory ordering/triage only
    HIGH = "HIGH"  # touches compatibility/exceptions; deterministic calc stays authoritative


@dataclass(frozen=True, slots=True)
class TaskSpec:
    """One versioned advisory task definition."""

    task_id: str
    version: int
    lifecycle: TaskLifecycle
    description: str
    risk_class: RiskClass
    language: str
    input_fields: tuple[str, ...]
    output_schema: dict[str, Any]  # question name -> AnswerKind contract
    candidate_vocabulary: str  # versioned knowledge source for choice candidates
    max_input_bytes: int = 16_384
    max_questions: int = 8
    context_budget_tokens: int = 4_096
    allowed_source_references: tuple[str, ...] = ("DECLARED_TEXT", "SYNTHETIC_FIXTURE")
    tenant_scope: str = "TENANT_SCOPED"
    requires_human_confirm: bool = True
    deterministic_authority: str = ""  # what remains authoritative regardless of output

    def __post_init__(self) -> None:
        if not self.task_id or self.version < 1:
            raise DomainError("Task requires an ID and a positive version.")
        if self.lifecycle not in TaskLifecycle:
            raise DomainError("Task lifecycle must be a known value.")
        if self.max_input_bytes <= 0 or self.max_questions <= 0:
            raise DomainError("Task limits must be positive.")
        if not self.output_schema:
            raise DomainError("Task requires an output schema (question contracts).")

    def is_usable(self) -> bool:
        return self.lifecycle in (TaskLifecycle.EVALUATED, TaskLifecycle.QUALIFIED)

    def metadata(self) -> dict[str, Any]:
        """Public metadata: no raw data, no prompts, no tenant content."""
        return {
            "task_id": self.task_id,
            "version": self.version,
            "lifecycle": self.lifecycle.value,
            "description": self.description,
            "risk_class": self.risk_class.value,
            "language": self.language,
            "input_fields": list(self.input_fields),
            "output_schema": {
                name: kind.value if hasattr(kind, "value") else str(kind)
                for name, kind in self.output_schema.items()
            },
            "candidate_vocabulary": self.candidate_vocabulary,
            "max_input_bytes": self.max_input_bytes,
            "max_questions": self.max_questions,
            "context_budget_tokens": self.context_budget_tokens,
            "allowed_source_references": list(self.allowed_source_references),
            "tenant_scope": self.tenant_scope,
            "requires_human_confirm": self.requires_human_confirm,
            "deterministic_authority": self.deterministic_authority,
        }


class TaskRegistry:
    """Versioned task registry with lifecycle control."""

    def __init__(self) -> None:
        self._tasks: dict[tuple[str, int], TaskSpec] = {}

    def register(self, spec: TaskSpec) -> None:
        key = (spec.task_id, spec.version)
        if key in self._tasks:
            raise DomainError(f"Task {spec.task_id!r} v{spec.version} is already registered.")
        self._tasks[key] = spec

    def get(self, task_id: str, version: int | None = None) -> TaskSpec:
        if version is not None:
            spec = self._tasks.get((task_id, version))
            if spec is None:
                raise TaskUnsupportedError(f"Unknown task {task_id!r} v{version}.")
            return spec
        candidates = [s for (tid, _), s in self._tasks.items() if tid == task_id]
        if not candidates:
            raise TaskUnsupportedError(f"Unknown task {task_id!r}.")
        return max(candidates, key=lambda s: s.version)

    def require_usable(self, task_id: str, version: int | None = None) -> TaskSpec:
        spec = self.get(task_id, version)
        if spec.lifecycle is TaskLifecycle.RETIRED:
            raise TaskUnsupportedError(f"Task {task_id!r} is retired.")
        if not spec.is_usable():
            raise TaskNotQualifiedError(
                f"Task {task_id!r} v{spec.version} is {spec.lifecycle.value}; "
                "only EVALUATED/QUALIFIED tasks may be requested (and QUALIFIED here "
                "means synthetic/dev scope only, never production)."
            )
        return spec

    def transition(self, task_id: str, version: int, target: TaskLifecycle) -> TaskSpec:
        spec = self.get(task_id, version)
        allowed = {
            TaskLifecycle.DRAFT: (TaskLifecycle.EVALUATED, TaskLifecycle.RETIRED),
            TaskLifecycle.EVALUATED: (
                TaskLifecycle.QUALIFIED,
                TaskLifecycle.SUSPENDED,
                TaskLifecycle.RETIRED,
            ),
            TaskLifecycle.QUALIFIED: (TaskLifecycle.SUSPENDED, TaskLifecycle.RETIRED),
            TaskLifecycle.SUSPENDED: (TaskLifecycle.EVALUATED, TaskLifecycle.RETIRED),
            TaskLifecycle.RETIRED: (),
        }
        if target not in allowed[spec.lifecycle]:
            raise DomainError(
                f"Illegal task lifecycle transition {spec.lifecycle.value} -> {target.value}."
            )
        # Synthetic qualification can never be relabeled as production qualification.
        updated = TaskSpec(
            task_id=spec.task_id,
            version=spec.version,
            lifecycle=target,
            description=spec.description
            + (
                " [scope: synthetic/dev qualification only]"
                if target is TaskLifecycle.QUALIFIED
                else ""
            ),
            risk_class=spec.risk_class,
            language=spec.language,
            input_fields=spec.input_fields,
            output_schema=spec.output_schema,
            candidate_vocabulary=spec.candidate_vocabulary,
            max_input_bytes=spec.max_input_bytes,
            max_questions=spec.max_questions,
            context_budget_tokens=spec.context_budget_tokens,
            allowed_source_references=spec.allowed_source_references,
            tenant_scope=spec.tenant_scope,
            requires_human_confirm=spec.requires_human_confirm,
            deterministic_authority=spec.deterministic_authority,
        )
        self._tasks[(task_id, version)] = updated
        return updated

    def list_all(self) -> list:
        return list(self._tasks.values())

    def list_metadata(self) -> list[dict[str, Any]]:
        return [
            spec.metadata()
            for spec in sorted(self._tasks.values(), key=lambda s: (s.task_id, s.version))
        ]

    def supported_by(self, model_supported_tasks: frozenset[str]) -> list[dict[str, Any]]:
        return [m for m in self.list_metadata() if m["task_id"] in model_supported_tasks]
