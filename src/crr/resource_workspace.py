"""Scoped resource exploration. Document hints never change material properties."""

import json
import re
from datetime import UTC, datetime
from importlib.resources import files
from urllib.parse import urlencode

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse
from pydantic import ValidationError

from crr import industrial_source_api as commands
from crr import recipient_api as api
from crr import resource_paths as paths
from crr.intelligence.adapters.registry import FALLBACK_KEY, LAYA_KEY
from crr.knowledge_model import KnowledgeEntry
from crr.recipient_workspace import hidden, page
from crr.workspace_api import _esc as esc
from crr.workspace_api import _form, _require

ROOT = "/workspace/paths"
router = APIRouter(prefix=ROOT, default_response_class=HTMLResponse)
DEMO = datetime(2026, 12, 26, tzinfo=UTC)
STYLE = """<style>
main{margin:auto;overflow-wrap:anywhere}main a{color:var(--accent);text-underline-offset:3px}
.path-grid{display:grid;gap:12px;grid-template-columns:repeat(auto-fit,minmax(min(100%,265px),1fr))}
.path-grid a{display:block;padding:14px;border-radius:6px;background:var(--surface);
border:1px solid #c9d4d0;text-decoration:none}
.path-grid a:hover,.path-grid a:focus-visible{border-color:var(--accent);background:var(--tint)}
.path-grid small{display:block;margin-top:6px;color:var(--muted)}
.path-status{font-weight:bold;color:var(--accent)}
.CONFLICT{border-inline-start:5px solid #983b28}
.MISSING_INPUT{border-inline-start:5px solid #b37b21}
.INVESTIGATE{border-inline-start:5px solid #217551}
main p,li{line-height:1.55}summary{cursor:pointer}pre{white-space:pre-wrap;word-break:break-word}
textarea{box-sizing:border-box;max-width:100%;width:100%}
select{max-width:100%;padding:8px}button{margin:6px 0}
</style>"""
HEAD = (
    STYLE
    + '<p><a href="/workspace/market">Saudi market research</a> · '
    + f'<a href="{ROOT}">Explore</a> · <a href="/workspace/recipients">Recipients</a></p>'
)
SNIPPET = re.compile(
    r"(?P<code>[a-z][a-z0-9_]{1,47}|رطوبة|نقاوة|رماد)\s*[:=]\s*"
    r"(?P<value>[0-9]{1,9}(?:\.[0-9]{1,6})?)\s*(?P<unit>percent|%|ppm|mg/l|mohs)",
    re.I,
)
TERMS = {"رطوبة": "moisture", "نقاوة": "purity", "رماد": "ash"}


def extract(text):
    """Only complete, labelled lines. Preserve provenance and repeated measurements."""
    hints = []
    for line, s in enumerate(text.splitlines(), 1):
        raw = s.strip().translate(str.maketrans("٠١٢٣٤٥٦٧٨٩٫٪", "0123456789.%"))
        match = SNIPPET.fullmatch(raw)
        if match:
            code, value, unit = (a.casefold() for a in match.groups())
            hints.append(
                (
                    line,
                    TERMS.get(code, code),
                    value,
                    {"%": "percent", "mg/l": "mg_l"}.get(unit, unit),
                )
            )
    return hints


def library(db, org, demo):
    if demo:
        rows = json.loads(files("crr").joinpath("data/resource_examples.json").read_text("utf8"))
        records = [
            (
                KnowledgeEntry(**r, record_id=r["entry_id"], revision=1),
                paths.profile(r["kind"], r["content"]),
            )
            for r in rows
        ]
        return records, DEMO, "Fictional sample · 26 Dec 2026 · Separate from saved profiles"
    now = api._now()
    records = []
    notes = []
    for kind in ("MATERIAL", "APPLICATION"):
        current, cov = paths.catalogue(db, org, kind, now)
        records.extend(current)
        note = f"{kind} · {cov['scanned']} scanned, {cov['invalid_or_inactive']} skipped"
        notes.append(note + (" · first 100 only" if cov["truncated"] else ""))
    return records, now, " / ".join(notes)


def link(demo, row):
    return esc(ROOT + "?" + urlencode({"demo": int(demo), "ref": row.record_id}))


def chooser(records, demo, query="", document=False):
    body = ""
    for kind, title in [("MATERIAL", "I have a resource"), ("APPLICATION", "I need an input")]:
        cards = []
        for row, profile in records:
            if row.kind != kind:
                continue
            names = [row.title, *profile.aliases]
            if document:
                if not any(
                    re.search(r"(?<!\w)" + re.escape(x.casefold()) + r"(?!\w)", query.casefold())
                    for x in names
                ):
                    continue
            elif (
                query.casefold()
                not in " ".join([*names, row.family or "", *profile.functions]).casefold()
            ):
                continue
            labels = " · ".join(esc(x) for x in names)
            cards.append(
                f'<a href="{link(demo, row)}"><bdi>{labels}</bdi>'
                f"<small>{esc(row.family or 'Application')} · "
                f"{esc(', '.join(profile.functions))}</small></a>"
            )
        body += (
            f'<h2>{title}</h2><div class="path-grid">'
            + ("".join(cards) or "No matching profiles.")
            + "</div>"
        )
    return body


def card(match, subject, demo, trial=False):
    status = match["status"]
    title = {
        "INVESTIGATE": "Investigate",
        "CONFLICT": "Conflicting requirement",
        "MISSING_INPUT": "Evidence needed",
    }[status]
    side = "application" if subject.kind == "MATERIAL" else "material"
    other = match[side]
    url = esc(ROOT + "?" + urlencode({"ref": other["record_id"], "demo": int(demo)}))
    chain = " → ".join([match["material"]["title"], *match["process"], match["product"]])
    body = (
        f'<article class="card {status}"><div class="path-status">{title}</div>'
        f'<h2><a href="{url}">{esc(other["title"])}</a></h2><p>{esc(chain)}</p>'
    )
    for field, label in [
        ("conflicts", "Does not meet"),
        ("missing", "Obtain or check"),
        ("functions", "Required functions"),
        ("evidence_needed", "Reviewer checklist"),
        ("regulatory_checks", "Open regulatory checks"),
    ]:
        if match[field]:
            body += f"<p><strong>{label}</strong> · {esc(', '.join(match[field]))}</p>"
    body += "<ul>"
    for check in match["checks"]:
        req = check["required"]
        r = check["reading"]
        actual = (
            f"{r['value']} ± {r['uncertainty']} {r['unit']} ({r['method']}, "
            f"{r['issuer']}, {r['reference']}, through {r['valid_through']})"
            if r
            else "No batch reading"
        )
        rule = (
            f"{req['property_code']} {req['bound']} {req['value']} {req['unit']} ({req['method']})"
        )
        body += f"<li>{esc(rule)} · {esc(actual)} · <strong>{check['result']}</strong></li>"
    body += "</ul><details><summary>Sources and proposed participants</summary>"
    for k in ("material", "application"):
        ref = match[k]
        body += f"<p>{esc(ref['source'])} · {esc(ref['source_revision'])} · {esc(ref['evidence'])}"
        body += (
            f" · {esc(ref['record_id'])} rev {ref['revision']} · through {ref['valid_through']}</p>"
        )
    for k in ("facility", "laboratory"):
        if match[k]:
            body += f"<p>Proposed {k} · {esc(match[k])}</p>"
    if trial or status != "INVESTIGATE":
        return body + "</details></article>"
    params = urlencode(
        {
            "guided": 1,
            "demo": int(demo),
            "material": match["material"]["record_id"],
            "application": match["application"]["record_id"],
        }
    )
    return (
        body + f'</details><a href="/workspace/planner?{esc(params)}">Test economics</a></article>'
    )


def report(selected, records, demo, now, can_advise, trial=False):
    row, profile = selected
    candidates = [r for r in records if r[0].kind != row.kind]
    data = paths.screen(selected, candidates, {}, now)
    labels = " · ".join([row.title, *profile.aliases])
    body = (
        f'<a href="{ROOT}?demo={int(demo)}">All profiles</a><h2>{esc(labels)}</h2>'
        "<p>Each path is a hypothesis. No buyer commitment, qualification, savings or "
        "permission to ship. Select a result to reverse the search.</p>"
        "<details><summary>Inspect input profile</summary><pre>"
        + esc(json.dumps(data["profile"], ensure_ascii=False, indent=2))
        + "</pre></details>"
    )
    if demo and row.kind == "MATERIAL":
        body += f"""<form method="post" action="{ROOT}/trial">{hidden("ref", row.record_id)}
        <label>Try a different {esc(profile.reports[0].property_code)} reading
        ({esc(profile.reports[0].unit)}) <input name="value" required inputmode="decimal"></label>
        <button>Recheck sample</button></form>"""
    if can_advise:
        body += f"""<details><summary>Optional Jev review</summary>
        <p>One budgeted advisory request using only the profile title. No fields change.
        Use synthetic titles only. Rules classify explicit material names.
        Laya may suggest a discovery focus or possible feedstock for review.</p>
        <form method="post" action="{ROOT}/hint">{hidden("ref", row.record_id)}
        {hidden("demo", int(demo))}<label>Local provider <select name="provider">
        <option value="{FALLBACK_KEY}">Rule-based title classification</option>
        <option value="{LAYA_KEY}">Laya if already admitted and loaded</option>
        </select></label><button>Request suggestion</button></form></details>"""
    return body + (
        "".join(card(m, row, demo, trial) for m in data["results"])
        or "<p>No declared functional path in this selection.</p>"
    )


@router.get("")
def home(
    request: Request,
    db: api.DB,
    demo: bool = False,
    ref: str = "",
    q: str = "",
    guided: bool = False,
    need: bool = False,
    draft: str = "",
    drafts: int = 0,
):
    principal, redirect = _require(request, db)
    if redirect:
        return redirect
    api.require(request, principal, {"knowledge:read"})
    from crr import intake_workspace as intake

    if "sample" in request.query_params:
        from crr import invited, journey

        choice = invited.sample(request.query_params["sample"])
        if not invited.enabled(request) or not choice:
            return intake.unavailable()
        intent, slug = choice
        records, now, _ = library(db, principal.organization_id, True)
        selected = next((r for r in records if r[0].record_id == "demo-material-" + slug), None)
        if not selected:
            return intake.unavailable()
        return journey.matches(selected, records, True, now, intent=intent)
    if (draft or drafts) and not intake.allowed(principal):
        return intake.unavailable()
    if intake.allowed(principal):
        if draft:
            return intake.review(db, principal, intake.service.load(db, principal, draft))
        if drafts:
            return intake.history(db, principal, drafts)
        if not request.query_params:
            return intake.start(False)
    records, now, info = library(db, principal.organization_id, demo)
    from crr import journey

    if not ref and (guided or not request.query_params):
        return journey.start(records, demo, need, info)
    body = HEAD + f"<p>{esc(info)}</p>"
    if ref:
        selected = next((r for r in records if r[0].record_id == ref), None)
        if not selected:
            return page("Profile unavailable", body, 404)
        if guided:
            return journey.matches(selected, records, demo, now)
        scopes = commands.WRITE | {"intelligence:advise"}
        allowed = "admin:*" in principal.scopes or scopes.issubset(principal.scopes)
        return page("Explore a path", body + report(selected, records, demo, now, allowed))
    body += f"""<p><a href="{ROOT}?demo=1">Try 16 sample materials</a> ·
    <a href="{ROOT}">Saved profiles</a> ·
    <a href="/workspace/planner?demo=1">Try a pooled delivery</a></p>
    <p>Start with a material or a desired use. Only declared input properties are screened.</p>
    <form method="get">{hidden("demo", int(demo))}<label>Search names or functions
    <input name="q" dir="auto" maxlength="120" value="{esc(q[:120])}"></label>
    <button>Search</button></form>
    <details><summary>Review a synthetic specification in English or Arabic</summary>
    <form method="post" action="{ROOT}/extract">{hidden("demo", int(demo))}
    <label>Paste a title and one reading per line
    <textarea rows="4" dir="auto" name="text" required maxlength="4096"
    placeholder="نوى التمر&#10;رطوبة: ٨٪"></textarea></label>
    <button>Extract for review</button></form></details>"""
    if not records:
        body += "<p>Use the sample library or add resource_v1 profiles via Knowledge.</p>"
    return page("Explore resources and uses", body + chooser(records, demo, q[:120]))


@router.post("/{action}")
async def preview(action: str, request: Request, db: api.DB):
    principal, redirect = _require(request, db)
    if redirect:
        return redirect
    api.require(request, principal, {"knowledge:read"})
    if not request.headers.get("content-type", "").startswith("application/x-www-form-urlencoded"):
        return page("Use the review form", HEAD, 415)
    if len(await request.body()) > 64000:
        return page("Form too large", HEAD, 413)
    form = await _form(request)
    if action == "draft":
        from crr import intake_workspace as intake

        return intake.submit(request, db, principal, form)
    demo = action == "trial" or form.get("demo") == "1"
    records, now, info = library(db, principal.organization_id, demo)
    body = HEAD + f"<p>{esc(info)}</p>"
    if action == "extract":
        text = form.get("text", "")
        if not text.strip() or len(text) > 4096:
            return page("Invalid document", body, 422)
        body += "<p>Review only. Check every value against its source. No records changed.</p>"
        hints = extract(text)
        body += "".join(f"<p>Line {i} · {esc(k)} · {esc(v)} {esc(u)}</p>" for i, k, v, u in hints)
        body += f"<p>{len(hints)} reading(s). Other lines remain uninterpreted.</p>"
        body += f'<pre dir="auto">{esc(text)}</pre>'
        return page("Review possible matches", body + chooser(records, demo, text, True))
    selected = next((r for r in records if r[0].record_id == form.get("ref")), None)
    if not selected:
        return page("Profile unavailable", body, 404)
    row, profile = selected
    if action == "trial" and row.kind == "MATERIAL":
        draft = profile.model_dump(mode="json")
        draft["reports"][0].update(value=form.get("value"), reference="What-if reading")
        try:
            changed = paths.Resource.model_validate(draft)
        except ValidationError:
            return page(
                "Invalid reading", body + "<p>Enter an in-range nonnegative decimal.</p>", 422
            )
        return page(
            "What-if only", body + report((row, changed), records, True, now, False, trial=True)
        )
    if action == "hint" and form.get("provider") in (FALLBACK_KEY, LAYA_KEY):
        if request.headers.get("origin") != str(request.base_url).rstrip("/"):
            return page("Same-origin form required", HEAD, 403)
        task, question = (
            ("inverse-discovery", "feedstock")
            if row.kind == "APPLICATION"
            else ("discovery-focus", "focus")
        )
        if form["provider"] == FALLBACK_KEY:
            # The local rule set supports classification only, not inverse discovery.
            task, question = "material-classification", "material_class"
        hint = commands.advisory_hint(
            request, db, principal, form["provider"], task, question, row.title
        )
        message = hint if isinstance(hint, str) else f"{question} · {hint[0]} via {hint[1]}"
        return page(
            "Advisory only",
            body + f"<p>{esc(message)}</p>" + report(selected, records, demo, now, False),
        )
    return page("Action unavailable", HEAD, 404)
