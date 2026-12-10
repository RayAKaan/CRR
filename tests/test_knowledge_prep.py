"""MD008-G tests: synthetic fixtures, draft public-source knowledge, no activation."""

from __future__ import annotations

from datetime import UTC, datetime
from hashlib import sha256

from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from crr.api import create_app
from crr.catalogue_model import CatalogueDefinition
from crr.knowledge import (
    DRAFT_PUBLIC_SOURCE_KNOWLEDGE,
    NOT_ADMITTED,
    SYNTHETIC_MATERIAL_FIXTURES,
    admission_decision_package,
    load_synthetic_fixtures,
)
from crr.models import Actor, APIKey, Base, Organization

NOW = datetime.now(UTC).replace(microsecond=0)


def make_factory():
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    Base.metadata.create_all(engine)
    return sessionmaker(bind=engine, expire_on_commit=False)


def test_synthetic_fixtures_are_marked_not_admitted():
    assert SYNTHETIC_MATERIAL_FIXTURES
    for fixture in SYNTHETIC_MATERIAL_FIXTURES.values():
        assert fixture["status"] == "SYNTHETIC_FIXTURE"
        assert fixture["admission"] == NOT_ADMITTED
        assert fixture["provenance"]["source_type"] == "CRR_SYNTHETIC_FIXTURE"


def test_draft_public_source_entries_are_unapproved_and_cited():
    assert len(DRAFT_PUBLIC_SOURCE_KNOWLEDGE) >= 5
    for entry in DRAFT_PUBLIC_SOURCE_KNOWLEDGE:
        assert entry["status"] == "DRAFT_UNAPPROVED"
        assert entry["admission"] == NOT_ADMITTED
        assert entry["url"].startswith("https://")
        assert entry["source"]


def test_admission_package_status_is_not_admitted():
    package = admission_decision_package()
    assert package["status"] == NOT_ADMITTED
    assert package["current_state"]["operational_catalogue_admission"] == NOT_ADMITTED
    assert package["decision_owner"] == "sole founder"
    assert package["draft_evidence"] is DRAFT_PUBLIC_SOURCE_KNOWLEDGE


def test_fixture_loading_is_idempotent_tenant_scoped_and_marked():
    factory = make_factory()
    with factory.begin() as session:
        session.add(Organization(id="org_a", name="T", status="ACTIVE", created_at=NOW))
        session.add(
            Actor(
                id="act_org_a",
                organization_id="org_a",
                name="A",
                role="ORG_ADMIN",
                active=True,
                created_at=NOW,
            )
        )
    with factory.begin() as session:
        first = load_synthetic_fixtures(session, "org_a", "act_org_a")
        assert len(first) == len(SYNTHETIC_MATERIAL_FIXTURES)
    with factory.begin() as session:
        second = load_synthetic_fixtures(session, "org_a", "act_org_a")
        assert second == []  # idempotent
        rows = session.scalars(
            select(CatalogueDefinition).where(CatalogueDefinition.organization_id == "org_a")
        ).all()
        assert len(rows) == len(SYNTHETIC_MATERIAL_FIXTURES)
        for row in rows:
            assert row.specification["admission"] == NOT_ADMITTED
            assert row.specification["status"] == "SYNTHETIC_FIXTURE"
            assert row.specification["provenance"]["source_type"] == "CRR_SYNTHETIC_FIXTURE"
        # Another tenant gets its own copy; no cross-tenant rows.
        with factory.begin() as other:
            other.add(Organization(id="org_b", name="T2", status="ACTIVE", created_at=NOW))
            other.add(
                Actor(
                    id="act_org_b",
                    organization_id="org_b",
                    name="B",
                    role="ORG_ADMIN",
                    active=True,
                    created_at=NOW,
                )
            )
        load_synthetic_fixtures(session, "org_b", "act_org_b")
        all_rows = session.scalars(select(CatalogueDefinition)).all()
        assert {r.organization_id for r in all_rows} == {"org_a", "org_b"}


def test_catalogue_api_is_not_active_by_default():
    factory = make_factory()
    with factory.begin() as session:
        session.add(Organization(id="org_a", name="T", status="ACTIVE", created_at=NOW))
        session.add(
            Actor(
                id="act_org_a",
                organization_id="org_a",
                name="A",
                role="ORG_ADMIN",
                active=True,
                created_at=NOW,
            )
        )
        session.add(
            APIKey(
                id="key_org_a",
                organization_id="org_a",
                actor_id="act_org_a",
                secret_hash=sha256(b"t").hexdigest(),
                scopes=["admin:*"],
                revoked=False,
                created_at=NOW,
            )
        )
    app = create_app(factory)
    spec = app.openapi()
    assert not any("/v1/catalogue" in path for path in spec["paths"]), (
        "catalogue API must stay default-disabled (no knowledge activation)"
    )
    client = TestClient(app)
    response = client.get(
        "/v1/catalogue/definitions/material/x/1", headers={"Authorization": "Bearer t"}
    )
    assert response.status_code == 404
