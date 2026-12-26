"""Compile a local research snapshot. Do not distribute the raw registry captures."""

import argparse
import csv
import json
import re
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

TAGS = {
    "dates": r"dates?|تمور",
    "coffee": r"coffee|بن",
    "dairy": r"dairy|milk|cheese",
    "fruit": r"juice|juices|fruit|fruits",
    "water": r"water|waters",
    "bakery": r"bakery|bakeries|bread|biscuit|biscuits",
    "oil": r"oil|oils",
    "grain": r"flour|mills?|grain",
    "confectionery": r"chocolates?|sweets?|candy",
    "packaging": r"packaging|packing",
}


def compile_snapshot(root, output):
    def save(name, rows):
        content = ",\n".join(
            json.dumps(row, ensure_ascii=False, separators=(",", ":")) for row in rows
        )
        (output / f"saudi_{name}.json").write_text("[\n" + content + "\n]\n", encoding="utf8")

    unique = {}
    for path in sorted((root / "s7").glob("*.json")):
        for name, registration, sector, license_id, url in json.loads(path.read_text("utf8")):
            query = parse_qs(urlsplit(url).query)
            series = "food" if query.get("typeSector") else "all"
            tag = next((k for k, v in TAGS.items() if re.search(rf"\b({v})\b", name, re.I)), "")
            if not registration or not license_id or query["licenseType"] != ["Manufacturer"]:
                raise ValueError("Incomplete manufacturer record")
            unique[registration] = [license_id, sector.lower(), tag, series, int(query["page"][0])]
    if not unique or len({row[0] for row in unique.values()}) != len(unique):
        raise ValueError("Review registry identity")
    save("directory", sorted(unique.values()))
    pack = root / "pack"

    def flow(r):
        if r:
            return [r["usd_k"], r["kg"], "ALL" if "/country/ALL/" in r["url"] else "SAU"]

    records = json.loads((pack / "saudi-trade.json").read_text("utf8"))
    save(
        "trade",
        [
            [r["hs"], r["year"], r["family"], flow(r["Import"]), flow(r["Export"]), r["hold"]]
            for r in records
        ],
    )
    for name, source in [("regions", "water-2024"), ("uses", "activity-map")]:
        with (pack / f"{source}.csv").open(encoding="utf-8-sig") as f:
            rows = list(csv.reader(f))[1:]
        if name == "regions":
            rows = [[r[0], int(r[1]), int(r[2])] for r in rows if r[0] != "Published total"]
        save(name, rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    compile_snapshot(args.input, args.output)
