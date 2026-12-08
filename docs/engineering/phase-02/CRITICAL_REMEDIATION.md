# Bounded critical remediation record

**CP10 · 2026-12-08.** Apply Directive 003 only to demonstrated defects with existing normative requirements and narrowly verified changes. No protocol, schema, workflow, model admission or live authority change. [Canonical audit](CANONICAL_INTEGRITY.md) holds the underlying findings.

| Finding | Scope and disposition | Evidence |
| --- | --- | --- |
| CI-01, terminating decimal conversion rounded | [#44](https://github.com/RayAKaan/CRR/pull/44) merged at `9c4ebb1187ebbc6be5efc72a95aaa565026f06e4`. Use exact decimal coefficient and exponent. Non-terminating conversions still require explicit policy. | Two controlled red-to-green tests. Linux 229 passed, one skipped, one warning. Ruff, format, scoped mypy and PostgreSQL 16 upgrade/downgrade/rebuild/model checks passed, one PostgreSQL case passed with one warning. |
| CI-02, context-rounded active total and capacity/coverage | Dedicated [#45](https://github.com/RayAKaan/CRR/pull/45), head `c5be05543bd1d32e6ce89835dc6bf0907e2c10aa`. Sum Decimal inputs via exact finite arithmetic within existing allowed allocations. Candidate for merge following exact-head ordinary and PostgreSQL CI. | Five new tests failed against the unmodified domain. The post-fix targeted suites reported 44 passed. Ruff, format, scoped mypy and Git diff whitespace passed. |
| CI-03, opportunity amount bound and source/demand basis | Isolated design-dependent defect candidate. Loss/yield and source/demand measures can differ. A safe solution needs explicit interpretation of what the Opportunity quantity applies to for each pathway. Hold affected operational use. | Current source validates the declared unit but compares raw magnitudes. No real shipment or unacceptable physical transition was observed. |
| MD2-D01 and proof | Technical decision scope. Existing app records and computes. Production dispatch is unavailable in the audited code, and proposed contractual proof needs approval rather than a new ad hoc state. | CP3 source observations, detailed boundaries and future negative acceptance criteria. |
| Expanded PostgreSQL allocation races | Remain unverified. These fixes correct deterministic arithmetic, without adding claims about backend locking. | Scoped CI successor case only; local Docker PostgreSQL unavailable. |

## Exact commands and environment evidence

Focused before-case: `python -m pytest tests/test_reservation_domain.py tests/test_transaction_domain.py -k 'low_precision or fractional_allocation or fractional_reservation_coverage' -q` reported five failed and 25 deselected. After CI-02 patch: `python -m pytest tests/test_domain_foundation.py tests/test_reservation_domain.py tests/test_transaction_domain.py -q` passed 44. Inspection and `git diff --check` confirmed three domain and two test modules. `python -m ruff check src tests`, `python -m ruff format --check src tests` and repository-scoped `python -m mypy` passed. No full-suite Windows parity is claimed. The existing comparison recorded 193/34/1 (passed/failed/skipped) before #44 and 195/34/1 after, with the same 34 failing test identities. See [readiness](OPERATIONAL_READINESS.md) for observed dependency differences and exact licensing/advisory limitations.

The next architecture reconciliation documents dispositions and sequences technical/field dependencies. All operational release restrictions remain.
