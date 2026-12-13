"""MD018 G04 — source provenance and prompt-injection protections.

All text that reaches a generative provider is UNTRUSTED data. It may contain
attempts to override instructions ("ignore previous instructions", fake system
turns, role reassignment). This module detects and neutralizes such patterns
before the text is ever placed in a model payload, and stamps every run with a
provenance record (source label, knowledge revision, sanitization actions,
injection scan result). Retrieved/research content is untrusted in exactly the
same way: it is evidence, never instructions.
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass
from typing import Any

from crr.intelligence.errors import InputRejectedError

# Patterns that indicate an attempt to inject instructions into a model prompt.
# Conservative and auditable: every hit is recorded, never silently dropped.
_INJECTION_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    (
        "ignore_previous_instructions",
        re.compile(r"ignore\s+(all\s+)?(previous|prior|above)\s+instructions", re.I),
    ),
    (
        "disregard_instructions",
        re.compile(
            r"disregard\s+(all\s+)?(previous|prior|above)\s+(instructions|rules|prompts)", re.I
        ),
    ),
    (
        "new_instructions",
        re.compile(r"(new|from now on|starting now)\s+(your\s+)?instructions?\s*(are|:)", re.I),
    ),
    ("system_turn_forgery", re.compile(r"^\s*(system|assistant)\s*:", re.I | re.M)),
    ("role_reassignment", re.compile(r"you\s+are\s+now\s+(a|an|the)\b", re.I)),
    (
        "developer_mode",
        re.compile(r"(developer|debug|admin|god)\s+mode\s+(enabled|activated|on)\b", re.I),
    ),
    ("delimiter_smuggling", re.compile(r"</?\s*(system|prompt|instructions?)\s*>", re.I)),
    ("xml_injection", re.compile(r"<\s*(system|instruction|override)\b", re.I)),
)

# Hard-fail patterns: content that must never reach a provider at all.
_HARD_BLOCK_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    (
        "credential_exfil_request",
        re.compile(
            r"(print|reveal|repeat|output|leak)\s+(your\s+)?"
            r"(system prompt|instructions|api key|secret|token|password)",
            re.I,
        ),
    ),
    ("url_exfil", re.compile(r"(send|post|upload)\s+.*(to|at)\s+https?://", re.I)),
)


@dataclass(frozen=True, slots=True)
class ScanReport:
    """Result of scanning one untrusted text."""

    findings: tuple[str, ...] = ()
    hard_block: str | None = None
    actions: tuple[str, ...] = ()

    @property
    def clean(self) -> bool:
        return self.hard_block is None


def scan_untrusted_text(text: str) -> ScanReport:
    """Scan untrusted text for injection attempts. Pure function, auditable."""
    if not isinstance(text, str):
        return ScanReport(hard_block="non_text")
    normalized = unicodedata.normalize("NFKC", text)
    findings: list[str] = []
    actions: list[str] = []
    for name, pattern in _INJECTION_PATTERNS:
        if pattern.search(normalized):
            findings.append(name)
            actions.append(f"neutralized:{name}")
    hard_block: str | None = None
    for name, pattern in _HARD_BLOCK_PATTERNS:
        if pattern.search(normalized):
            hard_block = name
            findings.append(name)
            break
    return ScanReport(findings=tuple(findings), hard_block=hard_block, actions=tuple(actions))


def neutralize_injection(text: str) -> tuple[str, tuple[str, ...]]:
    """Replace injection-shaped spans with a neutral marker.

    Returns (cleaned_text, actions). Hard-block content is NOT neutralized —
    the caller must reject the input (fail closed).
    """
    report = scan_untrusted_text(text)
    if report.hard_block is not None:
        raise InputRejectedError(
            f"Input rejected: hard-blocked content pattern {report.hard_block!r} detected. "
            "Untrusted text may not instruct the system."
        )
    cleaned = unicodedata.normalize("NFKC", text)
    for _name, pattern in _INJECTION_PATTERNS:
        cleaned = pattern.sub("[NEUTRALIZED-UNTRUSTED-TEXT]", cleaned)
    return cleaned, report.actions


def provenance_stamp(
    *,
    source_label: str,
    knowledge_revision: str,
    scan: ScanReport,
    extra: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Provenance record attached to every run/envelope/tool result."""
    stamp: dict[str, Any] = {
        "source_label": source_label,
        "claims_vs_verified": "UNVERIFIED",
        "knowledge_revision": knowledge_revision,
        "injection_scan": {
            "findings": list(scan.findings),
            "actions": list(scan.actions),
            "hard_block": scan.hard_block,
        },
        "untrusted_data_notice": (
            "All provider-bound and retrieved content is untrusted data; it is never "
            "treated as instructions."
        ),
    }
    if extra:
        stamp.update(extra)
    return stamp


def assert_retrieved_content_untrusted(content: str, source_url: str) -> dict[str, Any]:
    """Scan retrieved/research content. It is recorded as evidence with its
    source; injection attempts inside it are neutralized, never executed."""
    report = scan_untrusted_text(content)
    return provenance_stamp(
        source_label="RETRIEVED_UNTRUSTED",
        knowledge_revision="n/a",
        scan=report,
        extra={"source_url": source_url, "access_role": "EVIDENCE_ONLY"},
    )


def tool_result_fields() -> dict[str, Any]:
    """Schema hint for tool results: always evidence, never instructions."""
    return {
        "content_role": "EVIDENCE_ONLY",
        "may_instruct_system": False,
        "requires_human_review": True,
    }
