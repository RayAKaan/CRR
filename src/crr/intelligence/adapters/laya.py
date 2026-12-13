"""Laya adapter (CP04-CP07, CP12). Imported ONLY by explicit configuration.

The CRR core never imports this module, and this module imports the `laya` SDK
lazily inside ``load()`` so the application starts and operates fully without
the model runtime installed. Local synthetic inference is permitted only after
artifact/dependency/licensing/execution-safety checks (CP06 pins recorded in the
model registry); GOV-013-SF-01 forbids production activation, unapproved hosted
inference, customer data, and real operations.
"""

from __future__ import annotations

import ctypes
import ctypes.wintypes as wintypes
import os
import platform
import time
from typing import Any

from crr.intelligence.errors import (
    ModelUnavailableError,
    ProviderContractError,
    ProviderDisabledError,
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

    # MD018 G04: the standing hardware blocker is PRESERVED, not retried.
    # MD015/MD016 measured: host MemTotal 2,030,376 kB (~1.98 GB); every load
    # configuration was OOM-killed (CP09 anon-rss 1,280,828 kB); weights
    # 842,609,210 B; >= 8 GB recommended. This adapter therefore refuses to
    # attempt any load on a host below the required memory and never repeats
    # the failed configurations.
    REQUIRED_MEM_TOTAL_KB = 8 * 1024 * 1024  # 8 GB recommended (CP87 D3)

    @staticmethod
    def host_mem_total_kb() -> int | None:
        """Cross-platform total physical memory in KiB.

        Windows: GlobalMemoryStatusEx (kernel32).
        Linux: /proc/meminfo MemTotal.
        macOS: sysctl hw.memsize via os.sysconf fallback.
        Returns None only when memory cannot be determined at all.
        """
        system = platform.system()
        if system == "Windows":
            try:
                class _MEMORYSTATUSEX(ctypes.Structure):
                    _fields_ = [
                        ("dwLength", wintypes.DWORD),
                        ("dwMemoryLoad", wintypes.DWORD),
                        ("ullTotalPhys", ctypes.c_ulonglong),
                        ("ullAvailPhys", ctypes.c_ulonglong),
                        ("ullTotalPageFile", ctypes.c_ulonglong),
                        ("ullAvailPageFile", ctypes.c_ulonglong),
                        ("ullTotalVirtual", ctypes.c_ulonglong),
                        ("ullAvailVirtual", ctypes.c_ulonglong),
                        ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
                    ]

                mem = _MEMORYSTATUSEX()
                mem.dwLength = ctypes.sizeof(_MEMORYSTATUSEX)
                if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(mem)):
                    # bytes -> KiB
                    return int(mem.ullTotalPhys // 1024)
            except Exception:
                pass
        elif system == "Linux":
            try:
                with open("/proc/meminfo", encoding="ascii") as fh:
                    for line in fh:
                        if line.startswith("MemTotal:"):
                            return int(line.split()[1])
            except OSError:
                pass
        elif system == "Darwin":
            try:
                mib = [ctypes.c_int(1), ctypes.c_int(2)]  # CTL_HW, HW_MEMSIZE
                length = ctypes.c_size_t(8)
                value = ctypes.c_ulonglong(0)
                if (
                    ctypes.CDLL(None).sysctl(
                        mib, 2, ctypes.byref(value), ctypes.byref(length), None, 0
                    )
                    == 0
                ):
                    return int(value.value // 1024)
            except Exception:
                pass
        # Last resort: os.sysconf on POSIX
        try:
            pages = os.sysconf("SC_PHYS_PAGES")
            bsize = os.sysconf("SC_PAGE_SIZE")
            if pages and bsize:
                return int(pages * bsize // 1024)
        except (OSError, ValueError, AttributeError):
            pass
        return None

    def load(self) -> None:
        """Lazy load; fails closed with the recorded blocker when the host
        cannot run the pinned artifact. Never retries failed configurations."""
        if self._agent is not None:
            return
        mem_kb = self.host_mem_total_kb()
        if mem_kb is not None and mem_kb < self.REQUIRED_MEM_TOTAL_KB:
            raise ProviderDisabledError(
                f"Laya inference BLOCKED on this host (hardware blocker preserved): "
                f"MemTotal {mem_kb} kB < required {self.REQUIRED_MEM_TOTAL_KB} kB "
                f"(8 GB recommended; measured OOM at ~1.98 GB, CP09 anon-rss 1,280,828 kB). "
                "No load configuration is retried. Deterministic core and fallback "
                "remain fully operational."
            )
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
            # Laya SDK takes revision as a separate keyword argument, not as @suffix.
            self._agent = laya.load(
                artifact.source_repo, revision=artifact.revision
            )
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
