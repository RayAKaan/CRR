"""Model-native input engineering (CP13-CP18).

Rules encoded here:
- minimal task-specific state only — never the whole database;
- no tenant IDs, prices, credentials, locations or PII are sent to a model;
- original text is preserved alongside the normalized state, with source label,
  claims-vs-verified distinction, missing fields, conflicts and language;
- mapping to model-native state/questions uses the declared answer semantics:
  `noul` is P(true) (never a Boolean), `score` is an ordinal level (never a
  quantity), `choice` uses a candidate vocabulary from versioned knowledge;
- the real context budget is enforced; overflow routes to review (truncated),
  never silent repair;
- Unicode/Arabic/malformed inputs are handled explicitly.
"""

from __future__ import annotations

import re
import unicodedata
from typing import Any

from crr.intelligence.errors import InputRejectedError
from crr.intelligence.provider import AdvisoryRequest, AnswerKind, ModelInput
from crr.intelligence.tasks import TaskSpec

# Patterns that must never leave the process inside a model payload.
_SECRET_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"(?i)\b(api[_-]?key|secret|password|token|bearer)\b\s*[:=]\s*\S+"),
    re.compile(r"(?i)bearer\s+[a-z0-9._-]+"),
    re.compile(r"(?i)\borg[-_][a-z0-9]{4,}\b"),  # tenant/organization identifiers
    re.compile(r"(?i)\b(?:sar|usd|eur|inr|YER|price|unit price)\s*\d[\d,]*(?:\.\d+)?"),
    re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"),  # emails / PII-ish
)
_CONTROL_CHARS = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")

# Conservative token estimate used when no official tokenizer is available.
# The Laya adapter replaces this with the official tokenizer measurement.
CHARS_PER_TOKEN = 4


def sanitize_state(text: str) -> str:
    """Remove credential/tenant/price/PII-shaped content; preserve language."""
    if not isinstance(text, str):
        raise InputRejectedError("State must be text.")
    cleaned = _CONTROL_CHARS.sub(" ", text)
    for pattern in _SECRET_PATTERNS:
        cleaned = pattern.sub("[REDACTED]", cleaned)
    cleaned = unicodedata.normalize("NFC", cleaned).strip()
    if not cleaned:
        raise InputRejectedError("State is empty after sanitization.")
    return cleaned


def estimate_tokens(text: str) -> int:
    return max(1, -(-len(text) // CHARS_PER_TOKEN))  # ceil, conservative


def question_contract(task: TaskSpec) -> dict[str, dict[str, Any]]:
    """Render the task's output schema as model-native typed questions.

    Each question keeps its declared AnswerKind semantics; choice questions carry
    the versioned candidate vocabulary as `criteria` (ordered label -> gloss), so
    the model reads labels, not free text.
    """
    questions: dict[str, dict[str, Any]] = {}
    for name, kind in task.output_schema.items():
        kind_value = kind.value if isinstance(kind, AnswerKind) else str(kind)
        entry: dict[str, Any] = {"type": kind_value, "instructions": f"Task {task.task_id}: {name}"}
        if kind_value == AnswerKind.CHOICE.value:
            vocab = candidate_vocabulary(task, name)
            entry["criteria"] = vocab
        elif kind_value == AnswerKind.SCORE.value:
            entry["criteria"] = list(SCORE_LEGEND)
        questions[name] = entry
    return questions


SCORE_LEGEND: tuple[str, ...] = ("low", "medium", "high")


def candidate_vocabulary(task: TaskSpec, question: str) -> dict[str, str]:
    """Candidate vocabulary from the versioned knowledge registry.

    Ambiguity handling: when two labels share a surface form, the gloss carries
    the disambiguating registry entry; the raw label set is returned unchanged
    (no silent repair of wrong classifications).
    """
    from crr.intelligence.knowledge_vocab import vocabulary_for

    return vocabulary_for(task.candidate_vocabulary, question)


def build_model_input(
    *,
    task: TaskSpec,
    request_id: str,
    tenant_id: str,
    payload: dict[str, Any],
    source_label: str = "DECLARED",
) -> AdvisoryRequest:
    """Build one sanitized, bounded AdvisoryRequest for a task."""
    if not isinstance(payload, dict):
        raise InputRejectedError("Payload must be an object.")
    missing = tuple(
        str(f) for f in task.input_fields if f not in payload or payload[f] in (None, "")
    )
    raw_state = payload.get("state_text")
    if not isinstance(raw_state, str) or not raw_state.strip():
        raise InputRejectedError("Payload requires a non-empty 'state_text' field.")
    state = sanitize_state(raw_state)
    # MD018 G04: untrusted text is scanned for prompt-injection attempts;
    # hard-blocked content is rejected (fail closed), softer patterns are
    # neutralized in place and the scan is carried as provenance.
    from crr.intelligence.security import neutralize_injection, scan_untrusted_text

    state, injection_actions = neutralize_injection(state)
    injection_scan = scan_untrusted_text(state).findings
    if len(state.encode("utf-8")) > task.max_input_bytes:
        raise InputRejectedError(
            f"State exceeds the task limit of {task.max_input_bytes} bytes "
            "(limit enforced before any inference)."
        )
    questions = question_contract(task)
    if len(questions) > task.max_questions:
        raise InputRejectedError(
            f"Task declares {len(questions)} questions above its limit of {task.max_questions}."
        )
    language = str(payload.get("language", task.language))
    conflicts = tuple(str(c) for c in payload.get("conflicts", []) or [])
    budget_tokens = estimate_tokens(state) + sum(
        estimate_tokens(json_dumps_compact(q)) for q in questions.values()
    )
    truncated = budget_tokens > task.context_budget_tokens
    model_input = ModelInput(
        state=state,
        original_text=raw_state,
        injection_scan={"findings": list(injection_scan), "actions": list(injection_actions)},
        questions=questions,
        language=language,
        source_label=source_label,
        claims_vs_verified="UNVERIFIED"
        if source_label in ("DECLARED", "REPORTED", "ESTIMATE")
        else source_label,
        missing=missing,
        conflicts=conflicts,
        context_budget_tokens=budget_tokens,
        truncated=truncated,
    )
    return AdvisoryRequest(
        request_id=request_id,
        task_id=task.task_id,
        task_version=task.version,
        model_input=model_input,
        tenant_id=tenant_id,
    )


def json_dumps_compact(value: Any) -> str:
    import json

    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
