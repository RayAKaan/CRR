"""Private staging against the same disposable migrated schema as the recovery drill."""

from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import update
from test_nazmak_release import ORIGIN
from test_nazmak_release import configured as configured
from test_postgres_foundation import postgres_engine as postgres_engine

from crr import identity, nazmak
from crr.knowledge_model import PLATFORM_ORG
from crr.models import Organization
from scripts import invited_postgres


def test_staging_contract(configured, monkeypatch):
    monkeypatch.setenv("CRR_INVITED_PREVIEW", "1")
    with pytest.raises(RuntimeError):
        invited_postgres.settings()
    url = "postgresql+psycopg://staging@db.invalid:5432/crr_invited_staging"
    for suffix in ("", "?sslmode=require", "?sslmode=verify-full&host=example.invalid"):
        monkeypatch.setenv("CRR_DATABASE_URL", url + suffix)
        with pytest.raises(RuntimeError):
            invited_postgres.settings()
    monkeypatch.setenv("CRR_DATABASE_URL", url + "?sslmode=verify-full")
    assert invited_postgres.settings().origin == ORIGIN
    monkeypatch.setenv("CRR_INVITED_PREVIEW", "0")
    with pytest.raises(RuntimeError):
        invited_postgres.settings()


@pytest.mark.postgres
def test_invited_round_trip(configured, postgres_engine, monkeypatch):
    monkeypatch.setenv("CRR_INVITED_PREVIEW", "1")
    subject = str(uuid4())

    def double(self, path, body=None, bearer=None, method=None):
        if path == "verify":
            return {"access_token": "test-token", "expires_in": 300}
        assert path == "user" and bearer == "test-token"
        return {"id": subject, "email_confirmed_at": "2026-12-26"}

    monkeypatch.setattr(nazmak.Provider, "call", double)
    invited_postgres.initialize(postgres_engine)
    with pytest.raises(RuntimeError, match="empty"):
        invited_postgres.initialize(postgres_engine)
    app = invited_postgres.open_app(postgres_engine)
    issuer = app.state.nazmak.url
    args = (issuer, subject, "comparison-demo", "operator")
    form = {"email": "user@example.invalid", "code": "567890"}
    with TestClient(
        app, base_url=ORIGIN, headers={"origin": ORIGIN}, follow_redirects=False
    ) as client:
        assert client.get("/ready").json() == {"status": "ready"}
        assert client.get("/openapi.json").status_code == 404
        assert client.post("/auth/verify", data=form).status_code == 403
        with app.state.session_factory.begin() as db:
            identity.manage(db, *args, "operator", "nazmak-admin")
        assert client.post("/auth/verify", data=form).status_code == 303
        draft = client.post("/workspace/paths/draft", data={"note": "12 t of date seeds"})
        assert draft.status_code == 303
        path = draft.headers["location"]
        assert "date seeds" in client.get(path).text
        with app.state.session_factory.begin() as db:
            identity.manage(db, *args, "revoke", "nazmak-admin")
        assert client.get(path).status_code == 303
    with postgres_engine.begin() as conn:
        conn.execute(
            update(Organization).where(Organization.id == PLATFORM_ORG).values(name="Changed")
        )
    with pytest.raises(RuntimeError, match="platform organization"):
        invited_postgres.open_app(postgres_engine)
