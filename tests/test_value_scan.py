"""P20 Launch - CRR Value Scan: deterministic engine, qualification cases and API.

The 20 cases are the launch financial-qualification matrix (frozen; never edited
in place). The engine computes the answers - the matrix is not wired in as an
answer key.
"""

import hashlib
from datetime import UTC, date, datetime
from decimal import Decimal

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from crr.api import create_app
from crr.models import Actor, APIKey, Base, Organization
from crr.value_scan import (
    ValueScanInput,
    evaluate,
    sample_inputs,
)

NOW = datetime(2026, 12, 17, 10, 0, tzinfo=UTC)

# CASES.txt order: tonnes, baseline, direct, sorted price, yield %, sorting,
# freight (None=unknown), residue, capacity, grade ok, quote valid.
FROZEN_VALUE_SCAN_CASES = [
    (1, (20, 700, 760, 1100, 90, 100, 1800, 0, 20, True, True), "sorted", 2000),
    (2, (20, 700, 760, 1100, 90, 100, 2700, 0, 20, True, True), "direct", 1200),
    (3, (20, 700, 760, 1100, 90, 100, 2600, 0, 20, True, True), "direct/sorted", 1200),
    (4, (20, 700, 760, 1100, 90, 100, None, 0, 20, True, True), "direct", 1200),
    (5, (20, 700, 760, 1100, 90, 100, 1800, 0, 20, False, True), "direct", 1200),
    (6, (20, 700, 760, 1100, 90, 100, 1800, 0, 20, True, False), "direct", 1200),
    (7, (20, 700, 760, 1100, 90, 100, 1800, 0, 17, True, True), "direct", 1200),
    (8, (20, 700, 760, 1100, 90, 100, 1800, 0, 18, True, True), "sorted", 2000),
    (9, (20, 900, 760, 1100, 90, 100, 1800, 0, 20, True, True), "current", 0),
    (10, (20, 800, 800, 1100, 90, 100, 1800, 0, 20, True, True), "current/direct/sorted", 0),
    (11, (20, 700, 760, 1100, 0, 100, 1800, 0, 20, True, True), "direct", 1200),
    (12, (20, 700, 760, 1100, 100, 100, 1800, 0, 20, True, True), "sorted", 4200),
    (13, (20, 700, 760, 1100, 90, 100, 1800, 300, 20, True, True), "sorted", 1400),
    (14, (20, 700, 760, 1100, 90, 100, 1800, 500, 20, True, True), "direct", 1200),
    (15, (5, 700, 760, 1100, 90, 100, 1800, 0, 20, True, True), "direct", 300),
    (16, (20, 700, 760, 1100, 90, 100, 0, 0, 20, True, True), "sorted", 3800),
    (17, (20, -100, 760, 1100, 90, 100, None, 0, 20, True, True), "direct", 17200),
    (18, (20, 700, 760, 1100, 70, 100, 1800, 0, 20, True, True), "direct", 1200),
    (19, (10.5, 700, 760, 1100, 90, 100, 575, 0, 20, True, True), "sorted", 1420),
    (20, (20, 700, 700, 1100, 90, 100, 1800, 0, 20, True, False), "current/direct", 0),
]


def _inputs(row):
    t, b, d, p, y, s, h, r, cap, grade, valid = row
    return ValueScanInput(
        monthly_tonnes=Decimal(str(t)),
        baseline_net_per_tonne=Decimal(str(b)),
        direct_net_per_tonne=None if d is None else Decimal(str(d)),
        sorted_price_per_accepted_tonne=Decimal(str(p)),
        yield_percent=Decimal(str(y)),
        sorting_per_input_tonne=Decimal(str(s)),
        freight_per_lot=None if h is None else Decimal(str(h)),
        residue_per_rejected_tonne=Decimal(str(r)),
        capacity_accepted_tonnes=None if cap is None else Decimal(str(cap)),
        grade_accepted=grade,
        sorted_quote_valid=valid,
    )


@pytest.mark.parametrize("case_id,row,winner,uplift", FROZEN_VALUE_SCAN_CASES)
def test_frozen_case(case_id, row, winner, uplift):
    result = evaluate(_inputs(row))
    assert "/".join(result.winners) == winner, f"case {case_id} winner"
    assert result.uplift == Decimal(str(uplift)), f"case {case_id} uplift"


def test_case_count_is_twenty_and_unique():
    ids = [c[0] for c in FROZEN_VALUE_SCAN_CASES]
    assert len(ids) == 20 and len(set(ids)) == 20


def test_sample_recommends_and_is_deterministic():
    a = evaluate(sample_inputs())
    b = evaluate(sample_inputs())
    assert a.to_dict() == b.to_dict()
    assert a.winners == ("sorted",)
    assert a.uplift == Decimal("2000")


def test_unknown_freight_excludes_sorted_never_free():
    base = dict(
        monthly_tonnes="20",
        baseline_net_per_tonne="700",
        direct_net_per_tonne="760",
        sorted_price_per_accepted_tonne="1100",
        yield_percent="90",
        sorting_per_input_tonne="100",
        residue_per_rejected_tonne="0",
        capacity_accepted_tonnes="20",
    )
    known = evaluate(ValueScanInput(freight_per_lot=Decimal("0"), **base))
    unknown = evaluate(ValueScanInput(freight_per_lot=None, **base))
    assert known.winners == ("sorted",)
    assert unknown.winners == ("direct",)
    assert "sorted" in unknown.excluded


def test_expired_quote_by_date_excluded():
    inputs = ValueScanInput(
        monthly_tonnes=Decimal("20"),
        baseline_net_per_tonne=Decimal("700"),
        direct_net_per_tonne=Decimal("760"),
        sorted_price_per_accepted_tonne=Decimal("1100"),
        yield_percent=Decimal("90"),
        sorting_per_input_tonne=Decimal("100"),
        freight_per_lot=Decimal("1800"),
        residue_per_rejected_tonne=Decimal("0"),
        capacity_accepted_tonnes=Decimal("20"),
        sorted_quote_valid=True,
        sorted_quote_valid_until=date(2026, 12, 1),
    )
    result = evaluate(inputs, today=date(2026, 12, 17))
    assert "sorted" in result.excluded
    assert "expired" in dict((o.route, o.reason) for o in result.options)["sorted"]


@pytest.mark.parametrize(
    "bad",
    [
        dict(monthly_tonnes="NaN"),
        dict(monthly_tonnes="Infinity"),
        dict(monthly_tonnes="-5"),
        dict(monthly_tonnes="0"),
        dict(baseline_net_per_tonne="not-a-number"),
        dict(yield_percent="-1"),
        dict(yield_percent="101"),
        dict(sorting_per_input_tonne="-1"),
        dict(residue_per_rejected_tonne="-1"),
        dict(freight_per_lot="-1"),
        dict(currency="S"),
    ],
)
def test_invalid_inputs_rejected(bad):
    base = dict(
        monthly_tonnes="20",
        baseline_net_per_tonne="700",
        sorted_price_per_accepted_tonne="1100",
        yield_percent="90",
        sorting_per_input_tonne="100",
        residue_per_rejected_tonne="0",
    )
    base.update(bad)
    with pytest.raises(ValueError):
        ValueScanInput(**base)


def test_switch_point_freight_present():
    import dataclasses

    result = evaluate(sample_inputs())
    sp = result.switch_points.get("freight_per_lot")
    assert sp is not None
    threshold = Decimal(sp["ties_best_alternative_at"])
    # at exactly the threshold, sorted ties the best of current/direct.
    tied = evaluate(dataclasses.replace(sample_inputs(), freight_per_lot=threshold))
    non_sorted_best = max(
        o.net for o in tied.options if o.route in ("current", "direct") and o.net is not None
    )
    sorted_net = next(o.net for o in tied.options if o.route == "sorted")
    assert sorted_net == non_sorted_best


def test_tenant_isolation_and_supersession():
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, expire_on_commit=False)
    tokens = {"org_a": "tok_a", "org_b": "tok_b"}
    with factory.begin() as s:
        for org, token in tokens.items():
            s.add(Organization(id=org, name=org, status="ACTIVE", created_at=NOW))
            actor = f"act_{org}"
            s.add(
                Actor(
                    id=actor,
                    organization_id=org,
                    name="adm",
                    role="ORG_ADMIN",
                    active=True,
                    created_at=NOW,
                )
            )
            s.add(
                APIKey(
                    id=f"key_{org}",
                    organization_id=org,
                    actor_id=actor,
                    secret_hash=hashlib.sha256(token.encode()).hexdigest(),
                    scopes=["admin:*"],
                    revoked=False,
                    created_at=NOW,
                )
            )
    client = TestClient(create_app(session_factory=factory))
    ha = {"Authorization": "Bearer tok_a"}
    hb = {"Authorization": "Bearer tok_b"}
    payload = {
        "monthly_tonnes": "20",
        "baseline_net_per_tonne": "700",
        "direct_net_per_tonne": "760",
        "sorted_price_per_accepted_tonne": "1100",
        "yield_percent": "90",
        "sorting_per_input_tonne": "100",
        "freight_per_lot": "1800",
        "residue_per_rejected_tonne": "0",
        "capacity_accepted_tonnes": "20",
        "lot_id": "lot-1",
    }
    r1 = client.post("/v1/value-scans", json=payload, headers=ha)
    assert r1.status_code == 201, r1.text
    scan1 = r1.json()["data"]
    assert scan1["winner"] == "sorted"
    # tenant B cannot read tenant A's scan
    assert client.get(f"/v1/value-scans/{scan1['id']}", headers=hb).status_code == 404
    assert client.get(f"/v1/value-scans/{scan1['id']}", headers=ha).status_code == 200
    # a newer scan for the same lot supersedes (marks stale) the previous one
    payload2 = dict(payload, freight_per_lot="2700")
    r2 = client.post("/v1/value-scans", json=payload2, headers=ha)
    assert r2.status_code == 201, r2.text
    scan2 = r2.json()["data"]
    assert scan2["supersedes_id"] == scan1["id"]
    old = client.get(f"/v1/value-scans/{scan1['id']}", headers=ha).json()["data"]
    assert old["status"] == "SUPERSEDED" and old["stale"] is True
    assert old["result"]["winner"] == "sorted"  # historical snapshot preserved
    # idempotent replay returns the same scan
    r3 = client.post("/v1/value-scans", json=payload2, headers={**ha, "Idempotency-Key": "k1"})
    r4 = client.post("/v1/value-scans", json=payload2, headers={**ha, "Idempotency-Key": "k1"})
    assert r4.status_code == 200 and r4.json()["data"]["id"] == r3.json()["data"]["id"]
