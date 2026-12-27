# MD020 Acceptance Register

Baseline: `origin/main` = `a03544a3dc3675008f425d7f21092e0f9267722c` (PR #57 merged).
Branch: `eng/md020-integrated-product`.

Status vocabulary: PASS / FAIL / PARTIAL / BLOCKED_DECISION / BLOCKED_EXTERNAL /
BLOCKED_HARDWARE / NOT_RUN / NOT_APPLICABLE.

## Package register

| ID | Package | Weight | Status | Evidence |
|---|---|---:|---|---|
| P20-00 | Repository recovery & baseline | 3% | PASS | origin/main verified a03544a; branch created; directive + registers persisted |
| P20-01 | Inherited MD019 closure | 7% | PARTIAL | W1-W6 done, full PG regression 26/26 (docker path), worker 7/7, performance 10..100k; scientific completion bounded |
| P20-02 | Integrated product architecture | 7% | PARTIAL | duplicate mounts removed (9434c4a); cloud tenant leak + scope escalation fixed (1bdf121); authority matrix documented; legacy in-memory vs durable cloud surface coexists |
| P20-03 | Workspace product experience | 15% | PASS | 17 sections role-scoped; workspace suite green; browser W1-W6 |
| P20-04 | Industrial journeys W1-W6 | 15% | PASS | W1 12/12; W2-W6 48/48 (W3 commercial held B1-B6) |
| P20-05 | Genesis operational integration | 10% | PASS | genesis lifecycle + VOI; genesis test suite green; loopback inference available |
| P20-06 | Cloud operational completion | 10% | PASS | 7/7 process-level experiments; durable authority; scope guard |
| P20-07 | Monitoring network integration | 7% | PARTIAL | resource + demand revision triggers wired; 8 change types defined; other mutation paths not yet wired |
| P20-08 | Knowledge & Qualification Capital usability | 5% | PASS | knowledge/qualification views; knowledge_qualification tests green |
| P20-09 | Integrated deployment & onboarding | 8% | PARTIAL | crr_ctl interface + component status verified; fresh-env onboarding not re-run |
| P20-10 | Reliability, performance & scientific assurance | 8% | PARTIAL | performance done; A,B,E,F,G EXECUTED, C/D PARTIAL with genuine pinned inference |
| P20-11 | Final integrated product acceptance | 5% | PASS | quality gates green; regression 706 passed / 2 skipped; founder acceptance separate |

Full final accounting and verdict dimensions: `MD020_FINAL_REPORT.md`.

## Inherited MD019 obligations (not waived)

| ID | Requirement | Status |
|---|---|---|
| R07 | Workspace browser journeys W1–W3 | PARTIAL (baseline 9/9 only) |
| R08 | Scientific benchmark completion A–G | PARTIAL (arm C pilot 5/5 with 1.5B; C/D not full generative; E/F/G not full generative experiment) |
| R09 | Full applicable PostgreSQL regression | PARTIAL (foundation suite 26/26 via db_tools; complete inventory pending) |
| R06 | Operational worker verification (process-level) | PARTIAL (API/unit tests pass; process-level experiments pending) |
| R09 | Performance scaling 10→100k | NOT_RUN |
| R11 | Integrated deployment verification | PARTIAL |

## Quality gates (P20-11)

| Gate | Command | Status |
|---|---|---|
| Install | `uv sync --locked --extra dev` | PASS (prior) |
| Lint | `ruff check src tests` | PASS (6f7d940, re-verify before next push) |
| Format | `ruff format --check src tests` | PASS (re-verify) |
| Types | exact CI mypy command | PASS (28 files) |
| Regression | `pytest` | PASS (667 passed / 35 skipped, prior run) |
| Whitespace | `git diff --check` | PASS |

## Held / external

- B1–B6 transformed canonical operations: BLOCKED_DECISION.
- Production authorization: NOT GRANTED.
- Public-release readiness: not claimed.
