# MD-024 Phase 2 · Intelligent workspace

31 December 2026 · Invited synthetic preview · Built on Phase 1

## Try the workflow

1. In Cases, paste the three lines below. Check the extracted quantity, batch and location before saving corrections. Use Find inputs to switch to the buyer workflow.

   ```text
   I have 3200 kg of crushed concrete
   Batch: A-12
   Site: Riyadh
   ```

2. Choose the matching sample explicitly. Jev keeps the original description and reading lines for comparison. A single labeled batch or site can prefill a draft. Repeated labels stay unresolved. Measurements in the description never overwrite the evidence. Opportunities are ordered by readiness, conflict count and missing evidence. The action beside each result describes what to confirm.
3. For an organization batch, check recipients against shared demand. Within each page, fewer blockers come first and earlier closing times break ties. Unchanged form indices bind terms to the original site and revision. This order does not estimate profit or authorize shipment.
4. Open Network. Follow the supplier, processor and buyer for each selected quote. The map shows input tonnes, downside usable output and combined route gain. Compare base and downside gain for the same selection. Stress change equals downside minus base. A capacity scenario remains a separate experiment.
5. Save a plan and change a quote or capacity. Check route changes, exclusions, expiring quotes, lower value and expansion opportunities against the reference. Open Reviews after reporting a trial. The net difference subtracts the original forecast from the reported amount after costs. Pending records stay outside accepted totals. Independent review remains mandatory.

## Optional local assistance

The default path uses deterministic extraction and screening in both languages. No model download, hosted service or customer API key is required. A deployment administrator may set CRR_SAMPLE_ADVISOR_ACTOR to the exact actor ID of one authorized operator in the synthetic development tenant before startup. Leave it unset to keep this permission off. The grant only applies to the invited paths page and draft submission. The general hint endpoint and reviewers receive no additional permission.

For an owned sample draft at its current revision, the explicit button requests discovery focus for material or inverse discovery for demand. The existing advisory service checks model admission, load state, tenant policy and budget. The only model input is the bundled profile title. No draft text, quote, location or customer identity enters that input. The response cannot update evidence, scores, selections or authorization. Unavailable or abstaining providers leave the deterministic result visible. No live Laya inference was activated or verified.

## Withdrawal

Unset the optional actor setting and restart to remove the advisory permission. Disable the existing invited preview or redeploy Phase 1 to withdraw this interface. There is no schema migration. Existing draft values are retained.

## Verification

Windows, Python 3.12.16, SQLite 3.53.1, pytest 9.2.0, Ruff 0.17.6 and mypy 2.4.1. The Phase 1 in-process polling loop was used for pytest because the sandbox blocks the Windows asyncio socket pair. Application runtime and database settings were unchanged.

- Ran pytest with -q --tb=short and disposable database directories. Disk exhaustion interrupted earlier runs. An initial test fixture patched the Starlette state twice and failed to restore the preview environment. Assigning the setting on the disposable test app fixed teardown. Final runs covered 180 unique tests with zero failures. TestClient emitted a deprecation warning.
- The first group passed 61 tests across intelligent workspace, Nazmak and release, customer journey, guided intake, preview readiness and the industrial sources planner tenant test. The second passed 119 across decision workspace, network planning, recipient discovery and comparison, remaining industrial sources, MD-022 routes, MD-023 inventory, workspace i18n and showcase. The already-passed planner test was deselected in this group.
- Headless Edge ran the test_preview_readiness fixtures at 320, 390, 768 and 1280 pixels in English and Arabic. All 176 frames, 1,400 controls and 216 offline submissions passed the automated checks.
- Ruff check and format covered 288 files under src and tests. The CI mypy command passed for 28 files. Git whitespace checks passed.
- These are targeted checks. The full repository suite, live identity service, local model execution, PostgreSQL recovery and field results remain outside this verification.
