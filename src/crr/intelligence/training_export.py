"""Versioned training-data exporter and champion/challenger lifecycle (CP37-CP41).

Rules encoded here:
- exports are versioned (state/questions/expected) and validated before any dry
  run; seeds are recorded for reproducibility;
- soft distributions are exported ONLY when authorized; auto-accepted model
  outputs are NEVER used as labels (a previous model prediction is not ground
  truth);
- no paid GPU training and no automatic promotion: a champion/challenger
  lifecycle requires human admission; there is no continuous learning from live
  records (GOV-013-SF-01 forbids automatic learning from live records).
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from enum import StrEnum
from typing import Any

from crr.domain.errors import DomainError
from crr.intelligence.eval import EvalExample
from crr.intelligence.provider import AdvisoryRequest

EXPORT_VERSION = "jev-train-export-0.1"


class AdmissionState(StrEnum):
    CHALLENGER = "CHALLENGER"
    CHAMPION = "CHAMPION"  # only via explicit human admission
    REJECTED = "REJECTED"


@dataclass(frozen=True, slots=True)
class TrainingRecord:
    record_id: str
    task_id: str
    task_version: int
    state: str
    questions: dict[str, Any]
    expected: dict[str, Any]
    soft_distribution: dict[str, float] | None  # only when authorized
    label_source: str  # HUMAN | DETERMINISTIC_RULE | SYNTHETIC_FIXTURE — never AUTO_ACCEPTED_MODEL
    seed: int

    def __post_init__(self) -> None:
        if self.label_source == "AUTO_ACCEPTED_MODEL":
            raise DomainError("Auto-accepted model outputs can never be training labels.")
        if self.soft_distribution is not None and self.label_source != "HUMAN":
            raise DomainError("Soft distributions require human-authorized labels only.")

    def to_jsonl(self) -> str:
        return json.dumps(
            {
                "record_id": self.record_id,
                "task_id": self.task_id,
                "task_version": self.task_version,
                "state": self.state,
                "questions": self.questions,
                "expected": self.expected,
                "soft_distribution": self.soft_distribution,
                "label_source": self.label_source,
                "seed": self.seed,
            },
            ensure_ascii=False,
            sort_keys=True,
        )


def export_records(
    *,
    requests: list[AdvisoryRequest],
    gold: dict[str, dict[str, Any]],
    label_source: str = "SYNTHETIC_FIXTURE",
    soft_authorized: bool = False,
    seed: int = 20261210,
) -> list[TrainingRecord]:
    """Build a versioned export; validates that no model output became a label."""
    records: list[TrainingRecord] = []
    for request in requests:
        expected = gold.get(request.request_id)
        if expected is None:
            raise DomainError(f"Missing gold label for {request.request_id!r}.")
        records.append(
            TrainingRecord(
                record_id=request.request_id,
                task_id=request.task_id,
                task_version=request.task_version,
                state=request.model_input.state,
                questions=request.model_input.questions,
                expected=expected,
                soft_distribution=None,  # soft distributions only via explicit authorize_soft()
                label_source=label_source,
                seed=seed,
            )
        )
    if soft_authorized and label_source != "HUMAN":
        raise DomainError("Soft-distribution export requires HUMAN labels.")
    return records


def export_fingerprint(records: list[TrainingRecord]) -> str:
    h = hashlib.sha256()
    h.update(EXPORT_VERSION.encode())
    for r in sorted(records, key=lambda x: x.record_id):
        h.update(r.to_jsonl().encode())
    return h.hexdigest()


def validate_export(records: list[TrainingRecord]) -> list[str]:
    """Dry-run validation of an export; returns problems (empty = valid)."""
    problems: list[str] = []
    for r in records:
        if r.label_source == "AUTO_ACCEPTED_MODEL":
            problems.append(f"{r.record_id}: auto-accepted model label")
        if not r.state.strip():
            problems.append(f"{r.record_id}: empty state")
        if not r.expected:
            problems.append(f"{r.record_id}: empty expected labels")
    return problems


@dataclass(frozen=True, slots=True)
class ModelRun:
    run_id: str
    model_id: str
    dataset_fingerprint: str
    export_fingerprint: str
    admission: AdmissionState
    admitted_by: str | None = None  # human actor; None = not admitted

    def __post_init__(self) -> None:
        if self.admission is AdmissionState.CHAMPION and not self.admitted_by:
            raise DomainError("Champion admission requires a named human actor; no auto-promotion.")


class ChampionChallengerRegistry:
    """Lifecycle registry: challengers are evaluated; champions only by human admission."""

    def __init__(self) -> None:
        self._runs: dict[str, ModelRun] = {}

    def register_challenger(self, run: ModelRun) -> None:
        if run.admission is not AdmissionState.CHALLENGER:
            raise DomainError("Only challengers can be registered here.")
        self._runs[run.run_id] = run

    def admit_champion(self, run_id: str, human_actor: str) -> ModelRun:
        run = self._runs.get(run_id)
        if run is None:
            raise DomainError(f"Unknown run {run_id!r}.")
        promoted = ModelRun(
            run_id=run.run_id,
            model_id=run.model_id,
            dataset_fingerprint=run.dataset_fingerprint,
            export_fingerprint=run.export_fingerprint,
            admission=AdmissionState.CHAMPION,
            admitted_by=human_actor,
        )
        self._runs[run_id] = promoted
        return promoted

    def reject(self, run_id: str) -> ModelRun:
        run = self._runs.get(run_id)
        if run is None:
            raise DomainError(f"Unknown run {run_id!r}.")
        rejected = ModelRun(
            run_id=run.run_id,
            model_id=run.model_id,
            dataset_fingerprint=run.dataset_fingerprint,
            export_fingerprint=run.export_fingerprint,
            admission=AdmissionState.REJECTED,
        )
        self._runs[run_id] = rejected
        return rejected

    def champion(self) -> ModelRun | None:
        for run in self._runs.values():
            if run.admission is AdmissionState.CHAMPION:
                return run
        return None


def examples_to_requests(examples: list[EvalExample], task) -> list[AdvisoryRequest]:
    from crr.intelligence.inputs import build_model_input

    requests = []
    for e in examples:
        requests.append(
            build_model_input(
                task=task,
                request_id=e.example_id,
                tenant_id="training-export",
                payload={"state_text": e.state_text, "language": e.language},
                source_label="SYNTHETIC",
            )
        )
    return requests
