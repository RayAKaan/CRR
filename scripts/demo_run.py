#!/usr/bin/env python3
"""MD008-I — reproducible synthetic demo journey runner (self-contained, disposable).

Seeds a throwaway SQLite demo database, starts the API in-process, and walks the
demo narrative end-to-end over real HTTP: sign in to the Workspace, load dataset A,
run a resource-first assessment, inspect ranking/blockers/provenance, export JSON
and CSV, then load dataset E to show fail-closed availability. Prints a transcript.

    python scripts/demo_run.py            # uses a temp dir, deletes it afterwards
    python scripts/demo_run.py --keep     # keep the demo database for manual browsing

Everything is synthetic; the server binds 127.0.0.1 only and is stopped at the end.
"""

from __future__ import annotations

import argparse
import json
import shutil
import socket
import sys
import tempfile
import threading
import time
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import hashlib  # noqa: E402
from datetime import UTC, datetime  # noqa: E402

import uvicorn  # noqa: E402
from sqlalchemy import create_engine  # noqa: E402
from sqlalchemy.orm import sessionmaker  # noqa: E402

from crr.api import create_app  # noqa: E402
from crr.knowledge import load_synthetic_fixtures  # noqa: E402
from crr.models import Actor, APIKey, Base, Organization  # noqa: E402
from crr.workspace_api import PRESET_DATASETS, _seed_preset  # noqa: E402

DEMO_TOKEN = "crr_demo_synthetic_only"
ORG = "demo_org"


def free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


class Demo:
    def __init__(self, base: str, token: str):
        self.base = base
        self.token = token
        self.cookie = ""

    def request(self, method: str, path: str, form: dict | None = None, raw: bool = False):
        headers = {}
        body = None
        if form is not None:
            body = urllib.parse.urlencode(form).encode()
            headers["Content-Type"] = "application/x-www-form-urlencoded"
        if self.cookie:
            headers["Cookie"] = self.cookie
        req = urllib.request.Request(self.base + path, data=body, method=method, headers=headers)
        opener = urllib.request.build_opener(NoRedirect())
        try:
            response = opener.open(req, timeout=20)
            return response.status, response.headers, response.read()
        except urllib.error.HTTPError as exc:
            return exc.code, exc.headers, exc.read()

    def login(self) -> None:
        status, headers, _ = self.request("POST", "/workspace/login", {"api_key": self.token})
        assert status == 303, status
        set_cookie = headers.get("Set-Cookie") or ""
        self.cookie = set_cookie.split(";")[0]
        print(f"[login] signed in as {ORG} (synthetic demo tenant) -> {status}")

    def load_dataset(self, key: str) -> None:
        status, _, body = self.request("POST", f"/workspace/datasets/{key}/load")
        assert status == 200, (status, body[:200])
        print(f"[dataset] loaded {key}: {PRESET_DATASETS[key]['label']}")

    def run(self, state_id: str, demand_id: str, transport: str = "5") -> str:
        form = {
            "mode": "resource_first",
            "resource_state_id": state_id,
            "demand_id": demand_id,
            "currency": "SAR",
            "perspective": "BUYER",
            "transport": transport,
            "transport_unit": "t",
            "transport_applicable": "on",
            "fixed_label": "handling",
            "fixed_value": "100",
            "fixed_applicable": "on",
        }
        status, headers, _ = self.request("POST", "/workspace/run", form)
        assert status == 303, status
        location = headers.get("Location") or ""
        run_path = location.split("127.0.0.1")[-1] if "127.0.0.1" in location else location
        print(f"[run] resource-first {state_id} -> {run_path}")
        return run_path

    def page(self, path: str) -> str:
        status, _, body = self.request("GET", path)
        assert status == 200, (status, path)
        return body.decode()


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--keep", action="store_true", help="keep the demo database")
    args = parser.parse_args()

    tmp = tempfile.mkdtemp(prefix="crr-demo-")
    db_path = Path(tmp) / "crr-demo.db"
    db_url = f"sqlite:///{db_path}"
    engine = create_engine(db_url, connect_args={"check_same_thread": False})
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, expire_on_commit=False)
    now = datetime.now(UTC)
    with factory.begin() as session:
        session.add(
            Organization(id=ORG, name="Synthetic demo tenant", status="ACTIVE", created_at=now)
        )
        session.add(
            Actor(
                id=f"act_{ORG}",
                organization_id=ORG,
                name="Demo admin",
                role="ORG_ADMIN",
                active=True,
                created_at=now,
            )
        )
        session.add(
            APIKey(
                id=f"key_{ORG}",
                organization_id=ORG,
                actor_id=f"act_{ORG}",
                secret_hash=hashlib.sha256(DEMO_TOKEN.encode()).hexdigest(),
                scopes=["admin:*"],
                revoked=False,
                created_at=now,
            )
        )
        fixtures = load_synthetic_fixtures(session, ORG, f"act_{ORG}")
        print(f"[seed] synthetic knowledge fixtures (NOT ADMITTED): {len(fixtures)} definitions")
        for key in PRESET_DATASETS:
            _seed_preset(session, ORG, key)
        print(f"[seed] datasets loaded: {', '.join(sorted(PRESET_DATASETS))}")

    port = free_port()
    server = uvicorn.Server(
        uvicorn.Config(create_app(factory), host="127.0.0.1", port=port, log_level="warning")
    )
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    try:
        deadline = time.time() + 20
        while time.time() < deadline:
            try:
                with socket.create_connection(("127.0.0.1", port), timeout=0.5):
                    break
            except OSError:
                time.sleep(0.2)
        demo = Demo(f"http://127.0.0.1:{port}", DEMO_TOKEN)
        print("\n=== SYNTHETIC DEMO JOURNEY (all data synthetic; no real-world validity) ===\n")
        demo.login()
        demo.load_dataset("A_hdpe_pellet")
        run_path = demo.run("rst_demo_org_hdpe", "dem_demo_org_direct")
        page = demo.page(run_path)
        assert "SYNTHETIC DEMO" in page and "<svg" in page
        ranked = page.count("rank #")
        print(f"[inspect] results page OK: banner + route SVGs, {ranked} ranked candidates shown")
        for marker in ("COMPARABLE", "records_available_for_consideration", "not network-wide"):
            assert marker in page, marker
        print("[inspect] economics transparency + provenance + disclaimer present")
        run_id = run_path.rsplit("/", 1)[-1]
        status, _, body = demo.request("GET", f"/workspace/runs/{run_id}/export.json")
        payload = json.loads(body)
        print(
            f"[export] JSON OK: direction={payload['data']['direction']}, "
            f"ranked={len(payload['data']['ranking']['ordered'])}, "
            f"synthetic_demo={payload['meta']['synthetic_demo']}"
        )
        status, _, body = demo.request("GET", f"/workspace/runs/{run_id}/export.csv")
        lines = body.decode().splitlines()
        print(f"[export] CSV OK: {len(lines) - 1} candidate rows, header={lines[0].split(',')[0]}")
        demo.load_dataset("E_mixed_unit_reservation")
        run_path_e = demo.run("rst_demo_org_e", "dem_demo_org_e")
        page_e = demo.page(run_path_e)
        assert "AVAILABILITY_UNKNOWN" in page_e
        print(
            "[inspect] dataset E: mixed-unit reservation -> AVAILABILITY_UNKNOWN "
            "(fail-closed), no guessed number"
        )
        print("\n=== DEMO JOURNEY COMPLETE (synthetic only; grants no authorization) ===")
    finally:
        server.should_exit = True
        thread.join(timeout=10)
        if args.keep:
            print(f"demo database kept at {db_path}")
        else:
            shutil.rmtree(tmp, ignore_errors=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
