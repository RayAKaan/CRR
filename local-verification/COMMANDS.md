# Verification commands (Section 14.9–14.19)

All commands run from the repo root with the locked venv active.

## 9. Actual Laya inference verification (model host, >= 8 GB RAM)
```bash
python local-verification/verify.py --stage LAYA-01
# plus: pytest tests/test_intelligence_g04.py -q   (adapter contract + hardware gate)
```

## 10. Actual generative-provider inference verification
```bash
# only with an APPROVED provider in the allowlist + credentials from env:
CRR_INTELLIGENCE_PROVIDERS=<approved-provider> CRR_INTELLIGENCE_TASKS_EVALUATED=1 \
  python local-verification/verify.py --stage GEN-01
```

## 11. Model replacement tests
```bash
# change MODEL_CONFIG revision, rerun GEN-01/LAYA-02, verify pinning + deterministic fallback:
python local-verification/verify.py --stage LAYA-02
pytest tests/test_intelligence_contract.py tests/test_intelligence_eval_security.py -q
```

## 12. Model qualification and calibration commands
```bash
python local-verification/verify.py --stage QUAL-01   # registry: hardware_dependent_tests.json
pytest tests/test_knowledge_qualification_md018.py tests/test_intelligence_g04.py -q
```

## 13. Complete Genesis discovery evaluations
```bash
# start a demo server, then:
CRR_INTELLIGENCE_PROVIDERS=synthetic-reasoning CRR_INTELLIGENCE_TASKS_EVALUATED=1 \
  python scripts/demo_md018_journey_b.py        # Journey B (11 steps)
python scripts/demo_md018_journeys_final.py      # A,F,G,H,I,J,K,L (16 steps)
python scripts/demo_md018_journey_c2.py          # C2 sequential economic investigation (14)
# with real inference active, rerun Journey B (stage GEN-02) — VPS evidence is synthetic-adapter only
```

## 14. Scientific comparative benchmark commands
```bash
python -c "import sys,json; sys.path.insert(0,'src'); from crr.benchmarks import run_benchmark_suite; print(json.dumps(run_benchmark_suite(),indent=1))" > benchmarks/arms_A_G_latest.json
python local-verification/verify.py --stage BENCHMARKS
# arms C and the generative part of D flip from BLOCKED/PARTIAL to EXECUTED only with real inference
```

## 15. Full PostgreSQL regression commands
```bash
export CRR_PG_URL=postgresql+psycopg://crr@127.0.0.1:5432/crr
alembic upgrade head
python local-verification/verify.py --stage REGRESSION-PG
# or directly:
CRR_PG_URL=$CRR_PG_URL CRR_DATABASE_URL=$CRR_PG_URL python -m pytest tests/test_postgres_foundation.py tests/test_migrations.py -q
```

## 16. Browser and Workspace test commands
```bash
python -m pytest tests/test_workspace_api.py tests/test_workspace_i18n_g09.py tests/test_workspace_sections_final.py tests/test_md013_workspace_coordination.py -q
# manual browser check: start demo server, sign in at /workspace/login with a demo key,
# visit /workspace/sections and /workspace/section/{area}?lang=ar
```

## 17. Independent Cloud and agent integration commands
```bash
# independent stdlib clients (no SDK):
python examples/computational_client.py   # see examples/
python scripts/demo_md018_journey_g12.py  # agent-boundary steps K
# webhook security: pytest tests/test_cloud_jobs_g10.py -q (HMAC sign/verify, replay protection)
```

## 18. Performance and concurrency tests
```bash
python local-verification/verify.py --stage PERF    # 64 parallel reads, p50/p95/max recorded
# heavier: wrk/hey against /health and /v1/genesis/intents with a valid key, record results
```

## 19. Backup and restoration verification
```bash
python local-verification/verify.py --stage BACKUP-RESTORE
# restores the final bundle into a fresh temp clone, checks HEAD identity, runs spot tests
```

## 20/21. Schemas and hardware-dependent registry
- Output schemas: `contracts/*.schema.json` (envelope, error, assessment response).
- Hardware-dependent tests: `local-verification/hardware_dependent_tests.json`.
- Acceptance criteria: `ACCEPTANCE_CRITERIA.md`.
