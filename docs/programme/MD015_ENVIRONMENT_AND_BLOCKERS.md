# CRR MD015 — Environment Inventory (CP04), Blocker Resolution (CP05), Publication Status (CP03)

Date: 2026-12-11 (Asia/Calcutta, session clock). Branch: `release/crr-rc1`.

## CP00 — MD014 identity recovered and verified

- Repo `/home/user/CRR`, branch `feat/mvp-14-production-engineering` at inspection;
  HEAD **`6c625ea2a91f80db6570ad6cc380c3f32ff94b10`**, tree
  **`7ec41b12ae5f1eec615b526dae985b39e03457a6`** — agrees exactly with
  `/home/user/mvp14-recovery/DELIVERY.txt`. Working tree clean (0 modified).
- MD013 predecessor `fe550360d152b9baa0a4abec7cd9bb7a9f239705` confirmed as ancestor.
- MD014 commits: `9d26068`, `e871d57`, `e42667e`, `99fff02`, `6c625ea` (+ the
  directive-listed `d65b136`, which was amended into `99fff02`/`6c625ea` — the
  amended chain is the authoritative identity; history was NOT rewritten across
  the remote base).
- Remote main (`git ls-remote origin`): **`2a782b1ac4b81b076b277e165e7bbfd5af172ba8`**
  — matches the directive. Unpublished ancestry `2a782b1..HEAD`: 33 commits
  (MD007–MD015), verified recoverable from the bundle into a disposable clone.

## CP03 — GitHub publication: BLOCKED (no authorized write mechanism)

- `https://api.github.com/user` → **HTTP 401** (no token in session); `git push`
  would require credentials, which are never requested via chat or stored.
- Public read works: `git ls-remote origin` succeeded (remote main verified above).
- Exact founder/authorized-environment commands are in
  `/home/user/mvp15-recovery/README.md` (push `release/crr-rc1`, open PR to main,
  verify with `git ls-remote`). Publication remains outstanding until observable
  on GitHub; nothing is claimed as published.

## CP04 — Actual environment inventory (measured 2026-12-11)

| Item | Measured value |
|---|---|
| Physical memory | MemTotal 2,030,376 kB (~1.98 GB); MemAvailable ~1.44 GB |
| Process memory limits | ulimit -v/-m unlimited (no process cap; host RAM is the cap) |
| CPU | x86_64, Intel Xeon 2.60 GHz, **2 cores** (`nproc`=2) |
| Disk | /home/user JuiceFS 20 G (17 G free); /tmp tmpfs 992 M; / (root fs) 28 G (19 G free) |
| Python | 3.13.18 (system + `/home/user/.venv`) |
| Accelerators | none (`/dev/nvidia*` absent; torch not in app venv) |
| Container support | no docker, no podman |
| Network | pypi.org 200, github.com 200, api.github.com 401 (auth), HF reachable |
| PostgreSQL | client 17.12 only in system; **server binaries obtained via pip** (see CP16) |
| Filesystem persistence | /home/user is a JuiceFS fuse mount (went down once on 2026-12-10; platform remounted) |
| Artifact transfer | outbound HTTPS OK; no founder-side download channel exists in-session |
| GitHub auth | read-only (401 on authenticated API) |

## CP05 — Environmental blocker resolution

- **PostgreSQL blocker RESOLVED** (CP16): real PG **18.6 server** run from the
  `postgresql-binaries` 18.6.0 PyPI wheel (initdb/pg_ctl/postgres/pg_dump), data dir
  `/tmp/pgdata-rc1`, port 55432. Full suite: **487 passed / 0 failed / 0 skipped**.
- **Laya RAM blocker NOT resolved on this host — two new configurations attempted,
  both OOM-killed and now stopped** (per directive: do not repeat failing configs):
  1. MD014 config (direct `load_file`): OOM at anon-rss 1,280,828 kB.
  2. MD015 config (zero-copy mmap `safe_open(framework="pt")` + local-disk copy of
     the verified weights + 1–2 threads): OOM at anon-rss 1,026,724 kB inside
     `load_state_dict` (the copy into parameters allocates the full ~842 MB anon).
- **Environment requirement package (for a founder-controlled or authorized
  higher-memory environment)** — estimates labeled as estimates:
  - RAM: **≥ 4 GB** (estimate; measured failure at ~1.0–1.3 GB anon on 1.98 GB host);
    8 GB recommended for comfortable eval batches.
  - CPU: ≥ 4 x86-64 cores (2 cores made weight loading extremely slow even before OOM).
  - Disk: ≥ 5 GB free for the checkpoint copy; GPU optional (CPU path supported).
  - Software: Python ≥ 3.10, `laya==0.6.0`, `torch` CPU wheel
    (`pip install torch --index-url https://download.pytorch.org/whl/cpu` — reachable, HTTP 200),
    `tokenizers`, `safetensors`.
  - Artifact: `convaiinnovations/laya` revision `55cf4c4ebb4ebe31b2550e8bdf3bd21b99753851`,
    `model.safetensors` 842,609,210 B sha256
    `891102d372688fc2a094dac56a384bc537b87c63f21f9f3dac0be2b7cbc8d86c` (see
    `/home/user/mvp15-recovery/MODEL_ARTIFACTS.md`).
  - Exact command:
    `HF_HUB_CACHE=<cache> python -c "import laya; a=laya.load('convaiinnovations/laya', revision='55cf4c4ebb4ebe31b2550e8bdf3bd21b99753851', expected_sha256={'model.safetensors':'891102d3...'}, vegaml=False, device='cpu'); print(a.decide('HDPE bottles, clean, baled', questions={'material_class': {'type':'choice','options':['HDPE','PET','PP','LDPE','mixed']}}, return_details=True))"`
  - Expected evidence: load time, peak RSS (`VmHWM`), warm inference time, native
    answer structure for choice/noul/score — then CP09 parity, CP12 eval, CP13 calibration.
- No compute was purchased (requires founder approval).
