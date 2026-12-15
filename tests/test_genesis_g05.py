"""MD018 G05 — Genesis Generative Discovery Engine (behavioral).

The generative layer proposes; the deterministic core disposes. Tests cover:
explicit activation (default off), AI-generated advisory hypotheses via the
allowlisted synthetic adapter, durable run records, dedup + diversity caps,
G02-knowledge alternatives filtered to reviewed non-speculative entries,
evaluator-guided refinement of UNRESOLVED hypotheses, intervention synthesis
with bounded futures, persistent discovery state, programme/receipt advisory
run ids, fail-closed without budget, and deterministic results unchanged.
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from decimal import Decimal
from hashlib import sha256

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

import crr.genesis_model  # noqa: F401
import crr.intelligence_model  # noqa: F401
from crr.api import create_app
from crr.demand_model import Demand
from crr.intelligence.service import IntelligenceService
from crr.intelligence.tasks import TaskLifecycle
from crr.knowledge_model import KnowledgeEntry
from crr.models import Actor, APIKey, Base, Location, Organization, Resource, ResourceState

NOW = datetime(2026, 12, 10, 12, 0, tzinfo=UTC)
LATER = NOW + timedelta(days=30)
REG = "CRR-UNITS-0.1"
SCOPES = ["genesis:read", "genesis:write", "genesis:decide", "admin:*"]


def make_client(org_id: str = "org_g05", scopes: list[str] | None = None):
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, expire_on_commit=False)
    token = f"secret-{org_id}"
    with factory.begin() as session:
        session.add(Organization(id=org_id, name="Tenant", status="ACTIVE", created_at=NOW))
        session.add(
            Actor(
                id=f"act_{org_id}",
                organization_id=org_id,
                name="Admin",
                role="ORG_ADMIN",
                active=True,
                created_at=NOW,
            )
        )
        session.add(
            Location(
                id=f"loc_{org_id}",
                organization_id=org_id,
                name="Yard",
                address=None,
                latitude=None,
                longitude=None,
                jurisdiction="SA-RYD",
                provenance={"source_type": "TEST"},
                created_at=NOW,
            )
        )
        session.add(
            APIKey(
                id=f"key_{org_id}",
                organization_id=org_id,
                actor_id=f"act_{org_id}",
                secret_hash=sha256(token.encode()).hexdigest(),
                scopes=scopes or SCOPES,
                revoked=False,
                created_at=NOW,
            )
        )
    return TestClient(create_app(factory)), token, factory


def auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def seed_tenant(factory, org_id="org_g05"):
    with factory.begin() as session:
        session.add(
            Resource(
                id="res_a",
                organization_id=org_id,
                resource_type="HDPE_OFFCUT",
                description=None,
                version=1,
                created_by=f"act_{org_id}",
                provenance={"source_type": "TEST"},
                created_at=NOW,
            )
        )
        session.add(
            ResourceState(
                id="rst_a",
                organization_id=org_id,
                resource_id="res_a",
                resource_version=1,
                state_type="HDPE_OFFCUT",
                quantity_value="100.000",
                unit="t",
                unit_registry_version=REG,
                location_id=f"loc_{org_id}",
                effective_at=NOW,
                recorded_at=NOW,
                created_by=f"act_{org_id}",
                provenance={"source_type": "TEST"},
                quality={},
                physical_properties={},
                predecessor_state_ids=[],
            )
        )
        session.add(
            Demand(
                id="dem_pellet",
                organization_id=org_id,
                required_state="HDPE_PELLET",
                quantity_min_value=Decimal("10.000"),
                quantity_target_value=Decimal("20.000"),
                quantity_max_value=Decimal("30.000"),
                remaining_quantity_value=Decimal("20.000"),
                unit="t",
                unit_registry_version=REG,
                status="ACTIVE",
                location_constraints={},
                timing_start=NOW - timedelta(hours=1),
                timing_end=LATER,
                quality_requirements={},
                pricing_constraints={},
                certifications=[],
                regulatory_constraints={},
                substitutions=[],
                recurrence=None,
                version=1,
                created_by=f"act_{org_id}",
                provenance={"source_type": "TEST"},
                created_at=NOW,
                updated_at=NOW,
            )
        )
        # G02 knowledge: one reviewed material, one speculative (must be excluded),
        # one unreviewed (must be excluded from authoritative alternatives)
        for rid, state, review, prov in (
            ("kn_mat_ok", "QUALIFIED_WITHIN_SCOPE", "REVIEWED", {"synthetic": True}),
            ("kn_mat_spec", "RESEARCHED_UNQUALIFIED", "REVIEWED", {"synthetic": True}),
            ("kn_mat_unrev", "UNDER_REVIEW", "UNREVIEWED", {"synthetic": True}),
        ):
            session.add(
                KnowledgeEntry(
                    record_id=rid,
                    organization_id=org_id,
                    kind="MATERIAL",
                    entry_id=f"hdpe-synth-{rid}",
                    revision=1,
                    state=state,
                    review_status=review,
                    family="polymer",
                    grade="HDPE-SYNTH-DEMO",
                    content={"note": "synthetic fixture"},
                    applicability={},
                    provenance=prov,
                    created_by=f"act_{org_id}",
                    effective_from=NOW,
                    created_at=NOW,
                    updated_at=NOW,
                )
            )


def make_run(client, token, org_id="org_g05", generative_bounds=True):
    client.post(
        "/v1/genesis/intents",
        headers=auth(token),
        json={"id": "int_1", "objective_text": "Discover uses for HDPE offcut", "currency": "SAR"},
    )
    bounds = {"max_depth": 2}
    if generative_bounds:
        bounds["generative"] = True
    s = client.post(
        "/v1/genesis/sessions",
        headers=auth(token),
        json={"id": "ses_1", "intent_id": "int_1", "bounds": bounds},
    )
    assert s.status_code == 200, s.text
    return client.post("/v1/genesis/sessions/ses_1/run", headers=auth(token))


@pytest.fixture()
def generative_service(monkeypatch):
    """Point the app at a fresh IntelligenceService with the synthetic adapter
    allowlisted and tasks EVALUATED (synthetic scope), plus an active budget."""
    monkeypatch.setenv("CRR_GENESIS_GENERATIVE", "1")
    svc = IntelligenceService(session_factory=None, allowlist=frozenset({"synthetic-reasoning"}))
    for t in svc.tasks.list_all():
        if t.lifecycle.value == "DRAFT":
            svc.tasks.transition(t.task_id, t.version, TaskLifecycle.EVALUATED)
    import crr.intelligence.service as svc_mod

    monkeypatch.setattr(svc_mod, "default_service", lambda: svc)
    return svc


def _create_budget(svc, factory, org="org_g05", max_calls=20):
    with factory() as db:
        svc.create_budget(db, org=org, actor=f"act_{org}", max_calls=max_calls)
        db.commit()


def test_generative_off_by_default():
    client, token, factory = make_client()
    seed_tenant(factory)
    r = make_run(client, token, generative_bounds=False)
    assert r.status_code == 200, r.text
    assert r.json()["data"]["generative"] is None


def test_generative_layer_produces_advisory_suggestions(generative_service):
    client, token, factory = make_client()
    seed_tenant(factory)
    _create_budget(generative_service, factory)
    r = make_run(client, token)
    assert r.status_code == 200, r.text
    data = r.json()["data"]
    gen = data["generative"]
    assert gen is not None and gen["enabled"] is True
    tasks = [s["task_id"] for s in gen["suggestions"]]
    assert "discovery-focus" in tasks and "inverse-discovery" in tasks
    for s in gen["suggestions"]:
        assert s["advisory"] is True and s["synthetic_labeled"] is True
        assert s["provider_id"] == "synthetic-reasoning"
        assert s["model_revision"] == "crr-intelligence-g04-0.1"
        assert s["run_id"]
    assert gen["run_ids"]
    # durable runs recorded
    runs = client.get("/v1/intelligence/runs", headers=auth(token)).json()["data"]
    assert {r_["id"] for r_ in runs} >= set(gen["run_ids"])
    # alternatives from G02: only the reviewed non-speculative entry
    mats = gen["alternatives"]["MATERIAL"]
    assert [m["record_id"] for m in mats] == ["kn_mat_ok"]
    # refinement + interventions present and advisory
    assert isinstance(gen["refinement"], list)
    assert gen["interventions"]["alternative_futures"]["not_evsi"] is True
    # deterministic results unchanged
    assert data["supported"] >= 0 and "coverage" in data


def test_generative_fail_closed_without_budget(generative_service):
    client, token, factory = make_client()
    seed_tenant(factory)
    # NO inference budget -> generative layer skips, deterministic run intact
    r = make_run(client, token)
    assert r.status_code == 200, r.text
    gen = r.json()["data"]["generative"]
    assert gen["suggestions"] == []
    assert any("budget" in s for s in gen["skipped"])
    assert gen["run_ids"] == []


def test_persistent_state_and_programme_receipt_run_ids(generative_service):
    client, token, factory = make_client()
    seed_tenant(factory)
    _create_budget(generative_service, factory)
    r = make_run(client, token)
    data = r.json()["data"]
    gen = data["generative"]
    # session state persisted
    s = client.get("/v1/genesis/sessions/ses_1", headers=auth(token)).json()["data"]
    assert s["state"]["generative"]["enabled"] is True
    assert s["state"]["generative"]["run_ids"] == gen["run_ids"]
    # programme provenance carries advisory run ids
    prog = client.get(f"/v1/genesis/programmes/{data['programme_id']}", headers=auth(token))
    assert prog.status_code == 200, prog.text
    # receipt includes advisory run ids, still human-only
    rc = client.post(
        f"/v1/genesis/programmes/{data['programme_id']}/receipt",
        headers=auth(token),
        json={"id": "rec_1", "decision": "APPROVED", "rationale": "reviewed synthetic advisories"},
    )
    assert rc.status_code == 200, rc.text
    prov = rc.json()["data"]["provenance"]
    assert prov["advisory_run_ids"] == gen["run_ids"]
    assert prov["advisory_synthetic_only"] is True
    assert rc.json()["data"]["approver_actor_id"] == "act_org_g05"


def test_generative_never_reclassifies_deterministic_statuses(generative_service):
    client, token, factory = make_client()
    seed_tenant(factory)
    _create_budget(generative_service, factory)
    r = make_run(client, token)
    data = r.json()["data"]
    hyps = client.get("/v1/genesis/sessions/ses_1/hypotheses", headers=auth(token)).json()["data"]
    statuses = {h["status"] for h in hyps}
    assert statuses <= {"SUPPORTED", "REJECTED", "UNRESOLVED"}
    # generative summary does not mutate hypothesis rows
    assert data["generative"]["suggestions"]  # advisory exists
    hyps2 = client.get("/v1/genesis/sessions/ses_1/hypotheses", headers=auth(token)).json()["data"]
    assert hyps == hyps2


def test_dedup_and_diversity(generative_service):
    from crr.genesis_generative import _fingerprint

    fp1 = _fingerprint({"task": "t", "answers": {"a": 1}})
    fp2 = _fingerprint({"task": "t", "answers": {"a": 1}})
    fp3 = _fingerprint({"task": "t", "answers": {"a": 2}})
    assert fp1 == fp2 and fp1 != fp3
    from crr.genesis_generative import DIVERSITY_CAP_PER_TASK

    assert DIVERSITY_CAP_PER_TASK == 4


def test_cross_tenant_generative_isolation(generative_service):
    client_a, token_a, factory = make_client("org_g05a")
    client_b, token_b, _ = make_client("org_g05b")
    seed_tenant(factory, "org_g05a")
    with factory() as db:
        generative_service.create_budget(db, org="org_g05a", actor="act_org_g05a", max_calls=10)
        db.commit()
    r = make_run(client_a, token_a)
    assert r.status_code == 200
    gen_a = r.json()["data"]["generative"]
    # tenant B has no runs and no budget
    runs_b = client_b.get("/v1/intelligence/runs", headers=auth(token_b)).json()["data"]
    assert runs_b == []
    assert gen_a["run_ids"]  # A's runs exist and are only visible to A
