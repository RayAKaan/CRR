"""R09 - Integrated database restoration with relationship-preserving verification.

Builds an integrated synthetic PostgreSQL database through ACTUAL application
paths (bootstrap + Workspace preset loading + Genesis session + durable Cloud
job), backs it up with db_tools, restores into a separate disposable database,
compares per-table normalized digests, and continues a workflow against the
restored database through an isolated application.
"""
from __future__ import annotations

import os
import sys
from datetime import UTC, datetime

sys.path.insert(0, "src")
sys.path.insert(0, "scripts")

from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session, sessionmaker

from db_tools import DatabaseTools

SRC = "crr_integrated_test"
DST = "crr_integrated_restore"
ARCH_C = "/tmp/r09_integrated.dump"
ARCH_H = "H:/CRR/r09_integrated.dump"
PG = "postgresql+psycopg://crr:crr@127.0.0.1:5432"
SRC_URL = f"{PG}/{SRC}"
DST_URL = f"{PG}/{DST}"
KEY = "crr_r09_demo_key"

TABLES = [
    "organizations", "actors", "locations", "resources", "resource_states",
    "demands", "capabilities", "transformations", "knowledge_entries",
    "evidence_records", "qualifications", "discovery_sessions",
    "investigation_budgets", "investigation_actions", "opportunity_programmes",
    "decision_receipts", "learning_episodes", "cloud_jobs", "outbox_events",
]


def _digest(tools, db):
    out = {}
    for t in TABLES:
        out[t] = tools.query(
            db, f"SELECT md5(coalesce(string_agg(x::text, '|' ORDER BY x::text), '')) FROM {t} x"
        )
    return out


def main():
    tools = DatabaseTools(mode="docker", container="crr-pg-verify",
                          password="crr", host="127.0.0.1", port=5432, user="crr")
    admin = create_engine(f"{PG}/postgres", isolation_level="AUTOCOMMIT")
    with admin.connect() as c:
        for db in (SRC, DST):
            c.exec_driver_sql(f"DROP DATABASE IF EXISTS {db}")
            c.exec_driver_sql(f"CREATE DATABASE {db}")
    admin.dispose()

    from alembic import command
    from alembic.config import Config
    cfg = Config("alembic.ini"); cfg.set_main_option("sqlalchemy.url", SRC_URL)
    command.upgrade(cfg, "head")

    # --- populate through ACTUAL application paths ---
    eng = create_engine(SRC_URL)
    factory = sessionmaker(bind=eng, expire_on_commit=False)
    from crr.api import create_app
    from fastapi.testclient import TestClient
    import hashlib
    from crr.models import Organization, Actor, APIKey

    now = datetime(2026, 12, 15, 10, 0, tzinfo=UTC)
    with factory.begin() as s:
        s.add(Organization(id="org_r09", name="R09", status="ACTIVE", created_at=now))
        s.flush()  # PG enforces FKs; parents first
        s.add(Actor(id="act_org_r09", organization_id="org_r09", name="R09 Admin",
                    role="ORG_ADMIN", active=True, created_at=now))
        s.flush()
        s.add(APIKey(id="key_r09", organization_id="org_r09", actor_id="act_org_r09",
                     secret_hash=hashlib.sha256(KEY.encode()).hexdigest(),
                     scopes=["admin:*"], revoked=False, created_at=now))

    app = create_app(session_factory=factory)
    client = TestClient(app)
    hdr = {"Authorization": f"Bearer {KEY}"}
    login = client.post("/workspace/login", data={"api_key": KEY}, follow_redirects=False)
    assert login.status_code == 303, (login.status_code, login.text[:200])
    loads = []
    for ds in ("H_multi_demand_ranking", "B_aluminum_contrast", "F_partial_economics"):
        r = client.post(f"/workspace/datasets/{ds}/load", follow_redirects=False)
        loads.append((ds, r.status_code))
    print("preset loads:", loads)
    assert all(code in (200, 303) for _, code in loads), loads

    # Genesis session + budget + durable job
    with factory.begin() as s:
        from crr.genesis_model import DiscoverySession, InvestigationAction
        from crr.genesis_service import open_budget
        from crr.cloud_durable import submit_job_durable
        s.add(DiscoverySession(
            id="ses_r09", organization_id="org_r09", intent_id=None,
            objective={"objective_text": "r09 integrated", "currency": "SAR"},
            bounds={}, knowledge_revision="k", status="ACTIVE", mode="INVESTIGATE",
            state={"marker": "r09"}, coverage_disclosure={}, created_by="act_org_r09",
            provenance={"source": "r09"}, created_at=now, updated_at=now))
        s.flush()
        open_budget(s, org="org_r09", actor="act_org_r09", budget_id="bud_r09",
                    currency="SAR", total_amount="1000", session_id="ses_r09", now=now)
        s.add(InvestigationAction(
            id="act_inv_r09", organization_id="org_r09", session_id="ses_r09",
            action_type="RETRIEVAL", prerequisites=[], authority="PLATFORM",
            cost_amount="5", cost_currency="SAR", status="PROPOSED", result={},
            provenance={"source": "r09"}, created_at=now, updated_at=now))
        submit_job_durable(s, id="job_r09", organization_id="org_r09", kind="EVSI",
                           payload={"prior": {"a": "0.5", "b": "0.5"},
                                    "payoffs": {"x": {"a": "10", "b": "0"},
                                                "y": {"a": "0", "b": "4"}},
                                    "observations": ["z"],
                                    "likelihood": {"z": {"a": "0.9", "b": "0.2"}}},
                           idempotency_key="r09-job", now=now)

    src_digest = _digest(tools, SRC)
    counts = {t: tools.query(SRC, f"SELECT count(*) FROM {t}") for t in TABLES if src_digest[t]}
    print("source non-empty tables:", {k: v for k, v in counts.items() if int(v) > 0})
    assert int(counts["resource_states"]) >= 3
    assert int(counts["discovery_sessions"]) == 1
    assert int(counts["cloud_jobs"]) == 1
    assert int(counts["investigation_budgets"]) == 1

    # --- backup -> export -> restore ---
    tools.backup(SRC, ARCH_C)
    tools.export_archive(ARCH_C, ARCH_H)
    tools.import_archive(ARCH_H, ARCH_C)
    tools.restore(DST, ARCH_C, source=SRC)

    dst_digest = _digest(tools, DST)
    mism = {t: (src_digest[t], dst_digest[t]) for t in TABLES if src_digest[t] != dst_digest[t]}
    print("mismatched tables:", list(mism) or "none")
    assert not mism, mism

    # --- continuation workflow against the RESTORED database ---
    rest_eng = create_engine(DST_URL)
    rest_factory = sessionmaker(bind=rest_eng, expire_on_commit=False)
    rest_app = create_app(session_factory=rest_factory)
    rest = TestClient(rest_app)
    assert rest.get("/health").status_code == 200
    jobs = rest.get("/v1/cloud/durable/jobs", headers=hdr)
    assert jobs.status_code == 200, jobs.text
    assert any(j["id"] == "job_r09" for j in jobs.json()["data"])
    ses = rest.get("/v1/genesis/sessions/ses_r09", headers=hdr)
    assert ses.status_code == 200, ses.text
    # claim + execute the durable job on the restored DB (continuation)
    claimed = rest.post("/v1/cloud/durable/claim?worker_id=w-rest&kinds=EVSI", headers=hdr)
    assert claimed.json()["data"]["claimed"]["id"] == "job_r09"
    done = rest.post("/v1/cloud/durable/jobs/job_r09/execute", headers=hdr)
    assert done.status_code == 200, done.text
    print("restored continuation: job executed ->", done.json()["data"]["result"])
    rest_eng.dispose()
    eng.dispose()

    os.remove(ARCH_H)
    print("R09 INTEGRATED RESTORATION: OK (relationship digests match; workflow continues)")


if __name__ == "__main__":
    main()
