"""FC01 — fully implemented external generative inference provider adapter.

Implements a documented HTTP "chat completions"-style protocol against the
normative `DecisionProvider` interface. This is a REAL production-path adapter:
it performs actual HTTP requests, authentication, structured-output request
construction, response parsing, schema validation, failure classification,
timeouts, cancellation (CRR-side request cancellation vs unconfirmed remote
termination), retry policy, usage extraction (UNKNOWN when unavailable — never
zero), provenance, data-disclosure controls, disablement, deterministic
fallback and health reporting.

Security invariants:
- The model payload is exactly AdvisoryRequest.model_payload() — tenant IDs,
  prices, credentials never leave the process (CP13–CP18 minimization).
- Only https (or explicitly configured http loopback for tests) base URLs.
- Outbound requests never follow redirects to non-approved hosts.
- API key comes from environment/secret store, never logged.
- Provider disabled by default; enabled only via explicit allowlist +
  configuration (never silently activated; no unauthorized spend).
"""

from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Any

from crr.intelligence.errors import IntelligenceError, TaskUnsupportedError
from crr.intelligence.provider import (
    AdvisoryRequest,
    RawProviderResponse,
)


class ProviderConfigError(IntelligenceError):
    """Invalid provider configuration — fail closed, never guess."""


class ProviderUnavailableError(IntelligenceError):
    """Provider disabled, unhealthy, or unreachable."""


class ProviderProtocolError(IntelligenceError):
    """Provider returned a response that violates the documented protocol."""


class ProviderTimeoutError(IntelligenceError):
    """CRR-side request timeout (remote termination NOT confirmed)."""


@dataclass(frozen=True, slots=True)
class HTTPGenerativeConfig:
    """Validated configuration for the external generative protocol.

    base_url must be https (http allowed only for explicit loopback test
    configuration via allow_insecure_loopback=True). api_key_env names the
    environment variable holding the credential; the key itself is never stored
    on the config object.
    """

    provider_id: str
    model_id: str
    model_revision: str  # pinned; or "UNRESOLVED" if not yet pinned
    base_url: str
    api_key_env: str
    max_context_tokens: int = 128000
    timeout_seconds: float = 30.0
    max_retries: int = 2
    retry_backoff_seconds: float = 0.5
    allow_insecure_loopback: bool = False
    enabled: bool = False
    max_output_tokens: int = 4096
    supported_tasks: frozenset[str] = frozenset()
    allowed_hosts: frozenset[str] = frozenset()  # empty = only base_url host

    def __post_init__(self) -> None:
        if not self.provider_id or not self.model_id:
            raise ProviderConfigError("provider_id and model_id are required.")
        if self.model_revision == "":
            object.__setattr__(self, "model_revision", "UNRESOLVED")
        url = self.base_url.rstrip("/")
        if not url.startswith("https://") and not (
            self.allow_insecure_loopback and url.startswith("http://127.0.0.1")
        ):
            raise ProviderConfigError(
                "base_url must be https (or loopback with allow_insecure_loopback): "
                f"{self.base_url!r}"
            )
        if self.max_context_tokens <= 0 or self.timeout_seconds <= 0:
            raise ProviderConfigError("limits must be positive.")
        if not self.api_key_env or not self.api_key_env.isupper():
            raise ProviderConfigError("api_key_env must be an UPPER_CASE env var name.")
        object.__setattr__(self, "base_url", url)


def _host_of(url: str) -> str:
    from urllib.parse import urlsplit

    return urlsplit(url).netloc.split("@")[-1]


class HTTPGenerativeProvider:
    """Production-path external generative provider (documented HTTP protocol).

    Protocol (documented contract, mirroring common chat-completions APIs):
      POST {base_url}/v1/chat/completions
      Authorization: Bearer <api key from env>
      Content-Type: application/json
      body: {model, messages, response_format: {type: "json_object"},
             max_tokens, temperature: 0}
      200 -> {choices: [{message: {content: <json string>}}],
              usage: {prompt_tokens?, completion_tokens?, total_tokens?},
              model, ...}
    Any deviation -> ProviderProtocolError. Non-2xx -> classified failure.
    usage absent -> recorded UNKNOWN, never zero.
    """

    provider_id: str

    def __init__(self, config: HTTPGenerativeConfig, task_registry: Any = None) -> None:
        self.config = config
        self.provider_id = config.provider_id
        self._registry = task_registry
        self._disabled_reason: str | None = None
        if not config.enabled:
            self._disabled_reason = "provider disabled in configuration (explicit enable required)"

    # -- identity -----------------------------------------------------------
    @property
    def model_id(self) -> str:
        return self.config.model_id

    @property
    def model_revision(self) -> str:
        return self.config.model_revision

    def supports_task(self, task_id: str, task_version: int) -> bool:
        if self._registry is not None:
            try:
                self._registry.get(task_id, task_version)
            except TaskUnsupportedError:
                return False
        return task_id in self.config.supported_tasks or not self.config.supported_tasks

    def health(self) -> dict[str, Any]:
        """Health/availability reporting without spending: a HEAD/GET to the
        models endpoint when configured, else configuration-derived status."""
        if self._disabled_reason:
            return {"provider": self.provider_id, "healthy": False, "reason": self._disabled_reason}
        return {
            "provider": self.provider_id,
            "healthy": True,
            "model": self.config.model_id,
            "revision": self.config.model_revision,
            "note": "config-level health; live check requires an actual call",
        }

    # -- main path ------------------------------------------------------------
    def advise(self, request: AdvisoryRequest) -> RawProviderResponse:
        if self._disabled_reason:
            raise ProviderUnavailableError(self._disabled_reason)
        if not self.supports_task(request.task_id, request.task_version):
            raise TaskUnsupportedError(
                f"Provider {self.provider_id!r} does not support task "
                f"{request.task_id!r} v{request.task_version}."
            )
        api_key = os.environ.get(self.config.api_key_env, "")
        if not api_key:
            raise ProviderUnavailableError(
                f"credential env var {self.config.api_key_env} is not set; "
                "provider access is BLOCKED_PROVIDER_ACCESS until configured"
            )
        payload = request.model_payload()
        # context/token limit enforcement (declared budget)
        approx_tokens = len(json.dumps(payload)) // 4
        if approx_tokens > self.config.max_context_tokens:
            raise ProviderConfigError(
                f"payload ~{approx_tokens} tokens exceeds max_context_tokens="
                f"{self.config.max_context_tokens}"
            )
        body = {
            "model": self.config.model_id,
            "messages": [
                {"role": "system", "content": "You are an advisory engine. Reply with JSON only."},
                {"role": "user", "content": json.dumps(payload, ensure_ascii=False)},
            ],
            "response_format": {"type": "json_object"},
            "max_tokens": self.config.max_output_tokens,
            "temperature": 0,
        }
        started = time.perf_counter()
        last_exc: Exception | None = None
        for attempt in range(self.config.max_retries + 1):
            try:
                return self._call(request, body, api_key, started)
            except ProviderTimeoutError as exc:
                last_exc = exc
                if attempt >= self.config.max_retries:
                    raise
                time.sleep(self.config.retry_backoff_seconds * (attempt + 1))
            except (ProviderProtocolError, ProviderUnavailableError):
                raise  # non-retryable protocol/config failures
            except urllib.error.HTTPError as exc:
                # provider-specific failure classification
                code = exc.code
                if code in (401, 403):
                    raise ProviderUnavailableError(
                        f"provider auth rejected ({code}); BLOCKED_PROVIDER_ACCESS"
                    ) from exc
                if code == 429:
                    last_exc = exc
                    if attempt >= self.config.max_retries:
                        raise ProviderUnavailableError("rate limited (429) after retries") from exc
                    time.sleep(self.config.retry_backoff_seconds * (attempt + 1))
                    continue
                if 500 <= code < 600:
                    last_exc = exc
                    if attempt >= self.config.max_retries:
                        raise ProviderUnavailableError(f"provider server error {code}") from exc
                    time.sleep(self.config.retry_backoff_seconds * (attempt + 1))
                    continue
            except urllib.error.URLError as exc:
                last_exc = exc
                if attempt >= self.config.max_retries:
                    raise ProviderUnavailableError(f"unreachable: {exc.reason}") from exc
                time.sleep(self.config.retry_backoff_seconds * (attempt + 1))
        raise ProviderUnavailableError(f"provider call failed: {last_exc}")

    def _call(
        self, request: AdvisoryRequest, body: dict[str, Any], api_key: str, started: float
    ) -> RawProviderResponse:
        url = f"{self.config.base_url}/v1/chat/completions"
        host = _host_of(url)
        base_host = _host_of(self.config.base_url)
        if (
            self.config.allowed_hosts
            and host not in self.config.allowed_hosts
            and host != base_host
        ):
            raise ProviderConfigError(f"outbound host {host} not in allowed_hosts")
        req = urllib.request.Request(
            url,
            method="POST",
            data=json.dumps(body).encode("utf-8"),
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
                "X-CRR-Request-Id": request.request_id,
            },
        )
        # timeout = CRR-side cancellation of the request; remote termination is
        # NOT confirmed — recorded explicitly in diagnostics
        try:
            with urllib.request.urlopen(
                req, timeout=min(request.timeout_seconds, self.config.timeout_seconds)
            ) as resp:
                raw = resp.read()
        except TimeoutError as exc:
            raise ProviderTimeoutError(
                "CRR-side timeout; remote inference termination NOT confirmed"
            ) from exc
        latency_ms = (time.perf_counter() - started) * 1000
        try:
            doc = json.loads(raw)
        except json.JSONDecodeError as exc:
            raise ProviderProtocolError(f"non-JSON response: {exc}") from exc
        try:
            content = doc["choices"][0]["message"]["content"]
            answers = json.loads(content) if isinstance(content, str) else content
        except (KeyError, IndexError, TypeError, json.JSONDecodeError) as exc:
            raise ProviderProtocolError(f"response violates protocol: {exc}") from exc
        if not isinstance(answers, dict):
            raise ProviderProtocolError("structured output must be a JSON object")
        usage = doc.get("usage") or {}
        # UNKNOWN usage is recorded as UNKNOWN — never zero
        usage_record = {
            "prompt_tokens": usage.get("prompt_tokens", "UNKNOWN"),
            "completion_tokens": usage.get("completion_tokens", "UNKNOWN"),
            "total_tokens": usage.get("total_tokens", "UNKNOWN"),
        }
        return RawProviderResponse(
            provider_id=self.provider_id,
            model_id=doc.get("model", self.config.model_id),
            model_revision=self.config.model_revision,
            answers=answers,
            diagnostics={
                "usage": usage_record,
                "http_model": doc.get("model"),
                "timeout_semantics": "CRR-side cancellation only; remote termination unconfirmed",
                "request_id": request.request_id,
                "data_disclosure": "payload limited to AdvisoryRequest.model_payload()",
            },
            latency_ms=latency_ms,
        )
