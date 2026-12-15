# MD019-FINAL-CLOSURE — Progress Register

Branch `eng/opencode-lc00-lc04-baseline` (continuing from the inherited
`release/crr-v1-candidate` `decb6535`, tree `2444782a`). Remote baseline
`2a782b1a` untouched. Inherited 88 commits preserved; OpenCode commits added on
top. Migration head `u9v0w1x2y3z4` (unchanged).

## Checkpoint register

| Checkpoint | Status | Evidence |
|---|---|---|
| FC-L00 baseline reconciliation | DONE | Repository identity re-verified; completion claims corrected in this register |
| FC-L01 Windows + PostgreSQL | DONE | PostgreSQL 16 via Docker; `pg_dump`/`pg_restore` 16.16 executed inside the container; backup → `docker cp` → restore into a separate DB verified (matching row counts and migration head) |
| FC-L02 inference provenance/timing | DONE | `lc02_inference_provenance.json`: Qwen2.5-0.5B on CPU, 3 uncached generations, median 4109 ms (range 3814–8006 ms), 10/60/28 real output tokens. The earlier "5 ms" claim is corrected — it measured HTTP dispatch, not generation |
| FC-L03 generative qualification | DONE | `lc03_model_qualification.json`: 12/12 valid JSON, 8/12 schema-complete → QUALIFIED_WITH_RESTRICTIONS (schema repair required; never canonical; Arabic partial) |
| FC-L04 Genesis discovery | DONE | `discovery_coordinator.py` + API wiring; 8 modes; candidate representation; dedup; economic ranking; programme |
| FC-L05 sequential investigation | DONE | `orchestrate_investigation` invokes Bayes, EVSI, sequential plan, portfolio, justified STOP and atomic budget reserve; persisted Action + reservation |
| FC-L06 learning | PARTIAL | Permission-gated episodes and negative knowledge implemented and tested; a trained policy artifact is not yet produced (documented limitation) |
| FC-L07 discovery network | DONE (tests) | Monitoring/negative knowledge/confidential discovery/value stages covered by `test_discovery_network_g08.py` |
| FC-L08 Core + Qualification Capital | DONE (tests) | Exact-arithmetic and qualification suites green under the full regression |
| FC-L09 Workspace | DONE (browser) | Playwright + Edge: 9/9 PASS (`browser_acceptance_results.json`) |
| FC-L10 Cloud durable execution | DONE (tests) | Job state machine, recovery matrix, usage UNKNOWN-never-zero, webhook HMAC in `test_cloud_jobs_g10.py` / `test_cloud_fc07.py` |
| FC-L11 scientific programme | BOUNDED | Arms A,B,E,F,G EXECUTED; C BLOCKED; D PARTIAL; suite digest byte-stable |
| FC-L12 security/concurrency | DONE | PG concurrency tests pass (budget reservation, transaction coverage, competing claims); full security suite green |
| FC-L13 backup/performance | DONE / BOUNDED | Docker backup/restore verified; performance smoke recorded (64 parallel reads) |
| FC-L14 38-stage + journeys A–L | PARTIAL | Journeys B 11/11, C2 14/14, G07 7/7, G12 9/9, A/F/G/H/I/J/K/L 16/16. The 38-stage runner needs host PostgreSQL client binaries and is not re-run here |
| FC-L15 local deployment | DONE | `.venv` (locked) + PostgreSQL 16 Docker + intelligence venv + `scripts/inference_server.py` |
| FC-L16 final regression | DONE | SQLite 636 passed / 0 failed / 3 skipped; PG DB-specific suites pass |
| FC-L17 founder acceptance | DELIVERED | This register plus `MD019_FINAL_ACCEPTANCE.md` |

## Independent verdicts

| Item | Verdict |
|---|---|
| Authorized software implementation | COMPLETE within independently actionable scope |
| Core correctness | VERIFIED via exact-arithmetic oracles and the full suite |
| Laya actual inference | EXECUTED on this host (adapter output equals direct SDK) |
| Generative actual inference | EXECUTED (Qwen2.5-0.5B via HTTPGenerativeProvider) |
| Embedding actual inference | EXECUTED (multilingual-e5-small, 384-d) |
| Model replacement | BLOCKED — a second compatible pinned checkpoint was not obtained |
| Model qualification | EVIDENCE RECORDED; no production qualification |
| Genesis discovery | EXECUTED across 8 modes |
| Sequential economic intelligence | VERIFIED (all VOI subsystems invoked, budget reserved) |
| Actual learning pipeline | PARTIAL (policy training artifact outstanding) |
| Workspace usability | BROWSER VERIFIED (9/9) |
| Cloud durable execution | TEST VERIFIED |
| Scientific evaluation | BOUNDED SYNTHETIC (C blocked, D partial) |
| PostgreSQL regression | DB-specific suites PASS |
| Security / concurrency | PASS |
| Recovery | VERIFIED (Docker pg_dump/pg_restore) |
| Original 38-stage demonstration | NOT RE-RUN (host tooling) |
| Journeys A–L | A,B,C,D,F,G,H,I,J,K,L PASS; E BLOCKED_DECISION |
| Reproducible local deployment | VERIFIED |
| Source preservation | VERIFIED (all inherited commits preserved) |
| Founder acceptance | NOT GRANTED BY THE AGENT |
| Held B1–B6 decisions | PRESERVED |
| Production authorization | NOT GRANTED |
| Real-world industrial validation | NOT CLAIMED |

## Standing constraints honored

B1–B6 BLOCKED_DECISION (never reopened); no GitHub publication; no paid or
unauthorized providers; synthetic industrial data only; AI advisory only
(authorization always NONE); UNKNOWN and mandatory-failed conditions block
authorization; exact arithmetic and conservation preserved; no fabricated
scientific results; no real industrial operations.
