"""Error taxonomy for the Jev intelligence subsystem.

Every failure here is fail-closed: an intelligence failure never widens
authority, never blocks the deterministic core, and never converts into an
authorization. Codes are stable strings for monitoring and audit.
"""

from __future__ import annotations

from crr.domain.errors import DomainError


class IntelligenceError(DomainError):
    """Base class for all intelligence-subsystem failures."""

    code = "INTELLIGENCE_ERROR"


class TaskUnsupportedError(IntelligenceError):
    """The provider or registry explicitly rejects the requested task."""

    code = "TASK_UNSUPPORTED"


class TaskNotQualifiedError(IntelligenceError):
    """The task exists but is not qualified for the requested use."""

    code = "TASK_NOT_QUALIFIED"


class ModelUnavailableError(IntelligenceError):
    """The model runtime/artifact is absent, disabled, or failed to load."""

    code = "MODEL_UNAVAILABLE"


class ProviderDisabledError(IntelligenceError):
    """The kill switch or configuration disables this provider."""

    code = "PROVIDER_DISABLED"


class InputRejectedError(IntelligenceError):
    """The request input failed validation/sanitization before inference."""

    code = "INPUT_REJECTED"


class OutputRejectedError(IntelligenceError):
    """Provider output failed strict validation; treated as untrusted garbage."""

    code = "OUTPUT_REJECTED"


class LimitExceededError(IntelligenceError):
    """A configured runtime limit (bytes/tokens/questions/batch/queue) was hit."""

    code = "LIMIT_EXCEEDED"


class CircuitOpenError(IntelligenceError):
    """Circuit breaker is open after repeated provider failures."""

    code = "CIRCUIT_OPEN"


class ProviderContractError(IntelligenceError):
    """A provider violated the DecisionProvider contract."""

    code = "PROVIDER_CONTRACT_VIOLATION"
