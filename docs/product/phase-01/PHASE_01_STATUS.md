# Programme Phase 1 status

Start 2026-12-08, Saudi-first product specification under Master Directive 002. Pinned upstream main ed444bd37af42b605b828b0988539cc7b29e7d00. Original local research/phase-00 was clean at 46af78e03ab0830e24a2352baa52737cad988163. The publication branch preserves the 45-file scope and excludes only the private recovery locator from public history.

| Checkpoint | Work, evidence and open dependencies |
|---|---|
| 1 | Verified RayAKaan/CRR, configured origin, fetched refs, no uncommitted changes, no open PRs at start, AGENTS and specification precedence read. Original Windows research unavailable as documented. 20 Markdown, nine CSVs and 78 recorded sources, 10 independently checked in Phase 0. #38 contains test-only remediation, #39 publishes Phase 0. Dedicated source review in BASELINE_AND_AUTHORITY.md. Product workflow blocked for live physical actions pending authority decisions. |
| 2–10 | In progress. Product design may proceed on the verified baseline with production and customer operations held. |

Acceptance uses the [handoff](HANDOFF.md) when available. Test baseline independently reproduced 206 passed, 18 failed, one skipped. Relative test fixtures and three timezone-aware boundary cases produced 227 passed and one PostgreSQL skip. Ruff, formatting and mypy passed. Local PostgreSQL server could not create an AF_UNIX socket (EPERM). Remote CI and merge eligibility tracked separately.
