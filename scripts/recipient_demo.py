"""Run the two-role demonstration on loopback with a disposable SQLite database."""

from datetime import UTC, datetime, timedelta
from decimal import Decimal
from hashlib import sha256
from pathlib import Path
from secrets import token_urlsafe
from tempfile import TemporaryDirectory

import uvicorn
from sqlalchemy.orm import sessionmaker

from crr.api import create_app
from crr.database import make_engine
from crr.demand_model import Demand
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


def demo(engine):
    sessions = sessionmaker(bind=engine, expire_on_commit=False)
    org = "comparison-demo"
    app = create_app(
        sessions,
        catalogue_development_tenant=org,
        verification_development_tenant=org,
        synthetic_reviewers=frozenset({"reviewer"}),
    )
    Base.metadata.create_all(engine)
    now = datetime.now(UTC)
    keys = {}
    with sessions.begin() as db:
        db.add(Organization(id=org, name="Synthetic mill", status="ACTIVE", created_at=now))
        db.flush()
        for actor, scopes in (("operator", WRITE), ("reviewer", REVIEW)):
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
            keys[actor] = token_urlsafe(32)
            db.add(
                APIKey(
                    id=actor,
                    organization_id=org,
                    actor_id=actor,
                    secret_hash=sha256(keys[actor].encode()).hexdigest(),
                    scopes=sorted(scopes | {"demands:read"}),
                    created_at=now,
                    expires_at=now + timedelta(hours=2),
                )
            )
        seed_discovery(db, app, org, now)
    return app, keys


if __name__ == "__main__":
    with TemporaryDirectory(prefix="crr-recipient-") as folder:
        engine = make_engine(f"sqlite:///{Path(folder).as_posix()}/demo.db")
        try:
            app, keys = demo(engine)
            print("Synthetic data only. Open http://127.0.0.1:8396/workspace/login")
            print("Use separate browser profiles. Temporary keys expire in two hours.")
            for role, key in keys.items():
                print(f"{role}: {key}", flush=True)
            uvicorn.run(app, host="127.0.0.1", port=8396, access_log=False)
        finally:
            engine.dispose()
