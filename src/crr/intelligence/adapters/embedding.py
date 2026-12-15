"""FC01 — replaceable embedding-provider integration (semantic retrieval).

Implements a documented embedding protocol over the same HTTP generative-style
transport (POST {base_url}/v1/embeddings), with the same lifecycle controls as
the generative adapter: config validation, auth from env, token/size limits,
retry policy, usage extraction (UNKNOWN when unavailable), provenance,
disablement and health. Provider selection is configuration-driven and subject
to the existing allowlist controls — never silently activated.
"""

from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.request
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any

from crr.intelligence.adapters.http_generative import (
    ProviderConfigError,
    ProviderProtocolError,
)
from crr.intelligence.errors import IntelligenceError


class EmbeddingProviderError(IntelligenceError):
    """Embedding provider failure."""


@dataclass(frozen=True, slots=True)
class EmbeddingConfig:
    provider_id: str
    model_id: str
    model_revision: str
    base_url: str
    api_key_env: str
    dimensions: int = 1536
    max_inputs_per_request: int = 64
    timeout_seconds: float = 30.0
    max_retries: int = 2
    allow_insecure_loopback: bool = False
    enabled: bool = False

    def __post_init__(self) -> None:
        if not self.provider_id or not self.model_id:
            raise ProviderConfigError("provider_id and model_id are required.")
        url = self.base_url.rstrip("/")
        if not url.startswith("https://") and not (
            self.allow_insecure_loopback and url.startswith("http://127.0.0.1")
        ):
            raise ProviderConfigError(f"base_url must be https: {self.base_url!r}")
        if self.dimensions <= 0 or self.max_inputs_per_request <= 0:
            raise ProviderConfigError("limits must be positive.")
        if self.model_revision == "":
            object.__setattr__(self, "model_revision", "UNRESOLVED")
        object.__setattr__(self, "base_url", url)


class EmbeddingProvider:
    """Documented embedding protocol: POST /v1/embeddings
    {model, input: [str, ...]} -> {data: [{embedding: [float, ...]}], usage?}
    """

    def __init__(self, config: EmbeddingConfig) -> None:
        self.config = config
        self.provider_id = config.provider_id

    @property
    def model_id(self) -> str:
        return self.config.model_id

    @property
    def model_revision(self) -> str:
        return self.config.model_revision

    def health(self) -> dict[str, Any]:
        return {
            "provider": self.provider_id,
            "healthy": self.config.enabled,
            "model": self.config.model_id,
            "revision": self.config.model_revision,
            "dimensions": self.config.dimensions,
            **({} if self.config.enabled else {"reason": "disabled (explicit enable required)"}),
        }

    def embed(self, texts: Sequence[str]) -> dict[str, Any]:
        """Embed texts; returns vectors + usage + provenance. UNKNOWN usage
        is never zero. Empty input is rejected (no silent empty result)."""
        if not self.config.enabled:
            raise EmbeddingProviderError("embedding provider disabled (explicit enable required)")
        if not texts:
            raise EmbeddingProviderError("embed requires at least one input text.")
        if len(texts) > self.config.max_inputs_per_request:
            raise EmbeddingProviderError(
                f"{len(texts)} inputs exceed max_inputs_per_request="
                f"{self.config.max_inputs_per_request}"
            )
        api_key = os.environ.get(self.config.api_key_env, "")
        if not api_key:
            raise EmbeddingProviderError(
                f"credential env var {self.config.api_key_env} not set; "
                "BLOCKED_PROVIDER_ACCESS until configured"
            )
        started = time.perf_counter()
        body = {"model": self.config.model_id, "input": list(texts)}
        url = f"{self.config.base_url}/v1/embeddings"
        req = urllib.request.Request(
            url,
            method="POST",
            data=json.dumps(body).encode("utf-8"),
            headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
        )
        last_exc: Exception | None = None
        for attempt in range(self.config.max_retries + 1):
            try:
                with urllib.request.urlopen(req, timeout=self.config.timeout_seconds) as resp:
                    doc = json.loads(resp.read())
                break
            except urllib.error.HTTPError as exc:
                if exc.code in (401, 403):
                    raise EmbeddingProviderError(f"auth rejected ({exc.code})") from exc
                last_exc = exc
                if attempt >= self.config.max_retries or exc.code < 500:
                    raise EmbeddingProviderError(f"HTTP {exc.code}") from exc
                time.sleep(0.5 * (attempt + 1))
            except urllib.error.URLError as exc:
                last_exc = exc
                if attempt >= self.config.max_retries:
                    raise EmbeddingProviderError(f"unreachable: {exc.reason}") from exc
                time.sleep(0.5 * (attempt + 1))
        else:
            raise EmbeddingProviderError(f"failed: {last_exc}")
        try:
            data = doc["data"]
            vectors = [d["embedding"] for d in data]
        except (KeyError, TypeError) as exc:
            raise ProviderProtocolError(f"embedding response violates protocol: {exc}") from exc
        if len(vectors) != len(texts):
            raise ProviderProtocolError("vector count != input count")
        for v in vectors:
            if len(v) != self.config.dimensions:
                raise ProviderProtocolError(
                    f"embedding dimension {len(v)} != configured {self.config.dimensions}"
                )
        usage = doc.get("usage") or {}
        return {
            "provider": self.provider_id,
            "model": self.config.model_id,
            "model_revision": self.config.model_revision,
            "vectors": vectors,
            "usage": {
                "total_tokens": usage.get("total_tokens", "UNKNOWN"),
            },
            "latency_ms": (time.perf_counter() - started) * 1000,
            "provenance": "external embedding provider; inputs are untrusted text",
        }
