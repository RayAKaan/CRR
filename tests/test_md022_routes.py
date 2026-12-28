"""Review changes to the mounted synthetic application alongside the workflow map."""

from pathlib import Path

from fastapi.routing import iter_route_contexts

from scripts.recipient_demo import open_demo

INVENTORY = Path("docs/programme/md022/ROUTES.md")


def inventory(app):
    handlers = {}
    for route in iter_route_contexts(app.routes):
        endpoint = route.endpoint
        if not endpoint.__module__.startswith("crr."):
            continue
        for method in route.methods:
            key = (route.path, method)
            assert key not in handlers, f"Duplicate handler for {key}"
            handlers[key] = f"{endpoint.__module__}.{endpoint.__name__}"

    lines = [
        "# Synthetic application routes",
        "",
        "The recipient demo mounts these CRR handlers. A mounted route still requires",
        "its own permissions and configuration. Framework documentation routes are omitted.",
        "See [workflow ownership](PHASE-1.md) for scope and evidence.",
        "",
        "| Method | Path | Handler |",
        "| --- | --- | --- |",
    ]
    for (path, method), handler in sorted(handlers.items()):
        lines.append(f"| {method} | `{path}` | `{handler}` |")
    return "\n".join(lines) + "\n"


def test_mounted_routes(tmp_path):
    engine, app, _ = open_demo(tmp_path / "inventory.db", True)
    try:
        assert inventory(app) == INVENTORY.read_text(encoding="utf-8")
    finally:
        engine.dispose()
