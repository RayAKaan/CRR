"""CRR Workspace - Value Scan customer pages (server-rendered HTML).

One complete customer workflow for a factory operator comparing one recurring
lot: entry -> input (validated) -> results (explained) -> sensitivity -> report.
Synthetic data only; no transaction execution; no AI on the decision path.
"""

from __future__ import annotations

import json
from datetime import UTC, date, datetime
from decimal import Decimal
from typing import Annotated
from uuid import uuid4

from fastapi import APIRouter, Depends, Request
from fastapi.responses import HTMLResponse, RedirectResponse, Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from crr.models import OutboxEvent
from crr.value_scan import (
    ValueScanError,
    ValueScanInput,
    evaluate,
    sample_inputs,
)
from crr.value_scan_model import ValueScan
from crr.workspace_api import (
    _api,
    _esc,
    _form,
    _page,
    _require,
)

router = APIRouter()

DISCLAIMER_VS = (
    "Synthetic decision support. Not a confirmed buyer, not legal or regulatory approval, "
    "not guaranteed profit and not an executable trade. Figures are SAR per month for one lot."
)

INPUT_FIELDS = [
    ("lot_id", "Lot reference", "text", ""),
    ("grade", "Material grade", "text", "HDPE offcut"),
    ("form", "Form", "text", "baled"),
    ("contamination", "Contamination", "text", "clean"),
    ("location", "Location", "text", "Riyadh"),
    ("currency", "Currency", "text", "SAR"),
    ("monthly_tonnes", "Monthly input tonnes", "text", "20"),
    ("baseline_net_per_tonne", "Current net SAR / input tonne", "text", "700"),
    ("direct_net_per_tonne", "Direct offer net SAR / input tonne (blank = none)", "text", "760"),
    ("sorted_price_per_accepted_tonne", "Sorted price SAR / accepted tonne", "text", "1100"),
    ("yield_percent", "Accepted yield %", "text", "90"),
    ("sorting_per_input_tonne", "Sorting SAR / input tonne", "text", "100"),
    ("freight_per_lot", "Freight SAR / lot (blank = unknown)", "text", "1800"),
    ("residue_per_rejected_tonne", "Residue cost SAR / rejected tonne", "text", "0"),
    ("capacity_accepted_tonnes", "Buyer capacity (accepted tonnes)", "text", "20"),
    ("sorted_quote_valid_until", "Sorted quote valid until (YYYY-MM-DD)", "date", ""),
]


def _vs_nav() -> str:
    return (
        '<div class="card"><p>'
        '<a href="/workspace/value-scan">Value Scan home</a> · '
        '<a href="/workspace/value-scan/new">New scan</a> · '
        '<a href="/workspace/datasets">Datasets</a></p></div>'
    )


def _persist(
    session: Session,
    principal,
    inputs: ValueScanInput,
    result,
    now: datetime,
) -> ValueScan:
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
    return row


@router.get("/workspace/value-scan", response_class=HTMLResponse)
def value_scan_home(request: Request, session: Annotated[Session, Depends(_api().db_session)]):
    principal, redirect = _require(request, session)
    if redirect is not None:
        return redirect
    saved = session.scalars(
        select(ValueScan)
        .where(ValueScan.organization_id == principal.organization_id)
        .order_by(ValueScan.created_at.desc())
        .limit(20)
    ).all()
    rows = (
        "".join(
            f"<tr><td><a href='/workspace/value-scan/{_esc(r.id)}'>{_esc(r.id)}</a></td>"
            f"<td>{_esc(r.lot_id or '—')}</td><td>{_esc(r.winner)}</td>"
            f"<td>{_esc(r.uplift)}</td><td>{_esc(r.status)}</td>"
            f"<td>{_esc(r.created_at.isoformat())}</td></tr>"
            for r in saved
        )
        or '<tr><td colspan="6">No saved comparisons yet.</td></tr>'
    )
    body = f"""
<div class="card"><h2>Value Scan</h2>
<p>Compare what you get today with a direct offer and with sorting the lot first.
One lot, one comparison, one action. Everything here is synthetic.</p>
<form method="post" action="/workspace/value-scan/sample">
<button type="submit">Try the sample</button></form>
<p><a href="/workspace/value-scan/new">Start a new scan</a></p></div>
<div class="card"><h2>Saved comparisons</h2>
<table><tr><th>id</th><th>lot</th><th>winner</th><th>uplift SAR/month</th>
<th>status</th><th>created</th></tr>{rows}</table></div>
<div class="card"><p class="muted">{_esc(DISCLAIMER_VS)}</p></div>
{_vs_nav()}"""
    return _page("Value Scan", body)


def _render_form(values: dict[str, str], error: str = "") -> HTMLResponse:
    fields = "".join(
        f"<label>{_esc(label)}"
        f"<input name='{name}' type='{typ}' value='{_esc(values.get(name, default))}'></label>"
        for name, label, typ, default in INPUT_FIELDS
    )
    err = (
        f"<div class='card' style='border-color:#a12020;color:#a12020'><p>{_esc(error)}</p></div>"
        if error
        else ""
    )
    body = f"""
{err}
<div class="card"><h2>New scan</h2>
<p class="muted">Leave freight blank if unknown - an unknown freight excludes the sorted route
rather than assuming it free. Blank direct offer means no direct option.</p>
<form method="post" action="/workspace/value-scan">
{fields}
<label><input type="checkbox" name="grade_accepted" value="1" checked>
Buyer accepts the sorted grade</label>
<label><input type="checkbox" name="sorted_quote_valid" value="1" checked>
Sorted quote is still valid</label>
<button type="submit">Compare options</button></form></div>
<div class="card"><p class="muted">{_esc(DISCLAIMER_VS)}</p></div>
{_vs_nav()}"""
    return _page("New Value Scan", body)


@router.get("/workspace/value-scan/new", response_class=HTMLResponse)
def value_scan_new(request: Request, session: Annotated[Session, Depends(_api().db_session)]):
    principal, redirect = _require(request, session)
    if redirect is not None:
        return redirect
    sample = sample_inputs().canonical()
    prefill = {k: ("" if sample.get(k) is None else str(sample.get(k))) for k in sample}
    return _render_form(prefill)


def _input_from_form(form: dict[str, str]) -> ValueScanInput:
    def opt(key):
        v = form.get(key, "").strip()
        return v or None

    valid_until = None
    if form.get("sorted_quote_valid_until", "").strip():
        try:
            valid_until = date.fromisoformat(form["sorted_quote_valid_until"].strip())
        except ValueError as exc:
            raise ValueScanError("Sorted quote valid-until must be YYYY-MM-DD.") from exc
    return ValueScanInput(
        monthly_tonnes=Decimal(form.get("monthly_tonnes", "").strip()),
        baseline_net_per_tonne=Decimal(form.get("baseline_net_per_tonne", "").strip()),
        direct_net_per_tonne=(
            Decimal(opt("direct_net_per_tonne")) if opt("direct_net_per_tonne") else None
        ),
        sorted_price_per_accepted_tonne=Decimal(
            form.get("sorted_price_per_accepted_tonne", "").strip()
        ),
        yield_percent=Decimal(form.get("yield_percent", "").strip()),
        sorting_per_input_tonne=Decimal(form.get("sorting_per_input_tonne", "0").strip() or "0"),
        freight_per_lot=(Decimal(opt("freight_per_lot")) if opt("freight_per_lot") else None),
        residue_per_rejected_tonne=Decimal(
            form.get("residue_per_rejected_tonne", "0").strip() or "0"
        ),
        capacity_accepted_tonnes=(
            Decimal(opt("capacity_accepted_tonnes")) if opt("capacity_accepted_tonnes") else None
        ),
        grade_accepted=bool(form.get("grade_accepted")),
        sorted_quote_valid=bool(form.get("sorted_quote_valid")),
        sorted_quote_valid_until=valid_until,
        currency=(form.get("currency", "SAR") or "SAR").strip().upper()[:3],
        lot_id=form.get("lot_id", "").strip(),
        grade=form.get("grade", "").strip(),
        form=form.get("form", "").strip(),
        contamination=form.get("contamination", "").strip(),
        location=form.get("location", "").strip(),
    )


@router.post("/workspace/value-scan/sample")
def value_scan_sample(request: Request, session: Annotated[Session, Depends(_api().db_session)]):
    principal, redirect = _require(request, session)
    if redirect is not None:
        return redirect
    now = datetime.now(UTC)
    inputs = sample_inputs()
    result = evaluate(inputs, today=now.date())
    row = _persist(session, principal, inputs, result, now)
    session.commit()
    return RedirectResponse(f"/workspace/value-scan/{row.id}", status_code=303)


@router.post("/workspace/value-scan")
async def value_scan_submit(
    request: Request, session: Annotated[Session, Depends(_api().db_session)]
):
    principal, redirect = _require(request, session)
    if redirect is not None:
        return redirect
    form = await _form(request)
    try:
        inputs = _input_from_form(form)
        result = evaluate(inputs, today=datetime.now(UTC).date())
    except (ValueScanError, ValueError, ArithmeticError) as exc:
        return _render_form(form, error=f"Check your inputs: {exc}")
    now = datetime.now(UTC)
    row = _persist(session, principal, inputs, result, now)
    session.commit()
    return RedirectResponse(f"/workspace/value-scan/{row.id}", status_code=303)


def _find_scan(session: Session, principal, scan_id: str) -> ValueScan | None:
    return session.scalar(
        select(ValueScan).where(
            ValueScan.organization_id == principal.organization_id, ValueScan.id == scan_id
        )
    )


def _option_rows(result: dict) -> str:
    rows = []
    for o in result["options"]:
        net = o["net"] if o["net"] is not None else "Excluded"
        rows.append(
            f"<tr><td><b>{_esc(o['route'])}</b></td><td>{_esc(o['status'])}</td>"
            f"<td>{_esc(net)}</td><td>{_esc(o['reason'])}</td></tr>"
        )
    return "".join(rows)


@router.get("/workspace/value-scan/{scan_id}", response_class=HTMLResponse)
def value_scan_result(
    scan_id: str, request: Request, session: Annotated[Session, Depends(_api().db_session)]
):
    principal, redirect = _require(request, session)
    if redirect is not None:
        return redirect
    row = _find_scan(session, principal, scan_id)
    if row is None:
        return _page("Not found", "<p>No such scan in your tenant.</p>", status_code=404)
    result = row.result
    stale_banner = (
        '<div class="card" style="border-color:#b42318;color:#b42318">'
        "<p>This comparison has been superseded by a newer scan for the same lot. "
        "It is kept for history but is stale.</p></div>"
        if row.stale
        else ""
    )
    excluded = ", ".join(result.get("excluded", [])) or "none"
    switch = result.get("switch_points") or {}
    switch_txt = ""
    if "freight_per_lot" in switch:
        switch_txt = (
            f"Sorted ties the best of current/direct at freight of "
            f"SAR {_esc(switch['freight_per_lot']['ties_best_alternative_at'])} per lot. "
            "A negative threshold means sorting cannot win even at zero freight."
        )
    elif "yield_fraction" in switch:
        switch_txt = (
            f"Sorted ties the best alternative at an accepted yield of "
            f"{_esc(switch['yield_fraction']['as_percent'])}%."
        )
    gap = result.get("runner_up_gap")
    freight_val = _esc(row.inputs.get("freight_per_lot") or "")
    yield_val = _esc(row.inputs.get("yield_percent"))
    body = f"""
{stale_banner}
<div class="card"><h2>{_esc(row.lot_id or "Lot comparison")}</h2>
<p class="muted">Scenario {_esc(row.scenario_id)} · calculation {_esc(row.calculation_version)} ·
saved {_esc(row.created_at.isoformat())} · version {row.version} · status {_esc(row.status)}</p>
<p><b>Recommended:</b> {_esc(result["recommended"])}. {_esc(result["recommendation_text"])}</p>
<p><b>Incremental net vs today:</b> {_esc(row.uplift)} {_esc(row.currency)} / month ·
<b>runner-up gap:</b> {_esc(gap if gap is not None else "single option")}</p>
<p><b>Key uncertainty:</b> {_esc(result["key_uncertainty"])}<br>
<b>Next action:</b> {_esc(result["next_action"])}</p></div>
<div class="card"><h3>Options (SAR per month)</h3>
<table><tr><th>route</th><th>status</th><th>net</th><th>reason</th></tr>
{_option_rows(result)}</table>
<p class="muted">Winner(s): {_esc(result["winner"])} ·
excluded from ranking: {_esc(excluded)}. Alternatives are never summed.</p></div>
<div class="card"><h3>Sensitivity</h3><p>{_esc(switch_txt or "No switch point available.")}</p>
<form method="get" action="/workspace/value-scan/{_esc(row.id)}/sensitivity">
<label>Freight per lot <input name="freight_per_lot" value="{freight_val}"></label>
<label>Accepted yield % <input name="yield_percent" value="{yield_val}"></label>
<button type="submit">Recompute (not saved)</button></form></div>
<div class="card"><p><a href="/workspace/value-scan/{_esc(row.id)}/report">Printable report</a> ·
<a href="/workspace/value-scan/{_esc(row.id)}/export.json">Export JSON</a></p></div>
<div class="card"><p class="muted">{_esc(DISCLAIMER_VS)}</p></div>
{_vs_nav()}"""
    return _page("Value Scan result", body)


@router.get("/workspace/value-scan/{scan_id}/sensitivity", response_class=HTMLResponse)
def value_scan_sensitivity(
    scan_id: str,
    request: Request,
    session: Annotated[Session, Depends(_api().db_session)],
    freight_per_lot: str | None = None,
    yield_percent: str | None = None,
):
    principal, redirect = _require(request, session)
    if redirect is not None:
        return redirect
    row = _find_scan(session, principal, scan_id)
    if row is None:
        return _page("Not found", "<p>No such scan in your tenant.</p>", status_code=404)
    raw = dict(row.inputs)
    if freight_per_lot not in (None, ""):
        raw["freight_per_lot"] = freight_per_lot
    if yield_percent not in (None, ""):
        raw["yield_percent"] = yield_percent
    try:
        inputs = ValueScanInput(
            monthly_tonnes=Decimal(raw["monthly_tonnes"]),
            baseline_net_per_tonne=Decimal(raw["baseline_net_per_tonne"]),
            direct_net_per_tonne=(
                Decimal(raw["direct_net_per_tonne"]) if raw.get("direct_net_per_tonne") else None
            ),
            sorted_price_per_accepted_tonne=Decimal(raw["sorted_price_per_accepted_tonne"]),
            yield_percent=Decimal(raw["yield_percent"]),
            sorting_per_input_tonne=Decimal(raw["sorting_per_input_tonne"]),
            freight_per_lot=(
                Decimal(raw["freight_per_lot"]) if raw.get("freight_per_lot") else None
            ),
            residue_per_rejected_tonne=Decimal(raw["residue_per_rejected_tonne"]),
            capacity_accepted_tonnes=(
                Decimal(raw["capacity_accepted_tonnes"])
                if raw.get("capacity_accepted_tonnes")
                else None
            ),
            grade_accepted=bool(raw.get("grade_accepted", True)),
            sorted_quote_valid=bool(raw.get("sorted_quote_valid", True)),
            currency=raw.get("currency", "SAR"),
            lot_id=raw.get("lot_id", ""),
        )
        result = evaluate(inputs, today=datetime.now(UTC).date())
    except (ValueScanError, ArithmeticError) as exc:
        return _page("Sensitivity failed", f"<p>Safe error: {_esc(exc)}</p>", status_code=400)
    res = result.to_dict()
    body = f"""
<div class="card"><h2>Sensitivity (not saved)</h2>
<p class="muted">Recomputed from scan {_esc(row.id)} with overrides
freight={_esc(freight_per_lot or "(unchanged)")}, yield={_esc(yield_percent or "(unchanged)")}.
The saved scan is unchanged and remains authoritative.</p>
<p><b>Recommended:</b> {_esc(res["recommended"])}. {_esc(res["recommendation_text"])}</p>
<p><b>Incremental net:</b> {_esc(res["uplift"])} {_esc(res["currency"])} / month</p>
<table><tr><th>route</th><th>status</th><th>net</th><th>reason</th></tr>{_option_rows(res)}</table></div>
<div class="card"><p>
<a href="/workspace/value-scan/{_esc(row.id)}">Back to saved scan</a></p></div>"""
    return _page("Value Scan sensitivity", body)


@router.get("/workspace/value-scan/{scan_id}/report", response_class=HTMLResponse)
def value_scan_report(
    scan_id: str, request: Request, session: Annotated[Session, Depends(_api().db_session)]
):
    """Printable one-page management summary. Renders the SAVED snapshot, so a
    later edit to a newer scan never changes this printed assessment."""
    principal, redirect = _require(request, session)
    if redirect is not None:
        return redirect
    row = _find_scan(session, principal, scan_id)
    if row is None:
        return _page("Not found", "<p>No such scan in your tenant.</p>", status_code=404)
    result = row.result
    inp = row.inputs
    rejected = [
        f"{o['route']}: {o['reason']}" for o in result["options"] if o["status"] == "EXCLUDED"
    ] or ["none"]
    inputs_rows = "".join(
        f"<tr><td>{_esc(k)}</td><td>{_esc(v if v is not None else 'unknown')}</td></tr>"
        for k, v in inp.items()
        if v not in ("", None) or k in ("freight_per_lot",)
    )
    report_option_rows = "".join(
        f"<tr><td>{_esc(o['route'])}</td><td>{_esc(o['status'])}</td>"
        f"<td>{_esc(o['net'] or 'excluded')}</td></tr>"
        for o in result["options"]
    )
    body = f"""
<div class="card" style="max-width:800px">
<div style="display:flex;justify-content:space-between"><b>CRR / VALUE SCAN</b>
<small class="muted">SYNTHETIC · NOT FOR EXECUTION</small></div>
<h2>{_esc(row.lot_id or "Lot comparison")}</h2>
<p class="muted">Scenario {_esc(row.scenario_id)} · calculation {_esc(row.calculation_version)} ·
saved {_esc(row.created_at.isoformat())} · generated {_esc(datetime.now(UTC).isoformat())}</p>
<h3>Decision</h3>
<p><b>{_esc(result["recommended"])}</b> - {_esc(result["recommendation_text"])}</p>
<p><b>Incremental net vs current:</b> {_esc(row.uplift)} {_esc(row.currency)} per month</p>
<h3>Inputs</h3>
<table>{inputs_rows}</table>
<h3>Assumptions</h3>
<ul><li>All accepted tonnes sell at the sorted price; no other incremental costs.</li>
<li>Current and direct figures are already net per input tonne.</li>
<li>Freight unknown excludes the sorted route (never treated as free).</li></ul>
<h3>Rejected / excluded options</h3>
<ul>{"".join(f"<li>{_esc(x)}</li>" for x in rejected)}</ul>
<h3>Options (SAR per month)</h3>
<table><tr><th>route</th><th>status</th><th>net</th></tr>{report_option_rows}</table>
<h3>Next action</h3><p>{_esc(result["next_action"])}</p>
<p class="muted">{_esc(DISCLAIMER_VS)}</p>
</div>
<div class="card"><p><a href="/workspace/value-scan/{_esc(row.id)}">Back to scan</a> ·
<a href="#" onclick="window.print();return false;">Print this page</a></p></div>"""
    return _page("Value Scan report", body)


@router.get("/workspace/value-scan/{scan_id}/export.json")
def value_scan_export(
    scan_id: str, request: Request, session: Annotated[Session, Depends(_api().db_session)]
):
    principal, redirect = _require(request, session)
    if redirect is not None:
        return redirect
    row = _find_scan(session, principal, scan_id)
    if row is None:
        return Response(
            json.dumps({"error": {"code": "NOT_FOUND"}}),
            status_code=404,
            media_type="application/json",
        )
    payload = {
        "id": row.id,
        "lot_id": row.lot_id,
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
