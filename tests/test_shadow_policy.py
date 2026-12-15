"""R04 - shadow policy endpoint through the application."""

import hashlib
import json
from datetime import UTC, datetime

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from crr.api import create_app
from crr.genesis_model import DiscoverySession
from crr.learning_policy import (
    build_artifact,
    evaluate,
    fit_ridge,
    generate_scenario_groups,
    grouped_split,
)
from crr.models import Actor, APIKey, Base, Organization

NOW = datetime(2026, 12, 15, 10, 0, tzinfo=UTC)
TOKEN = "crr_shadow_token"


def _app_with_session():
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    Base.metadata.create_all(engine)
    import crr.genesis_model  # noqa: F401
    import crr.intelligence_model  # noqa: F401

    # ensure genesis/intelligence tables exist
    factory = sessionmaker(bind=engine, expire_on_commit=False)
    with factory.begin() as s:
        s.add(Organization(id="org_sh", name="SH", status="ACTIVE", created_at=NOW))
        s.add(
            Actor(
                id="act_sh",
                organization_id="org_sh",
                name="A",
                role="ORG_ADMIN",
                active=True,
                created_at=NOW,
            )
        )
        s.add(
            APIKey(
                id="key_sh",
                organization_id="org_sh",
                actor_id="act_sh",
                secret_hash=hashlib.sha256(TOKEN.encode()).hexdigest(),
                scopes=["admin:*"],
                revoked=False,
                created_at=NOW,
            )
        )
        s.add(
            DiscoverySession(
                id="ses_sh",
                organization_id="org_sh",
                intent_id=None,
                objective={"objective_text": "shadow", "currency": "SAR"},
                bounds={},
                knowledge_revision="k",
                status="ACTIVE",
                mode="INVESTIGATE",
                state={},
                coverage_disclosure={},
                created_by="act_sh",
                provenance={"source": "test"},
                created_at=NOW,
                updated_at=NOW,
            )
        )
    app = create_app(session_factory=factory)
    return app


@pytest.fixture(scope="module")
def artifact_file(tmp_path_factory):
    groups = generate_scenario_groups(30, seed=3)
    split = grouped_split(groups)
    rows = [r for g in split["train"] for r in g["rows"]]
    model = fit_ridge(rows, 1.0)
    art = build_artifact(
        model,
        training_config={"lambda": 1.0},
        dataset_digest="d",
        split_digest="s",
        metrics=evaluate(model, split["heldout"]),
    )
    p = tmp_path_factory.mktemp("pol") / "artifact.json"
    p.write_text(json.dumps(art), encoding="utf-8")
    return str(p)


def test_shadow_endpoint_persists_comparison(monkeypatch, artifact_file):
    monkeypatch.setenv("CRR_POLICY_ARTIFACT", artifact_file)
    client = TestClient(_app_with_session())
    headers = {"Authorization": f"Bearer {TOKEN}"}
    body = {
        "actions": [
            {"action": "EXPENSIVE", "features": [50.0, 100.0, 0.5, 2, 1, 0.5, 100, 1, 0]},
            {"action": "CHEAP", "features": [1.0, 100.0, 0.01, 2, 1, 0.5, 100, 1, 1]},
        ],
        "admitted_action": "CHEAP",
        "eligible": ["CHEAP"],
    }
    r = client.post("/v1/genesis/sessions/ses_sh/policy-shadow", headers=headers, json=body)
    assert r.status_code == 200, r.text
    data = r.json()["data"]
    assert data["admitted"] == "CHEAP"
    assert data["learned_proposal"] == "CHEAP"  # EXPENSIVE never proposed
    assert data["agreement"] is True
    assert data["artifact_status"] == "RESEARCH_ONLY"
    # persisted
    s = client.get("/v1/genesis/sessions/ses_sh", headers=headers).json()["data"]
    assert s["state"]["policy_shadow"]["learned_proposal"] == "CHEAP"


def test_shadow_endpoint_rejects_unconfigured(monkeypatch):
    monkeypatch.delenv("CRR_POLICY_ARTIFACT", raising=False)
    client = TestClient(_app_with_session())
    headers = {"Authorization": f"Bearer {TOKEN}"}
    r = client.post(
        "/v1/genesis/sessions/ses_sh/policy-shadow",
        headers=headers,
        json={
            "actions": [{"action": "A", "features": [1, 1, 0, 1, 0, 0, 0, 0, 0]}],
            "admitted_action": "A",
        },
    )
    assert r.status_code == 409


def test_shadow_endpoint_rejects_invalid_artifact(monkeypatch, tmp_path):
    bad = tmp_path / "bad.json"
    bad.write_text('{"schema_version": "nope"}', encoding="utf-8")
    monkeypatch.setenv("CRR_POLICY_ARTIFACT", str(bad))
    client = TestClient(_app_with_session())
    headers = {"Authorization": f"Bearer {TOKEN}"}
    r = client.post(
        "/v1/genesis/sessions/ses_sh/policy-shadow",
        headers=headers,
        json={
            "actions": [{"action": "A", "features": [1, 1, 0, 1, 0, 0, 0, 0, 0]}],
            "admitted_action": "A",
        },
    )
    assert r.status_code == 422
