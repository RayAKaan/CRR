# Phase 5 • Discover uses and alternative feedstocks

This is the product roadmap's synthetic resource screen. It changes no protocol,
commercial operation, source approval or existing discovery_v1 contract.

## Reproduce with the existing API

Start the local comparison demo. Use an operator key for the configured synthetic
catalogue development tenant. Run from the repository root in its dev environment.
Replace the loopback port with the port of the demo. Keep keys out of files.

```python
import getpass, json, httpx
from pathlib import Path

rows = json.loads(Path("src/crr/data/resource_examples.json").read_text("utf-8"))
with httpx.Client(base_url="http://127.0.0.1:8390",
                  headers={"Authorization": "Bearer "+getpass.getpass()}) as c:
    ids = []
    for row in rows[:3]:
        response = c.post("/v1/knowledge/entries", json=row)
        ids.append(response.raise_for_status().json()["data"]["record_id"])
    for ref in ids[:2]:
        response = c.get("/v1/knowledge/resource-paths/"+ref)
        print(response.raise_for_status().json()["data"])
```

Each POST appends a revision. Use a disposable tenant. The first example asks which
process might take date seeds. The reverse query on the carbon study also finds
wood chips but requests a missing moisture result. All example observations,
grades, sites and thresholds are invented for testing on 26 December 2026.
The fixed fixtures expire after 2027-12-31. Never refresh real evidence by editing dates.

## Interpretation

- The knowledge record supplies family, title, revision, source identity and
  source revision. Use its optional subfamily, grade, form or condition on an
  application only to constrain input. The application family is descriptive.
  Use permitted_families for a restricted set. Shared functions are explicit
  tenant hypotheses. Names, translated aliases and sector alone never prove fit.
- content.resource_v1 is opt-in. Each MATERIAL declares a batch, origin,
  validity and evidence. Quantity is tonnes. Current value is SAR per tonne.
  Each measured property requires issuer, reference, matching batch, method,
  unit, absolute uncertainty and dates. Enter all decimals as strings.
  A single undated average cannot substitute for a batch report.
- Each APPLICATION describes a desired product, processing sequence, possible
  facility and laboratory and input limits. A use is a demand hypothesis only.
  No capacity, order, commercial terms or license is inferred.
- All required function keys must be present. Property methods and units must
  match exactly. An interval touching a permitted boundary from inside is
  acceptable for investigation. A crossing interval requires evidence. A wholly
  excluded interval is a conflict. Missing and stale readings never pass.
  Regulatory checks always remain open. No application authorizes operation.
- Only current tenant-local synthetic revisions are eligible. Candidates are
  bounded to the first 100 opted-in latest records by stable entry ID per kind.
  Check coverage for truncation and inactive or invalid records. The lookup
  accepts knowledge:read. Admission uses existing knowledge:write and tenant
  checks. No schema, migration, external provider or cross-tenant access added.

## Evaluation checkpoint

Run the repository CI Ruff and scoped mypy checks plus
`uv run --locked --extra dev pytest tests/test_resource_paths.py tests/test_application_discovery.py -q`.
The boundary matrix enumerates 16 fictional material families × four readings
relative to each limit × eight evidence or context states. These 512 parameterized
expectations can be inspected individually by pytest ID. They test software
behavior, not discovery precision, human validation or industrial acceptance.
Python 3.12.16, SQLite 3.55.0, Ruff 0.17.6, mypy 2.4.1, pytest 9.2.0.
The developer mirror is partial. See PR checks for the full repository.
Next review concerns vocabulary applicability and real evidence permissions.
