"""MD018 G04 — Synthetic generative reasoning adapter.

A REAL adapter implementing the DecisionProvider contract with generative-style
structured output (seeded sampling over the task's candidate vocabulary), but
explicitly scoped to SYNTHETIC data only: its outputs are labeled synthetic and
never constitute real inference claims, qualification, or authorization.

Activation is NEVER silent: the adapter is constructed only when the operator
explicitly lists `synthetic-reasoning` in the provider allowlist (env
CRR_INTELLIGENCE_PROVIDERS) or passes it explicitly to the adapter registry.
"""

from __future__ import annotations

import hashlib
import json
import time
from typing import Any

from crr.intelligence.errors import TaskUnsupportedError
from crr.intelligence.provider import (
    AdvisoryRequest,
    AnswerKind,
    RawProviderResponse,
)
from crr.intelligence.tasks import TaskRegistry


class SyntheticReasoningAdapter:
    """Seeded generative-style adapter for synthetic/dev scope only.

    Produces structured answers by sampling the task's declared candidate
    vocabulary with a seed derived from the (sanitized) input digest, so the
    same input deterministically yields the same structured output. Every
    response is marked synthetic; this is not a claim of real model inference.
    """

    provider_id = "synthetic-reasoning"

    def __init__(self, model_id: str, model_revision: str, task_registry: TaskRegistry) -> None:
        self._model_id = model_id
        self._model_revision = model_revision
        self._registry = task_registry

    @property
    def model_id(self) -> str:
        return self._model_id

    @property
    def model_revision(self) -> str:
        return self._model_revision

    def supports_task(self, task_id: str, task_version: int) -> bool:
        try:
            self._registry.get(task_id, task_version)
        except TaskUnsupportedError:
            return False
        return True

    def advise(self, request: AdvisoryRequest) -> RawProviderResponse:
        if not self.supports_task(request.task_id, request.task_version):
            raise TaskUnsupportedError(
                f"Synthetic adapter explicitly does not support task "
                f"{request.task_id!r} v{request.task_version}."
            )
        payload = request.model_payload()
        started = time.perf_counter()
        digest = hashlib.sha256(
            json.dumps(payload, sort_keys=True, ensure_ascii=False).encode("utf-8")
        ).hexdigest()
        answers: dict[str, Any] = {}
        for name, contract in payload["questions"].items():
            kind = contract.get("type", AnswerKind.CHOICE.value)
            criteria = contract.get("criteria") or []
            if kind == AnswerKind.CHOICE.value and criteria:
                options = list(criteria.keys()) if isinstance(criteria, dict) else list(criteria)
                pick = options[int(digest[:8], 16) % len(options)]
                # spread probabilities deterministically over the vocabulary
                even = round(1.0 / len(options), 6)
                probs = {str(o): even for o in options}
                probs[str(pick)] = round(1.0 - (len(options) - 1) * even, 6)
                answers[name] = {
                    "type": kind,
                    "choice": pick,
                    "probabilities": probs,
                    "answer_confidence": 0.5,
                }
            elif kind == AnswerKind.NOUL.value:
                answers[name] = {
                    "type": kind,
                    "noul": round((int(digest[8:16], 16) % 1000) / 1000.0, 6),
                    "answer_confidence": 0.5,
                }
            elif kind == AnswerKind.SCORE.value:
                levels = sorted(criteria, key=str) if criteria else ["low", "medium", "high"]
                # score is an ordinal expected value over the legend, not a quantity
                idx = int(digest[16:24], 16) % len(levels)
                answers[name] = {
                    "type": kind,
                    "score": float(idx),
                    "legend": {str(i): str(level) for i, level in enumerate(levels)},
                    "answer_confidence": 0.5,
                }
            else:
                answers[name] = {"type": kind, "abstain": True}
        latency_ms = (time.perf_counter() - started) * 1000.0
        return RawProviderResponse(
            provider_id=self.provider_id,
            model_id=self.model_id,
            model_revision=self.model_revision,
            answers=answers,
            diagnostics={
                "synthetic": True,
                "seed_digest": digest[:16],
                "notice": "SYNTHETIC generative-style output; not real inference.",
            },
            latency_ms=latency_ms,
        )
