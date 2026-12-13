# CRR Local Verification Package (MD018-FINAL Section 14)

Everything a separate engineering agent needs to independently validate CRR on a
suitable local machine — without reconstructing tests or guessing how to operate it.

## Entry point

```bash
python local-verification/verify.py --list          # list stages
python local-verification/verify.py                 # run all applicable stages
python local-verification/verify.py --stage SYS-01  # one stage (SYS-01 = full run)
```

Results are preserved exactly in `local-verification/results.json`. A stage that
cannot run is reported `BLOCKED` with the reason; a failing stage is `FAILED`.
Nothing is ever reported as passing without executing.

## Contents

| File | Purpose |
|---|---|
| `INSTALL.md` | Reproducible installation, OS/runtime requirements, DB install+migrations |
| `HARDWARE.md` | CPU/RAM/GPU/storage per model configuration (incl. Laya >= 8 GB gate) |
| `ENVIRONMENT_TEMPLATE.env` | Secure env-var template — NO credentials, placeholders only |
| `MODEL_CONFIG_TEMPLATE.json` | Model configuration template (provider, revision pinning, limits) |
| `COMMANDS.md` | Every verification command (Laya, generative, replacement, qualification, Genesis evals, benchmarks, PG regression, browser/workspace, cloud/agent, perf, backup/restore) |
| `ACCEPTANCE_CRITERIA.md` | Expected output schemas and explicit acceptance criteria per stage |
| `hardware_dependent_tests.json` | Machine-readable registry of every remaining hardware-dependent test with exact blocked stage |
| `verify.py` | Executable entry point (prereqs -> stages -> results.json) |
| `results.json` | Exact results from the latest run (regenerated each run) |

## Lockfiles and dependencies

- Application + dev environment: `uv.lock` (verify with `uv lock --check`).
- Optional Laya model runtime only: `requirements-model.txt` (pinned with recorded
  wheel sha256; the deterministic core NEVER imports laya/torch/transformers at startup).
- Provider credentials are supplied ONLY via environment variables on the model host
  (see `ENVIRONMENT_TEMPLATE.env`); none are stored in this repository.

## Quick start (VPS-compatible parts)

```bash
uv sync --locked                 # or: python -m venv .venv && pip install -r <lock-derived reqs>
python local-verification/verify.py --stage PREREQ
python local-verification/verify.py --stage REGRESSION-SQLITE
python local-verification/verify.py --stage FROZEN-CASES
python local-verification/verify.py --stage BENCHMARKS
python local-verification/verify.py --stage ASSURANCE
```

PostgreSQL regression: set `CRR_PG_URL=postgresql+psycopg://USER@HOST:5432/DB` then
`python local-verification/verify.py --stage REGRESSION-PG` (see COMMANDS.md).

Hardware-dependent stages (LAYA-*, GEN-*) are BLOCKED on this VPS by policy
(MemTotal 2,030,376 kB < 8 GB for Laya; no approved paid provider). Run them on the
target machine; see `hardware_dependent_tests.json`.
