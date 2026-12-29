"""Run the two-role demonstration on loopback with an optional reusable synthetic database."""

import argparse
import os
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from hashlib import sha256
from pathlib import Path
from secrets import token_urlsafe
from tempfile import TemporaryDirectory

import uvicorn
from sqlalchemy import inspect
from sqlalchemy.orm import sessionmaker

from crr.api import create_app
from crr.database import make_engine
from crr.demand_model import Demand
from crr.intelligence_model import IntelligenceBudget
from crr.models import Actor, APIKey, Base, Organization
from crr.recipient_api import REVIEW, WRITE


def seed_discovery(db, app, org, now):
    """Disposable demand declarations. No prices, approvals or contact details."""
    examples = []
    for family, state, form, sites in (
        (
            "agricultural_byproducts",
            "date_seed",
            "whole",
            [
                ("Desert Carbon", "Carbon feedstock", "12000"),
                ("Oasis Materials", "Composite filler", "10000"),
                ("Small Kiln", "Carbon feedstock", "4000"),
            ],
        ),
        (
            "paper",
            "corrugated",
            "bales",
            [("Mill A", "Pulp", "15000"), ("Mill B", "Pulp", "10000")],
        ),
        ("metal", "aluminium", "offcuts", [("Foundry", "Remelting", "18000")]),
    ):
        examples.append(
            dict(family=family, subfamily=state, grade="A", physical_form=form, tonnes="10")
        )
        if db is None:
            continue
        for index, (recipient, application, kg) in enumerate(sites):
            code = f"demo-{state}-{index}"
            profile = {
                "recipient": recipient,
                "site": ["North", "East", "West"][index],
                "application": application,
                "specification": "REV1",
                "reference": code,
                "family": family,
                "grade": "A",
                "physical_form": form,
                "property_code": "moisture",
                "unit": "percent",
                "method": "M1",
                "bound": "max",
                "limit": "8",
            }
            if family == "metal":
                profile.update(property_code="purity", method="P1", bound="min", limit="98")
            db.add(
                Demand(
                    id=code,
                    organization_id=org,
                    required_state=state,
                    quantity_min_value=Decimal("1000"),
                    quantity_target_value=Decimal(kg),
                    quantity_max_value=Decimal(kg),
                    remaining_quantity_value=Decimal(kg),
                    unit="kg",
                    unit_registry_version=app.state.unit_registry.version,
                    status="ACTIVE",
                    timing_start=now - timedelta(days=1),
                    timing_end=now + timedelta(days=14),
                    location_constraints={},
                    pricing_constraints={},
                    certifications=[],
                    regulatory_constraints={},
                    substitutions=[],
                    recurrence={},
                    quality_requirements={"required_keys": [profile["property_code"]]},
                    version=1,
                    created_by="operator",
                    created_at=now,
                    updated_at=now,
                    provenance={
                        "source_type": "SYNTHETIC",
                        "share_for_recipient_comparison": True,
                        "recipient_discovery_v1": profile,
                    },
                )
            )
    app.state.discovery_examples = examples


def workspace(engine):
    sessions = sessionmaker(bind=engine, expire_on_commit=False)
    org = "comparison-demo"
    app = create_app(
        sessions,
        catalogue_development_tenant=org,
        verification_development_tenant=org,
        synthetic_reviewers=frozenset({"reviewer"}),
    )
    app.state.network_plans = {org: "team"}
    return app


def demo(engine, *, resume=False, account_only=False):
    app = workspace(engine)
    sessions = app.state.session_factory
    org = app.state.catalogue_development_tenant
    if account_only and (not app.state.nazmak or resume):
        raise RuntimeError("Use a new account-only fixture with Nazmak authentication.")
    if not resume:
        Base.metadata.create_all(engine)
    else:
        from crr.models import BrowserSession, Membership

        Base.metadata.create_all(engine, tables=[Membership.__table__, BrowserSession.__table__])
    now = datetime.now(UTC)
    keys = {}
    with sessions.begin() as db:
        if not resume:
            db.add(Organization(id=org, name="Synthetic mill", status="ACTIVE", created_at=now))
            db.flush()
        if app.state.nazmak and not db.get(Actor, "nazmak-admin"):
            db.add(
                Actor(
                    id="nazmak-admin",
                    organization_id=org,
                    role="ORG_ADMIN",
                    name="Synthetic administrator",
                    active=True,
                    created_at=now,
                )
            )
            db.flush()
        for actor, scopes in (
            ("operator", WRITE | {"intelligence:advise"}),
            ("reviewer", REVIEW | {"demands:write"}),
        ):
            if not account_only:
                keys[actor] = token_urlsafe(32)
            if resume:
                key = db.get(APIKey, actor)
                if (
                    key is None
                    or key.organization_id != org
                    or key.actor_id != actor
                    or key.revoked
                ):
                    raise RuntimeError("Unexpected demo identity. Refusing to rotate keys.")
            else:
                db.add(
                    Actor(
                        id=actor,
                        organization_id=org,
                        name=actor,
                        role="OPERATOR",
                        active=True,
                        created_at=now,
                    )
                )
                db.flush()
                if account_only:
                    continue
                key = APIKey(
                    id=actor,
                    organization_id=org,
                    actor_id=actor,
                    scopes=sorted(scopes | {"demands:read"}),
                    created_at=now,
                )
                db.add(key)
            key.secret_hash = sha256(keys[actor].encode()).hexdigest()
            key.expires_at = now + timedelta(hours=2)
        seed_discovery(None if resume else db, app, org, now)
        if (
            os.getenv("CRR_INTELLIGENCE_TASKS_EVALUATED", "").lower()
            in (
                "1",
                "true",
                "yes",
            )
            and not db.query(IntelligenceBudget).filter_by(organization_id=org).first()
        ):
            from crr.intelligence.service import default_service

            default_service().create_budget(
                db, org=org, actor="operator", max_calls=25, label="Synthetic source checks"
            )
    return app, keys


def open_demo(path: Path, keep: bool):
    if path.is_symlink():
        raise RuntimeError("Refusing to open a linked database.")
    engine = make_engine(f"sqlite:///{path.as_posix()}")
    try:
        resume = keep and path.exists()
        if resume:
            with engine.connect() as conn:
                if conn.exec_driver_sql("PRAGMA application_id").scalar() != 0x43525234:
                    raise RuntimeError("This file is not a CRR source demo. Leaving it unchanged.")
        if not resume and inspect(engine).get_table_names():
            raise RuntimeError("Refusing to seed an existing database.")
        app, keys = demo(engine, resume=resume)
        if keep and not resume:
            with engine.begin() as conn:
                conn.exec_driver_sql("PRAGMA application_id=0x43525234")
        return engine, app, keys
    except Exception:
        engine.dispose()
        raise


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--monitor", action="store_true", help="Check watches every minute")
    parser.add_argument("--keep", action="store_true", help="Reopen the local synthetic workspace")
    args = parser.parse_args()
    with TemporaryDirectory(prefix="crr-recipient-") as folder:
        directory = Path.home() / ".crr-source-demo" if args.keep else Path(folder)
        directory.mkdir(mode=0o700, exist_ok=True)
        engine, app, keys = open_demo(directory / "workspace.db", args.keep)
        if args.monitor:
            from crr.network_operations import install_monitor

            install_monitor(app)
        try:
            if app.state.nazmak:
                print("Synthetic account mode. Use the configured HTTPS origin.")
            else:
                print("Synthetic data only. Open http://127.0.0.1:8396/")
                print("Explore the story and materials without signing in.")
                print("Developer workspace only: http://127.0.0.1:8396/workspace/login")
                print("Use separate browser profiles. Temporary keys expire in two hours.")
                for role, key in keys.items():
                    print(f"{role}: {key}", flush=True)
            uvicorn.run(app, host="127.0.0.1", port=8396, access_log=False)
        finally:
            engine.dispose()
