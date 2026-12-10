# MD009 Checkpoint 01 — repository publication and integration package

**State (verified 2026-12-10):** GitHub `/user` → 401; no write access from this
environment. Remote `main` = `2a782b1ac4b81b076b277e165e7bbfd5af172ba8`. Local branch
`feat/mvp-08-product-proof` = `52a95c770c8a2619660bbde14df860b4bdfe1432`, clean tree,
15 commits ahead of `main`, `main` is an ancestor (no divergence). No unreviewed changes
were applied to `main`.

## 1. Verified transferable artifacts (session workspace `/home/user/mvp8-delivery/`)

- `crr-mvp8.bundle` — heads: `main` → `2a782b1…`, `feat/mvp-08-product-proof` → `52a95c7…`
- `0001`–`0015` numbered `.patch` files (`git format-patch main..HEAD`)
- `SHA256SUMS.txt` — `sha256sum -c` → **16/16 OK** (re-verified 2026-12-10)

## 2. Exact founder instructions (once write access exists)

```bash
# 1. Verify the bundle before importing anything
cd /home/user/mvp8-delivery && sha256sum -c SHA256SUMS.txt
git bundle verify crr-mvp8.bundle        # requires main @ 2a782b1 in the repo

# 2. Import the branch (from a clone of the repo with main @ 2a782b1)
git fetch /home/user/mvp8-delivery/crr-mvp8.bundle \
    feat/mvp-08-product-proof:feat/mvp-08-product-proof
# or apply patches:
#   git am /home/user/mvp8-delivery/00*.patch   (on a branch from main @ 2a782b1)

# 3. Verify identity and tree equivalence
git rev-parse feat/mvp-08-product-proof            # must be 52a95c770c8a2619660bbde14df860b4bdfe1432
# bundle import preserves SHAs exactly; `git am` preserves trees, may rewrite committer dates/SHAs
#    -> record original vs imported identities (bundle import: identical; patch import: tree-identical, SHAs change)

# 4. Open a pull request feat/mvp-08-product-proof -> main (never push to main directly)
#    PR title: "MVP-7 + MVP-8: assessment engine, assurance corrections, workspace, security, demo env"
#    PR body: link MD007/MD008/MD009 acceptance packages + this integration package

# 5. Required checks (CI runs automatically on the PR)
#    - job `test`: ruff check, ruff format --check, scoped mypy, pytest (SQLite)
#    - job `postgres` (postgres:16 service): alembic upgrade head, downgrade base, rebuild,
#      alembic check, PG conformance test, full PG-gated suite tests/test_postgres_foundation.py
#    These CI jobs are the authoritative PostgreSQL validation for the MVP-8 commits
#    (see Checkpoint 02): 27 PG-gated tests are expected to run there, not locally.

# 6. After merge: record merge commit SHA + CI run IDs in docs/programme/DECISIONS.md
```

## 3. Governance record ordering

DECISIONS.md entries are ordered MD006 → MD007 → MD008 → MD009; each directive's decisions
reference exact commit SHAs. The MD009-A acceptance records the *pre-integration* SHA
`52a95c7…`; after a squash-merge the main-side SHA will differ — record both identities and
tree equivalence in the merge record. Do not silently move acceptance references.

## 4. What is NOT claimed

No remote publication, no PR, no CI verification of the MVP-7/MVP-8 commits has occurred.
The unpublished branch is not described as the authoritative production baseline.
