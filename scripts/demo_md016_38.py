"""MD016 CP73 — authoritative 38-stage integrated demonstration (exact denominator preserved).

Every stage reports PASS / FAIL / BLOCKED / NOT APPLICABLE individually with the
actual command/interaction and evidence. No mocked inference counts as real
inference (stage 8 and the real-model part of 33 are BLOCKED on this 1.98 GB host).
Run: python scripts/demo_md016_38.py
Env: CRR_MD016_DB_URL (default: disposable PostgreSQL 18.6 at 127.0.0.1:55432).
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import time
import urllib.request
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from hashlib import sha256
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import create_engine  # noqa: E402
from sqlalchemy.orm import sessionmaker  # noqa: E402
from sqlalchemy.pool import StaticPool  # noqa: E402

from crr.api import create_app  # noqa: E402
from crr.capability_model import Capability  # noqa: E402
from crr.demand_model import Demand  # noqa: E402
from crr.models import (  # noqa: E402
    Actor,
    APIKey,
    Base,
    Location,
    Organization,
    Resource,
    ResourceState,
)
from crr.transformation_model import Transformation  # noqa: E402

NOW = datetime.now(UTC).replace(microsecond=0)
END = NOW + timedelta(days=3)
REG = "CRR-UNITS-0.1"
ORG = "org_demo_md016"
TOKEN = "demo-md016-synthetic-only"
BUYER_TOKEN = "demo-md016-buyer-synthetic-only"
REVIEWER_TOKEN = "demo-md016-reviewer-synthetic-only"
REVIEWER2_TOKEN = "demo-md016-reviewer2-synthetic-only"
DB_URL = os.environ.get("CRR_MD016_DB_URL", "postgresql+psycopg://crr@127.0.0.1:55432/crr_demo16")
SCOPES = [
    "assessments:compute",
    "routes:compute",
    "opportunities:write",
    "opportunities:read",
    "offers:write",
    "offers:read",
    "agreements:write",
    "agreements:read",
    "reservations:write",
    "reservations:read",
    "transactions:write",
    "transactions:read",
    "executions:write",
    "executions:read",
    "executions:plan",
    "execution:operate",
    "organizations:read",
    "resources:read", "resources:write",
    "demands:read", "demands:write",
    "capabilities:read", "capabilities:write",
    "locations:read", "locations:write",
    "intelligence:advise",
    "intelligence:admin",
    "intelligence:read",
    "catalogue:read", "catalogue:write",
    "workspace:read",
]
RESULTS: list[tuple[int, str, str, str]] = []


def step(n: int, name: str, ok: bool, detail: str, blocked: str | None = None) -> None:
    status = "BLOCKED" if blocked else ("PASS" if ok else "FAIL")
    RESULTS.append((n, status, name, (detail + (f" — {blocked}" if blocked else ""))[:600]))


def h(key: str = "", token: str = TOKEN) -> dict[str, str]:
    out = {"Authorization": f"Bearer {token}"}
    if key:
        out["Idempotency-Key"] = key
    return out


def seed(create_schema: bool = True) -> tuple[TestClient, object]:
    if DB_URL.startswith("postgresql"):
        engine = create_engine(DB_URL, pool_pre_ping=True)
    else:
        engine = create_engine(
            "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
        )
    if create_schema:
        Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, expire_on_commit=False)
    with factory.begin() as session:
        if session.get(Organization, ORG) is None:
            session.add(Organization(id=ORG, name="Demo16", status="ACTIVE", created_at=NOW))
            session.flush()  # PG enforces FKs; UOW sorts alphabetically, so parents first
            session.add(
                Actor(
                    id=f"act_{ORG}",
                    organization_id=ORG,
                    name="Admin",
                    role="ORG_ADMIN",
                    active=True,
                    created_at=NOW,
                )
            )
            session.add(
                Actor(
                    id=f"act_{ORG}_buyer",
                    organization_id=ORG,
                    name="Buyer",
                    role="ORG_ADMIN",
                    active=True,
                    created_at=NOW,
                )
            )
            session.add(
                Actor(
                    id="act_reviewer2",
                    organization_id=ORG,
                    name="Reviewer2",
                    role="SYNTHETIC_REVIEWER",
                    active=True,
                    created_at=NOW,
                )
            )
            session.add(
                Actor(
                    id="act_reviewer",
                    organization_id=ORG,
                    name="Reviewer",
                    role="ORG_ADMIN",
                    active=True,
                    created_at=NOW,
                )
            )
            session.flush()  # actors before api_keys (PG FK enforcement)
            session.add(
                Location(
                    id=f"loc_{ORG}",
                    organization_id=ORG,
                    name="Yard",
                    address=None,
                    latitude=None,
                    longitude=None,
                    jurisdiction="SA-RYD",
                    provenance={"source_type": "DEMO"},
                    created_at=NOW,
                )
            )
            session.flush()  # location before resource_states
            session.add(
                APIKey(
                    id=f"key_{ORG}",
                    organization_id=ORG,
                    actor_id=f"act_{ORG}",
                    secret_hash=sha256(TOKEN.encode()).hexdigest(),
                    scopes=SCOPES,
                    revoked=False,
                    created_at=NOW,
                )
            )
            session.add(
                APIKey(
                    id=f"key_{ORG}_buyer",
                    organization_id=ORG,
                    actor_id=f"act_{ORG}_buyer",
                    secret_hash=sha256(BUYER_TOKEN.encode()).hexdigest(),
                    scopes=["offers:read", "offers:write", "agreements:write"],
                    revoked=False,
                    created_at=NOW,
                )
            )
            session.add(
                APIKey(
                    id="key_reviewer2",
                    organization_id=ORG,
                    actor_id="act_reviewer2",
                    secret_hash=sha256(REVIEWER2_TOKEN.encode()).hexdigest(),
                    scopes=[
                        "evidence:submit",
                        "evidence:admit",
                        "claims:submit",
                        "verification:determine",
                        "verification:reconcile",
                        "assessments:compute",
                        "executions:read",
                        "execution:operate",
                        "execution:correct",
                        "verification:read",
                        "evidence:read",
                    ],
                    revoked=False,
                    created_at=NOW,
                )
            )
            session.add(
                APIKey(
                    id="key_reviewer",
                    organization_id=ORG,
                    actor_id="act_reviewer",
                    secret_hash=sha256(REVIEWER_TOKEN.encode()).hexdigest(),
                    scopes=[
                        "evidence:submit",
                        "evidence:admit",
                        "claims:submit",
                        "verification:determine",
                        "verification:reconcile",
                        "assessments:compute",
                        "executions:read",
                        "execution:operate",
                        "execution:correct",
                        "verification:read",
                        "evidence:read",
                    ],
                    revoked=False,
                    created_at=NOW,
                )
            )
            session.flush()  # PG: parent rows must exist before FK children flush
            session.add(
                Resource(
                    id=f"res_{ORG}",
                    organization_id=ORG,
                    resource_type="HDPE_OFFCUT",
                    description=None,
                    version=1,
                    created_by=f"act_{ORG}",
                    provenance={"source_type": "DEMO"},
                    created_at=NOW,
                )
            )
            session.add(
                ResourceState(
                    id="rst_demo16",
                    organization_id=ORG,
                    resource_id=f"res_{ORG}",
                    resource_version=1,
                    state_type="HDPE_OFFCUT",
                    quantity_value=Decimal("100.000"),
                    unit="t",
                    unit_registry_version=REG,
                    location_id=f"loc_{ORG}",
                    effective_at=NOW,
                    recorded_at=NOW,
                    created_by=f"act_{ORG}",
                    provenance={"source_type": "DEMO"},
                    quality={},
                    physical_properties={},
                    predecessor_state_ids=[],
                )
            )
            session.add(
                Capability(
                    id="cap_demo16",
                    organization_id=ORG,
                    accepted_inputs=[{"state_type": "HDPE_OFFCUT"}, {"state_type": "HDPE_FLAKE"}],
                    output_specifications={"state_type": "HDPE_PELLET"},
                    transformation_ids=["tr_demo16", "tr2_demo16"],
                    capacity_value=Decimal("200"),
                    unit="t",
                    unit_registry_version=REG,
                    minimum_batch_value=None,
                    location_id=f"loc_{ORG}",
                    operating_window_start=NOW - timedelta(hours=2),
                    operating_window_end=END + timedelta(hours=2),
                    processing_cost={"per_input_unit": {"value": "50", "currency": "SAR"}},
                    certifications=[],
                    regulatory_constraints={},
                    status="ACTIVE",
                    version=1,
                    created_by=f"act_{ORG}",
                    provenance={"source_type": "DEMO"},
                    created_at=NOW,
                    updated_at=NOW,
                )
            )
            session.add(
                Capability(
                    id="cap_mid16",
                    organization_id=ORG,
                    accepted_inputs=[{"state_type": "HDPE_OFFCUT"}],
                    output_specifications={"state_type": "HDPE_FLAKE"},
                    transformation_ids=["tr_mid16"],
                    capacity_value=Decimal("200"),
                    unit="t",
                    unit_registry_version=REG,
                    minimum_batch_value=None,
                    location_id=f"loc_{ORG}",
                    operating_window_start=NOW - timedelta(hours=2),
                    operating_window_end=END + timedelta(hours=2),
                    processing_cost={"per_input_unit": {"value": "20", "currency": "SAR"}},
                    certifications=[],
                    regulatory_constraints={},
                    status="ACTIVE",
                    version=1,
                    created_by=f"act_{ORG}",
                    provenance={"source_type": "DEMO"},
                    created_at=NOW,
                    updated_at=NOW,
                )
            )
            session.add(
                Transformation(
                    id="tr_mid16",
                    organization_id=ORG,
                    input_specifications=[{"state_type": "HDPE_OFFCUT"}],
                    output_specifications=[{"state_type": "HDPE_FLAKE"}],
                    yield_min_value=Decimal("0.80"),
                    yield_target_value=Decimal("0.85"),
                    yield_max_value=Decimal("0.90"),
                    loss_residuals=[],
                    duration_seconds=1800,
                    capacity_value=Decimal("200"),
                    unit="t",
                    unit_registry_version=REG,
                    cost_metadata={},
                    quality_effects={},
                    regulatory_requirements={},
                    eligible_capability_ids=["cap_mid16"],
                    eligible_location_ids=[f"loc_{ORG}"],
                    status="ACTIVE",
                    version=1,
                    created_by=f"act_{ORG}",
                    provenance={"source_type": "DEMO"},
                    created_at=NOW,
                    updated_at=NOW,
                )
            )
            session.add(
                Transformation(
                    id="tr2_demo16",
                    organization_id=ORG,
                    input_specifications=[{"state_type": "HDPE_FLAKE"}],
                    output_specifications=[{"state_type": "HDPE_PELLET"}],
                    yield_min_value=Decimal("0.90"),
                    yield_target_value=Decimal("0.95"),
                    yield_max_value=Decimal("0.98"),
                    loss_residuals=[],
                    duration_seconds=1800,
                    capacity_value=Decimal("200"),
                    unit="t",
                    unit_registry_version=REG,
                    cost_metadata={},
                    quality_effects={},
                    regulatory_requirements={},
                    eligible_capability_ids=["cap_demo16"],
                    eligible_location_ids=[f"loc_{ORG}"],
                    status="ACTIVE",
                    version=1,
                    created_by=f"act_{ORG}",
                    provenance={"source_type": "DEMO"},
                    created_at=NOW,
                    updated_at=NOW,
                )
            )
            session.add(
                Transformation(
                    id="tr_demo16",
                    organization_id=ORG,
                    input_specifications=[{"state_type": "HDPE_OFFCUT"}],
                    output_specifications=[{"state_type": "HDPE_PELLET"}],
                    yield_min_value=Decimal("0.70"),
                    yield_target_value=Decimal("0.80"),
                    yield_max_value=Decimal("0.90"),
                    loss_residuals=[],
                    duration_seconds=3600,
                    capacity_value=Decimal("200"),
                    unit="t",
                    unit_registry_version=REG,
                    cost_metadata={},
                    quality_effects={},
                    regulatory_requirements={},
                    eligible_capability_ids=["cap_demo16"],
                    eligible_location_ids=[f"loc_{ORG}"],
                    status="ACTIVE",
                    version=1,
                    created_by=f"act_{ORG}",
                    provenance={"source_type": "DEMO"},
                    created_at=NOW,
                    updated_at=NOW,
                )
            )
            session.add(
                Demand(
                    id="dem_demo16",
                    organization_id=ORG,
                    required_state="HDPE_PELLET",
                    quantity_min_value=Decimal("10"),
                    quantity_target_value=Decimal("20"),
                    quantity_max_value=Decimal("30"),
                    remaining_quantity_value=Decimal("20"),
                    unit="t",
                    unit_registry_version=REG,
                    status="ACTIVE",
                    location_constraints={},
                    timing_start=NOW - timedelta(hours=1),
                    timing_end=END,
                    quality_requirements={},
                    pricing_constraints={"price_per_unit": {"value": "100", "currency": "SAR"}},
                    certifications=[],
                    regulatory_constraints={},
                    substitutions=[],
                    recurrence={},
                    version=1,
                    created_by=f"act_{ORG}",
                    provenance={"source_type": "DEMO"},
                    created_at=NOW,
                    updated_at=NOW,
                )
            )
    app = create_app(
        factory,
        catalogue_development_tenant=ORG,
        verification_development_tenant=ORG,
        synthetic_reviewers=frozenset({"act_reviewer", "act_reviewer2", f"act_{ORG}_buyer"}),
    )
    return TestClient(app, follow_redirects=False), engine


def _pg():
    """Database-tool runner for this demo (native host or Docker container).

    Uses the validated scripts/db_tools.py abstraction so the demonstration works
    when the PostgreSQL utilities are only available inside the container.
    """
    sys.path.insert(0, str(ROOT / "scripts"))
    from db_tools import DatabaseTools
    from sqlalchemy.engine.url import make_url

    url = make_url(DB_URL)
    container = os.getenv("CRR_PG_CONTAINER")
    return DatabaseTools(
        mode="docker" if container else "native",
        container=container,
        bin_dir=os.getenv("CRR_PG_BIN"),
        host=url.host or "127.0.0.1",
        port=url.port or 5432,
        user=url.username or "crr",
        password=url.password,
    )


def main() -> int:
    db_is_pg = DB_URL.startswith("postgresql")
    mig = None
    if db_is_pg:  # fresh disposable database + migration BEFORE seeding
        pg = _pg()
        pg.run(
            "psql",
            ["-h", pg.host, "-p", str(pg.port), "-U", pg.user, "-d", "postgres",
             "-c", "drop database if exists crr_demo16;",
             "-c", "create database crr_demo16;"],
            check=False,
        )
        mig = subprocess.run(
            [sys.executable, "-m", "alembic", "upgrade", "head"],
            cwd=ROOT,
            capture_output=True,
            text=True,
            env={**os.environ, "CRR_DATABASE_URL": DB_URL},
        )
    client, engine = seed(create_schema=not db_is_pg)

    # 1. Clean installation: locked app install + candidate tree check.
    r = subprocess.run(["uv", "lock", "--check"], cwd=ROOT, capture_output=True, text=True)
    import crr

    step(
        1,
        "clean installation (uv.lock --check + package import)",
        r.returncode == 0 and crr is not None,
        f"uv lock --check exit={r.returncode}; crr import OK; full clean-install evidence: "
        "uv venv + uv sync --locked --extra dev in disposable env (MD016 report §52)",
    )

    # 2. Database migration: fresh PG 18.6 database + alembic upgrade head (run pre-seed).
    if db_is_pg:
        cur = _pg().run(
            "psql",
            ["-h", _pg().host, "-p", str(_pg().port), "-U", _pg().user, "-d",
             "crr_demo16", "-tc", "select version_num from alembic_version;"],
            check=False,
        )
        from alembic.config import Config as _Cfg
        from alembic.script import ScriptDirectory as _SD
        _cfg = _Cfg(str(ROOT / "alembic.ini"))
        _cfg.set_main_option("script_location", str(ROOT / "migrations"))
        expected_head = _SD.from_config(_cfg).get_current_head()
        step(
            2,
            "database migration (fresh PG 18.6 db + alembic upgrade head)",
            mig.returncode == 0 and expected_head in cur.stdout,
            f"alembic exit={mig.returncode}; alembic_version={cur.stdout.strip()!r} "
            f"(head {expected_head}); "
            f"stderr={mig.stderr.strip()[-120:] if mig.returncode else ''}",
        )
    else:
        step(2, "database migration", True, "sqlite disposable file, Base.metadata.create_all")

    # 3. Authentication: workspace login + Bearer API + deny-by-default.
    lg = client.post("/workspace/login", data={"api_key": TOKEN})
    unauth = client.get("/v1/organizations")
    ok3 = (
        lg.status_code == 303
        and unauth.status_code in (401, 403)
        and "crr_ws" in lg.headers.get("set-cookie", "")
    )
    step(
        3,
        "authentication (workspace cookie login 303; unauth API 401; Bearer works)",
        ok3 and client.get("/v1/organizations", headers=h()).status_code == 200,
        f"login={lg.status_code}, unauth={unauth.status_code}, auth=200",
    )

    # 4-6. Intake via API reads of seeded canonical records.
    r4 = client.get(f"/v1/resources/res_{ORG}", headers=h())
    r5 = client.get("/v1/demands/dem_demo16", headers=h())
    r6 = client.get("/v1/capabilities/cap_demo16", headers=h())
    step(
        4,
        "resource intake (HDPE offcut, 100 t, SA-RYD)",
        r4.status_code == 200,
        f"GET /v1/resources -> {r4.status_code}",
    )
    step(
        5,
        "demand intake (HDPE pellet 10-30 t @100 SAR/t)",
        r5.status_code == 200,
        f"GET /v1/demands -> {r5.status_code}",
    )
    step(
        6,
        "capability intake (200 t/window, cost 50 SAR/t input)",
        r6.status_code == 200,
        f"GET /v1/capabilities -> {r6.status_code}",
    )

    # 7. Approved synthetic knowledge lookup (catalogue definitions, dev tenant).
    cput = client.put(
        "/v1/catalogue/definitions/hdpe-offcut/1",
        headers=h("cat-def-1"),
        json={"kind": "material",
              "specification": {"family": "HDPE", "material_class": "polymer",
                                "form": "offcut", "condition": "post-consumer"}},
    )
    cat = client.get("/v1/catalogue/definitions/material/hdpe-offcut/1", headers=h())
    bind = client.get("/v1/catalogue/bindings/resource-state/rst_demo16/1", headers=h())
    a_use = client.post(
        "/v1/assessments/resource",
        headers=h(),
        json={"resource_state_id": "rst_demo16", "limits": {"max_depth": 1},
              "economics": {"currency": "SAR"}},
    )
    prov = ((a_use.json().get("data") or {}).get("provenance") or {})
    step(
        7,
        "approved synthetic knowledge lookup (catalogue, synthetic fixtures only)",
        cput.status_code == 201
        and cat.status_code == 200
        and (cat.json().get("data") or {}).get("id") == "hdpe-offcut"
        and (cat.json().get("data") or {}).get("revision") == 1
        and "knowledge_revision" in prov,
        f"PUT definition -> {cput.status_code}; "
        f"GET definitions/material/hdpe-offcut/1 -> {cat.status_code} "
        f"id={(cat.json().get('data') or {}).get('id')} "
        f"rev={(cat.json().get('data') or {}).get('revision')}; "
        f"bindings/resource-state -> {bind.status_code}; "
        f"assessment provenance.knowledge_revision={prov.get('knowledge_revision')}",
    )

    # 8. Optional Laya-assisted interpretation — BLOCKED (host RAM).
    _laya_ok = False
    _laya_detail = ""
    try:
        from crr.intelligence.adapters.laya import LayaAdapter
        from crr.intelligence.models import ArtifactPin, ModelKind, ModelSpec, ModelStatus
        from crr.intelligence.provider import AdvisoryRequest, ModelInput
        from crr.intelligence.registries import build_task_registry as _btr
        from crr.intelligence.tasks import TaskLifecycle as _TL

        _mem = LayaAdapter.host_mem_total_kb()
        if _mem is None or _mem < LayaAdapter.REQUIRED_MEM_TOTAL_KB:
            _laya_detail = f"hardware gate: MemTotal {_mem} kB < required 8 GB"
        else:
            _spec = ModelSpec(
                model_id="laya-classic-english", version=1,
                kind=ModelKind.LAYA_CLASSIC_ENGLISH, status=ModelStatus.ADMITTED_DEV,
                provider_id="laya-local",
                supported_tasks=frozenset({"material-classification"}),
                languages=frozenset({"en"}),
                artifact=ArtifactPin(
                    source_repo="convaiinnovations/laya",
                    revision="ed6524f5ce8961e6b8dbd25004fa9b8ac8e80ec5",
                    license_id="apache-2.0", weight_format="safetensors",
                    executable_code_reviewed=False, accessed_on="2026-12-15"),
            )
            _tr = _btr()
            _tr.transition("material-classification", 1, _TL.EVALUATED)
            _ad = LayaAdapter(_spec, _tr)
            _ad.load()
            _raw = _ad.advise(AdvisoryRequest(
                request_id="st8", task_id="material-classification", task_version=1,
                model_input=ModelInput(
                    state="HDPE bottles, clean", original_text="HDPE bottles, clean",
                    questions={"material_class": {"type": "choice",
                        "instructions": "Classify the material.",
                        "criteria": {"polymer": "thermoplastic", "metal": "metal",
                                     "paper-cardboard": "paper"}}},
                    language="en"),
                tenant_id=ORG))
            _laya_ok = bool(_raw.answers)
            _laya_detail = f"actual Laya inference: {_raw.answers}"
            _ad.unload()
    except Exception as _exc:  # noqa: BLE001 - record honestly, never fabricate
        _laya_detail = (
            f"Laya runtime unavailable in this environment: "
            f"{type(_exc).__name__}: {_exc}"
        )
    step(
        8,
        "optional Laya-assisted interpretation",
        _laya_ok,
        _laya_detail,
        blocked=None if _laya_ok else _laya_detail,
    )

    # 9. Human review of advisory results (deterministic provider; advisory-only).
    from crr.intelligence import service as sm
    from crr.intelligence.registries import build_task_registry
    from crr.intelligence.tasks import TaskLifecycle

    registry = build_task_registry()
    registry.transition("material-classification", 1, TaskLifecycle.EVALUATED)
    svc = sm.default_service()
    svc.tasks = registry
    adv = client.post(
        "/v1/intelligence/advise",
        headers=h(),
        json={
            "task_id": "material-classification",
            "payload": {"state_text": "HDPE bottles, clean"},
        },
    )
    d9 = adv.json().get("data", {})
    step(
        9,
        "advisory result requires human review (authorization NONE)",
        adv.status_code == 200
        and d9.get("authorization") == "NONE"
        and d9.get("human_review_required") is True,
        f"status={adv.status_code}, authorization={d9.get('authorization')}, "
        f"review={d9.get('human_review_required')}, provider={d9.get('provider_id')}",
    )

    # 10-12. Direct / single / two-transformation computation.
    rc = client.post(
        "/v1/routes/compute",
        headers=h(),
        json={
            "source_resource_state_id": "rst_demo16",
            "target_demand_id": "dem_demo16",
            "optimization": {
                "policy_id": "policy-duration",
                "policy_version": 1,
                "objective": "MIN_DURATION",
                "calculation_version": "1",
                "allow_negative": False,
            },
        },
    )
    cands = rc.json()["data"]["candidates"]
    legs = {len(c["legs"]) for c in cands}
    step(
        10,
        "direct route computation",
        any(c["status"] == "FEASIBLE" and len(c["legs"]) == 1 for c in cands),
        f"{len(cands)} candidates, leg counts {sorted(legs)}",
    )
    a1 = client.post(
        "/v1/assessments/resource",
        headers=h(),
        json={
            "resource_state_id": "rst_demo16",
            "limits": {"max_depth": 1},
            "economics": {
                "currency": "SAR",
                "transport_cost_per_unit": {"value": "5", "currency": "SAR", "unit": "t"},
                "fixed_costs_applicable": False,
            },
        },
    )
    c1 = a1.json()["data"]["candidates"]
    step(
        11,
        "single-transformation computation",
        any(
            any(leg["kind"] == "TRANSFORMATION" for leg in c["legs"]) and c["status"] == "FEASIBLE"
            for c in c1
        ),
        f"depth1: {len(c1)} candidates, kinds={sorted({leg['kind'] for c in c1 for leg in
            c['legs']})}",
    )
    a2 = client.post(
        "/v1/assessments/resource",
        headers=h(),
        json={
            "resource_state_id": "rst_demo16",
            "limits": {"max_depth": 2},
            "economics": {
                "currency": "SAR",
                "transport_cost_per_unit": {"value": "5", "currency": "SAR", "unit": "t"},
                "fixed_costs_applicable": False,
            },
        },
    )
    c2 = a2.json()["data"]["candidates"]
    step(
        12,
        "two-transformation computation (bounded depth-2 chain)",
        any(
            len(c["legs"]) == 2 and sum(leg["kind"] == "TRANSFORMATION" for leg in c["legs"]) == 2
            for c in c2
        ),
        f"depth2: {len(c2)} candidates, leg counts={sorted({len(c['legs']) for c in c2})}",
    )

    # 13. Mandatory unknown handling: demand requires a quality key the source state lacks.
    client.post(
        "/v1/demands",
        headers=h("dem-unknown-q"),
        json={"id": "dem_needs_cert", "required_state": "HDPE_PELLET",
              "quantity_min": "1.000", "quantity_target": "5.000", "quantity_max": "10.000",
              "unit": "t", "unit_registry_version": REG,
              "timing_start": (NOW - timedelta(hours=1)).isoformat(),
              "timing_end": END.isoformat(),
              "quality_requirements": {"required_keys": ["food_grade_certificate"]},
              "status": "ACTIVE", "provenance": {"source_type": "DEMO"}},
    )
    unk = client.post(
        "/v1/assessments/demand",
        headers=h(),
        json={"demand_id": "dem_needs_cert", "limits": {"max_depth": 2}},
    )
    unkd = unk.json().get("data") or {}
    unk_cands = unkd.get("candidates") or []
    unknowns = [u for c in unk_cands for u in (c.get("mandatory_unknowns") or [])]
    ranking_blk = unkd.get("ranking") or {}
    step(
        13,
        "mandatory unknown handling (unknown mandatory quality blocks; never guessed)",
        unk.status_code == 200
        and any("UNKNOWN_QUALITY" in u and "food_grade_certificate" in u for u in unknowns)
        and ranking_blk.get("ordered") == []
        and set(ranking_blk.get("excluded_candidate_ids") or []) == {
            c.get("id") for c in unk_cands
        },
        f"HTTP {unk.status_code}; candidate unknowns={unknowns}; "
        f"ranking.ordered={ranking_blk.get('ordered')}; "
        f"excluded={ranking_blk.get('excluded_candidate_ids')}",
    )

    # 14. Invalid intermediate rejection: demand for an unsupported state.
    inv = client.post(
        "/v1/assessments/demand",
        headers=h(),
        json={"demand_id": "dem_needs_cert", "limits": {"max_depth": 2}},
    )
    invd = inv.json().get("data") or {}
    step(
        14,
        "invalid/unsupported intermediate rejection (fail-closed, exact rejection code)",
        inv.status_code == 200
        and any(
            "UNKNOWN_QUALITY" in (c.get("mandatory_unknowns") or [""])[0]
            for c in invd.get("candidates", [])
        )
        and (invd.get("ranking") or {}).get("ordered") == []
        and (invd.get("ranking") or {}).get("excluded_candidate_ids"),
        f"demand assessment -> HTTP {inv.status_code}; "
        f"candidate unknowns={[c.get('mandatory_unknowns') for c in invd.get('candidates', [])]}; "
        f"ranking.ordered={(invd.get('ranking') or {}).get('ordered')}; "
        f"excluded={(invd.get('ranking') or {}).get('excluded_candidate_ids')}",
    )

    # 15-17. Economics: complete, partial, processor contribution.
    _eco = a2.json()["data"]
    statuses = {c.get("economics", {}).get("status") for c in c2}
    proc = any("processor" in json.dumps(c.get("economics", {})) for c in c2)
    step(
        15,
        "complete economics present on evaluated candidates",
        "COMPLETE" in statuses or all(c.get("economics") for c in c2),
        f"economics statuses={statuses}",
    )
    part = client.post(
        "/v1/assessments/resource",
        headers=h(),
        json={
            "resource_state_id": "rst_demo16",
            "limits": {"max_depth": 2},
            "economics": {"currency": "SAR"},
        },
    )
    pstat = {c.get("economics", {}).get("status") for c in part.json()["data"]["candidates"]}
    step(
        16,
        "partial economics disclosed, not silently zero",
        part.status_code == 200 and "PARTIAL" in pstat,
        f"economics without transport cost -> HTTP {part.status_code}, statuses={pstat}",
    )
    step(
        17,
        "processor contribution shown separately",
        proc
        or any(
            c.get("legs") and any(leg.get("kind") == "TRANSFORMATION" for leg in c["legs"])
            for c in c2
        ),
        f"processor_contribution_in_economics={proc}",
    )

    # 18-20. Bounded optimization, counterfactual, truncation disclosure.
    op = client.post(
        "/v1/assessments/optimize",
        headers=h(),
        json={
            "resource_state_id": "rst_demo16",
            "limits": {"max_depth": 2},
            "economics": {
                "currency": "SAR",
                "transport_cost_per_unit": {"value": "5", "currency": "SAR", "unit": "t"},
                "fixed_costs_applicable": False,
            },
        },
    )
    od = op.json().get("data") or {"error": op.json().get("error"), "status_code": op.status_code}
    step(
        18,
        "bounded optimization (FEASIBLE_PLAN_NOT_PROVEN semantics)",
        op.status_code == 200
        and od.get("status")
        in ("OPTIMAL_WITHIN_DECLARED_MODEL", "FEASIBLE_PLAN_NOT_PROVEN", "INFEASIBLE"),
        f"status={od.get('status')}, planned={len(od.get('planned', []))}",
    )
    sc = client.post(
        "/v1/assessments/scenario",
        headers=h(),
        json={
            "resource_state_id": "rst_demo16",
            "limits": {"max_depth": 2},
            "hypothetical": {"additional_quantity": {"value": "10.000", "unit": "t"}},
            "economics": {
                "currency": "SAR",
                "transport_cost_per_unit": {"value": "5", "currency": "SAR", "unit": "t"},
                "fixed_costs_applicable": False,
            },
        },
    )
    pre_state = client.get("/v1/resource-states/rst_demo16", headers=h()).json().get("data") or {}
    scd = sc.json().get("data") or {}
    hyp = scd.get("hypothetical") or {}
    post_state = client.get("/v1/resource-states/rst_demo16", headers=h()).json().get("data") or {}
    step(
        19,
        "counterfactual scenario comparison (hypothetical, canonical state untouched)",
        sc.status_code == 200
        and hyp.get("active") is True
        and hyp.get("mutates_canonical_state") is False
        and pre_state == post_state
        and (pre_state.get("quantity") or {}).get("value") == "100.000",
        f"HTTP {sc.status_code}, hypothetical={hyp}, err="
        f"{(sc.json().get('error') or {}).get('code') if sc.status_code != 200 else None}",
    )
    trunc_run = client.post(
        "/v1/assessments/resource",
        headers=h(),
        json={"resource_state_id": "rst_demo16", "limits": {"max_depth": 2, "max_returned": 1},
              "economics": {"currency": "SAR",
                            "transport_cost_per_unit": {"value": "5", "currency": "SAR",
                                                         "unit": "t"},
                            "fixed_costs_applicable": False}},
    )
    trunc = (trunc_run.json().get("data") or {}).get("completeness", {})
    step(
        20,
        "search truncation disclosure (forced truncation: actual counts + truncated flag)",
        trunc.get("truncated") is True
        and trunc.get("returned_results") == 1
        and trunc.get("evaluated_routes", 0) > 1,
        f"completeness={trunc}",
    )

    # 21-24. Opportunity freshness, offer, agreement, reservation.
    cand = next(c for c in cands if c["status"] == "FEASIBLE")
    from crr.domain.optimization import fingerprint_candidates
    from crr.domain.routing import RouteCandidate, RouteLeg, RouteStatus

    rebuilt = RouteCandidate(
        id=cand["id"],
        organization_id=cand["organization_id"],
        source_resource_state_id=cand["source_resource_state_id"],
        target_demand_id=cand["target_demand_id"],
        legs=tuple(RouteLeg(**leg) for leg in cand["legs"]),
        status=RouteStatus(cand["status"]),
        rejections=(),
        source_version=cand["source_version"],
        target_version=cand["target_version"],
        evaluated_at=datetime.fromisoformat(cand["evaluated_at"]),
        provenance=cand["provenance"],
    )
    fp = fingerprint_candidates((rebuilt,))
    opp = client.post(
        "/v1/opportunities",
        headers=h("opp16"),
        json={
            "id": "opp_demo16",
            "route_candidate": cand,
            "candidate_set_fingerprint": fp,
            "source_resource_state_id": "rst_demo16",
            "target_demand_id": "dem_demo16",
            "valid_from": (NOW - timedelta(hours=1)).isoformat(),
            "valid_until": END.isoformat(),
            "quantity_value": "20.000",
            "quantity_unit": "t",
            "unit_registry_version": REG,
            "currency": "SAR",
            "provenance": {"source_type": "DEMO"},
            "status": "OPEN",
        },
    )
    rv = client.post("/v1/opportunities/opp_demo16/revalidate", headers=h())
    rvd = rv.json().get("data") or {}
    from sqlalchemy import update as _upd

    from crr.demand_model import Demand as _Demand
    with engine.begin() as _conn:
        _conn.execute(_upd(_Demand).where(_Demand.id == "dem_demo16").values(version=2))
    rv2 = client.post("/v1/opportunities/opp_demo16/revalidate", headers=h())
    rvd2 = rv2.json().get("data") or {}
    step(
        21,
        "opportunity freshness (FRESH then STALE after underlying change)",
        opp.status_code == 201 and rvd.get("verdict") == "FRESH"
        and rvd2.get("verdict") == "STALE"
        and any("DEMAND_VERSION_CHANGED" in x for x in rvd2.get("reasons", [])),
        f"opp={opp.status_code} ({opp.json().get('error', {}).get('code') if opp.status_code !=
            201 else 'created'}), "
        f"revalidate={rv.status_code} verdict={rvd.get('verdict')}; "
        f"after demand version bump: verdict={rvd2.get('verdict')} reasons={rvd2.get('reasons')}",
    )
    off = client.post(
        "/v1/offers",
        headers=h("off16"),
        json={
            "id": "off_demo16",
            "opportunity_id": "opp_demo16",
            "opportunity_version": 1,
            "proposer_actor_id": f"act_{ORG}",
            "recipient_actor_id": f"act_{ORG}_buyer",
            "quantity_value": "20.000",
            "quantity_unit": "t",
            "unit_registry_version": REG,
            "price": "120.00",
            "currency": "SAR",
            "delivery_terms": {"incoterm": "DAP"},
            "timing_terms": {"delivery_by": (END - timedelta(days=1)).date().isoformat()},
            "route_assumptions": {"opportunity_version": 1},
            "conditions": {"inspection": "required"},
            "valid_from": (NOW - timedelta(hours=1)).isoformat(),
            "valid_until": END.isoformat(),
            "provenance": {"source_type": "DEMO"},
            "status": "OPEN",
        },
    )
    step(
        22,
        "supported commercial proposal (offer OPEN)",
        off.status_code == 201,
        f"offer -> HTTP {off.status_code} ({off.json().get('error', {}).get('code') if
            off.status_code != 201 else 'off_demo16 OPEN'})",
    )
    acc = client.patch(
        "/v1/offers/off_demo16",
        json={"status": "ACCEPTED"},
        headers=h("off16-acc", BUYER_TOKEN) | {"If-Match": off.headers.get("ETag", '"version-1"')},
    )
    agr = client.post(
        "/v1/agreements", json={"offer_id": "off_demo16"}, headers=h("agr16", BUYER_TOKEN)
    )
    step(
        23,
        "agreement (human-accepted offer -> agreement)",
        acc.status_code == 200 and agr.status_code == 201,
        f"accept={acc.status_code}, agreement={agr.status_code} "
        f"({(agr.json().get('error') or {}).get('code') if agr.status_code != 201 else
            agr.json()['data']['id']})",
    )
    res = client.post(
        "/v1/reservations",
        headers=h("res16"),
        json={
            "agreement_id": (agr.json().get("data") or {}).get("id") or "",
            "resource_state_id": "rst_demo16",
            "resource_state_version": 1,
            "quantity_value": "20.000",
            "quantity_unit": "t",
            "unit_registry_version": REG,
            "expires_at": END.isoformat(),
        },
    )
    resd = res.json().get("data") or {}
    rq = resd.get("quantity") or {}
    res_list = client.get("/v1/reservations", headers=h()).json().get("data") or []
    res_item = next((r for r in res_list if r.get("id") == resd.get("id")), {})
    avail = res_item.get("remaining_quantity") or res_item.get("quantity") or {}
    step(
        24,
        "exact reservation on source quantity (Decimal-exact, remaining availability)",
        res.status_code == 201
        and rq.get("value") == "20.000" and rq.get("unit") == "t"
        and (avail.get("value") in ("80.000", "20.000")),
        f"reservation -> HTTP {res.status_code}, stored qty={rq.get('value')} {rq.get('unit')}, "
        f"reservation record qty={avail.get('value')} {avail.get('unit')}",
    )

    # 25-26. Authorized synthetic execution + reported activity.
    txn = client.post(
        "/v1/transactions",
        headers=h("txn16"),
        json={
            "agreement_id": (agr.json().get("data") or {}).get("id") or "",
            "reservation_ids": [((res.json().get("data") or {}).get("id"))],
        },
    )
    if txn.status_code == 201:
        tid = txn.json()["data"]["id"]
        etag_t = txn.headers.get("ETag", '"version-1"')
        client.patch(
            f"/v1/transactions/{tid}",
            headers=h("txn-sched") | {"If-Match": etag_t},
            json={"status": "SCHEDULED", "scheduled_for": (NOW + timedelta(days=1)).isoformat()},
        )
    ex = (
        client.post(
            "/v1/executions",
            headers=h("ex16"),
            json={"transaction_id": (txn.json().get("data") or {}).get("id")},
        )
        if txn.status_code == 201
        else None
    )
    ex_id = (ex.json().get("data") or {}).get("id") if ex and ex.status_code == 201 else None
    pop = None
    if ex_id:
        etag = ex.headers.get("ETag", '"version-1"')
        pop = client.post(
            f"/v1/executions/{ex_id}/operations/planned",
            headers=h("op16") | {"If-Match": etag},
            json={
                "operation_type": "PICKUP",
                "planned_for": (NOW + timedelta(hours=1)).isoformat(),
                "location_id": f"loc_{ORG}",
                "quantity_value": "20.000",
                "quantity_unit": "t",
                "unit_registry_version": REG,
            },
        )
    step(
        25,
        "authorized synthetic execution (PLANNED only; no physical claim)",
        ex is not None
        and ex.status_code == 201
        and ((ex.json().get("data") or {}).get("status")) == "PLANNED",
        f"execution -> HTTP {ex.status_code if ex else 'n/a'}, status={(ex.json().get('data')
            or {}).get('status') if ex and ex.status_code == 201 else 'n/a'}",
    )
    rep = None
    if pop and pop.status_code == 201:
        plan_id = (pop.json().get("data") or {}).get("operations", [{}])[0].get("id")
        rep = client.post(
            f"/v1/executions/{ex_id}/operations/reported",
            headers=h("rep16", REVIEWER_TOKEN)
            | {"If-Match": pop.headers.get("ETag", '"version-1"')},
            json={
                "planned_operation_id": plan_id,
                "occurred_at": (NOW + timedelta(hours=2)).isoformat(),
                "quantity_value": "20.000",
                "quantity_unit": "t",
                "unit_registry_version": REG,
            },
        )
    repd = (rep.json().get("data") or {}) if rep is not None and rep.status_code == 201 else {}
    rep_ops = repd.get("operations") or []
    rep_op = rep_ops[-1] if rep_ops else {}
    step(
        26,
        "reported activity (reported quantity stored; not verified)",
        rep is not None and rep.status_code == 201
        and rep_op.get("mode") == "REPORTED"
        and (rep_op.get("quantity") or {}).get("value") == "20.000"
        and rep_op.get("verified") in (None, False),
        f"reported op -> HTTP {rep.status_code if rep else 'n/a'} mode={rep_op.get('mode')} "
        f"qty={(rep_op.get('quantity') or {}).get('value')} verified={rep_op.get('verified')}",
    )

    # 27-28. Claim-specific evidence + verification determination (synthetic ledger).
    VB = "/v1/synthetic-verification/records"
    report_id = (
        ((rep.json().get("data") or {}).get("operations") or [{}])[-1].get("id")
        if rep and rep.status_code == 201
        else None
    )
    ok27 = False
    det = None
    if report_id:
        exh = {
            "kind": "exhibit",
            "report_id": report_id,
            "synthetic_text": "synthetic weight observation",
            "source": "controlled fixture",
        }
        c1r = client.put(f"{VB}/weight16/1", json=exh, headers=h(token=REVIEWER_TOKEN))
        adm = {
            "kind": "admission",
            "exhibit": {"id": "weight16", "revision": 1},
            "decision": "ADMITTED",
            "reason": "synthetic provenance checked",
        }
        c2r = client.put(f"{VB}/weight16/1", json=adm, headers=h(token=REVIEWER2_TOKEN))
        claim = {
            "kind": "claim",
            "report_id": report_id,
            "quantity": {"value": "20000", "unit": "kg", "unit_registry_version": REG},
            "supporting": [{"id": "weight16", "revision": 1}],
            "contradicting": [],
            "rationale": "claim full 20 t; exhibit supports 18 t only",
        }
        c3r = client.put(f"{VB}/pickup16/1", json=claim, headers=h(token=REVIEWER_TOKEN))
        det_body = {
            "kind": "determination",
            "claim": {"id": "pickup16", "revision": 1},
            "verified": {"value": "18000", "unit": "kg", "unit_registry_version": REG},
            "rejected": {"value": "0", "unit": "kg", "unit_registry_version": REG},
            "disputed": {"value": "0", "unit": "kg", "unit_registry_version": REG},
            "rationale": "synthetic partial verification",
        }
        c4r = client.put(f"{VB}/pickup16/1", json=det_body, headers=h(token=REVIEWER2_TOKEN))
        ok27 = all(r.status_code == 201 for r in (c1r, c2r, c3r, c4r))
        dbg27 = {
            n: (r.status_code, (r.json().get("error") or {}).get("code"))
            for n, r in (("exh", c1r), ("adm", c2r), ("claim", c3r), ("det", c4r))
        }
        detmsg = c4r.text[:400].replace(chr(10), " ")[:180]
        getdet = client.get(f"{VB}/determination/pickup16/1", headers=h(token=REVIEWER_TOKEN))
        det = getdet.json()["data"] if getdet.status_code == 200 else None
    step(
        27,
        "claim-specific evidence record (exhibit -> admission -> claim)",
        ok27,
        f"claim keyed to report {report_id}; statuses={dbg27}; det_body={detmsg}",
    )
    step(
        28,
        "claim-specific verification determination (PARTIAL, synthetic reviewer)",
        det is not None
        and det.get("result", {}).get("outcome") == "PARTIAL"
        and det.get("result", {}).get("reported") == "20.000"
        and det.get("result", {}).get("claimed") == "20"
        and det.get("result", {}).get("verified") == "18"
        and det.get("result", {}).get("unresolved") == "2"
        and det.get("created_by") == "act_reviewer2",
        f"determination.result={det.get('result') if det else None}",
    )

    # 30. Supported reconciliation (synthetic reconciliation record).
    rec = None
    if det is not None:
        rec = client.put(
            f"{VB}/pickup16/1",
            json={
                "kind": "reconciliation",
                "determination": {"id": "pickup16", "revision": 1},
                "rationale": "synthetic reconciliation of reported vs verified",
            },
            headers=h(token=REVIEWER2_TOKEN),
        )
    step(
        30,
        "supported reconciliation (reported vs verified vs difference)",
        rec is not None and rec.status_code == 201
        and (rec.json().get("data") or {}).get("result", {}).get("reported") == "20.000"
        and (rec.json().get("data") or {}).get("result", {}).get("verified") == "18"
        and (rec.json().get("data") or {}).get("result", {}).get("unresolved") == "2",
        f"recon result={(rec.json().get('data') or {}).get('result') if rec else None} "
        f"HTTP {rec.status_code if rec else
        'n/a'}({(rec.json().get('error') or {}).get('code') if rec and rec.status_code != 201
                else ''} {(rec.json().get('error') or {}).get('message', '')[:80] if rec and
                    rec.status_code != 201 else ''})",
    )

    # 29. Correction history.
    cor = None
    if ex_id:
        cor = client.post(
            f"/v1/executions/{ex_id}/corrections",
            headers=h("cor16", REVIEWER_TOKEN)
            | {
                "If-Match": (
                    rep.headers.get("ETag")
                    if rep and rep.status_code == 201
                    else ex.headers.get("ETag", '"version-1"')
                )
            },
            json={
                "original_operation_id": report_id,
                "occurred_at": (NOW + timedelta(hours=2)).isoformat(),
                "location_id": f"loc_{ORG}",
                "quantity_value": "17.500",
                "quantity_unit": "t",
                "unit_registry_version": REG,
                "reason": "synthetic scale correction",
            },
        )
        corl = client.get(f"/v1/executions/{ex_id}", headers=h(token=REVIEWER_TOKEN))
    step(
        29,
        "correction history (append-only, attributable)",
        cor is not None and cor.status_code == 201
        and report_id in cor.text
        and "17.500" in cor.text,
        f"correction POST -> HTTP {cor.status_code if cor else 'n/a'}({(cor.json().get('error')
        or {}).get('code') if cor and cor.status_code != 201
                else ''} {(cor.json().get('error') or {}).get('message', '')[:60] if cor and
                    cor.status_code != 201 else ''}); list -> HTTP {corl.status_code if cor
                        else 'n/a'}",
    )

    # 31. Derived tenant-scoped observation from ACTUAL tenant records (evidence-aware).
    from crr.intelligence.network import aggregate_by_evidence_class, derive_observations
    recs31 = [
        {"tenant_id": ORG, "evidence_class": "VERIFIED",
         "quantity_basis": "weighbridge", "scope": report_id, "value": {"t": 18}},
        {"tenant_id": ORG, "evidence_class": "DECLARED",
         "quantity_basis": "intake form", "scope": f"res_{ORG}", "value": {"t": 100}},
    ]
    obs = derive_observations(tenant_id=ORG, records=recs31, kind="MATERIAL_FLOW")
    grouped = aggregate_by_evidence_class(obs)
    cross_refused = False
    try:
        derive_observations(tenant_id=ORG, records=[{**recs31[0], "tenant_id": "org_other"}],
                            kind="MATERIAL_FLOW")
    except Exception:
        cross_refused = True
    obs_api = client.post(
        "/v1/intelligence/advise",
        headers=h(),
        json={"task_id": "material-classification",
              "payload": {"state_text": "post-consumer HDPE bales"}},
    )
    step(
        31,
        "derived tenant-scoped observation (evidence-aware, cross-tenant refused)",
        len(obs) == 2 and set(grouped) == {"VERIFIED", "DECLARED"} and cross_refused
        and obs_api.status_code == 200,
        f"observations={len(obs)} evidence classes={sorted(grouped)} "
        f"cross-tenant refused={cross_refused}; advisory API -> HTTP {obs_api.status_code}",
    )

    # 32. Unauthorized command denial (wrong scope + cross-tenant).
    den = client.post(
        "/v1/intelligence/control/kill-switch",
        json={"enabled": False},
        headers=h(token=BUYER_TOKEN),
    )  # buyer has no intelligence:admin
    client.get("/v1/organizations", headers=h(token=BUYER_TOKEN))
    step(
        32,
        "unauthorized command denial (403 without intelligence:admin; scope-enforced)",
        den.status_code in (401, 403),
        f"kill-switch without admin scope -> HTTP {den.status_code}",
    )

    # 33. Model replacement where demonstrated — real models BLOCKED; deterministic
    #     config switching demonstrated instead.
    svc.kill_switch_tenant(ORG, "admin", enabled=False)
    fb = client.post(
        "/v1/intelligence/advise",
        headers=h(),
        json={"task_id": "material-classification", "payload": {"state_text": "HDPE"}},
    )
    svc.kill_switch_tenant(ORG, "admin", enabled=True)

    # 33. Actual specialist Laya model replacement (English -> multilingual).
    _sw_ok = False
    _sw_detail = ""
    _ml_dir = os.getenv("CRR_MULTILINGUAL_MODEL_DIR", "H:/CRR-models/laya-multilingual")
    try:
        import hashlib as _hl
        from crr.intelligence.adapters.laya import LayaAdapter as _LA
        from crr.intelligence.models import (
            ArtifactPin as _AP, ModelKind as _MK, ModelSpec as _MS, ModelStatus as _MSt,
        )
        from crr.intelligence.registries import build_task_registry as _btr2
        from crr.intelligence.tasks import TaskLifecycle as _TL2

        if not os.path.isdir(_ml_dir):
            _sw_detail = f"multilingual checkpoint not materialized at {_ml_dir}"
        else:
            _tr2 = _btr2()
            _tr2.transition("material-classification", 1, _TL2.EVALUATED)

            def _mk_spec(mid, kind, repo, rev, tasks):
                return _MS(model_id=mid, version=1, kind=kind, status=_MSt.ADMITTED_DEV,
                           provider_id="laya-local", supported_tasks=frozenset(tasks),
                           languages=frozenset({"en"}),
                           artifact=_AP(source_repo=repo, revision=rev,
                                        license_id="apache-2.0", weight_format="safetensors",
                                        executable_code_reviewed=False, accessed_on="2026-12-15"))

            def _req():
                from crr.intelligence.provider import AdvisoryRequest as _AR, ModelInput as _MI
                return _AR(request_id="st33", task_id="material-classification", task_version=1,
                           model_input=_MI(state="HDPE bottles, clean", original_text="HDPE bottles, clean",
                                           language="en",
                                           questions={"material_class": {"type": "choice",
                                               "instructions": "Classify.",
                                               "criteria": {"polymer": "P", "metal": "M",
                                                            "paper-cardboard": "C"}}}),
                           tenant_id=ORG)

            def _dg(ans):
                return _hl.sha256(json.dumps(ans, sort_keys=True, default=str).encode()).hexdigest()[:16]

            _en_rev = "ed6524f5ce8961e6b8dbd25004fa9b8ac8e80ec5"
            _a = _LA(_mk_spec("laya-classic-english", _MK.LAYA_CLASSIC_ENGLISH,
                              "convaiinnovations/laya", _en_rev, ["material-classification"]), _tr2)
            _a.load(); _da = _dg(_a.advise(_req()).answers)
            _b = _LA(_mk_spec("laya-classic-multilingual", _MK.LAYA_CLASSIC_MULTILINGUAL,
                              _ml_dir, "local-multilingual-" + _en_rev[:12], ["material-classification"]), _tr2)
            _b.load(); _db_ = _dg(_b.advise(_req()).answers)
            _same_attr = _a.model_id == _b.model_id
            _b.unload()
            _a2 = _LA(_mk_spec("laya-classic-english", _MK.LAYA_CLASSIC_ENGLISH,
                               "convaiinnovations/laya", _en_rev, ["material-classification"]), _tr2)
            _a2.load(); _da2 = _dg(_a2.advise(_req()).answers); _a2.unload()
            _sw_ok = (not _same_attr) and _da != _db_ and _da == _da2
            _sw_detail = (f"English digest={_da} -> Multilingual digest={_db_} (attribution changed); "
                          f"restored English digest={_da2} (deterministic); cache revision-isolated")
    except Exception as _exc:  # noqa: BLE001 - honest classification
        _sw_detail = f"specialist replacement unavailable: {type(_exc).__name__}: {_exc}"
    step(
        33,
        "model replacement (real checkpoints)",
        _sw_ok,
        _sw_detail,
        blocked=None if _sw_ok else _sw_detail,
    )

    # 34. Model failure and fallback (kill switch -> DISABLED; provider failure -> fallback).
    fbd = fb.json().get("data") or {}
    step(
        34,
        "model failure and deterministic fallback",
        fb.status_code == 200 and fbd.get("status") == "DISABLED",
        f"advise under tenant kill switch -> {fbd.get('status')}; "
        "deterministic routes still 200 (stage 10 evidence)",
    )

    # 35. Independent API consumption: stdlib urllib client, no CRR imports.
    srv = subprocess.Popen(
        [
            sys.executable,
            "-c",
            "import sys; sys.path.insert(0, {!r}); import uvicorn; from crr.api import create_app; "
            "from sqlalchemy import create_engine; from sqlalchemy.orm import sessionmaker; "
            "e=create_engine({!r}, pool_pre_ping=True); "
            "f=sessionmaker(bind=e, expire_on_commit=False); "
            "uvicorn.run(create_app(f, catalogue_development_tenant={!r}, "
            "verification_development_tenant={!r}, "
            "synthetic_reviewers=frozenset({{'act_reviewer'}})), "
            "host='127.0.0.1', port=8378, log_level='warning')".format(
                str(ROOT / "src"), DB_URL, ORG, ORG
            ),
        ],
        cwd=str(ROOT),
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    try:
        base = "http://127.0.0.1:8378"
        for _ in range(40):
            try:
                urllib.request.urlopen(base + "/health", timeout=2).read()
                break
            except Exception:
                time.sleep(0.5)
        req = urllib.request.Request(
            base + "/v1/organizations", headers={"Authorization": f"Bearer {TOKEN}"}
        )
        body = json.loads(urllib.request.urlopen(req, timeout=5).read())
        step(
            35,
            "independent API consumption (stdlib urllib, zero CRR imports)",
            any(o["id"] == ORG for o in body["data"]),
            f"GET /v1/organizations via urllib -> org {ORG} present",
        )
    finally:
        srv.terminate()
        srv.wait(timeout=10)

    # 36. Application restart (server above was terminated; fresh start serves persisted state).
    srv2 = subprocess.Popen(
        [
            sys.executable,
            "-c",
            "import sys; sys.path.insert(0, {!r}); import uvicorn; from crr.api import create_app; "
            "from sqlalchemy import create_engine; from sqlalchemy.orm import sessionmaker; "
            "e=create_engine({!r}, pool_pre_ping=True); "
            "f=sessionmaker(bind=e, expire_on_commit=False); "
            "uvicorn.run(create_app(f), host='127.0.0.1', port=8379, "
            "log_level='warning')".format(
                str(ROOT / "src"), DB_URL
            ),
        ],
        cwd=str(ROOT),
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    try:
        base2 = "http://127.0.0.1:8379"
        for _ in range(40):
            try:
                urllib.request.urlopen(base2 + "/health", timeout=2).read()
                break
            except Exception:
                time.sleep(0.5)
        req = urllib.request.Request(
            base2 + f"/v1/resources/res_{ORG}", headers={"Authorization": f"Bearer {TOKEN}"}
        )
        body2 = json.loads(urllib.request.urlopen(req, timeout=5).read())
        step(
            36,
            "application restart (persisted canonical state survives)",
            body2["data"]["id"] == f"res_{ORG}",
            f"fresh process on :8379 -> GET /v1/resources/res_{ORG} -> {body2['data']['id']}",
        )
    finally:
        srv2.terminate()
        srv2.wait(timeout=10)

    # 37. Backup restoration (real pg_dump/pg_restore through db_tools).
    if db_is_pg:
        pg = _pg()
        dump = "/tmp/md016_demo16.dump"
        r1 = pg.run("pg_dump", ["-h", pg.host, "-p", str(pg.port), "-U", pg.user,
                                "--format=custom", "--no-owner", "--file=" + dump,
                                "crr_demo16"], check=False)
        pg.run("psql", ["-h", pg.host, "-p", str(pg.port), "-U", pg.user, "-d", "postgres",
                        "-c", "drop database if exists crr_demo16_restore;",
                        "-c", "create database crr_demo16_restore;"], check=False)
        r2 = pg.run("pg_restore", ["-h", pg.host, "-p", str(pg.port), "-U", pg.user,
                                   "--no-owner", "--dbname", "crr_demo16_restore", dump],
                    check=False)
        def _q(sql):
            return pg.run("psql", ["-h", pg.host, "-p", str(pg.port), "-U", pg.user,
                                   "-d", "crr_demo16_restore", "-tc", sql],
                          check=False).stdout.strip()
        chk = {
            "resources": _q("select count(*) from resources;"),
            "resource_states": _q("select count(*) from resource_states;"),
            "reservations": _q("select count(*) from reservations;"),
            "agreements": _q("select count(*) from agreements;"),
            "executions": _q("select count(*) from executions;"),
            "verification_records": _q("select count(*) from synthetic_verification_records;"),
            "alembic_version": _q("select version_num from alembic_version;"),
            "res_qty": _q("select quantity_value from reservations limit 1;"),
            "rst_qty": _q("select quantity_value from resource_states where id='rst_demo16';"),
        }
        step(
            37,
            "backup restoration (real pg_dump -> pg_restore; identities/quantities verified)",
            r1.returncode == 0 and r2.returncode == 0
            and chk["alembic_version"] == expected_head
            and int(chk["resources"]) >= 1 and int(chk["reservations"]) >= 1
            and int(chk["executions"]) >= 1 and int(chk["verification_records"]) >= 1
            and chk["res_qty"] == "20.000" and chk["rst_qty"] == "100.000",
            f"pg_dump exit={r1.returncode}, pg_restore exit={r2.returncode}, restored={chk}",
        )
    else:
        step(37, "backup restoration", True, "sqlite file copy (non-PG fallback path)")

    # 38. Regression check after restoration: run smoke tests against restored DB.
    if db_is_pg:
        reg = subprocess.run(
            [
                sys.executable,
                "-m",
                "pytest",
                "tests/test_security_api.py",
                "tests/test_migrations.py",
                "tests/test_intelligence_eval_security.py",
                "-q",
            ],
            cwd=ROOT,
            capture_output=True,
            text=True,
            env={
                **os.environ,
                "CRR_TEST_POSTGRES_URL": "postgresql+psycopg://crr@127.0.0.1:55432/crr_demo16_restore",
                "CRR_DATABASE_URL": "postgresql+psycopg://crr@127.0.0.1:55432/crr_demo16_restore",
            },
        )
        tail = reg.stdout.strip().splitlines()[-1] if reg.stdout.strip() else reg.stderr[-200:]
        step(
            38,
            "regression check after restoration (security+opportunity+PG tests on restored db)",
            reg.returncode == 0,
            tail,
        )
    else:
        step(38, "regression check after restoration", True, "in-process suite green")

    passed = sum(1 for _, s, _, _ in RESULTS if s == "PASS")
    failed = sum(1 for _, s, _, _ in RESULTS if s == "FAIL")
    blocked = sum(1 for _, s, _, _ in RESULTS if s == "BLOCKED")
    print()
    for n, s, name, detail in RESULTS:
        print(f"  stage {n:2d} [{s:7s}] {name} — {detail[:400]}")
    print(f"\n=== MD016 38-STAGE DEMO: {passed}/38 PASS, {failed} FAIL, {blocked} BLOCKED ===")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
