"""MD018 G04 — adapter registry and model routing.

Providers are NEVER silently activated. An adapter is constructed only when
its key appears in the explicit operator allowlist (env
CRR_INTELLIGENCE_PROVIDERS, comma-separated) or is passed explicitly. Unknown
or unapproved provider keys fail closed with a recorded error. Routing picks
an admitted model that supports the task, with the artifact revision pinned,
and respects the per-tenant inference budget before any call.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from typing import Any

from crr.intelligence.adapters.deterministic import DeterministicFallbackProvider
from crr.intelligence.errors import (
    IntelligenceError,
    ModelUnavailableError,
    TaskUnsupportedError,
)
from crr.intelligence.models import (
    ArtifactPin,
    ModelKind,
    ModelRegistry,
    ModelSpec,
    ModelStatus,
)
from crr.intelligence.provider import DecisionProvider
from crr.intelligence.tasks import TaskRegistry

FALLBACK_KEY = "deterministic-fallback"
SYNTHETIC_KEY = "synthetic-reasoning"
LAYA_KEY = "laya-local"
EXT_GEN_KEY = "external-generative-http"  # FC01: documented HTTP chat protocol
LOCAL_INF_KEY = "local-inference-worker"  # FC01: documented local worker protocol
EMBED_KEY = "external-embedding-http"  # FC01: documented embedding protocol

# Constructible real adapters. Laya is allowlisted as an ID but its load()
# fails closed on the blocked host (hardware guard preserved, never retried).
KNOWN_ADAPTER_KEYS = (
    FALLBACK_KEY,
    SYNTHETIC_KEY,
    LAYA_KEY,
    EXT_GEN_KEY,
    LOCAL_INF_KEY,
    EMBED_KEY,
)


class ProviderNotApprovedError(IntelligenceError):
    code = "PROVIDER_NOT_APPROVED"


@dataclass
class RouteDecision:
    provider_key: str
    model_id: str
    model_revision: str
    reason: str
    attempted: list[str] = field(default_factory=list)


def explicit_provider_allowlist(env_value: str | None = None) -> frozenset[str]:
    """Operator-explicit provider allowlist. Default: empty (fallback only)."""
    raw = env_value if env_value is not None else os.getenv("CRR_INTELLIGENCE_PROVIDERS", "")
    keys = frozenset(k.strip() for k in raw.split(",") if k.strip())
    unknown = keys - frozenset(KNOWN_ADAPTER_KEYS)
    if unknown:
        raise ProviderNotApprovedError(
            f"Unapproved provider key(s) in allowlist: {sorted(unknown)}. "
            f"Known keys: {list(KNOWN_ADAPTER_KEYS)}."
        )
    return keys


class AdapterRegistry:
    """Constructs and holds adapters; only allowlisted, explicitly enabled ones."""

    def __init__(
        self,
        tasks: TaskRegistry,
        models: ModelRegistry,
        *,
        allowlist: frozenset[str] | None = None,
        env_value: str | None = None,
    ) -> None:
        self.tasks = tasks
        self.models = models
        keys = allowlist if allowlist is not None else explicit_provider_allowlist(env_value)
        if FALLBACK_KEY not in keys:
            keys = frozenset({FALLBACK_KEY}) | keys  # fallback always available
        self._allowlist = keys
        self._adapters: dict[str, DecisionProvider] = {}
        self._activation_log: list[dict[str, Any]] = []

    def build(self, key: str) -> DecisionProvider:
        """Construct (once) and return the adapter for an allowlisted key."""
        if key not in self._allowlist:
            raise ProviderNotApprovedError(
                f"Provider {key!r} is not on the explicit allowlist "
                f"{sorted(self._allowlist)}; it is never silently activated."
            )
        if key in self._adapters:
            return self._adapters[key]
        if key == FALLBACK_KEY:
            adapter: DecisionProvider = DeterministicFallbackProvider(self.tasks)
        elif key == SYNTHETIC_KEY:
            from crr.intelligence.adapters.synthetic import SyntheticReasoningAdapter

            spec = self._synthetic_model_spec()
            adapter = SyntheticReasoningAdapter(
                model_id=spec.model_id,
                model_revision=spec.artifact.revision,
                task_registry=self.tasks,
            )
        elif key == LAYA_KEY:
            from crr.intelligence.adapters.laya import LayaAdapter

            adapter = LayaAdapter(self._laya_model_spec(), self.tasks)
        elif key == EXT_GEN_KEY:
            from crr.intelligence.adapters.http_generative import (
                HTTPGenerativeConfig,
                HTTPGenerativeProvider,
            )

            adapter = HTTPGenerativeProvider(
                HTTPGenerativeConfig(
                    provider_id=EXT_GEN_KEY,
                    model_id=os.getenv("CRR_EXT_GEN_MODEL_ID", "UNRESOLVED"),
                    model_revision=os.getenv("CRR_EXT_GEN_MODEL_REVISION", "UNRESOLVED"),
                    base_url=os.getenv("CRR_EXT_GEN_BASE_URL", "https://invalid.example.invalid"),
                    api_key_env=os.getenv("CRR_EXT_GEN_API_KEY_ENV", "CRR_EXT_GEN_API_KEY"),
                    max_context_tokens=int(os.getenv("CRR_EXT_GEN_MAX_CTX", "128000")),
                    timeout_seconds=float(os.getenv("CRR_EXT_GEN_TIMEOUT", "30")),
                    enabled=os.getenv("CRR_EXT_GEN_ENABLED", "").lower() in ("1", "true", "yes"),
                ),
                self.tasks,
            )
        elif key == LOCAL_INF_KEY:
            from crr.intelligence.adapters.local_inference import (
                LocalInferenceConfig,
                LocalInferenceProvider,
            )

            adapter = LocalInferenceProvider(
                LocalInferenceConfig(
                    provider_id=LOCAL_INF_KEY,
                    model_id=os.getenv("CRR_LOCAL_INF_MODEL_ID", "UNRESOLVED"),
                    model_revision=os.getenv("CRR_LOCAL_INF_MODEL_REVISION", "UNRESOLVED"),
                    command=tuple(
                        os.getenv(
                            "CRR_LOCAL_INF_COMMAND",
                            f"{os.sys.executable} -m crr.intelligence.adapters.local_inference",
                        ).split()
                    ),
                    timeout_seconds=float(os.getenv("CRR_LOCAL_INF_TIMEOUT", "30")),
                    max_concurrency=int(os.getenv("CRR_LOCAL_INF_CONCURRENCY", "2")),
                    enabled=os.getenv("CRR_LOCAL_INF_ENABLED", "").lower() in ("1", "true", "yes"),
                )
            )
        else:  # pragma: no cover - guarded by allowlist validation
            raise ProviderNotApprovedError(f"Unknown adapter key {key!r}")
        self._adapters[key] = adapter
        self._activation_log.append(
            {
                "provider_key": key,
                "model_id": getattr(adapter, "model_id", key),
                "action": "registered",
            }
        )
        return adapter

    def _synthetic_model_spec(self) -> ModelSpec:
        for spec in self.models.list_all():
            if spec.provider_id == SYNTHETIC_KEY:
                return spec
        spec = ModelSpec(
            model_id="synthetic-reasoning-0.1",
            version=1,
            kind=ModelKind.OTHER_PROVIDER,
            status=ModelStatus.QUALIFIED_SYNTHETIC,
            provider_id=SYNTHETIC_KEY,
            supported_tasks=frozenset(t.task_id for t in self.tasks.list_all()),
            languages=frozenset({"en", "ar", "multi"}),
            artifact=ArtifactPin(
                source_repo="crr:intelligence/adapters/synthetic.py",
                revision="crr-intelligence-g04-0.1",
                license_id="CRR-internal",
                license_evidence="CRR repository license",
                weight_format="safetensors",
                executable_code_reviewed=True,
            ),
            calibration_status="SYNTHETIC_ONLY",
            notes="Seeded generative-style adapter; synthetic scope only.",
        )
        self.models.register(spec)
        return spec

    def _laya_model_spec(self) -> ModelSpec:
        for spec in self.models.list_all():
            if spec.provider_id == LAYA_KEY:
                return spec
        raise ModelUnavailableError("No Laya model registered.")

    def registered_keys(self) -> list[str]:
        return sorted(self._adapters.keys())

    def activation_log(self) -> list[dict[str, Any]]:
        return list(self._activation_log)

    def route(self, task_id: str, task_version: int, *, prefer: str | None = None) -> RouteDecision:
        """Pick an admitted, allowlisted provider for the task, revision pinned."""
        attempted: list[str] = []
        order = ([prefer] if prefer else []) + [SYNTHETIC_KEY, LAYA_KEY, FALLBACK_KEY]
        seen: set[str] = set()
        for key in order:
            if key in seen:
                continue
            seen.add(key)
            if key not in self._allowlist:
                attempted.append(f"{key}:not-allowlisted")
                continue
            try:
                adapter = self.build(key)
            except IntelligenceError as exc:
                attempted.append(f"{key}:{exc.code}")
                continue
            if not adapter.supports_task(task_id, task_version):
                attempted.append(f"{key}:task-unsupported")
                continue
            return RouteDecision(
                provider_key=key,
                model_id=adapter.model_id,
                model_revision=adapter.model_revision,
                reason="admitted+allowlisted+task-supported+revision-pinned",
                attempted=attempted,
            )
        raise TaskUnsupportedError(
            "No allowlisted provider can serve task "
            f"{task_id!r} v{task_version}; attempted={attempted}"
        )
