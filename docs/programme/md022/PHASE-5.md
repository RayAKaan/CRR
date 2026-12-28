# MD-022 Phase 5 · CRR by Nazmak

Baseline `3587e63` includes the Phase 4 merge. This release separates the
anonymous demonstration from the invited synthetic workspace. Neither
authorizes real industrial records, trading, payments, orders or dispatch.

## Public demonstration

The public package contains only HTML and a header configuration. No account,
backend, API key, database, AI provider or browser storage is needed. It uses
the same engine-generated scenarios as the in-app story. It cannot read saved
work. Opening the demo on a new page restores the initial example.

Use the repository root, Python 3.12.16 and a clean output path.

```sh
uv sync --locked --extra dev
uv run --locked --extra dev python -m scripts.build_showcase .deploy/nazmak
uv run --locked --extra dev python -m scripts.build_showcase .deploy/nazmak --verify
uv run --locked --extra dev python -m http.server 8395 --bind 127.0.0.1 --directory .deploy/nazmak
```

The local server previews layouts only. For a release use the verified
directory or the extracted `nazmak-crr-demo` CI artifact from the exact
reviewed revision. Verify the extracted directory with the same command.
Check both CI jobs, including the independent PostgreSQL job. Never upload
the repository, the development server or a database to a static host.

| Route | Expected result |
| --- | --- |
| `/`, `/crr/` | Illustrated CRR by Nazmak story with motion controls |
| `/crr/demo/` | Open comparison with working controls and a return to the story |
| `/ar/`, `/ar/crr/`, `/ar/crr/demo/` | Arabic, RTL, same calculations |
| `/privacy/`, `/terms/` and their `/ar/` variants | Scope of this demonstration |
| `/workspace`, `/login`, `/docs`, `/v1/actors`, unknown paths | 404 |

The illustrative network date is fixed. At 12 tonnes, 11% fines and SAR 0.20
per tonne-km, largest-first yields SAR 4,162 and CRR yields SAR 4,508.
At 24 tonnes CRR yields SAR 5,662 before expansion costs. Check Reset, the
16 materials, evidence gaps and the separate pilot outcome. Do not present
these numbers as measured savings or a general competitor benchmark.

Before publication, confirm authority over the proposed host
`nazmak.runs-on.dev`, its DNS target and HTTPS certificate. Use directory
indexes and a real 404, without an SPA fallback. Check the actual host's
logging, retention and visible notices with the owner. Disable injected
analytics and script rewriting. For a host supporting
[Pages-style headers](https://developers.cloudflare.com/pages/configuration/headers/)
retain `_headers`. Otherwise apply its directives at the server. The
[script hash](https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Content-Security-Policy/script-src)
is computed from the exact embedded code. Verify the response headers,
language links and controls on the HTTPS origin before directing visitors
there. Roll back atomically to a previously verified directory and purge
cached pages. No workflow in this change publishes a site or changes DNS.

## Private evaluation

Use a **different, access-controlled HTTPS origin** for invited testers.
Follow [Phase 2](PHASE-2.md) for the Supabase test project, email code
templates, redirect URLs and the five identity settings. The preview uses
a dedicated SQLite fixture. Set `CRR_DATABASE_URL` to an absolute path such
as `sqlite:////srv/nazmak/private/preview.db` in a protected directory outside
the document root. Use the same environment for every command. No paid
providers or real customer data are required.

```sh
uv run --locked --extra dev python -m scripts.nazmak_preview init
uv run --locked --extra dev python -m scripts.nazmak_preview check
uv run --locked --extra dev python -m scripts.nazmak_preview serve --monitor
```

Run init once. It refuses existing files and creates no integration keys.
Check validates local configuration, the fixture marker, schema, actors
and membership issuer. It does not test provider connectivity. Serve binds
one process on loopback port 8396 with access logs disabled. Only trust the
local proxy. Require HTTPS, replace forwarded headers with the actual scheme
and client address, preserve Host and Origin, limit bodies to 1 MiB, enforce
rate limits on sign-in and email flows, and suppress sensitive logs. Keep the
private origin inaccessible to anonymous internet traffic. Do not point
Alembic, the developer launcher or a production database at this fixture.

Check `/health` and `/ready` through the proxy. The latter only checks database
reachability. Verify signup with an isolated test inbox. A verified user
without a membership must see pending access. Use the trusted CLI with the
verified subject UUID and a separate identity for each role.

```sh
uv run --locked --extra dev python -m scripts.nazmak_membership operator --subject <operator-uuid> --organization comparison-demo --actor operator --administrator nazmak-admin
uv run --locked --extra dev python -m scripts.nazmak_membership reviewer --subject <reviewer-uuid> --organization comparison-demo --actor reviewer --administrator nazmak-admin
```

Only one synthetic organization with two evaluation roles is provided.
Do not share identities or reassign a used actor to another person. Create
a fresh isolated fixture for another evaluation. Test both roles in separate
browser profiles. Exercise the [Phase 4 route](PHASE-4.md), including a
blocked quote, watch and independent review. Check date validity before
testing current offers. Monitoring is opt-in and rechecks operator authority
on each sweep. Use the same membership command with action `revoke` to end
local access. Check logout, expired sessions, disabled users, recovery,
MFA and any enabled OAuth callback against the actual test provider.

For rollback close proxy access, stop the process and revoke test access.
Keep each fixture with its matching build. Restore the previous build and
its isolated fixture only after checking memberships and revocations again.

## Engineering verification

The [release tests](../../../tests/test_nazmak_release.py) verify package
integrity, synthetic isolation, account-only startup, browser access,
script hashes and monitoring after revocation. The provider is simulated.
Edge checked the generated HTML in both languages at 320, 390, 768 and
1280 pixels. The checks exercised all 12 control combinations per frame,
dialog fit, reset, materials and close. This does not certify accessibility
or measure real industrial performance.

Use the [Phase 3 quality commands](PHASE-3.md), adding
`tests/test_nazmak_release.py` and `tests/test_migrations.py` to the focused
run and the three changed scripts to Ruff. Local Windows tests use the
external TestClient asyncio wakeup shim. CI runs standard pytest and the
PostgreSQL upgrade, downgrade, rebuild, model and concurrency checks.
No new schema migration or runtime dependency is needed.

Public release approval, domain and TLS checks, real provider verification,
hosting policy review and any future commercial authorization remain separate.
