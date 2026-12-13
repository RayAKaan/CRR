# Hardware requirements per model configuration (Section 14.3)

| Configuration | CPU | RAM | GPU | Storage | Notes |
|---|---|---|---|---|---|
| Deterministic CRR core + API + tests (no models) | 2 cores | 4 GB | none | 2 GB | Runs on the VPS; full regression verified here |
| PostgreSQL production regression | 2 cores | 4 GB | none | 10 GB | PG 18.6 verified |
| Synthetic-reasoning adapter (contract tests) | 2 cores | 4 GB | none | 2 GB | Deterministic synthetic outputs; NEVER represented as real inference |
| Laya native inference | 8 cores | **>= 8 GB (hard gate)** | optional | model weights + 20 GB | VPS has MemTotal 2,030,376 kB < 8 GB -> ProviderDisabledError; NEVER retry on the VPS |
| External generative provider (API) | 2 cores | 4 GB | none | 2 GB | Requires approved provider + credentials via env vars; never silently activated |
| Full benchmark suite incl. arms C/D generative | 8 cores | 16 GB | recommended | 50 GB | Frozen synthetic population + real inference |
| Simulation lab at scale (100 orgs / 200 cases) | 4 cores | 8 GB | none | 5 GB | Verified on VPS |
