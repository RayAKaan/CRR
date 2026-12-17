"""CRR Value Scan web surface - supplied frontend integrated with the real backend.

Two modes of the same supplied single-page frontend:

- Public preview (`/value-scan`): fully self-contained and synthetic. The landing,
  six-part tour, FAQ and the example comparison use the bundled local engine only.
  No tenant key is ever placed in markup and no intake runs against the server.
- Authenticated Workspace (`/workspace/value-scan`): the same visual design and
  interactions, but the workspace screens are bound to the authoritative backend
  through same-origin, cookie-authenticated JSON endpoints that reuse the exact
  Decimal engine, validation, idempotency and tenant scoping of `/v1/value-scans`.

No credential is stored in JavaScript or in the URL. The HttpOnly workspace cookie
is the only session, so the browser script calls same-origin bridge routes rather
than the bearer-authenticated REST API directly.
"""

from __future__ import annotations

import json
from datetime import UTC, datetime
from typing import Annotated, Any
from uuid import uuid4

from fastapi import APIRouter, Depends, Request
from fastapi.responses import HTMLResponse, JSONResponse, Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from crr.models import OutboxEvent
from crr.value_scan import ValueScanError, ValueScanInput, evaluate
from crr.value_scan_api import ValueScanCreate, _build_inputs
from crr.value_scan_model import ValueScan
from crr.workspace_api import _api, _esc, _require

router = APIRouter()

STATIC_URL = "/workspace/value-scan/static"


def _index_html(*, server_mode: bool, bootstrap: dict[str, Any] | None = None) -> str:
    boot = json.dumps(bootstrap or {}, default=str)
    mode = "true" if server_mode else "false"
    return f"""<!DOCTYPE html>
<html lang="en"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>CRR - Value Scan</title><meta name="theme-color" content="#061410">
<link rel="stylesheet" href="{STATIC_URL}/style.css">
<script>window.CRR_SERVER_MODE = {mode}; window.CRR_BOOTSTRAP = {boot};</script>
</head><body>
<div id="app"></div><dialog id="modal"></dialog><div id="notice" role="status"></div>
<script src="{STATIC_URL}/engine.js"></script><script src="{STATIC_URL}/app.js"></script>
</body></html>"""


def _spa(server_mode: bool, bootstrap: dict[str, Any] | None = None) -> HTMLResponse:
    """SPA document with no-store caching so a stale page can never mask the UI."""
    return HTMLResponse(
        _index_html(server_mode=server_mode, bootstrap=bootstrap),
        headers={"Cache-Control": "no-store, must-revalidate"},
    )


@router.get("/value-scan", response_class=HTMLResponse)
def value_scan_preview():
    """Public, self-contained synthetic preview - no backend intake, no key."""
    return _spa(False)


@router.get("/", response_class=HTMLResponse)
def value_scan_root(request: Request, session: Annotated[Session, Depends(_api().db_session)]):
    """The supplied frontend is the application entry UI.

    Signed-in visitors get the server-backed Workspace build; everyone else gets
    the self-contained synthetic preview. Existing internal routes are unchanged.
    """
    principal = _require_json(request, session)
    if principal is None:
        return _spa(False)
    rows = session.scalars(
        select(ValueScan)
        .where(ValueScan.organization_id == principal.organization_id)
        .order_by(ValueScan.created_at.desc())
        .limit(50)
    ).all()
    return _spa(True, {"scans": [_scan_summary(r) for r in rows]})


def _scan_summary(row: ValueScan) -> dict[str, Any]:
    return {
        "id": row.id,
        "lot_id": row.lot_id,
        "winner": row.winner,
        "uplift": row.uplift,
        "status": row.status,
        "stale": row.stale,
        "created_at": row.created_at.isoformat(),
        "t": (row.inputs or {}).get("monthly_tonnes"),
    }


def _scan_full(row: ValueScan) -> dict[str, Any]:
    data = _scan_summary(row)
    data.update(
        {
            "inputs": row.inputs,
            "result": row.result,
            "scenario_id": row.scenario_id,
            "calculation_version": row.calculation_version,
            "currency": row.currency,
        }
    )
    return data


@router.get("/workspace/value-scan", response_class=HTMLResponse)
def value_scan_workspace_app(
    request: Request, session: Annotated[Session, Depends(_api().db_session)]
):
    principal, redirect = _require(request, session)
    if redirect is not None:
        return redirect
    rows = session.scalars(
        select(ValueScan)
        .where(ValueScan.organization_id == principal.organization_id)
        .order_by(ValueScan.created_at.desc())
        .limit(50)
    ).all()
    return _spa(True, {"scans": [_scan_summary(r) for r in rows]})


# --- cookie-authenticated JSON bridge (same service as /v1) ------------------------


def _require_json(request: Request, session: Session):
    principal = _api().Principal
    raw = request.cookies.get("crr_ws")
    from hashlib import sha256

    from crr.models import Actor, APIKey
    from crr.security import key_is_usable

    if not raw:
        return None
    key = session.scalar(
        select(APIKey).where(
            APIKey.secret_hash == sha256(raw.encode("utf-8")).hexdigest(),
            APIKey.revoked.is_(False),
        )
    )
    if key is None or not key_is_usable(key):
        return None
    actor = session.scalar(
        select(Actor).where(
            Actor.id == key.actor_id,
            Actor.organization_id == key.organization_id,
            Actor.active.is_(True),
        )
    )
    if actor is None or ("assessments:compute" not in key.scopes and "admin:*" not in key.scopes):
        return None
    return principal(key.organization_id, key.actor_id, key.scopes)


def _unauthorized() -> JSONResponse:
    return JSONResponse({"error": {"code": "AUTHENTICATION_REQUIRED"}}, status_code=401)


@router.get("/workspace/value-scan/api/scans")
def api_list(request: Request, session: Annotated[Session, Depends(_api().db_session)]):
    principal = _require_json(request, session)
    if principal is None:
        return _unauthorized()
    rows = session.scalars(
        select(ValueScan)
        .where(ValueScan.organization_id == principal.organization_id)
        .order_by(ValueScan.created_at.desc())
        .limit(100)
    ).all()
    return {"scans": [_scan_summary(r) for r in rows]}


@router.post("/workspace/value-scan/api/scans")
async def api_create(request: Request, session: Annotated[Session, Depends(_api().db_session)]):
    principal = _require_json(request, session)
    if principal is None:
        return _unauthorized()
    try:
        body = ValueScanCreate(**await request.json())
        inputs = _build_inputs(body)
        result = evaluate(inputs, today=datetime.now(UTC).date())
    except (ValueScanError, ValueError, TypeError) as exc:
        return JSONResponse(
            {"error": {"code": "VALUE_SCAN_INVALID", "message": str(exc)}}, status_code=422
        )
    now = datetime.now(UTC)
    prior_active = (
        session.scalar(
            select(ValueScan)
            .where(
                ValueScan.organization_id == principal.organization_id,
                ValueScan.lot_id == inputs.lot_id,
                ValueScan.status == "ACTIVE",
            )
            .order_by(ValueScan.created_at.desc())
        )
        if inputs.lot_id
        else None
    )
    row = ValueScan(
        id=f"vscan_{uuid4().hex}",
        organization_id=principal.organization_id,
        lot_id=inputs.lot_id,
        scenario_digest=inputs.scenario_digest(),
        scenario_id=result.scenario_id,
        calculation_version=result.calculation_version,
        currency=inputs.currency,
        inputs=inputs.canonical(),
        result=result.to_dict(),
        winner="/".join(result.winners),
        uplift=str(result.uplift),
        status="ACTIVE",
        stale=False,
        supersedes_id=prior_active.id if prior_active else None,
        version=1,
        created_by=principal.actor_id,
        created_at=now,
        updated_at=now,
    )
    if prior_active is not None:
        prior_active.status = "SUPERSEDED"
        prior_active.stale = True
        prior_active.updated_at = now
    session.add(row)
    session.add(
        OutboxEvent(
            id=f"evt_{uuid4().hex}",
            event_type="value_scan.created",
            event_version=1,
            aggregate_type="ValueScan",
            aggregate_id=row.id,
            aggregate_version=1,
            organization_id=principal.organization_id,
            actor_id=principal.actor_id,
            occurred_at=now,
            published_at=None,
            correlation_id="workspace",
            causation_id=None,
            idempotency_key=None,
            payload={"value_scan_id": row.id, "winner": row.winner},
            provenance={"source_type": "CRR_WORKSPACE_VALUE_SCAN"},
            schema_version="0.1",
        )
    )
    session.commit()
    return JSONResponse(_scan_full(row), status_code=201)


def _find(session: Session, principal, scan_id: str) -> ValueScan | None:
    return session.scalar(
        select(ValueScan).where(
            ValueScan.organization_id == principal.organization_id, ValueScan.id == scan_id
        )
    )


@router.get("/workspace/value-scan/api/scans/{scan_id}")
def api_get(
    scan_id: str, request: Request, session: Annotated[Session, Depends(_api().db_session)]
):
    principal = _require_json(request, session)
    if principal is None:
        return _unauthorized()
    row = _find(session, principal, scan_id)
    if row is None:
        return JSONResponse({"error": {"code": "NOT_FOUND"}}, status_code=404)
    return _scan_full(row)


@router.get("/workspace/value-scan/api/scans/{scan_id}/sensitivity")
def api_sensitivity(
    scan_id: str,
    request: Request,
    session: Annotated[Session, Depends(_api().db_session)],
    freight_per_lot: str | None = None,
    yield_percent: str | None = None,
):
    principal = _require_json(request, session)
    if principal is None:
        return _unauthorized()
    row = _find(session, principal, scan_id)
    if row is None:
        return JSONResponse({"error": {"code": "NOT_FOUND"}}, status_code=404)
    raw = dict(row.inputs)
    if freight_per_lot == "none":
        raw["freight_per_lot"] = None
    elif freight_per_lot not in (None, ""):
        raw["freight_per_lot"] = freight_per_lot
    if yield_percent not in (None, ""):
        raw["yield_percent"] = yield_percent
    try:
        inputs = ValueScanInput(**raw)
        result = evaluate(inputs, today=datetime.now(UTC).date())
    except (ValueScanError, ValueError, TypeError) as exc:
        return JSONResponse(
            {"error": {"code": "VALUE_SCAN_INVALID", "message": str(exc)}}, status_code=422
        )
    return {
        "sensitivity": True,
        "source_scan_id": row.id,
        "overrides": {"freight_per_lot": freight_per_lot, "yield_percent": yield_percent},
        "result": result.to_dict(),
        "note": "Recomputation only; the saved scan is unchanged.",
    }


@router.get("/workspace/value-scan/report/{scan_id}", response_class=HTMLResponse)
def api_report(
    scan_id: str, request: Request, session: Annotated[Session, Depends(_api().db_session)]
):
    """Printable report of the AUTHORIZED saved snapshot (never a client payload)."""
    principal, redirect = _require(request, session)
    if redirect is not None:
        return redirect
    row = _find(session, principal, scan_id)
    if row is None:
        return HTMLResponse("<p>No such scan in your tenant.</p>", status_code=404)
    r = row.result
    inp = row.inputs
    options = "".join(
        f"<tr><td>{_esc(o['route'])}</td><td>{_esc(o['status'])}</td>"
        f"<td>{_esc(o['net'] if o['net'] is not None else 'excluded')}</td>"
        f"<td>{_esc(o['reason'])}</td></tr>"
        for o in r["options"]
    )
    inp_rows = "".join(
        f"<tr><td>{_esc(k)}</td><td>{_esc(v if v is not None else 'unknown')}</td></tr>"
        for k, v in inp.items()
    )
    return HTMLResponse(
        f"""<!doctype html><html><head><meta charset="utf-8"><title>CRR Value Scan report</title>
<style>body{{font-family:system-ui;max-width:780px;margin:24px auto;color:#112e35}}
h2{{margin:.2em 0}}table{{border-collapse:collapse;width:100%;margin:8px 0}}
td,th{{border:1px solid #ccd9d3;padding:6px 8px;text-align:left;font-size:13px}}
.muted{{color:#5b6472;font-size:12px}}.tag{{letter-spacing:1px;font-weight:700}}</style></head><body>
<div class="tag">CRR / VALUE SCAN - SYNTHETIC</div>
<h2>{_esc(row.result.get("recommended", ""))} - {_esc(row.lot_id or "Lot comparison")}</h2>
<p class="muted">Scenario {_esc(row.scenario_id)} · calculation {_esc(row.calculation_version)} ·
saved {_esc(row.created_at.isoformat())} · status {_esc(row.status)}
{" · SUPERSEDED (stale)" if row.stale else ""}</p>
<p><b>{_esc(r.get("recommendation_text", ""))}</b></p>
<p>Incremental net vs current: <b>{_esc(row.uplift)} {_esc(row.currency)} / month</b></p>
<h3>Options (per month)</h3>
<table><tr><th>route</th><th>status</th><th>net</th><th>reason</th></tr>{options}</table>
<h3>Inputs</h3><table>{inp_rows}</table>
<p class="muted">Synthetic decision support. Not a confirmed buyer, legal approval, guaranteed
profit or an executable trade.</p>
<p><button onclick="window.print()">Print / Save PDF</button></p>
</body></html>"""
    )


@router.get("/workspace/value-scan/export/{scan_id}.json")
def api_export(
    scan_id: str, request: Request, session: Annotated[Session, Depends(_api().db_session)]
):
    principal, redirect = _require(request, session)
    if redirect is not None:
        return redirect
    row = _find(session, principal, scan_id)
    if row is None:
        return Response(
            '{"error":{"code":"NOT_FOUND"}}', status_code=404, media_type="application/json"
        )
    payload = {
        "id": row.id,
        "scenario_id": row.scenario_id,
        "calculation_version": row.calculation_version,
        "inputs": row.inputs,
        "result": row.result,
        "meta": {"synthetic": True, "workspace": "CRR_WORKSPACE_VALUE_SCAN"},
    }
    return Response(
        json.dumps(payload, indent=2, default=str),
        media_type="application/json",
        headers={"Content-Disposition": f'attachment; filename="value-scan-{row.id}.json"'},
    )
