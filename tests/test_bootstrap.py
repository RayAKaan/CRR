"""Bootstrap against migrated SQLite with enforced foreign keys."""

from hashlib import sha256

from sqlalchemy import select
from sqlalchemy.orm import sessionmaker

from crr import bootstrap
from crr.database import make_engine
from crr.models import Actor, APIKey, Organization


def test_bootstrap_persists_organization_admin_and_key_in_foreign_key_order(tmp_path, monkeypatch):
    url = f"sqlite:///{tmp_path / 'bootstrap.sqlite'}"
    engine = make_engine(url)
    factory = sessionmaker(bind=engine)
    monkeypatch.setenv("CRR_DATABASE_URL", url)
    monkeypatch.setattr(bootstrap, "SessionLocal", factory)
    try:
        token = bootstrap.bootstrap("org_test", "Test Factory", "act_test", "Test Admin")
        with factory() as session:
            assert session.get(Organization, "org_test").status == "ACTIVE"
            actor = session.get(Actor, "act_test")
            assert actor.organization_id == "org_test" and actor.role == "ORG_ADMIN"
            key = session.scalars(select(APIKey)).one()
            assert key.actor_id == actor.id
            assert key.organization_id == "org_test"
            assert key.secret_hash == sha256(token.encode()).hexdigest()
    finally:
        engine.dispose()
