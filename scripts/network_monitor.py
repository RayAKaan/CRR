"""Poll private synthetic watches on the local demo. No network destinations or redirects."""

import argparse
import json
from getpass import getpass
from http.client import HTTPConnection
from time import sleep


def fetch(key, path):
    conn = HTTPConnection("127.0.0.1", 8396, timeout=15)
    try:
        conn.request(
            "GET", "/v1/network/watches" + path, headers={"Authorization": "Bearer " + key}
        )
        response = conn.getresponse()
        if response.status != 200:
            raise SystemExit(
                f"Monitoring stopped. Check access and active watches ({response.status})."
            )
        return json.loads(response.read())["data"]
    finally:
        conn.close()


def changes(key, previous):
    index = fetch(key, "")
    if index["truncated"]:
        raise SystemExit("More than 50 watches. Narrow the active set before monitoring.")
    current = {}
    updates = []
    for ref in index["active"]:
        data = fetch(key, "/" + ref)
        alerts = data["alerts"]
        current[ref] = alerts
        if previous.get(ref) != alerts:
            updates.append({"ref": ref, "alerts": alerts})
    for ref in previous.keys() - current.keys():
        updates.append({"ref": ref, "inactive": True})
    return current, updates


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--once", action="store_true")
    args = parser.parse_args()
    key = getpass("Local operator key: ")
    last = {}
    while True:
        last, events = changes(key, last)
        print(json.dumps({"active": len(last), "changes": events}), flush=True)
        if args.once:
            break
        sleep(60)
