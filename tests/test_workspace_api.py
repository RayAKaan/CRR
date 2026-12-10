"""MD008-C workspace tests: synthetic-demo browser UI over the shared assessment service."""

from datetime import UTC, datetime
from hashlib import sha256

from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from crr.api import create_app
from crr.models import Actor, APIKey, Base, Organization, ResourceState
from crr.workspace_api import BANNER, FORBIDDEN_CLAIMS

NOW = datetime.now(UTC).replace(microsecond=0)


def make_client(org_id: str = "org_a", scopes: list[str] | None = None, token: str = "ws-secret"):
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, expire_on_commit=False)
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
            APIKey(
                id=f"key_{org_id}",
                organization_id=org_id,
                actor_id=f"act_{org_id}",
                secret_hash=sha256(token.encode()).hexdigest(),
                scopes=scopes or ["assessments:compute"],
                revoked=False,
                created_at=NOW,
            )
        )
    return TestClient(create_app(factory)), token, engine


def login(client: TestClient, token: str) -> TestClient:
    response = client.post("/workspace/login", data={"api_key": token}, follow_redirects=False)
    assert response.status_code == 303
    return client


def test_workspace_requires_login_and_synthetic_banner():
    client, _token, _engine = make_client()
    response = client.get("/workspace", follow_redirects=False)
    assert response.status_code == 303
    assert "/workspace/login" in response.headers["location"]
    page = client.get("/workspace/login")
    assert page.status_code == 200
    assert "SYNTHETIC DEMO" in page.text


def test_login_dashboard_dataset_run_and_inspection():
    client, token, engine = make_client()
    login(client, token)
    dashboard = client.get("/workspace")
    assert dashboard.status_code == 200
    assert "SYNTHETIC DEMO" in dashboard.text
    assert "org_a" in dashboard.text

    # Dataset selection: load preset synthetic dataset.
    loaded = client.post("/workspace/datasets/A_hdpe_pellet/load")
    assert loaded.status_code == 200
    assert "A_hdpe_pellet" in loaded.text

    # Execution: resource-first run through the shared assessment service.
    run = client.post(
        "/workspace/run",
        data={
            "mode": "resource_first",
            "resource_state_id": "rst_org_a_hdpe",
            "demand_id": "dem_org_a_direct",
            "currency": "SAR",
            "perspective": "BUYER",
            "transport": "5",
            "transport_unit": "t",
            "transport_applicable": "on",
            "fixed_label": "handling",
            "fixed_value": "100",
            "fixed_applicable": "on",
        },
        follow_redirects=False,
    )
    assert run.status_code == 303
    run_url = run.headers["location"]
    assert run_url.startswith("/workspace/runs/")

    # Inspection: results page with route visualization, economics, blockers, export.
    page = client.get(run_url)
    assert page.status_code == 200
    assert "SYNTHETIC DEMO" in page.text
    assert "<svg" in page.text  # route visualization
    assert "TRANSFORMATION" in page.text
    assert "economics" in page.text
    assert "not network-wide" in page.text
    assert "Export JSON" in page.text and "Export CSV" in page.text
    assert "records_available_for_consideration" in page.text
    # Ranking present (economics fully supplied -> COMPARABLE).
    assert "rank" in page.text

    # Export JSON.
    run_id = run_url.rsplit("/", 1)[-1]
    export = client.get(f"/workspace/runs/{run_id}/export.json")
    assert export.status_code == 200
    payload = export.json()
    assert payload["meta"]["synthetic_demo"] is True
    assert payload["data"]["direction"] == "RESOURCE_FIRST"
    assert payload["data"]["ranking"]["ordered"]
    assert payload["data"]["provenance"]["workspace"] == "CRR_WORKSPACE_SYNTHETIC_DEMO"

    # Export CSV.
    csv_response = client.get(f"/workspace/runs/{run_id}/export.csv")
    assert csv_response.status_code == 200
    assert "candidate_id" in csv_response.text.splitlines()[0]
    assert "TRANSFORMATION" in csv_response.text
    assert csv_response.headers.get("x-crr-synthetic-demo") == "true"


def test_demand_first_run_and_blockers_are_shown():
    client, token, engine = make_client()
    login(client, token)
    client.post("/workspace/datasets/B_aluminum_contrast/load")
    run = client.post(
        "/workspace/run",
        data={
            "mode": "demand_first",
            "resource_state_id": "rst_org_a_alu",
            "demand_id": "dem_org_a_hdpeB",
            "currency": "SAR",
            "perspective": "BUYER",
            "transport": "",
            "transport_applicable": "on",
            "fixed_label": "",
            "fixed_value": "",
            "fixed_applicable": "on",
        },
        follow_redirects=False,
    )
    assert run.status_code == 303
    page = client.get(run.headers["location"])
    assert page.status_code == 200
    # Material-incompatible blocker / unrealized opportunity is disclosed.
    assert "MATERIAL_OR_STATE_INCOMPATIBLE" in page.text
    # Omitted applicable economics -> PARTIAL disclosed, never ranked.
    assert "PARTIAL" in page.text
    assert "no ranked candidates" in page.text


def test_data_entry_creates_synthetic_records_in_own_tenant_only():
    client, token, engine = make_client()
    login(client, token)
    state = client.post(
        "/workspace/enter/state",
        follow_redirects=False,
        data={
            "state_id": "rst_ws1",
            "resource_id": "res_ws1",
            "state_type": "HDPE_OFFCUT",
            "quantity": "42.000",
            "unit": "t",
        },
    )
    assert state.status_code == 303
    demand = client.post(
        "/workspace/enter/demand",
        follow_redirects=False,
        data={
            "demand_id": "dem_ws1",
            "required_state": "HDPE_OFFCUT",
            "minimum": "5.000",
            "target": "10.000",
            "maximum": "20.000",
            "unit": "t",
            "price": "100",
            "currency": "SAR",
        },
    )
    assert demand.status_code == 303
    dashboard = client.get("/workspace")
    assert "rst_ws1" in dashboard.text
    assert "dem_ws1" in dashboard.text
    assert "CRR_WORKSPACE_SYNTHETIC_DEMO" in dashboard.text

    factory = sessionmaker(bind=engine, expire_on_commit=False)
    with factory.begin() as session:
        row = session.get(ResourceState, "rst_ws1")
        assert row is not None
        assert row.organization_id == "org_a"
        assert row.provenance["source_type"] == "CRR_WORKSPACE_SYNTHETIC_DEMO"
        assert str(row.quantity_value) == "42.000"

    # Invalid input -> safe 400, no mutation.
    bad = client.post(
        "/workspace/enter/state",
        data={
            "state_id": "rst_bad",
            "resource_id": "res_bad",
            "state_type": "X",
            "quantity": "not-a-number",
            "unit": "t",
        },
    )
    assert bad.status_code == 400
    assert "Safe error" in bad.text
    assert "Traceback" not in bad.text


def test_workspace_is_tenant_isolated():
    client_a, token_a, _ = make_client("org_a")
    login(client_a, token_a)
    client_a.post("/workspace/datasets/A_hdpe_pellet/load")
    run = client_a.post(
        "/workspace/run",
        data={
            "mode": "resource_first",
            "resource_state_id": "rst_org_a_hdpe",
            "demand_id": "dem_org_a_direct",
            "currency": "SAR",
            "perspective": "BUYER",
            "transport": "5",
            "transport_unit": "t",
            "transport_applicable": "on",
            "fixed_label": "handling",
            "fixed_value": "100",
            "fixed_applicable": "on",
        },
        follow_redirects=False,
    )
    run_id = run.headers["location"].rsplit("/", 1)[-1]

    client_b, token_b, _ = make_client("org_b", token="other-secret")
    login(client_b, token_b)
    # org_b cannot see org_a's run, records, or export.
    assert client_b.get(f"/workspace/runs/{run_id}").status_code == 404
    assert client_b.get(f"/workspace/runs/{run_id}/export.json").status_code == 404
    assert client_b.get(f"/workspace/runs/{run_id}/export.csv").status_code == 404
    dashboard_b = client_b.get("/workspace")
    assert "rst_org_a_hdpe" not in dashboard_b.text
    # org_b cannot run against org_a's state id.
    run_b = client_b.post(
        "/workspace/run",
        data={"mode": "resource_first", "resource_state_id": "rst_org_a_hdpe", "demand_id": "x"},
    )
    assert run_b.status_code == 404


def test_workspace_run_is_read_only_for_canonical_state():
    client, token, engine = make_client()
    login(client, token)
    client.post("/workspace/datasets/A_hdpe_pellet/load")
    client.post(
        "/workspace/run",
        data={
            "mode": "resource_first",
            "resource_state_id": "rst_org_a_hdpe",
            "demand_id": "dem_org_a_direct",
            "currency": "SAR",
            "transport": "5",
            "transport_unit": "t",
            "transport_applicable": "on",
            "fixed_label": "handling",
            "fixed_value": "100",
            "fixed_applicable": "on",
        },
    )
    factory = sessionmaker(bind=engine, expire_on_commit=False)
    with factory.begin() as session:
        row = session.execute(
            select(ResourceState).where(ResourceState.id == "rst_org_a_hdpe")
        ).scalar_one()
        assert str(row.quantity_value) == "100.000"
        assert row.resource_version == 1


def test_workspace_pages_contain_no_forbidden_claims():
    client, token, _ = make_client()
    login(client, token)
    client.post("/workspace/datasets/A_hdpe_pellet/load")
    run = client.post(
        "/workspace/run",
        data={
            "mode": "resource_first",
            "resource_state_id": "rst_org_a_hdpe",
            "demand_id": "dem_org_a_direct",
            "currency": "SAR",
            "transport": "5",
            "transport_unit": "t",
            "transport_applicable": "on",
            "fixed_label": "handling",
            "fixed_value": "100",
            "fixed_applicable": "on",
        },
        follow_redirects=False,
    )
    pages = [
        client.get("/workspace").text,
        client.get("/workspace/datasets").text,
        client.get("/workspace/enter").text,
        client.get("/workspace/run").text,
        client.get(run.headers["location"]).text,
    ]
    for page in pages:
        assert "SYNTHETIC DEMO" in page
        for claim in FORBIDDEN_CLAIMS:
            assert claim not in page.lower(), claim
    assert BANNER.split("—")[0].strip() in pages[0]


def test_workspace_requires_assessment_scope():
    client, token, _ = make_client(scopes=["resources:read"])
    response = client.post("/workspace/login", data={"api_key": token})
    assert response.status_code == 403


# --- MD008-I: datasets A-H --------------------------------------------------------

DATASET_EXPECTATIONS = {
    "A_hdpe_pellet": ("rst_{org}_hdpe", "dem_{org}_direct", "resource_first", "rank #"),
    "B_aluminum_contrast": (
        "rst_{org}_alu",
        "dem_{org}_hdpeB",
        "resource_first",
        "MATERIAL_OR_STATE_INCOMPATIBLE",
    ),
    "C_quantity_shortfall": ("rst_{org}_c", "dem_{org}_c", "resource_first", "QUANTITY_SHORTFALL"),
    "D_fully_reserved": ("rst_{org}_d", "dem_{org}_d", "resource_first", "QUANTITY_SHORTFALL"),
    "E_mixed_unit_reservation": (
        "rst_{org}_e",
        "dem_{org}_e",
        "resource_first",
        "AVAILABILITY_UNKNOWN",
    ),
    "F_partial_economics": ("rst_{org}_f", "dem_{org}_f", "resource_first", "PARTIAL"),
    "G_mandatory_unknown": ("rst_{org}_g", "dem_{org}_g", "resource_first", "density_certificate"),
    "H_multi_demand_ranking": ("rst_{org}_h", "dem_{org}_h1", "resource_first", "rank #"),
}


def _run_workspace(client, state_id, demand_id, mode="resource_first", transport="5"):
    data = {
        "mode": mode,
        "resource_state_id": state_id,
        "demand_id": demand_id,
        "currency": "SAR",
        "perspective": "BUYER",
        "transport": transport,
        "transport_unit": "t",
        "transport_applicable": "on",
        "fixed_label": "handling",
        "fixed_value": "100",
        "fixed_applicable": "on",
    }
    run = client.post("/workspace/run", data=data, follow_redirects=False)
    assert run.status_code == 303, run.text
    return client.get(run.headers["location"]).text


def test_all_datasets_A_to_H_load_and_produce_expected_outcomes():
    from crr.workspace_api import PRESET_DATASETS

    assert sorted(PRESET_DATASETS) == sorted(DATASET_EXPECTATIONS), "datasets A-H must all exist"
    for key, (state_tpl, demand_tpl, mode, expected) in DATASET_EXPECTATIONS.items():
        client, token, _ = make_client(f"org_{key}")
        login(client, token)
        loaded = client.post(f"/workspace/datasets/{key}/load")
        assert loaded.status_code == 200, loaded.text
        page = _run_workspace(
            client,
            state_tpl.replace("{org}", f"org_{key}"),
            demand_tpl.replace("{org}", f"org_{key}"),
            mode=mode,
            transport="" if key == "F_partial_economics" else "5",
        )
        assert "SYNTHETIC DEMO" in page
        assert expected in page, f"{key}: expected {expected!r} in results page"


def test_dataset_F_omitted_applicable_economics_is_partial_and_unranked():
    client, token, _ = make_client("org_F")
    login(client, token)
    client.post("/workspace/datasets/F_partial_economics/load")
    page = _run_workspace(client, "rst_org_F_f", "dem_org_F_f", transport="")
    assert "PARTIAL" in page
    assert "no ranked candidates" in page
    assert "transport (applicable, not supplied)" in page


def test_dataset_E_mixed_unit_reservation_fails_closed():
    client, token, _ = make_client("org_E")
    login(client, token)
    client.post("/workspace/datasets/E_mixed_unit_reservation/load")
    page = _run_workspace(client, "rst_org_E_e", "dem_org_E_e")
    assert "AVAILABILITY_UNKNOWN" in page
    assert "unknown" in page  # available_quantity shown as unknown, never guessed
