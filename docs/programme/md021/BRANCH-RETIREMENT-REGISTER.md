# Branch Retirement Register — MD-021 Consolidation

Integration candidate: `H:\CRR-MD021`, commit `82eccfc`.

## Retirement policy

| Branch category | Policy |
|---|---|
| `main` | Retain permanently |
| Active feature branches | Retain until completion |
| Current integration branch | Retire after verified merge |
| `eng/md020-integrated-product` | Retire after final ancestry and recovery verification |
| Merged experience branches | Eligible for retirement |
| Merged phase branches | Eligible for retirement |
| Superseded branches | Eligible after equivalence review |
| Unique experimental branches | Preserve pending decision |
| Local recovery branches | Preserve |
| Unverified divergent branches | Preserve |

## Branches safe to delete (after merge authorization)

Remote branches fully merged into `origin/eng/md020-integrated-product` (ancestor confirmed):

- `origin/experience/continuous-world` — merged via PR #73
- `origin/experience/industrial-journey` — merged via PR #74
- `origin/experience/invisible-economy` — merged via PR #71
- `origin/experience/one-decision` — merged via PR #72
- `origin/phase8-operations-phase9-outcomes` — merged via PR #70
- `origin/phase8-network-planning` — merged via PR #69
- `origin/phase7-commercial-intelligence` — merged via PR #68
- `origin/phase6-opportunity-planner` — merged via PR #67
- `origin/phase4-reviewed-industrial-sources` — merged via PR #63
- `origin/phase3-recipient-discovery` — merged via PR #62
- `origin/phase2-recipient-comparison` — merged via PR #61
- `origin/phase1-material-applications` — merged via PR #59
- `origin/phase1-offer-clock` — merged via PR #60
- `origin/phase1-jev-discovery-guards` — merged via PR #58
- `origin/fix/route-cost-and-no-action` — merged via PR #64

## Branches requiring review before retirement

| Branch | Reason |
|---|---|
| `origin/phase5-resource-paths` | Divergent history (2 commits). PR #67 restored Phase 5 workspace on integration branch. Superseded — eligible after equivalence review. |
| `origin/phase5-discovery-workspace` | Divergent history (1 commit). Same as above — superseded by PR #67. |
| `origin/phase7/evidence-verification-plan` | Divergent history (1 doc commit). Unique documentation not in target. Preserve pending decision. |

## Branches to preserve

| Branch | Reason |
|---|---|
| `main` | Canonical production branch |
| `eng/md020-integrated-product` | Contains 46 local-only MD020-C commits not yet on GitHub |
| `archive/pre-md021-local-*` | Local recovery branch (created before consolidation) |
| `origin/phase2/transformation-foundation` | Patch-equivalent in target, but keep for reference |
| `origin/phase2d/network-reality-closure` | Patch-equivalent in target, but keep for reference |

## Pre-conditions for deletion

1. PR merged into `main` with all required checks passing
2. Post-merge verification confirms `de34239` and `5171b0d` are ancestors of `origin/main`
3. Founder authorization obtained for branch deletion
4. No open pull requests reference the branch
5. No active developers or workflows depend on the branch

## Deletion procedure (when authorized)

```powershell
# Remote branch deletion (only individually verified)
git push origin --delete <VERIFIED_BRANCH_NAME>

# Local branch deletion (safe deletion, not forced)
git branch -d <VERIFIED_BRANCH_NAME>
```

No blanket branch deletion. No forced deletion to circumvent Git ancestry warnings.
