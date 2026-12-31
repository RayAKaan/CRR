"""Private synthetic evaluation only. Run behind a trusted local HTTPS proxy."""

import argparse
import os
from datetime import UTC, datetime
from pathlib import Path

import uvicorn
from fastapi import Request, Response
from sqlalchemy import inspect, select
from sqlalchemy.engine import make_url

from crr import accounts, identity, nazmak
from crr.database import make_engine
from crr.knowledge_model import PLATFORM_ORG
from crr.models import Actor, APIKey, Base, Membership, Organization
from scripts.recipient_demo import demo, seed_discovery, workspace

# Distinct from the development workspace. Never upgrade or rotate developer keys here.
MARKER = 0x4E5A4D35
PUBLIC = {"/", "/crr", "/crr/demo", "/health", "/ready", "/favicon.ico"}
ACCOUNT = accounts.ROUTES | {"/auth/factor"}


def settings():
    provider = nazmak.configuration()
    if not provider:
        raise RuntimeError("Nazmak Supabase settings are required.")
    url = make_url(os.environ.get("CRR_DATABASE_URL") or "sqlite://")
    path = Path(url.database or "")
    if (
        url.drivername != "sqlite"
        or url.query
        or url.host
        or not path.is_absolute()
        or path.is_symlink()
        or path.suffix != ".db"
    ):
        raise RuntimeError("Use an absolute SQLite URL for a dedicated .db fixture.")
    if os.environ.get("CRR_INTELLIGENCE_TASKS_EVALUATED", "").lower() in {"1", "yes", "true"}:
        raise RuntimeError("External intelligence is outside this preview.")
    return provider, path


def initialize():
    _, path = settings()
    # Exclusive creation. The operator can inspect an interrupted build separately.
    path.touch(mode=0o600, exist_ok=False)
    engine = make_engine(os.environ["CRR_DATABASE_URL"])
    try:
        demo(engine, account_only=True)
        with engine.begin() as conn:
            conn.exec_driver_sql(f"PRAGMA application_id={MARKER}")
    finally:
        engine.dispose()


def check_database(engine, app):
    org = app.state.catalogue_development_tenant
    expected = {org}
    with engine.connect() as conn:
        if conn.dialect.name == "sqlite":
            if conn.exec_driver_sql("PRAGMA application_id").scalar() != MARKER:
                raise RuntimeError("Expected a Nazmak preview fixture.")
        elif conn.dialect.name == "postgresql":
            from scripts.invited_postgres import verify_platform, verify_schema

            verify_schema(conn)
            verify_platform(conn)
            expected.add(PLATFORM_ORG)
        else:
            raise RuntimeError("Unsupported preview database.")
        schema = inspect(conn)
        for name, table in Base.metadata.tables.items():
            if not schema.has_table(name) or set(table.columns.keys()) != {
                c["name"] for c in schema.get_columns(name)
            }:
                raise RuntimeError("Preview schema mismatch. Prepare a new fixture.")
    with app.state.session_factory() as db:
        if (
            db.scalar(select(APIKey.id).limit(1)) is not None
            or set(db.scalars(select(Organization.id))) != expected
            or db.scalar(select(Actor.id).where(Actor.organization_id != org).limit(1)) is not None
            or not all(
                identity.active(db, org, k) for k in ("nazmak-admin", "operator", "reviewer")
            )
        ):
            raise RuntimeError("Expected the isolated account-only organization.")
        for member in db.scalars(select(Membership)):
            if member.issuer != app.state.nazmak.url or member.organization_id != org:
                raise RuntimeError("Membership does not belong to this preview.")


def protect(app):
    from crr.industrial_source_workspace import IMPORT_SCRIPT as sources
    from crr.recipient_workspace import IMPORT_SCRIPT as quotes
    from crr.showcase import render, script_source

    story = render(accounts=True).split("<script>", 1)[1].split("</script>", 1)[0]
    scripts = " ".join(script_source(code) for code in (story, quotes, sources))
    origin = app.state.nazmak.origin

    @app.middleware("http")
    async def browser_only(request: Request, call_next):
        path = request.scope["path"]
        if str(request.base_url).rstrip("/") != origin:
            return Response(status_code=403)
        if not (path in PUBLIC | ACCOUNT or path == "/workspace" or path.startswith("/workspace/")):
            return Response(status_code=404)
        if request.method not in {"GET", "HEAD", "POST"}:
            return Response(status_code=405)
        if request.method == "POST":
            if request.headers.get("origin") != origin:
                return Response(status_code=403)
            # Also enforce a request limit at the reverse proxy.
            size = request.headers.get("content-length", "")
            if not size.isascii() or not size.isdecimal() or len(size) > 7 or int(size) > 1048576:
                return Response(status_code=413)
        response = await call_next(request)
        response.headers["Strict-Transport-Security"] = "max-age=86400"
        response.headers["Cache-Control"] = "no-store"
        response.headers["Referrer-Policy"] = "same-origin"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Permissions-Policy"] = "microphone=(), camera=(), geolocation=()"
        response.headers.setdefault(
            "Content-Security-Policy",
            f"default-src 'none'; script-src {scripts}; style-src 'unsafe-inline'; "
            "img-src 'self' data:; form-action 'self'; base-uri 'none'; frame-ancestors 'none'",
        )
        return response


def open_preview():
    provider, path = settings()
    if not path.is_file():
        raise RuntimeError("Initialize the Nazmak preview first.")
    engine = make_engine(os.environ["CRR_DATABASE_URL"])
    try:
        app = workspace(engine)
        if not app.state.nazmak or app.state.nazmak.origin != provider.origin:
            raise RuntimeError("Expected Nazmak account mode.")
        check_database(engine, app)
        seed_discovery(None, app, app.state.catalogue_development_tenant, datetime.now(UTC))
        protect(app)
        return engine, app
    except Exception:
        engine.dispose()
        raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("init", "check", "serve"))
    parser.add_argument("--monitor", action="store_true", help="Recheck watched plans each minute")
    args = parser.parse_args()
    if args.command == "init":
        initialize()
    engine, app = open_preview()
    run(engine, app, args)


def run(engine, app, args):
    try:
        if args.command == "serve":
            if args.monitor:
                from crr.network_operations import install_monitor

                install_monitor(app)
            uvicorn.run(
                app,
                host="127.0.0.1",
                port=8396,
                access_log=False,
                proxy_headers=True,
                forwarded_allow_ips="127.0.0.1",
                ws="none",
            )
        else:
            print("Synthetic fixture and local settings verified. Provider connectivity untested.")
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
