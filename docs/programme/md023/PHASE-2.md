# MD-023 Phase 2 · Invited CRR experience

Baseline `1e0ca11` on main. This preview is limited to the synthetic recipient demo.
It introduces no schema, external library, commercial decision or deployment.

## Open the preview

On a private evaluation host configured for [Nazmak accounts](../md022/PHASE-2.md),
set `CRR_INVITED_PREVIEW=1` **before** starting the app. Use a pre-provisioned test
identity with a separate, active organization grant. Keep self-registration off
at the provider for an invitation-only evaluation. Enable Google only if its
provider access policy has been checked. Email code requests on this path set
`create_user` to false for both tabs. Identity verification alone grants no access.

```powershell
$env:CRR_INVITED_PREVIEW = "1"
uv run --locked --extra dev python -m scripts.recipient_demo --keep
```

Use the configured HTTPS origin. The default API host and public static files
do not mount the private case. A missing identity provider prevents preview startup.
Set the flag to `0` and restart to restore the previous account experience.
Existing accounts, saved work, developer API integrations and grants are unchanged.

## Acceptance walk

- Visit `/crr` and choose **Try CRR**. The example sheet opens without credentials.
  Choose **Compare costs** then **Continue in CRR**. No identifying or industrial
  content is transferred from the public experience.
- Sign in with an invited work email. Try resend, correction and language change.
  For provisioned accounts, password, recovery, Google and second factor continue
  to use the existing provider boundary. Check the pending state with an identity
  that has no organization grant.
- Inspect the concrete case. The extra fee gives approximately 5% buyer savings.
  Remove it for approximately 20%. The supplier's projected 38% increase uses a
  different baseline. Never add those percentages.
- Choose 13% or no test. The application withholds the estimate and next network
  submission. Restore the sample, switch languages and open the cost details.
  Check network capacity or edit route terms. Both paths retain the chosen fee.
- Return to Home. Recent saved assessments and watched plans stay scoped to the
  actor and organization. Reviewers can reach review work first. More tools
  preserves specialist controls. The example creates no saved case.
- Repeat on a narrow viewport with motion disabled using Tab, Shift+Tab, Enter
  and Space. Confirm visible focus, Arabic direction, meaningful headings,
  equivalent units and the presence of the selected state.

## Boundaries

The server accepts only known return names. The six example combinations use
fixed reading and dispatch choices. Unknown destinations fall back to Home.
An expired network handoff returns to the matching read-only example for a fresh
decision. No submitted form is replayed. Other specialist tools can return to
their named entry pages. Arbitrary record references, unsent edits and raw query
strings are never stored in a sign-in URL. Draft recovery belongs to Phase 3.

The original example and simulated readings are isolated in memory. The planner
and network service enforce scopes independently. Forecasts come from the
existing solver using the fixture date. Quality conflicts and missing evidence
have separate explanations. No estimate is operational clearance.

## Verification record

Local Windows tooling used Python 3.12.16, SQLite 3.53.1, uv 0.13.7, pytest 9.2,
Ruff 0.17.6 and mypy 2.4.1. The existing Windows test runner supplied its
asyncio wake-up adapter outside the checkout. The local commands used the
locked development environment with `--no-sync`.

```sh
uv run --locked --extra dev ruff check src tests
uv run --locked --extra dev ruff format --check src tests
uv run --locked --extra dev mypy src/crr/domain src/crr/models.py src/crr/schemas.py src/crr/unit_registry.py src/crr/database.py src/crr/bootstrap.py
uv run --locked --extra dev pytest tests/test_nazmak.py tests/test_workspace_journeys.py tests/test_nazmak_release.py tests/test_showcase.py tests/test_md023_inventory.py
uv run --locked --extra dev python -m scripts.build_showcase ../demo
uv run --locked --extra dev python -m scripts.build_showcase ../demo --verify
uv run --locked --extra dev python -m scripts.check_story ../demo ../check.html
git diff --check
```

The initial opt-out assertion matched a JavaScript string. The regression now
checks the actual link markup. A broader run hit SQLite disk exhaustion while
creating disposable fixtures (2,264 passed, four failed, nine errors).
After temporary profile cleanup, the complete selection passed 2,277 tests.
The final focused selection passed 37 tests. Starlette emitted its existing
TestClient deprecation warning. All four new assets are in package data.

Edge checked 72 account and workspace layouts across two languages at 320,
390, 768 and 1280 CSS pixels. The static package passed the 24-frame browser
harness, 384 material selections and 336 keyboard positions. These checks used
synthetic fixtures and a local identity double. They do not establish real
email delivery, provider configuration, physical device compatibility,
screen-reader usability, human comprehension or production readiness.
