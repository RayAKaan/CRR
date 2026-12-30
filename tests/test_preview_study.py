"""Synthetic scoring examples only. None are study evidence."""

import csv
from io import StringIO

import pytest

from scripts import preview_study as study


def score(rows):
    stream = StringIO()
    writer = csv.DictWriter(stream, fieldnames=study.FIELDS)
    writer.writeheader()
    writer.writerows(rows)
    stream.seek(0)
    return study.evaluate(stream)


def completed():
    return [
        r
        | dict(
            cold="independent",
            return_visit="independent",
            explained="yes",
            misread="none",
            failure="none",
            first_seconds="10",
            change_seconds="8",
            errors="0",
            reentries="1",
        )
        for r in study.schedule()
    ]


def test_empty_counterbalanced_template_is_on_hold():
    rows = list(study.schedule())
    report = score(rows)
    assert report["assessments"] == 0 and report["usability"] == "hold"
    assert report["latency"]["mobile"]["sample_p75_ms"] is None
    assert len(rows) == 30
    for i in range(0, 30, 2):
        a, b = rows[i : i + 2]
        assert a["slot"] == b["slot"] and a["case"] != b["case"] and a["version"] != b["version"]
    for role in study.ROLES:
        first = [r for r in rows if r["role"] == role and r["order"] == "1"]
        assert len(first) == 5 and {r["version"] for r in first} == set(study.VERSIONS)
        assert {r["input"] for r in first} == {"keyboard", "pointer", "touch"}
        assert {r["language"] for r in first} == {"ar", "en"}


def test_four_of_five_per_role_and_misinterpretation_veto():
    rows = completed()
    proposed = [r for r in rows if r["version"] == "proposed" and r["role"] == "buyer"]
    proposed[0].update(return_visit="helped", failure="navigation")
    report = score(rows)
    assert report["usability"] == "ready for human review" and not report["release_authorized"]
    assert report["cohorts"]["proposed"]["buyer"]["ar"]["failures"] == {"navigation": 1}
    proposed[0].update(misread="saving")
    assert score(rows)["usability"] == "hold"
    proposed[0].update(misread="none")
    proposed[1].update(cold="failed", first_seconds="", failure="entry")
    assert score(rows)["usability"] == "hold"
    assert len(score(rows)["failures"]) == 2


def test_device_samples_do_not_authorize_release():
    rows = completed()
    mobile = [r for r in rows if r["device"] == "mobile" and r["version"] == "proposed"]
    for r, value in zip(mobile[:4], ("1", "199", "201", "300"), strict=True):
        r["inp_ms"] = value
    report = score(rows)
    assert report["latency"]["mobile"] == dict(n=4, sample_p75_ms=201)
    assert not report["release_authorized"]


@pytest.mark.parametrize(
    "change",
    [
        dict(errors="-1"),
        dict(first_seconds=""),
        dict(misread="approval"),
        dict(role="buyer"),
        dict(inp_ms="NaN"),
        dict(failure="access"),
    ],
)
def test_reject_unscorable_data(change):
    rows = completed()
    rows[0].update(change)
    with pytest.raises(ValueError):
        score(rows)


def test_reject_missing_and_duplicate_rows():
    rows = completed()
    for bad in [rows[:-1], rows + [rows[0]]]:
        with pytest.raises(ValueError):
            score(bad)
