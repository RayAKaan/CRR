"""Research only. Never turn national unit values or a licence into a demand."""

import json
from decimal import ROUND_HALF_UP
from decimal import Decimal as D
from functools import cache
from importlib.resources import files

WATER = "https://www.mewa.gov.sa/ar/InformationCenter/Researchs/Reports/GeneralReports/TheStatisticalBook.pdf#page=55"
WITS = "https://wits.worldbank.org/trade/comtrade/en"
SFDA = "https://www.sfda.gov.sa/en/licensed-establishments-list"
# Process clues, illustrative pathways and questions. No confirmed company relationships.
CLUES = {
    "dates": ("تمور", "Date seeds", "Ask a carbon processor for dry yield and ash limits."),
    "water": ("مياه", "HDPE trim", "Check closure polymer and separate PET before pricing."),
    "bakery": ("مخبز", "Corrugated bales", "Confirm dry secondary packaging and bale density."),
    "confectionery": ("حلويات", "Corrugated bales", "Check coatings and food contamination."),
    "packaging": ("تغليف", "HDPE trim", "Identify resin and separate multilayer rejects."),
    "coffee": ("قهوة", "Carbon media trial", "Test grounds for drying cost and ash first."),
    "grain": ("حبوب", "Composting trial", "Check prior feed use and segregation of hulls."),
    "oil": ("زيوت", "Carbon feedstock study", "Ask about separated pits and residual oil."),
    "fruit": ("عصير", "Fruit pomace", "Confirm dry solids and the spoilage window."),
    "dairy": ("ألبان", "Reclaimed rinse water", "Check salinity and permitted cooling use."),
}


@cache
def rows(name):
    raw = files("crr").joinpath(f"data/saudi_{name}.json").read_text("utf8")
    return tuple(tuple(row) for row in json.loads(raw))


def directory(query, offset):
    query = query.strip().casefold()
    hits = []
    for ref, sector, tag, series, number in rows("directory"):
        arabic, example, check = CLUES.get(tag, ("", "", "Confirm the process first."))
        if query and not any(query in v.casefold() for v in (ref, sector, tag, arabic, example)):
            continue
        suffix = "169&typeSector=Food" if series == "food" else "236&typeSector="
        url = (
            f"{SFDA}?companyNameAR=&crNumber=&licenseNumber=&licenseType=Manufacturer"
            f"&page={number}&pg={suffix}"
        )
        hits.append(
            dict(license=ref, sector=sector, clue=tag, example=example, check=check, source=url)
        )
    return {"count": len(hits), "offset": offset, "items": hits[offset : offset + 10]}


def observation(row, cost=300):
    hs, year, family, imports, exports, hold = row
    result = dict(hs=hs, year=year, family=family, hold=hold, eligible=False)
    for key, flow in (("Imports", imports), ("Exports", exports)):
        if not flow:
            continue
        usd, kg, country = flow
        partner = "WLD" if country == "ALL" else "ALL"
        url = f"{WITS}/country/{country}/year/{year}/tradeflow/{key}/partner/{partner}/product/{hs}"
        result[key] = dict(usd_k=usd, kg=kg, url=url)
        if kg and D(kg) > 0 and D(usd) > 0:
            value = (D(usd) * 3750000 / D(kg)).quantize(D(".01"), rounding=ROUND_HALF_UP)
            result[key]["sar_t"] = str(value)
    if hold:
        return result
    if any("sar_t" not in result.get(k, {}) for k in ("Imports", "Exports")):
        return result | {"hold": "Missing comparable mass or value"}
    i, e = (D(result[k]["sar_t"]) for k in ("Imports", "Exports"))
    depth = min(D(imports[1]), D(exports[1])) / 1000
    ceiling = i * D(".90") * D(".88") - e
    if depth < 1000:
        return result | {"hold": "Below 1,000 t in one or both directions"}
    return result | dict(
        eligible=True,
        depth_t=str(depth),
        gross=str(i - e),
        cost_limit=str(ceiling),
        net=str(ceiling - cost),
        stress=str(i * D(".80") * D(".75") - e - cost - 150),
    )


def replay(observations):
    """Select using only the earlier row. Each scored selection represents one input tonne."""
    lookup = {(o["hs"], o["year"]): o for o in observations}
    results = []
    for rule in ("incumbent", "gross", "net", "stress"):
        selected = []
        eligible = 0
        for o in observations:
            if not o["eligible"] or o["year"] >= 2025:
                continue
            eligible += 1
            if rule == "incumbent" or D(o[rule]) <= 0:
                continue
            later = lookup.get((o["hs"], o["year"] + 1))
            outcome = later["net"] if later and later["eligible"] else None
            selected.append(dict(hs=o["hs"], year=o["year"], next_net=outcome))
        scores = [D(s["next_net"]) for s in selected if s["next_net"] is not None]
        results.append(
            dict(
                rule=rule,
                eligible=eligible,
                selected=len(selected),
                missing=len(selected) - len(scores),
                positive=sum(v > 0 for v in scores),
                negative=sum(v < 0 for v in scores),
                total=str(sum(scores)) if scores or not selected else None,
                decisions=selected,
            )
        )
    return results


def activity_id(use):
    return "E2" if use[0] == "E Waste services" else use[0].split()[0]


def research(q="", offset=0, activity="17", region="Riyadh", cost=300, hs=""):
    uses = rows("uses")
    use = next((u for u in uses if activity_id(u) == activity), None)
    water = next((w for w in rows("regions") if w[0] == region), None)
    observations = [observation(r, cost) for r in rows("trade")]
    if not use or not water or (hs and not any(o["hs"] == hs for o in observations)):
        raise ValueError("Unknown activity, region or HS code")
    code = hs or use[3]
    return dict(
        snapshot="2026-12-26",
        authorization="NONE",
        buyer_confirmed=False,
        scope="Historical proxies only. No plant volume, quote or route approval.",
        activity=use,
        region=dict(name=region, treated=water[1], reused=water[2], source=WATER),
        directory=directory(q, offset),
        cost=cost,
        trade=[o for o in observations if o["hs"] == code],
        leaders=sorted(
            (o for o in observations if o["eligible"] and D(o["net"]) > 0),
            key=lambda x: D(x["net"]),
            reverse=True,
        ),
        replay=replay(observations),
    )
