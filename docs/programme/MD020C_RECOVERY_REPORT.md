# MD020C Recovery Report

## Bundle
- Path (outside the repository): `H:\CRR-recovery\md020c\crr-md020c.bundle`
- Format: `git bundle` of all refs (full development history)
- SHA-256: `684DE9EFEA7166F29E762BB63B90647D7B24F76F725720A1436A68526FB9AD3D`
- Excluded: credentials, secrets, model weights, unrelated files (the bundle
  contains only repository history)

## Isolated restoration (performed this session)
Restored into `H:\CRR-recovery\md020c\restore` (a separate location, not the
working directory).

| Stage | Result |
|---|---|
| Archive extraction (git clone from bundle) | PASS |
| Commit identity | PASS - HEAD `f96729c2fb24fad68d9266878e29096688b675ee` matches source |
| Tree identity | PASS - `9c32b27a59cc8338d7cc0eb9e4e863d66d4d6c77` matches source |
| History | PASS - 776 commits |
| Dependency reconstruction (`uv sync --locked --extra dev`) | PASS |
| Database creation | PASS |
| Migrations | PASS - head `w1b2c3d4e5f6` |
| Application startup (loopback :8391) | PASS - `/health` = ok |
| Assessment generation | PASS - workspace form produced FEASIBLE/INFEASIBLE candidates with economics |
| Persistence | PASS - restored DB served resource records |
| Browser smoke journey | NOT EXECUTED in the restored clone |
| Report generation | NOT EXECUTED in the restored clone |

## Limitations
This restoration was performed by the same engineering agent. It is valuable
verification but does **not** constitute independent external validation.
