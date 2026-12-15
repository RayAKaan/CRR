# MD017 CP123 — Final Requirement-to-Evidence Matrix (GOV-017-SF-01)

Branch `release/crr-v1-candidate`, HEAD at matrix creation: `828bf363f93b3f5ed4bb8bd122cd814280733b8b`.
All evidence is synthetic/dev/disposable scope; production and industrial operations are NOT authorized.

| Req | Normative ref | Implementation | Test/demo evidence | Classification | Outstanding dependency |
|---|---|---|---|---|---|
| R01 Canonical entities | CRR_DOMAIN_MODEL | src/crr/*_model.py | 487 tests; CP73 s4–6 | VERIFIED | none |
| R02 Invariants (identity, tenant, units, versions, referential integrity) | CRR_VALIDATION_AND_INVARIANTS | domain modules | test_phase1_conformance_closure (PG concurrency, 1 winner) | VERIFIED | none |
| R03 Claims vs facts vs derived | spec §claims | assessment provenance, verification ledger | CP73 s13–14, 27–28 | VERIFIED | none |
| R04 Versioned knowledge | MD006-CP08/CP11 | catalogue_api.py | CP73 s7 (PUT definition 201, GET 200 rev=1, knowledge_revision in provenance) | VERIFIED (synthetic only) | real-world admission held |
| R05 Horizontal extensibility | spec | knowledge-driven, no material branching | oracle tests polymer/metal/paper synthetic fixtures | VERIFIED (synthetic) | real specs held |
| R06 Forward assessment | CRR_ASSESSMENT_CONTRACT | assessment_api.py | CP73 s10–12, 20 | VERIFIED | none |
| R07 Inverse assessment | same | assessment_api demand | CP73 s14 | VERIFIED | none |
| R08–R10 Direct / 1-step / 2-step routing | spec routing | domain/routing.py | CP73 s10–12 (TRANSFORMATION legs, depth-2 chains) | VERIFIED within max_depth bounds | deeper depth excluded |
| R11 Exact arithmetic (Decimal/Fraction) | P3-N02 (adopted) | direct_quantity.py | oracle cases kg/t, chained yield, required input | VERIFIED | none |
| R12 Economics (buyer/supplier/processor, PARTIAL/UNKNOWN) | economic contract | domain/economics.py | CP73 s15–17 | VERIFIED | none |
| R13 Bounded optimization + proof class | optimization contract | domain/optimization.py | CP73 s18 OPTIMAL_WITHIN_DECLARED_MODEL | VERIFIED within declared model | global optimality excluded |
| R14 Counterfactual non-mutation | scenario contract | assessment scenario | CP73 s19 pre/post state equality | VERIFIED | none |
| R15 Search completeness disclosure | contract | completeness block | CP73 s20 forced truncated=true, returned=1 | VERIFIED | none |
| R16 Opportunity freshness FRESH→STALE | opportunity contract | opportunity_api.py | CP73 s21 (DEMAND_VERSION_CHANGED) | VERIFIED | none |
| R17–R22 Direct commercial lifecycle | MD012 contracts | opportunity→reconciliation APIs | CP73 s21–30 | VERIFIED (synthetic) | none |
| R23 Transformed execution contracts A–F | P3-N01/N03 held | — | decision package required | BLOCKED_DECISION | founder approval |
| R24 Jev provider independence | MD013 | src/crr/intelligence/ | MD013 24/24; CP73 s9, 31–34 | VERIFIED (architecture) | none |
| R25 Real Laya inference | MD014 rules | scripts/laya_rc_verification.py | artifacts verified; inference OOM on 2,030,376 kB host | BLOCKED_EXTERNAL (D3–D5) | ≥8 GB founder/CI host |
| R26 Workspace | product | api.py workspace routes | CP73 s3 | VERIFIED (dev) | none |
| R27 Developer APIs + independent client | MD008-D/MD017 CP87 | OpenAPI; examples/computational_client.py | 12/12 steps, opportunity FRESH, workflow graph | VERIFIED | none |
| R28 PG assurance + migrations + concurrency | MD014 real-PG rule | alembic/, PG 18.6 disposable | gates 487/0/0 with CRR_DATABASE_URL; CP73 s2, 37–38 | VERIFIED (disposable PG) | production DB version review deferred |
| R29 Security (auth, scopes, sessions, limits) | MD014 | security.py, api.py | test_security_api; CP73 s3, 32 | VERIFIED | none |
| R30 Reproducible install | uv.lock | uv.lock (42 pkgs) | CP73 s1 uv lock --check exit 0 | VERIFIED | full clean-env install recorded MD016 §52 |
| R31 Backup/restore | MD015 | pg_dump/pg_restore | CP73 s37 record-level identity check | VERIFIED | none |
| R32 Founder possession | MD017 CP135 | /home/user/mvp17-recovery/ | bundle verify OK; restored clone HEAD/tree match | prepared-but-inaccessible | founder transfer channel (D1) |
| R33 GitHub publication | MD017 CP134 | — | api.github.com 403 unauthenticated | BLOCKED_EXTERNAL (D2) | founder-held token outside chat |
