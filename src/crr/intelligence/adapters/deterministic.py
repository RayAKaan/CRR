"""Deterministic fallback/test provider (CP11 replaceability, CP42-CP48).

This provider requires NO model runtime: the application starts and operates
fully with it, and it doubles as the deterministic test double used by the eval
harness. It answers only the registered synthetic tasks, from the versioned
knowledge vocabulary, and explicitly rejects everything else. Its outputs are
advisory and never override deterministic authority.
"""

from __future__ import annotations

import time
from typing import Any

from crr.intelligence.errors import TaskUnsupportedError
from crr.intelligence.provider import (
    AdvisoryRequest,
    AnswerKind,
    RawProviderResponse,
)
from crr.intelligence.tasks import TaskRegistry

# Keyword rules over the sanitized state. Deterministic, auditable, synthetic.
_RULES: dict[str, list[tuple[str, tuple[str, ...]]]] = {
    "material-classification": [
        ("polymer", ("hdpe", "ldpe", "pet", "pp", "plastic", "polymer")),
        ("metal", ("aluminium", "aluminum", "steel", "copper", "metal", "iron")),
        ("paper_cardboard", ("paper", "cardboard", "carton")),
    ],
    "origin-classification": [
        ("post_consumer", ("post-consumer", "post consumer", "household")),
        ("industrial", ("industrial", "factory", "process scrap")),
        ("mixed", ("mixed",)),
    ],
    "condition-classification": [
        ("clean_sorted", ("clean", "sorted")),
        ("contaminated", ("contaminated", "dirty", "food residue")),
        ("mixed_condition", ("mixed",)),
    ],
    "evidence-triage": [
        ("supports", ("certificate", "lab report", "weighbridge")),
        ("contradicts", ("contradicts", "conflicts with")),
        ("insufficient", ("no evidence", "not provided")),
    ],
    "exception-priority": [
        ("high", ("safety", "regulatory", "urgent")),
        ("medium", ("delay", "partial")),
        ("low", ("minor", "cosmetic")),
    ],
    "compatibility-advisory": [
        ("possibly_compatible", ("similar", "compatible with")),
        ("not_compatible", ("incompatible", "not compatible")),
    ],
    "demand-intent": [
        ("buy", ("want to buy", "looking to buy", "purchase")),
        ("sell", ("want to sell", "offering", "for sale")),
        ("transform", ("transform", "reprocess", "recycle into")),
    ],
    "capability-intent": [
        ("stated", ("we have", "equipped with", "capacity of")),
        ("partial", ("some", "partially")),
    ],
}

_DEFAULT_CHOICE: dict[str, str] = {
    "material-classification": "unknown",
    "origin-classification": "unknown",
    "condition-classification": "unknown",
    "evidence-triage": "needs_review",
    "exception-priority": "escalate",
    "compatibility-advisory": "insufficient_information",
    "demand-intent": "unclear",
    "capability-intent": "unclear",
}


class DeterministicFallbackProvider:
    """Rule-based provider with no model dependency (implements DecisionProvider)."""

    provider_id = "deterministic-fallback"
    model_id = "deterministic-fallback"
    model_revision = "crr-intelligence-0.1"

    def __init__(self, task_registry: TaskRegistry) -> None:
        self._registry = task_registry

    def supports_task(self, task_id: str, task_version: int) -> bool:
        try:
            spec = self._registry.get(task_id, task_version)
        except TaskUnsupportedError:
            return False
        return spec.task_id in _RULES

    def advise(self, request: AdvisoryRequest) -> RawProviderResponse:
        if not self.supports_task(request.task_id, request.task_version):
            raise TaskUnsupportedError(
                f"Deterministic fallback explicitly does not support {request.task_id!r}."
            )
        started = time.perf_counter()
        state = request.model_input.state.lower()
        answers: dict[str, Any] = {}
        task = self._registry.get(request.task_id, request.task_version)
        for name, kind in task.output_schema.items():
            kind_value = kind.value if isinstance(kind, AnswerKind) else str(kind)
            if kind_value == AnswerKind.CHOICE.value:
                rules = _RULES.get(task.task_id, [])
                hit = next((label for label, kws in rules if any(k in state for k in kws)), None)
                choice = hit or _DEFAULT_CHOICE.get(task.task_id, "unknown")
                answers[name] = {
                    "type": "choice",
                    "choice": choice,
                    "probabilities": {},
                    "answer_confidence": None,  # rule-based: no calibrated probability
                    "confidence": None,
                    "act_probability": None,
                    "abstain": hit is None,
                }
            elif kind_value == AnswerKind.NOUL.value:
                answers[name] = {
                    "type": "noul",
                    "noul": None,  # unavailable, not zero
                    "answer_confidence": None,
                    "confidence": None,
                    "act_probability": None,
                }
            else:
                answers[name] = {
                    "type": "score",
                    "score": None,
                    "legend": {},
                    "probabilities": {},
                    "answer_confidence": None,
                    "confidence": None,
                    "act_probability": None,
                }
        return RawProviderResponse(
            provider_id=self.provider_id,
            model_id=self.model_id,
            model_revision=self.model_revision,
            answers=answers,
            diagnostics={"deterministic": True, "rules_version": "synthetic-r1"},
            latency_ms=(time.perf_counter() - started) * 1000.0,
        )
