"""Laya adapter (CP04-CP07, CP12). Imported ONLY by explicit configuration.

The CRR core never imports this module, and this module imports the `laya` SDK
lazily inside ``load()`` so the application starts and operates fully without
the model runtime installed. Local synthetic inference is permitted only after
artifact/dependency/licensing/execution-safety checks (CP06 pins recorded in the
model registry); GOV-013-SF-01 forbids production activation, unapproved hosted
inference, customer data, and real operations.
"""

from __future__ import annotations

import time
from typing import Any

from crr.intelligence.errors import (
    ModelUnavailableError,
    ProviderContractError,
    TaskUnsupportedError,
)
from crr.intelligence.models import ModelSpec
from crr.intelligence.provider import AdvisoryRequest, RawProviderResponse
from crr.intelligence.tasks import TaskRegistry


class LayaAdapter:
    """Adapter for original Laya checkpoints (Classic English dev candidate).

    Maps the sanitized CRR model input onto Laya's native state/questions
    interface (``system_one`` with typed questions). Answer semantics are
    preserved downstream in outputs.py: noul stays a probability, score stays an
    ordinal level. This adapter does not assume the current upstream ``main``
    matches the archived benchmarked checkpoint; the model registry pins the
    exact revision used.
    """

    provider_id = "laya-local"

    def __init__(self, model: ModelSpec, task_registry: TaskRegistry) -> None:
        if model.artifact is None:
            raise ModelUnavailableError("Laya adapter requires an artifact pin.")
        self._model = model
        self._registry = task_registry
        self._agent: Any = None

    @property
    def model_id(self) -> str:
        return self._model.model_id

    @property
    def model_revision(self) -> str:
        return self._model.artifact.revision if self._model.artifact else "unpinned"

    def supports_task(self, task_id: str, task_version: int) -> bool:
        try:
            self._registry.get(task_id, task_version)
        except TaskUnsupportedError:
            return False
        return self._model.supports(task_id)

    def load(self) -> None:
        """Lazy load; raises ModelUnavailableError when the runtime is absent."""
        if self._agent is not None:
            return
        try:
            import laya  # type: ignore[import-not-found]  # lazy: core never imports this
        except Exception as exc:  # pragma: no cover - depends on environment
            raise ModelUnavailableError(
                "The laya runtime is not installed in this environment; the deterministic "
                "core and fallback provider remain fully operational."
            ) from exc
        artifact = self._model.artifact
        try:
            # Pin the exact revision; never float on upstream main.
            self._agent = laya.load(f"{artifact.source_repo}@{artifact.revision}")
        except Exception as exc:
            raise ModelUnavailableError(f"Failed to load pinned Laya artifact: {exc}") from exc

    def unload(self) -> None:
        self._agent = None

    @property
    def is_loaded(self) -> bool:
        return self._agent is not None

    def advise(self, request: AdvisoryRequest) -> RawProviderResponse:
        if not self.supports_task(request.task_id, request.task_version):
            raise TaskUnsupportedError(
                f"Laya model {self.model_id!r} explicitly does not support task "
                f"{request.task_id!r} v{request.task_version}."
            )
        if self._agent is None:
            raise ModelUnavailableError("Laya adapter is not loaded.")
        payload = request.model_payload()
        started = time.perf_counter()
        try:
            result = self._agent.system_one({"text": payload["state"]}, payload["questions"])
        except Exception as exc:
            raise ProviderContractError(f"Laya inference failed: {exc}") from exc
        latency_ms = (time.perf_counter() - started) * 1000.0
        answers = result.get("answers", {}) if isinstance(result, dict) else {}
        if not isinstance(answers, dict):
            raise ProviderContractError("Laya returned a non-object answers field.")
        return RawProviderResponse(
            provider_id=self.provider_id,
            model_id=self.model_id,
            model_revision=self.model_revision,
            answers=answers,
            diagnostics={"backend": self._model.artifact.backend if self._model.artifact else ""},
            latency_ms=latency_ms,
        )
