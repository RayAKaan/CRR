# Find recipients before collecting quotes

For source intake and review, start with [Industrial sources](industrial-sources.md).

Start with the material, form, grade and weight. CRR looks for declared
uses at sites in the same organization's synthetic demand records. The
result is a list of questions to investigate. Nothing is sent to a site.

## Rehearse the decision

Run `uv run --locked --extra dev python scripts/recipient_demo.py` from
the project root. Open http://127.0.0.1:8396/workspace/login in separate
operator and reviewer browser profiles using the temporary keys. Keep
the keys private. The loopback database is discarded on exit.

1. As operator, open **Compare recipient quotes** and **Find recipients
   from recorded demand**. Choose **date_seed** and then **Find recipients**.
   A 10 t lot fits two sample requests for 12,000 kg and 10,000 kg. The
   4,000 kg request cannot take the lot. Change the lot to 12.001 t and
   all three should be excluded. Return to the 10 t example.
2. Open **What to ask this site**. It describes the lot and the site's
   declared requirements. Do not contact anyone. Select the two eligible
   sites and enter the following invented terms with tomorrow's expiry.

| Site | Confirmed capacity (t) | Price (SAR/t) | Handling (SAR/t) | Freight (SAR) | QA (SAR) |
| --- | ---: | ---: | ---: | ---: | ---: |
| Desert Carbon | 10 | 780 | 20 | 400 | 100 |
| Oasis Materials | 10 | 820 | 20 | 1,100 | 100 |

3. Use batch LOT-1 and current total net 6000. Enter a synthetic report
   from Demo Lab, reference R1, batch LOT-1, method M1, property code
   moisture, unit percent, value 6 and uncertainty 0.4. Use today's UTC
   date for observation and tomorrow for validity. Submit for review.
4. In the reviewer profile open the latest comparison. Check the terms
   and the declared report against each site. Record a reason and confirm
   each eligible site. Refresh the operator page. The first site leaves
   SAR 7,100 versus SAR 6,800 for the second. Until a review succeeds
   there is no financial leader.
5. Search again using corrugated or aluminium. The foundry example asks
   for a different property and test method. The values are invented for
   software testing and have no industrial or safety authority.

## Publish a synthetic request inside the development tenant

Use the existing authenticated POST /v1/demands with demands:write,
an Idempotency-Key and a valid DemandInput. Only use synthetic data.
Set required_state to the exact subfamily code. Supply quantity bounds,
units and registry version, an active window and ACTIVE status. Include
the following provenance object. Each request represents one site and use.

```json
{
  "source_type": "SYNTHETIC",
  "share_for_recipient_comparison": true,
  "recipient_discovery_v1": {
    "recipient": "Example mill",
    "site": "North",
    "application": "Pulp",
    "specification": "REV1",
    "reference": "EXAMPLE-01",
    "family": "paper",
    "grade": "A",
    "physical_form": "bales",
    "property_code": "moisture",
    "unit": "percent",
    "method": "M1",
    "bound": "max",
    "limit": "8"
  }
}
```

Sharing explicitly permits copying the listed profile into the tenant's
existing comparison and application records. Withdrawing demand blocks
linked economics. It does not erase historical records or revoke access
to previously copied knowledge. Additional provenance fields are excluded
from the discovery response. No contact details belong in a profile.

## API and controls

The [comparison](recipient-comparison.md) development gates and roles apply.
Linked comparisons and discovery also require demands:read. Use the same
API prefix `/v1/recipient-comparisons` for both POST operations.

- `/discover` takes family, subfamily, grade, physical_form and tonnes as
  strings. It reads up to 25 matching demand records per page in ID order,
  showing eligible leads first within the page. Pass coverage.next_cursor
  as the after query parameter until null. Skipped records include missing,
  malformed or unshared profiles. An empty page cannot establish absence
  of demand elsewhere.
- `/from-demand` takes the comparison lot and report plus a quotes array.
  Supply demand_id, integer version, capacity_t, price_sar_t, handling_sar_t,
  freight_sar, qa_sar and quote_through for each selected site. Enter decimal
  strings and a YYYY-MM-DD date. The server loads the profile itself.
  A changed or blocked demand prevents the whole submission. Resubmitting
  the same active inputs returns the same comparison.
- Read and review with the existing comparison endpoints. Each result
  identifies the source request, revision and reference. Once a linked
  demand changes or expires it can no longer win. Other valid sites stay
  comparable. Search again and obtain a fresh review for revised terms.

CRR uses the configured unit registry, the inclusive minimum and current
remaining quantity, with an inclusive start and exclusive end in UTC.
Uninterpreted conditions block the handoff. Only empty quality requirements
or a single required_keys entry equal to the declared test are supported.
The workflow does not reserve demand, authenticate the issuer, establish
physical feasibility, optimize split lots, or approve a transaction. Direct
intake only. External data collection and outreach remain outside scope.

## Verification

Run `uv run --locked --extra dev pytest -q tests/test_recipient_discovery.py
tests/test_recipient_comparison.py` for both workflows. Local checks used
Python 3.12.16, SQLite 3.55.0 and separate PostgreSQL 16.2 exercises of
duplicate intake, review and demand revision. Chromium covered separate
operator and reviewer sessions. The first demo run caught missing required
constraint fields in the seed data. The fixture now sets them explicitly
and the discovery tests start from that same seed.
