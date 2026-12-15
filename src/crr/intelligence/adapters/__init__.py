"""Provider adapters.

Adapters are the ONLY place that knows a concrete model SDK. The core
intelligence package never imports Laya/PyTorch/Transformers/Vega/hosted SDKs;
the Laya adapter imports its SDK lazily inside ``load()`` and the app runs fully
without it.
"""

from crr.intelligence.adapters.deterministic import DeterministicFallbackProvider

__all__ = ["DeterministicFallbackProvider"]
