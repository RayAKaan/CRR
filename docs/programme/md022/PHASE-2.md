# Nazmak accounts for CRR · MD-022 Phase 2

The engineering baseline is `f838730`. The intended audience is a synthetic
evaluation team. Live identity infrastructure, customer data and publication
are outside the evidence in this change.

## Sign in

The account mode adds the following routes to the development inventory.
Existing CRR service keys still authenticate REST clients independently.

| Route | Purpose |
| --- | --- |
| GET and POST `/login`, `/signup` | Email code, optional password sign-in and registration |
| POST `/auth/verify` | Verify email code and optionally set or reset a password |
| POST `/auth/google`, GET `/auth/callback` | Google via Supabase PKCE |
| POST `/auth/factor` | Complete an already enrolled authenticator challenge |
| GET `/app`, `/app/crr` | Return to the workspace |
| GET `/settings`, POST `/logout` | See organization and role, end the local session |

Visitors can still open the public synthetic story in the recipient demo.
Existing workspace login links map to an allowlisted destination. The old
operator form and its POST are unavailable in Supabase mode. A legacy sign-out
link leads to the account page for POST confirmation. No API or AI credentials
are requested from customers.

## Configuration for a private evaluation

Use a separate, disposable Supabase project. Keep settings out of Git.
The application expects all of the following in the server environment.

| Variable | Value |
| --- | --- |
| `CRR_AUTH_MODE` | `supabase` |
| `CRR_SUPABASE_URL` | `https://<project-ref>.supabase.co` |
| `CRR_SUPABASE_PUBLISHABLE_KEY` | Project publishable key beginning with `sb_publishable_` |
| `CRR_PUBLIC_ORIGIN` | Exact HTTPS origin with no path, for example `https://nazmak.runs-on.dev` only after domain control and TLS are verified |
| `CRR_GOOGLE_LOGIN` | `0` by default. Set `1` only after configuring Google in Supabase |

Partial configuration fails startup. With these settings absent the historical
local operator mode remains available. Never expose that mode publicly.

1. Set up the Supabase email provider with confirmation enabled, a test inbox
   and email templates that send `{{ .Token }}` for both signup and passwordless
   login. Verify delivery, expiry and rate limits. Enter the email code before
   choosing a new password. Use that same flow to recover an account.
2. For Google, register the Supabase callback with Google and allow the exact
   application origin plus `/auth/callback` in Supabase. Keep provider secrets
   at the provider. Enroll TOTP in the provider separately if desired.
3. For a migration-managed database run `alembic upgrade head` using its explicit
   `CRR_DATABASE_URL`. For the standalone synthetic fixture use
   `python -m scripts.recipient_demo --keep` instead. The fixture uses its own
   SQLite schema at `~/.crr-source-demo/workspace.db` and creates the synthetic
   administrator in account mode. Point the membership command at that same
   absolute SQLite path using `CRR_DATABASE_URL`. Never migrate the fixture as
   though it were an empty Alembic database.
4. Use a trusted HTTPS reverse proxy to the loopback server. Preserve the
   original host and scheme and strip untrusted forwarding headers. Disable
   request-body, query-string and credential logging, especially at the callback.
5. After confirming the test user's identity, obtain their UUID from the
   configured Supabase project. A trusted database operator may run the following
   command in the project environment. Supply the UUID in place of SUBJECT_UUID.

```sh
python -m scripts.nazmak_membership operator --subject SUBJECT_UUID --organization comparison-demo --actor operator --administrator nazmak-admin
```

Use `reviewer` for both role and actor with a different verified UUID. Use
`revoke` as the action with the original actor to end access. The command
requires local database privileges. The administrator argument attributes
the change to an existing, separate organization administrator. It is not
a remote authentication mechanism. Validate that grant, duplicate grant,
revocation and regrant produce the expected audit records and that the
original session cannot be reused.

## Authorization and limits

- Server-side Supabase user lookup requires a confirmed, nonanonymous subject.
  Only an explicit issuer and subject binding can access a CRR organization.
  User metadata, email domain and client-provided roles never create grants.
  One organization and actor per identity are supported. Changes of role
  require revocation followed by an explicit grant.
- The server stores session digests. Account cookies are Secure, HttpOnly,
  SameSite=Lax and host-only. Account sessions expire within one hour or the
  provider token lifetime, whichever is shorter. Sign-out is local to this
  browser. Provider-only revocation may take until expiry to take effect.
  Revoke CRR membership for immediate local removal. Development sessions
  also check the API key's rotation, expiry and revocation on each request.
- The single-process TOTP continuation holds the provider access token in
  server memory only. It expires after three minutes, is consumed once and is
  cleared on restart. Use one process for this evaluation. Shared challenge
  storage and distributed throttling are required before scaling out.
- Actor and organization activity are checked on every protected workspace
  request. REST authentication and synthetic reviewer gates remain separate.
  Signup does not confer access or any operational authority.

## Evidence and rollback

Windows Python 3.12.16, SQLite 3.53.1, FastAPI 0.166.0, SQLAlchemy 2.1.10,
Alembic 1.20.1, pytest 9.2.0, Ruff 0.17.6 and mypy 2.4.1. The locked local
environment used the external Windows asyncio wakeup shim for TestClient.
CI runs unmodified pytest and PostgreSQL. No new runtime dependencies.

```sh
uv run --locked --extra dev ruff check src tests
uv run --locked --extra dev ruff format --check src tests
uv run --locked --extra dev mypy src/crr/domain src/crr/models.py src/crr/schemas.py src/crr/unit_registry.py src/crr/database.py src/crr/bootstrap.py
uv run --locked --extra dev pytest tests/test_nazmak.py tests/test_workspace*.py tests/test_md014_security_fixes.py tests/test_industrial_sources.py tests/test_recipient_comparison.py tests/test_showcase.py tests/test_migrations.py tests/test_md022_routes.py
git diff --check
```

The isolated SQLite upgrade, downgrade to `x1c2d3e4f5a6` and re-upgrade reached
`y2d3e4f5a6b7`. Downgrade drops memberships and sessions. Back up any needed
bindings first and remove external access before reverting the application.
The CLI grant/revoke smoke test used synthetic UUIDs. Edge inspection covered
English and Arabic forms. The OTP field regression checks the rendered numeric
pattern. Provider traffic was simulated. Before activating any deployment,
test real test-inbox delivery, Google consent and callback, password change,
TOTP, expiry, disabled accounts and logout against an isolated HTTPS environment.

References reviewed 2026-12-28 for this adapter include the
[Supabase email OTP guide](https://supabase.com/docs/guides/auth/auth-email-passwordless),
[PKCE flow](https://supabase.com/docs/guides/auth/sessions/pkce-flow),
[Auth API schema](https://github.com/supabase/auth/blob/master/openapi.yaml)
and [OWASP session guidance](https://cheatsheetseries.owasp.org/cheatsheets/Session_Management_Cheat_Sheet.html).
