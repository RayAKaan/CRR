# CRR by Nazmak · Computational Resource Routing

**Which industrial leftovers can replace a purchased input, and who benefits after costs?**

CRR helps suppliers find uses for by-products and helps buyers find alternative inputs. It checks material specifications, calculates what each party stands to gain, and compares routes across plants that share limited capacity.

[Run the demo](#run-the-demo) · [See the evidence](#engineering-evidence) · [Read the specification](docs/CRR_SPECIFICATION_INDEX.md)

![Illustrative route from a demolition site to a processing plant. Twelve tonnes of crushed concrete yield 10.2 tonnes of usable aggregate.](docs/industrial-route.svg)

> **Development preview** · The examples use synthetic materials, quotes and pilot records. The figures below describe modeled decisions. Independent industrial validation is pending.

## Would you move this load?

A demolition crew has **12 tonnes of crushed concrete**. A buyer needs aggregate. The buyer allows up to 12% fine particles, and the sample lab report shows 8%. The load passes that check. Now the question is whether moving it 80 km makes economic sense.

At an assumed 85% yield, the buyer can replace **10.2 tonnes** of newly quarried stone. The remaining 1.8 tonnes still cost money to handle.

| Participant | Change from the current arrangement | Estimated gain |
|---|---|---:|
| Supplier | SAR 3,600 received less SAR 2,700 in existing returns and additional handling | SAR 900 |
| Buyer | SAR 6,936 in avoided purchases less SAR 3,600 for the load and SAR 1,982 in costs | SAR 1,354 |
| **Combined** | **The payment between the two parties cancels out** | **SAR 2,254** |

The buyer’s costs include SAR 192 for transport, SAR 500 for testing, SAR 1,200 for processing and SAR 90 for disposal. [Inspect the assumptions and calculations](docs/examples/invisible-economy.md#scope-and-evidence).

## Why the biggest offer can pay less

Now add a stone supplier, a paper supplier and a second plant with room for just one load. Taking the largest individual gain first commits both mineral batches to the first plant. CRR compares feasible combinations before committing a batch to a plan.

| Strategy | First plant | Second plant | Combined gain |
|---|---|---|---:|
| Largest gain first | Concrete and stone | Paper | SAR 4,162 |
| CRR allocation | Concrete | Stone | **SAR 4,508** |

**The difference is SAR 346, or 8.31%,** on the same four offers. Paper stays on its current route. This comparison uses a simple selection rule as the baseline. It does not measure performance against a competing product.

The decision changes when the facts change.

- **A smaller offer.** The second plant lowers its stone limit to 10 tonnes. The 12-tonne batch cannot be split. CRR flags the change and recommends the combined mineral route plus paper.
- **More capacity.** Under the original terms, another 12 tonnes of capacity adds SAR 1,154 before expansion costs. At the higher freight rate in the demo, that same expansion adds zero.
- **A different outcome.** In a fictional trial of the revised plan, the recorded gain is SAR 4,100 before fees, SAR 62 below forecast. CRR preserves the forecast and shows the difference for review.

[Compare allocations](docs/examples/network-planning.md) · [Inspect the revised quotes](docs/examples/quote-update.csv) · [Review pilot evidence](docs/examples/pilot-outcomes.md)

## Start with supply or demand

| Your question | What CRR evaluates |
|---|---|
| [Who could use this material?](docs/examples/recipient-discovery.md) | Candidate applications and recipients, with the evidence each match still needs |
| [What else could we buy?](docs/examples/resource-paths.md) | Alternative inputs against the buyer’s required functions, measurement methods and limits |
| [Where should we investigate?](docs/examples/saudi-market.md) | Saudi directory leads and historical market data, kept separate from supplier quotes |
| [Which terms could work for both sides?](docs/examples/opportunity-planner.md) | Yield, costs, break-even prices and the option to keep the current arrangement |

For example, a carbon producer specifies a 10% moisture ceiling. Date seeds measure 9% in the example. Olive pruning chips have no comparable reading. CRR recommends investigating the seeds and requesting evidence for the chips. A missing measurement never becomes a passing result.

The explorer covers **16 material examples**. Engineering tests exercise **12 network configurations**. Core decisions use explicit rules and decimal arithmetic. Optional AI assistance cannot approve a route, authorize a shipment or verify a reported outcome.

## Run the demo

**Explore without signing in.** Build a standalone copy of the illustrated
story and material explorer in English and Arabic. Use a fresh output
directory for each build.

```sh
uv sync --locked --extra dev
uv run --locked --extra dev python -m scripts.build_showcase .deploy/nazmak
uv run --locked --extra dev python -m http.server 8395 --bind 127.0.0.1 --directory .deploy/nazmak
```

Open the [story](http://127.0.0.1:8395/), [material explorer](http://127.0.0.1:8395/crr/demo/)
or [العربية](http://127.0.0.1:8395/ar/). Only the generated files belong on
a public static host. The [release guide](docs/programme/md022/PHASE-5.md)
covers verification, the private Nazmak account preview and rollback.

### Developer workspace on loopback

Use Python 3.12.16 and `uv` from a local checkout.

```sh
git clone https://github.com/RayAKaan/CRR.git
cd CRR
uv sync --locked --extra dev
uv run --locked --extra dev python -m scripts.recipient_demo
```

Open [English](http://127.0.0.1:8396/) or [العربية](http://127.0.0.1:8396/?ar=1). Drag the landscape or use the arrow keys on the playback bar. Choose **Explore materials** at any point to try another input or inspect the [illustrative percentages](docs/programme/md022/LIVING-LANDSCAPE.md). No sign-in is needed.

The [operator workspace](http://127.0.0.1:8396/workspace/login) uses temporary keys printed in your terminal. Keep them private. The default workspace is temporary. Add `--keep` to reuse the local demo database or `--monitor` to check saved plans every minute.

## Engineering evidence

| Question | Recorded result | Evidence |
|---|---|---|
| Do the economics agree with a separate calculation? | 832 numerical comparisons with zero recorded discrepancies across 1,000 synthetic cases | [Results](md020c_scenario_results.csv) · [Validation script](scripts/md020c_scenario_validation.py) |
| Does the planner find the best feasible combination? | 100 seeded networks of eight offers checked against exhaustive enumeration, including ties and reversed input order | [Network tests](tests/test_network_planning.py) |
| How fast was indexed retrieval? | 1.09 ms median and 1.57 ms p95 for a 50-record page at 100,000 records, over 20 repetitions on in-memory SQLite | [Benchmark](p20_performance_results.json) · [Method](scripts/p20_performance.py) |
| What passed at consolidation? | 3,436 tests passed, 35 skipped. The separate PostgreSQL job passed 27 checks. | [GitHub Actions run 52104774374](https://github.com/RayAKaan/CRR/actions/runs/52104774374) |

<details>
<summary>How to interpret the 1,000 cases and reproduce the checks</summary>

The [scenario manifest](md020c_scenario_manifest.json) covers ten material families using the same economic model. The dataset deliberately includes adverse conditions.

| Decision | Cases |
|---|---:|
| Alternative provides a gain | 529 |
| Retain the current route, including 36 ties | 303 |
| Reject for insufficient capacity or an expired offer | 117 |
| Abstain | 51 |

The 117 rejections and 51 abstentions have no numerical comparison. These counts describe the test design. They cannot estimate how frequently a real factory will find a profitable alternative. The retrieval benchmark measures a database operation only.

```sh
uv run --locked --extra dev pytest tests/test_showcase.py tests/test_network_planning.py tests/test_resource_paths.py tests/test_saudi_market.py -q
uv run --locked --extra dev pytest -ra
```

See the [CI workflow](.github/workflows/ci.yml) for the PostgreSQL environment and quality checks.

</details>

## Technical reference

CRR also defines a proposed protocol for describing resources, transformations, commitments and physical outcomes. The specification is project-defined. A proposed route, a commercial agreement and verified delivery are separate records.

[Specification index](docs/CRR_SPECIFICATION_INDEX.md) · [Protocol](docs/CRR_PROTOCOL_SPEC.md) · [Domain model](docs/CRR_DOMAIN_MODEL.md) · [API contract](docs/CRR_API_CONTRACT.md) · [Original technical overview](docs/technical-overview.md)
