# MD016 CP87 — Dependency Register (GOV-016-SF-01)

Branch `release/crr-rc1-integration`, HEAD `a8336c02fecc35f016f14ca83e691a9392128f24`,
tree `8ea9b8049f2caba31e8fdba42c97571d75ecee9e`, 39 unpublished commits over remote main
`2a782b1ac4b81b076b277e165e7bbfd5af172ba8`. Date: 2026-12-10 (Asia/Calcutta).

| ID | Dependency | State | Classification | Blocking evidence / required resource |
|----|-----------|-------|----------------|----------------------------------------|
| D1 | Founder possession of complete history | **BLOCKED** | prepared-but-inaccessible | Recovery packages verified locally (`/home/user/mvp15-recovery/`, SHA256SUMS 5/5 OK, disposable import verified), but no founder-side download/transfer channel exists from `/home/user`; transfer is classified, never claimed as handoff |
| D2 | Authorized GitHub publication | **BLOCKED** | blocked | `git ls-remote` works (remote HEAD `2a782b1a...`); `api.github.com/user` returns 403 unauthenticated — no credentials may be requested via chat; no further unauthenticated attempts (MD015 rule); push requires founder-held token outside this workspace |
| D3 | Real Laya inference execution | **BLOCKED** | blocked | host MemTotal ≈ 1,982 MB; every load config OOM-killed (CP09 anon-rss 1,280,828 kB; mmap load also OOMs); weights 842,609,210 B; requires founder-controlled / ≥8 GB-recommended / CI environment with measured RSS+latency; artifacts+provenance already verified (`scripts/laya_rc_verification.py --artifacts-only` all_ok) |
| D4 | Model replacement with real checkpoints (CP73 stage 33) | **BLOCKED** | blocked | same host boundary as D3; config-based deterministic provider switching (A–F) is verified, real checkpoint switching is not |
| D5 | Laya-assisted interpretation stage (CP73 stage 8) | **BLOCKED** | blocked | same host boundary as D3 |
| D6 | Paid compute / higher-memory host | **BLOCKED** | blocked | MD016: no paid resources without founder approval; none purchased |
| D7 | Production activation / external industrial operations | **NOT AUTHORIZED** | out of scope | MD016 explicitly does not authorize; dev acceptance ≠ production |
| D8 | Commercial discovery workstream | **SEPARATE** | out of scope | not awaited, not started under MD016 |

No dependency is claimed resolved that is not. D1/D2 are the highest-priority founder actions;
D3–D5 stop at the physical host boundary and require a founder-controlled environment.
