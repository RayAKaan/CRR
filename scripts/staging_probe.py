"""Read-only private staging checks. Never sends email or follows redirects."""

import argparse
import csv
import json
import math
import time
from http.client import HTTPException, HTTPSConnection

from crr import nazmak
from scripts.preview_study import evaluate


def fetch(host, path, headers):
    conn = HTTPSConnection(host, timeout=6)
    try:
        conn.request("GET", path, headers=headers)
        response = conn.getresponse()
        body = response.read(262145)
        if len(body) > 262144:
            raise ValueError("Response exceeded probe limit")
        return response.status, response.headers, body
    finally:
        conn.close()


def check(provider, samples=5):
    host = provider.origin.removeprefix("https://")
    failures = []
    timings = {}
    for path, status, marker in (
        ("/health", 200, b'"ok"'),
        ("/ready", 200, b'"ready"'),
        ("/crr/demo", 200, b"CRR"),
        ("/crr/demo?ar=1", 200, b"rtl"),
        ("/login", 200, b"email"),
        ("/workspace", 303, b""),
        ("/openapi.json", 404, b""),
    ):
        durations = []
        for _ in range(samples):
            start = time.monotonic()
            code, headers, body = fetch(host, path, {})
            durations.append((time.monotonic() - start) * 1000)
            if code != status or marker not in body or provider.key.encode() in body:
                failures.append(path)
            if status == 303 and not headers.get("Location", "").startswith("/login?"):
                failures.append("login redirect")
            if status == 200 and (
                "no-store" not in headers.get("Cache-Control", "")
                or headers.get("X-Frame-Options") != "DENY"
                or not headers.get("Strict-Transport-Security")
                or not headers.get("Content-Security-Policy")
            ):
                failures.append("response policy")
        timings[path] = round(sorted(durations)[math.ceil(samples * 0.95) - 1], 1)
    settings = provider.call("settings")
    external = settings.get("external")
    if not isinstance(external, dict):
        external = {}
    if external.get("email") is not True:
        failures.append("email provider")
    if provider.google and external.get("google") is not True:
        failures.append("Google provider")
    return {"holds": sorted(set(failures)), "sample_p95_ms": timings, "samples_per_path": samples}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--study")
    parser.add_argument("--max-p95-ms", type=int, required=True)
    args = parser.parse_args()
    if args.max_p95_ms < 1:
        parser.error("Provide an approved positive response time budget")
    provider = nazmak.configuration()
    if not provider:
        parser.error("Expected configured Supabase provider")
    try:
        result = check(provider)
        if max(result["sample_p95_ms"].values()) > args.max_p95_ms:
            result["holds"].append("response time budget")
        if args.study:
            with open(args.study, encoding="utf-8-sig", newline="") as stream:
                study = evaluate(stream)
            result["holds"].extend(study["holds"])
            result["latency"] = study["latency"]
        else:
            result["holds"].append("missing paired observations")
    except (csv.Error, OSError, ValueError, HTTPException, nazmak.Unavailable, nazmak.Denied):
        result = {"holds": ["staging, provider or study check failed"]}
    result["release_authorized"] = False
    print(json.dumps(result, indent=2))
    return int(bool(result["holds"]))


if __name__ == "__main__":
    raise SystemExit(main())
