"""Jev — CRR's provider-independent intelligence subsystem (MD013).

Design boundary (normative, preserved from amendment 0.1.1 §8 and routing spec
§§19-23): intelligence is task-driven and advisory-only. Deterministic systems
retain authority over canonical state, feasibility, quantities, economics,
optimization, commitments, reservations, execution authorization, verification
and financial authorization. Unknown mandatory information still blocks. This
package never imports Laya/PyTorch/Transformers/Vega/hosted SDKs; concrete SDKs
live only in lazily-loaded adapters.
"""

from crr.intelligence.errors import (
    CircuitOpenError,
    InputRejectedError,
    IntelligenceError,
    LimitExceededError,
    ModelUnavailableError,
    OutputRejectedError,
    ProviderContractError,
    ProviderDisabledError,
    TaskNotQualifiedError,
    TaskUnsupportedError,
)
from crr.intelligence.models import ModelRegistry, ModelSpec, ModelStatus
from crr.intelligence.provider import (
    AdvisoryAnswer,
    AdvisoryEnvelope,
    AdvisoryRequest,
    AdvisoryStatus,
    AnswerKind,
    DecisionProvider,
    ModelInput,
    RawProviderResponse,
)
from crr.intelligence.runtime import IntelligenceRuntime, RuntimeLimits
from crr.intelligence.service import IntelligenceService, default_service
from crr.intelligence.tasks import TaskLifecycle, TaskRegistry, TaskSpec

__all__ = [
    "AdvisoryAnswer",
    "AdvisoryEnvelope",
    "AdvisoryRequest",
    "AdvisoryStatus",
    "AnswerKind",
    "CircuitOpenError",
    "DecisionProvider",
    "InputRejectedError",
    "IntelligenceError",
    "IntelligenceRuntime",
    "IntelligenceService",
    "LimitExceededError",
    "ModelInput",
    "ModelRegistry",
    "ModelSpec",
    "ModelStatus",
    "ModelUnavailableError",
    "OutputRejectedError",
    "ProviderContractError",
    "ProviderDisabledError",
    "RawProviderResponse",
    "RuntimeLimits",
    "TaskLifecycle",
    "TaskNotQualifiedError",
    "TaskRegistry",
    "TaskSpec",
    "TaskUnsupportedError",
    "default_service",
]
