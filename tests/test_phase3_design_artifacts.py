"""Structural checks for the proposed Phase 3 design artifacts."""

import csv
import json
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator

PHASE3 = Path(__file__).resolve().parents[1] / "docs" / "engineering" / "phase-03"


def test_proposed_command_contract_is_valid_and_has_unique_actions():
    schema = json.loads((PHASE3 / "command_contracts.json").read_text())
    Draft202012Validator.check_schema(schema)

    actions = [command["properties"]["action"]["const"] for command in schema["oneOf"]]
    assert len(actions) == len(set(actions))
    assert actions


@pytest.mark.parametrize("path", sorted(PHASE3.glob("*.csv")), ids=lambda path: path.name)
def test_phase3_register_rows_match_headers(path):
    with path.open(newline="", encoding="utf-8") as register:
        header, *rows = csv.reader(register, strict=True)

    assert header and all(header) and len(set(header)) == len(header)
    assert rows and all(len(row) == len(header) for row in rows)
    if header[0] == "id":
        assert all(row[0] for row in rows)
        assert len({row[0] for row in rows}) == len(rows)
