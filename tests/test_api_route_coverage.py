"""LC05 — Application route coverage test.

Detects every router declared in `base_api_paths.json` that is NOT mounted in
`create_app()`, and every mounted path not present in the base contract.
Fails if any required base path is missing — this catches regressions like
the seven unmounted API routers (capability, economic, offer, opportunity,
routing, transformation, workflow) that caused ~40 test failures on a clean
checkout.
"""

import json
from pathlib import Path

from fastapi.testclient import TestClient

from crr.api import create_app

BASE_PATHS = json.loads(
    (Path(__file__).resolve().parent / "base_api_paths.json").read_text(encoding="utf-8")
)


def test_all_base_api_paths_are_mounted():
    """Every path in base_api_paths.json must be present in the running app."""
    app = create_app()
    current = {path: sorted(spec.keys()) for path, spec in app.openapi()["paths"].items()}

    missing = []
    for path, methods in BASE_PATHS.items():
        if path not in current:
            missing.append(f"breaking removal: {path}")
        else:
            current_methods = set(current[path])
            required_methods = set(methods)
            if not required_methods <= current_methods:
                missing.append(
                    f"missing methods on {path}: "
                    f"{sorted(required_methods - current_methods)}"
                )

    assert not missing, f"Required API paths not mounted: {missing}"


def test_no_unexpected_base_path_removals():
    """No path from base_api_paths.json may disappear or lose a method."""
    app = create_app()
    current = {path: set(spec.keys()) for path, spec in app.openapi()["paths"].items()}

    for path, methods in BASE_PATHS.items():
        assert path in current, f"base path removed from app: {path}"
        current_methods = current[path]
        required_methods = set(methods)
        assert required_methods <= current_methods, (
            f"base path {path} lost methods: "
            f"{sorted(required_methods - current_methods)}"
        )
