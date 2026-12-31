"""Single-tenant synthetic staging on a dedicated, migrated PostgreSQL database."""

import argparse
import os
from datetime import UTC, datetime

from alembic.config import Config
from alembic.script import ScriptDirectory
from sqlalchemy import inspect, select
from sqlalchemy.engine import make_url

from crr import nazmak
from crr.database import make_engine
from crr.knowledge_model import PLATFORM_ORG
from crr.models import Base, Organization
from scripts import nazmak_preview
from scripts.recipient_demo import demo, seed_discovery, workspace


def settings():
    provider = nazmak.configuration()
    url = make_url(os.environ.get("CRR_DATABASE_URL") or "sqlite://")
    if (
        not provider
        or os.getenv("CRR_INVITED_PREVIEW") != "1"
        or os.getenv("CRR_INTELLIGENCE_TASKS_EVALUATED", "0") != "0"
        or url.drivername != "postgresql+psycopg"
        or url.database != "crr_invited_staging"
        or not url.username
        or not url.host
        or not url.port
        or url.query != {"sslmode": "verify-full"}
    ):
        raise RuntimeError("Expected dedicated TLS staging, invited accounts and offline intake.")
    return provider


def verify_schema(conn):
    heads = ScriptDirectory.from_config(Config("alembic.ini")).get_heads()
    versions = conn.exec_driver_sql("SELECT version_num FROM alembic_version").scalars().all()
    if len(heads) != 1 or versions != heads or conn.dialect.name != "postgresql":
        raise RuntimeError("Expected migrated PostgreSQL staging.")
    if conn.dialect.server_version_info[0] != 16:
        raise RuntimeError("This staging candidate targets PostgreSQL 16.")


def verify_platform(conn):
    # Migration q8f9a0b1c2d3 installs this reserved research owner.
    row = conn.execute(
        select(Organization.name, Organization.status).where(Organization.id == PLATFORM_ORG)
    ).one_or_none()
    if row != ("CRR platform research (source-attributed, unqualified)", "ACTIVE"):
        raise RuntimeError("Unexpected platform organization.")


def initialize(engine):
    # Seed only the dedicated empty schema. Never migrate or reseed on startup.
    with engine.begin() as conn:
        verify_schema(conn)
        tables = set(inspect(conn).get_table_names())
        if tables != set(Base.metadata.tables) | {"alembic_version"}:
            raise RuntimeError("Unexpected staging schema.")
        conn.exec_driver_sql("LOCK TABLE organizations IN ACCESS EXCLUSIVE MODE")
        verify_platform(conn)
        for table in Base.metadata.tables.values():
            query = table.select()
            if table is Organization.__table__:
                query = query.where(table.c.id != PLATFORM_ORG)
            if conn.execute(query.limit(1)).first() is not None:
                raise RuntimeError("Expected an empty staging database.")
        demo(conn, account_only=True)


def open_app(engine):
    app = workspace(engine)
    if not app.state.nazmak or not app.state.nazmak.preview:
        raise RuntimeError("Invited account mode required.")
    nazmak_preview.check_database(engine, app)
    seed_discovery(None, app, app.state.catalogue_development_tenant, datetime.now(UTC))
    nazmak_preview.protect(app)
    return app


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("init", "check", "serve"))
    parser.add_argument("--monitor", action="store_true")
    args = parser.parse_args()
    settings()
    engine = make_engine(os.environ["CRR_DATABASE_URL"])
    try:
        if args.command == "init":
            initialize(engine)
        app = open_app(engine)
    except Exception:
        engine.dispose()
        raise
    nazmak_preview.run(engine, app, args)


if __name__ == "__main__":
    main()
