"""Freeze the existing entry points before changing workspace navigation."""

import csv
from pathlib import Path

from crr import accounts
from crr import workspace_api as workspace
from crr import workspace_ui as ui

ROOT = Path("docs/programme")
with (ROOT / "md023/CAPABILITIES.csv").open(encoding="utf8") as source:
    MATRIX = list(csv.DictReader(source))


def test_entry_points_and_effective_section_roles():
    documented = {(row["method"], row["path"]): row for row in MATRIX}
    assert len(documented) == len(MATRIX)
    for row in MATRIX:
        assert row["destination"] in {"Public", "Account", "Home", "Cases", "Network", "Reviews"}
        assert row["guard"] and Path(row["suite"]).is_file()
    # The MD-022 test checks this file against the live mounts, including APIs.
    expected = {
        (line.split("|")[1].strip(), line.split("`")[1])
        for line in (ROOT / "md022/ROUTES.md").read_text(encoding="utf8").splitlines()
        if "`/workspace" in line
    }
    assert len(expected) == 44
    expected.update(
        (method, route.path) for route in accounts.router.routes for method in route.methods
    )
    for section in workspace.WORKSPACE_SECTIONS:
        root = "/workspace/section/" + section
        expected.add(("GET", root))
        allowed = [
            role for role, sections in workspace.SECTION_ROLES.items() if section in sections
        ]
        held = section in ("commercial", "execution")
        assert documented["GET", root]["guard"] == "+".join(allowed) + (
            " BLOCKED_DECISION" if held else ""
        )
        actions = workspace.SECTION_ACTIONS.get(section, [])
        assert bool(actions) != held
        for action in actions:
            path = root + "/do/" + action["action"]
            expected.add(("POST", path))
            eligible = []
            for role in allowed:
                enabled = workspace.ROLE_LEVEL[role] >= workspace.ROLE_LEVEL[action["min_role"]]
                if enabled:
                    eligible.append(role)
                assert (f'action="{path}"' in workspace._controls_html(section, role)) == enabled
            assert documented["POST", path]["guard"] == "+".join(eligible)
    assert expected == {key for key in documented if key[0] in ("GET", "POST")}
    assert {
        r["guard"]: r["path"] for r in MATRIX if r["method"] == "RETURN"
    } == workspace._DESTINATIONS
    for method, path in documented:
        if method == "VARIANT":
            assert ("POST" if "#" in path else "GET", path.split("?")[0].split("#")[0]) in expected
    assert {p for method, p in documented if method == "STATIC"} == {
        prefix + path
        for prefix in ("/", "/ar/")
        for path in ("", "crr/", "crr/demo/", "terms/", "privacy/")
    }


def test_navigation_by_entitlement():
    def links(**options):
        return {item[0] for item in ui.links(ui.View(**options))}

    base = {"", "run", "sections"}
    assert links() == base
    comparison = base | {"paths", "market", "planner", "recipients"}
    assert links(compare=True) == comparison
    preview = comparison | {"network", "recipients/find", "sources"}
    assert links(compare=True, network=True, discovery=True) == preview
    for reviewer in (True, False):
        assert links(
            compare=True, network=True, discovery=True, team=True, reviewer=reviewer
        ) == preview | {"pilot"}
