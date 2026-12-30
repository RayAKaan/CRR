"""Local MD-023 usability worksheet. No names, accounts, network access or release authority."""

import argparse
import csv
import json
import math
from collections import Counter
from pathlib import Path
from statistics import median

ROLES = ("supplier", "buyer", "reviewer")
VERSIONS = ("current", "proposed")
TASK = ("slot", "role", "language", "device", "input", "order", "version", "case")
OUTCOME = (
    "cold",
    "return_visit",
    "explained",
    "misread",
    "failure",
    "first_seconds",
    "change_seconds",
    "reentries",
    "errors",
    "inp_ms",
)
FIELDS = TASK + OUTCOME
CHOICES = {
    "cold": ("independent", "helped", "failed"),
    "return_visit": ("independent", "helped", "failed"),
    "explained": ("yes", "no"),
    "misread": ("none", "saving", "approval", "both"),
    "failure": (
        "none",
        "entry",
        "navigation",
        "validation",
        "calculation",
        "understanding",
        "access",
        "connectivity",
        "other",
    ),
}


def schedule():
    for group, role in enumerate(ROLES):
        for i in range(5):
            index = 5 * group + i
            for order in range(2):
                yield dict(
                    slot=f"P{index + 1:02}",
                    role=role,
                    language="ar" if index % 2 else "en",
                    device="desktop" if i in (0, 3, 4) else "mobile",
                    input="keyboard" if i == 0 else "touch" if i in (1, 2) else "pointer",
                    order=str(order + 1),
                    version=VERSIONS[(i + group + order) % 2],
                    case="AB"[(i // 2 + group + order) % 2],
                )


def number(value, line, optional=False):
    if optional and value == "":
        return None
    if not value.isascii() or not value.isdecimal() or len(value) > 7:
        raise ValueError(f"Row {line} needs a nonnegative whole number")
    return int(value)


def validate(row, line):
    if any(row[key] not in options for key, options in CHOICES.items()):
        raise ValueError(f"Invalid or incomplete outcome on row {line}")
    success = (
        row["cold"] == row["return_visit"] == "independent"
        and row["explained"] == "yes"
        and row["misread"] == "none"
    )
    if success != (row["failure"] == "none"):
        raise ValueError(f"Check the failure classification on row {line}")
    for key in OUTCOME[5:]:
        row[key] = number(
            row[key], line, optional=key in ("first_seconds", "change_seconds", "inp_ms")
        )
    if (row["cold"] == "independent") != (row["first_seconds"] is not None):
        raise ValueError(f"Record time only for independent first success on row {line}")
    if row["return_visit"] == "independent" and row["change_seconds"] is None:
        raise ValueError(f"Missing time to identify the change on row {line}")
    if row["inp_ms"] == 0:
        raise ValueError(f"Leave unavailable latency blank on row {line}")


def summarize(rows):
    def mid(key):
        values = [r[key] for r in rows if r[key] is not None]
        return median(values) if values else None

    return dict(
        observed=len(rows),
        independent=sum(r["failure"] == "none" for r in rows),
        cold=sum(r["cold"] == "independent" for r in rows),
        returning=sum(r["return_visit"] == "independent" for r in rows),
        failures=dict(Counter(r["failure"] for r in rows if r["failure"] != "none")),
        median_first_seconds=mid("first_seconds"),
        median_change_seconds=mid("change_seconds"),
        errors=sum(r["errors"] for r in rows),
        reentries=sum(r["reentries"] for r in rows),
    )


def evaluate(stream):
    reader = csv.DictReader(stream, strict=True)
    if reader.fieldnames != list(FIELDS):
        raise ValueError("Unexpected worksheet header")
    tasks = {(r["slot"], r["version"]): r for r in schedule()}
    observations = []
    for line, row in enumerate(reader, 2):
        key = row["slot"], row["version"]
        if None in row or None in row.values() or tasks.pop(key, None) != {k: row[k] for k in TASK}:
            raise ValueError(f"Duplicate, missing or modified assignment on row {line}")
        if any(row[k] for k in OUTCOME):
            validate(row, line)
            observations.append(row)
    if tasks:
        raise ValueError("Missing assignments")
    holds = []
    if len(observations) != 30:
        holds.append("Incomplete paired observations")
    groups = {}
    for version in VERSIONS:
        cohort = [r for r in observations if r["version"] == version]
        groups[version] = {}
        for role in ROLES:
            members = [r for r in cohort if r["role"] == role]
            result = summarize(members)
            if version == "proposed" and result["independent"] < 4:
                holds.append(f"Fewer than four independent completions for {role}")
            groups[version][role] = result | {
                lang: summarize([r for r in members if r["language"] == lang])
                for lang in ("en", "ar")
            }
    if any(r["misread"] != "none" for r in observations):
        holds.append("Forecast mistaken for savings or authority")
    if any(r["failure"] == "calculation" for r in observations):
        holds.append("Check business correctness")
    latency = {}
    for device in ("mobile", "desktop"):
        values = sorted(
            r["inp_ms"]
            for r in observations
            if r["version"] == "proposed" and r["device"] == device and r["inp_ms"] is not None
        )
        latency[device] = {
            "n": len(values),
            "sample_p75_ms": values[math.ceil(len(values) * 0.75) - 1] if values else None,
        }
    return dict(
        assessments=len(observations),
        holds=holds,
        cohorts=groups,
        latency=latency,
        failures=[
            {k: r[k] for k in ("slot", "role", "language", "version", "failure", "misread")}
            for r in observations
            if r["failure"] != "none"
        ],
        usability="hold" if holds else "ready for human review",
        release_authorized=False,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("template", "check"))
    parser.add_argument("path", type=Path)
    args = parser.parse_args()
    try:
        if args.command == "template":
            with args.path.open("x", encoding="utf8", newline="") as out:
                writer = csv.DictWriter(out, fieldnames=FIELDS)
                writer.writeheader()
                writer.writerows(schedule())
            return 0
        with args.path.open(encoding="utf-8-sig", newline="") as source:
            result = evaluate(source)
    except (OSError, ValueError, csv.Error) as error:
        parser.error(str(error))
    print(json.dumps(result, indent=2))
    return int(bool(result["holds"]))


if __name__ == "__main__":
    raise SystemExit(main())
