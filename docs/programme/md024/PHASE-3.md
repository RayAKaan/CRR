# MD-024 Phase 3 · Private release candidate

**Hold invitations and public rollout.** This candidate is for the isolated synthetic workspace. A passing CI run does not authorize a deployment or a real material transaction.

## Release procedure

1. Identify the immutable candidate and previous working revision. Require successful Linux tests, migrations in both directions, PostgreSQL integrity, restore and invited session checks on the candidate. Download the verified standalone site artifact separately. It contains no account endpoints.
2. Use a private staging hostname and an organization-controlled TLS certificate. Never point the public Nazmak name at this preview. Review deploy/preview.nginx.conf.example and replace the host, certificate locations and access rules. Keep access restricted to approved operators. Test configuration before reload. Use a single app process on loopback. Do not log authorization headers, cookies, codes or callback query parameters.
3. Create a dedicated PostgreSQL 16 database named crr_invited_staging with a separate migration owner and a restricted runtime role. Set the trusted root certificate on the host. Supply the following through the host secret manager. Keep secrets outside Git and shell history.

| Setting | Required value |
| --- | --- |
| CRR_DATABASE_URL | postgresql+psycopg URL with explicit host, port, staging database and only sslmode=verify-full in the query |
| CRR_PUBLIC_ORIGIN | Exact private HTTPS origin |
| CRR_AUTH_MODE | supabase |
| CRR_SUPABASE_URL | Approved staging project URL |
| CRR_SUPABASE_PUBLISHABLE_KEY | Publishable key for that project |
| CRR_INVITED_PREVIEW | 1 |
| CRR_GOOGLE_LOGIN | 0 unless the provider and exact callback were tested |
| CRR_INTELLIGENCE_TASKS_EVALUATED | 0 |

4. Run from the repository root with the pinned dependencies. Apply migrations as the migration owner to a new empty staging database. Verify the database name independently before running migrations. Initialize the fixture once with a role allowed to lock the organizations table. Never initialize on restart. Limit the service role to the table and sequence privileges needed by the app and deny DDL. Recheck with the service identity.

```sh
uv sync --locked
uv run --locked alembic upgrade head
uv run --locked alembic check
uv run --locked python -m scripts.invited_postgres init
uv run --locked python -m scripts.invited_postgres check
uv run --locked python -m scripts.invited_postgres serve --monitor
```

5. Register only verified staging identities through scripts.nazmak_membership using comparison-demo, the appropriate operator or reviewer actor, and nazmak-admin. Use distinct subjects. Verify login, denial of an unbound subject, recovery, second factor, expiry, revocation, organization isolation and reviewer separation on the private host. The read-only probe checks provider settings, not email delivery. Do not use customer data.
6. Generate the observation worksheet with `python -m scripts.preview_study template study.csv`. Follow docs/programme/md023/STUDY.md with five suppliers, five buyers and five reviewers. Record both versions for each participant, observed language, device, completion, mistakes and timing. Never fabricate missing observations. Keep this worksheet private.
7. Run `python -m scripts.staging_probe --max-p95-ms "$APPROVED_BUDGET_MS" --study study.csv` from the approved network. Review every hold, sample count and device latency. Five cold HTTPS requests per path are a smoke check. Perform representative load, touch, keyboard and screen reader checks separately. Monitor health and readiness outside the app, page the operator on persistent failures and monitor disk, error rate and database pool pressure. Record named ownership and response times before invitations.
8. Rehearse a backup and restore on an isolated target with PostgreSQL 16 tools. Record snapshot time, restore time, data loss window, counts, receipts, outbox and ownership checks. CI uses the PostgreSQL service container for both utilities. The original snapshot and count assertions remain in force. Do not restore over the running database.

## Rollback

Deny ingress first. Stop the monitor and the process. Preserve the failing revision, redacted evidence and a protected database snapshot. If a known compatible revision exists, start it against a restored isolated copy, invalidate old sessions and verify readiness, access boundaries and sample consistency before switching traffic. Phase 2 uses a separate SQLite launcher. Never point it at the PostgreSQL database or overwrite a newer database with a previous fixture. When no compatible rollback exists, leave access closed and restore only the previous verified public static artifact. Require a separate release decision before reopening.

Record CI URLs, candidate and rollback IDs, operator sign-off, provider checks, observation report, approved latency and recovery budgets and actual measurements. None are implied by this procedure.

## Engineering evidence

The Windows rehearsal used Python 3.12.16, SQLite 3.53.1 and the locked project environment. Run Ruff check and format on src and tests, the CI mypy scope and git diff --check. The initial local run of the staging, study, account, journey and intake tests passed 42 with the PostgreSQL test deferred to CI. The follow-up staging and preview run passed 10 with the same deferral. TestClient emitted a deprecation warning. An in-process polling loop was used because the sandbox blocks Windows asyncio socket pairs.

Edge checked 176 English and Arabic frames and 216 offline submissions without failures. The public build verified 12 files. Across 30 warm TestClient requests per route, local p95 was 17.63 ms for readiness, 21.46 ms for the English demo, 76.91 ms for Arabic, 19.45 ms for login and 19.45 ms for the workspace redirect. These timings exclude TLS, real authentication and rendering.

The first Phase 3 CI run restored the database with PostgreSQL 16.16 tools but the new staging test rejected the research organization seeded by migration q8f9a0b1c2d3. The revised initializer verifies its exact ID, name and status, rejects other pre-existing data and refuses reseeding. Startup also rejects extra organizations, actors outside the preview and changes to the reserved organization. Check the current branch run for final CI results.
