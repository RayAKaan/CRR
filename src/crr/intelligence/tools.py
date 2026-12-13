"""MD018 G04 — authorized research and retrieval tools.

Only tools on the explicit allowlist can be invoked, and only with the
`intelligence:research` scope. Every invocation is durably recorded with full
provenance (tool, query digest, source URLs, access date, injection scan).
Retrieved content is ALWAYS untrusted evidence: it is scanned for prompt
injection, labeled EVIDENCE_ONLY, and is never treated as instructions — the
system does not act on anything a retrieved page says.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.orm import Session

from crr.intelligence.errors import IntelligenceError
from crr.intelligence.security import (
    assert_retrieved_content_untrusted,
    scan_untrusted_text,
)
from crr.intelligence_model import IntelligenceToolCall

ALLOWED_TOOLS: tuple[str, ...] = ("web_search", "page_fetch")


class ToolNotAuthorizedError(IntelligenceError):
    code = "TOOL_NOT_AUTHORIZED"


@dataclass(frozen=True, slots=True)
class ToolResult:
    tool_name: str
    query_digest: str
    sources: tuple[str, ...]
    access_date: str
    summary: str
    provenance: dict[str, Any]
    record_id: str


class ResearchToolRegistry:
    """Allowlist-gated research/retrieval tools with provenance recording."""

    def __init__(self, session_factory, *, fetch_impl=None, search_impl=None) -> None:
        self._session_factory = session_factory
        # fetch_impl/search_impl are injected callables (e.g. wrapping the
        # platform web tools). They are ONLY called for allowlisted tools and
        # their output is always scanned as untrusted.
        self._fetch_impl = fetch_impl
        self._search_impl = search_impl

    def authorize(self, tool_name: str, scope: str) -> None:
        if tool_name not in ALLOWED_TOOLS:
            raise ToolNotAuthorizedError(
                f"Tool {tool_name!r} is not on the research allowlist."
            )
        if scope != "intelligence:research":
            raise ToolNotAuthorizedError(
                "Research tools require the intelligence:research scope."
            )

    def call_tool(
        self,
        db: Session,
        *,
        org: str,
        actor_id: str,
        tool_name: str,
        query: str,
        scope: str,
        now: datetime | None = None,
    ) -> ToolResult:
        """Invoke one allowlisted tool and durably record provenance."""
        self.authorize(tool_name, scope)
        now = now or datetime.now(UTC)
        access_date = now.date().isoformat()
        q_digest = __import__("hashlib").sha256(query.encode("utf-8")).hexdigest()

        sources: list[str] = []
        raw_content = ""
        if tool_name == "web_search" and self._search_impl is not None:
            results = self._search_impl(query) or []
            raw_content = " ".join(str(r.get("url", "")) + " " + str(r.get("title", 
                "")) for r in results)
            sources = [str(r.get("url", "")) for r in results if r.get("url")]
        elif tool_name == "page_fetch" and self._fetch_impl is not None:
            page = self._fetch_impl(query) or {}
            raw_content = str(page.get("content", ""))[:20000]
            if page.get("url"):
                sources.append(str(page["url"]))
            if page.get("image"):
                sources.append(str(page["image"]))
        else:
            raise ToolNotAuthorizedError(
                f"Tool {tool_name!r} has no authorized implementation in this deployment."
            )

        # Retrieved content is UNTRUSTED: scan + label; never instructions.
        scan = scan_untrusted_text(raw_content)
        provenance = assert_retrieved_content_untrusted(raw_content, "; ".join(sources[:5]))
        summary = (
            f"{tool_name} over query digest {q_digest[:12]}; {len(sources)} source(s); "
            f"content role EVIDENCE_ONLY; injection findings: {list(scan.findings) or 'none'}"
        )
        row = IntelligenceToolCall(
            id=f"tool_{uuid4().hex[:20]}",
            organization_id=org,
            tool_name=tool_name,
            authorized_scope=scope,
            query_digest=q_digest,
            sources=sources[:50],
            access_date=access_date,
            content_role="EVIDENCE_ONLY",
            injection_scan={"findings": list(scan.findings), "hard_block": scan.hard_block},
            result_summary=summary,
            actor_id=actor_id,
            created_at=now,
        )
        db.add(row)
        db.flush()
        return ToolResult(
            tool_name=tool_name,
            query_digest=q_digest,
            sources=tuple(sources[:50]),
            access_date=access_date,
            summary=summary,
            provenance=provenance,
            record_id=row.id,
        )

    def list_calls(self, db: Session, *, org: str, limit: int = 50) -> list[IntelligenceToolCall]:
        return list(
            db.scalars(
                select(IntelligenceToolCall)
                .where(IntelligenceToolCall.organization_id == org)
                .order_by(IntelligenceToolCall.created_at.desc())
                .limit(min(limit, 200))
            ).all()
        )
