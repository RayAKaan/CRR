"""MD013 CP49-CP56: developer example — bounded intelligence API over plain HTTP.

Stdlib only, like examples/assessment_client.py. The intelligence API is
task-driven and advisory-only: no arbitrary prompts, no unapproved models, no
credential leaks. Every response is synthetic-labeled and requires human review;
intake suggestions would still need explicit human confirmation through existing
authorized commands (not offered here).

Run against a live server:  python examples/intelligence_client.py [base_url]
"""

from __future__ import annotations

import json
import sys
import urllib.request

DEMO_TOKEN = "crr_demo_synthetic_only"  # synthetic demo credential, demo envs only


def _call(base: str, method: str, path: str, body: dict | None = None) -> dict:
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(
        base + path,
        data=data,
        method=method,
        headers={
            "Authorization": f"Bearer {DEMO_TOKEN}",
            "Content-Type": "application/json",
        },
    )
    with urllib.request.urlopen(req) as resp:  # noqa: S310 - example client, fixed base
        return json.loads(resp.read().decode())


def main() -> int:
    base = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8000"

    tasks = _call(base, "GET", "/v1/intelligence/tasks")["data"]
    print(f"registered tasks: {[t['task_id'] for t in tasks]}")

    models = _call(base, "GET", "/v1/intelligence/models")["data"]
    print(f"registered models: {[(m['model_id'], m['status']) for m in models]}")

    advisory = _call(
        base,
        "POST",
        "/v1/intelligence/advise",
        {
            "task_id": "material-classification",
            "payload": {"state_text": "HDPE plastic bottles, clean and sorted"},
            "source_label": "DECLARED",
        },
    )["data"]
    print("advisory:", json.dumps(advisory, ensure_ascii=False)[:400])
    assert advisory["authorization"] == "NONE"
    assert advisory["human_review_required"] is True
    assert advisory["synthetic_labeled"] is True
    print("\nadvisory-only confirmed: authorization=NONE, human review required, synthetic-labeled")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
