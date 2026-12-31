"""MD-024 invited workspace. All source material and identities are synthetic."""

import pytest
from test_guided_intake import POST, create
from test_guided_intake import signed as signed
from test_nazmak import customer as customer

from crr import industrial_source_api, intake, review_ui
from crr.recipient_workspace import recipient_order


def test_fields_and_ambiguity():
    assert intake.note_fields("دفعة: أ-٢\nموقع: الرياض") == {"batch": "أ-٢", "site": "الرياض"}
    assert intake.note_fields("Site: A\n  Location: B\nLot: <script>") == {}
    assert intake.note_fields("Batch:\nRiyadh\nSite: unknown") == {}
    assert intake.note_fields("site: " + "x" * 81) == {}


def test_review_order():
    def item(status, missing):
        return {"status": status, "missing": missing, "conflicts": []}

    rows = [
        item("CONFLICT", []),
        item("MISSING_INPUT", ["a", "b"]),
        item("INVESTIGATE", []),
        item("MISSING_INPUT", ["a"]),
    ]
    assert sorted(rows, key=intake.evidence_order) == [rows[2], rows[3], rows[1], rows[0]]
    leads = [
        dict(blockers=["closed"], closes="2026-01-01"),
        dict(blockers=[], closes="2026-03-01"),
        dict(blockers=[], closes="2026-02-01"),
    ]
    assert sorted(leads, key=recipient_order) == [leads[2], leads[1], leads[0]]


def test_watch_action_priorities_and_escaping():
    old = dict(selected=["lost"], downside_sar="200")
    report = dict(
        best=dict(selected=[], downside_sar="0"),
        as_of="2026-12-31",
        options=[
            dict(id="<bad>", blockers=["CONFLICT"]),
            dict(id="soon", through="2027-01-07", blockers=[]),
        ],
        capacity_trials=[],
    )
    html = review_ui.watch_actions(lambda en, ar: en, old, report)
    assert "lower gain" in html and "which routes" in html and "Refresh this quote" in html
    assert "&lt;bad&gt;" in html and "<bad>" not in html


@pytest.mark.parametrize("customer", [True], indirect=True)
def test_draft_assistance(signed, monkeypatch):
    c = signed
    url, key = create(c, note="I have 3200 kg of crushed concrete\nBatch: A-12\nSite: Riyadh")
    html = c.get(url).text
    assert all(f'value="{value}"' in html for value in ("3200", "A-12", "Riyadh"))
    ask = dict(draft=key, version=1, advisor="laya-local")
    assert c.post(POST + "?draft=" + key, data=ask).status_code == 403
    example, ref = create(c, example=1)
    assert "Review order follows evidence" in c.get(example).text
    target = POST + "?draft=" + ref
    assert c.post(target, data=ask | dict(draft=ref)).status_code == 403
    assert "Ask Jev about this example" not in c.get(example).text
    c.app.state.sample_advisor_actor = "another-operator"
    assert c.post(target, data=ask | dict(draft=ref)).status_code == 403
    c.app.state.sample_advisor_actor = "operator"
    assert "Ask Jev about this example" in c.get(example).text
    assert "Ask Jev about this example" not in c.get(url).text
    assert (
        c.post(
            "/workspace/paths/hint",
            data={"ref": "demo-material-construction", "demo": "1", "provider": "laya-local"},
        ).status_code
        == 403
    )
    calls = []

    def hint(request, db, p, provider, task, question, label):
        calls.append((provider, task, question, label))
        return "<choice>", provider

    monkeypatch.setattr(industrial_source_api, "advisory_hint", hint)
    assert c.post(POST + "?draft=" + key, data=ask).status_code == 403
    form = ask | dict(draft=ref, note="private", profile="forged")
    assert c.post(target, data=form | dict(version=99)).status_code == 409
    assert c.post(target, data=form | dict(advisor="other")).status_code == 403
    assert not calls
    result = c.post(target, data=form)
    assert result.status_code == 200 and "&lt;choice&gt;" in result.text
    assert len(calls) == 1 and calls[0][:3] == ("laya-local", "discovery-focus", "focus")
    assert "concrete" in calls[0][3].lower() and "private" not in str(calls)
    assert 'name="version" value="1"' in c.get(example).text
    monkeypatch.setattr(industrial_source_api, "advisory_hint", lambda *args: "unavailable")
    assert "No local suggestion" in c.post(target, data=form).text
