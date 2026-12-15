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
                    f"missing methods on {path}: {sorted(required_methods - current_methods)}"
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
            f"base path {path} lost methods: {sorted(required_methods - current_methods)}"
        )


def test_operation_ids_are_unique():
    """Regression for the duplicate router mounts: every OpenAPI operation id
    must be unique (duplicate mounts registered the same route twice)."""
    spec = create_app().openapi()
    seen: dict[str, str] = {}
    duplicates: list[str] = []
    for path, methods in spec["paths"].items():
        for method, op in methods.items():
            op_id = op.get("operationId")
            if op_id is None:
                continue
            if op_id in seen:
                duplicates.append(f"{op_id} ({seen[op_id]} and {method.upper()} {path})")
            else:
                seen[op_id] = f"{method.upper()} {path}"
    assert not duplicates, f"duplicate operation ids: {duplicates}"


def test_no_duplicate_method_path_registrations():
    """Each (method, path) pair is registered at most once in the app routes."""
    from collections import Counter

    from crr.api import create_app as _create

    app = _create()
    pairs = Counter()
    for route in app.routes:
        methods = getattr(route, "methods", None)
        path = getattr(route, "path", None)
        if methods and path:
            for m in methods:
                pairs[(m, path)] += 1
    dup = {k: v for k, v in pairs.items() if v > 1}
    assert not dup, f"duplicate method/path registrations: {dup}"
