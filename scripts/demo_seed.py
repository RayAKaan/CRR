"""MD008-I helper: seed a disposable synthetic demo environment (SQLite by default).

Creates a demo tenant with a deterministic demo API key and loads the preset
synthetic datasets. Demo-only credential: the printed token is meant for local
disposable demos and must never be used against a real deployment.

Usage:
    CRR_DATABASE_URL=sqlite:///./crr-demo.db python scripts/demo_seed.py
    CRR_DATABASE_URL=sqlite:///./crr-demo.db uvicorn crr.api:app --host 0.0.0.0 --port 8000
"""

from __future__ import annotations

import argparse
import hashlib
import os
from datetime import UTC, datetime
from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

from crr.knowledge import load_synthetic_fixtures
from crr.models import Actor, APIKey, Base, Organization
from crr.workspace_api import PRESET_DATASETS, _seed_preset

DEMO_TOKEN = "crr_demo_synthetic_only"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--database-url", default=os.getenv("CRR_DATABASE_URL", "sqlite:///./crr-demo.db")
    )
    parser.add_argument("--org-id", default="demo_org")
    # MD009 Checkpoint 03: engine type alone is not proof of disposability. Refuse to
    # touch an existing non-empty SQLite file (it may be an arbitrary existing database).
    parser.add_argument(
        "--allow-existing",
        action="store_true",
        help="allow seeding into an existing non-empty SQLite file (NOT recommended)",
    )
    args = parser.parse_args()
    if not args.database_url.startswith("sqlite://"):
        raise SystemExit("Refusing to seed a non-disposable database; use sqlite:/// for demos.")
    db_file = args.database_url.replace("sqlite:///", "", 1)
    if (
        not args.allow_existing
        and db_file not in (":memory:", "")
        and Path(db_file).exists()
        and Path(db_file).stat().st_size > 0
    ):
        probe = create_engine(args.database_url, connect_args={"check_same_thread": False})
        with probe.connect() as connection:
            tables = (
                connection.execute(text("SELECT name FROM sqlite_master WHERE type='table'"))
                .scalars()
                .all()
            )
        if tables:
            raise SystemExit(
                f"Refusing to seed into existing non-empty SQLite database {db_file!r} "
                f"({len(tables)} tables present). Use a fresh file or pass --allow-existing "
                "only for a database you have verified is disposable."
            )

    command.upgrade(Config("alembic.ini"), "head")
    engine = create_engine(args.database_url, connect_args={"check_same_thread": False})
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, expire_on_commit=False)
    now = datetime.now(UTC)
    with factory.begin() as session:
        if session.get(Organization, args.org_id) is None:
            session.add(
                Organization(
                    id=args.org_id,
                    name="Synthetic demo tenant",
                    status="ACTIVE",
                    created_at=now,
                )
            )
            session.flush()
            session.add(
                Actor(
                    id=f"act_{args.org_id}",
                    organization_id=args.org_id,
                    name="Demo admin",
                    role="ORG_ADMIN",
                    active=True,
                    created_at=now,
                )
            )
            session.flush()
            session.add(
                APIKey(
                    id=f"key_{args.org_id}",
                    organization_id=args.org_id,
                    actor_id=f"act_{args.org_id}",
                    secret_hash=hashlib.sha256(DEMO_TOKEN.encode("utf-8")).hexdigest(),
                    scopes=["admin:*"],
                    revoked=False,
                    created_at=now,
                )
            )
    with factory.begin() as session:
        fixtures = load_synthetic_fixtures(session, args.org_id, f"act_{args.org_id}")
        print(f"synthetic knowledge fixtures (NOT ADMITTED, demo only): {', '.join(fixtures)}")
        for key in PRESET_DATASETS:
            created = _seed_preset(session, args.org_id, key)
            print(f"dataset {key}: {', '.join(created) or 'already present'}")
    print(f"demo tenant: {args.org_id}")
    print(f"demo API key (synthetic demo only, disposable env): {DEMO_TOKEN}")
    print("sign in at /workspace/login with this key")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
