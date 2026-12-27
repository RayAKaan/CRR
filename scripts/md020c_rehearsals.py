"""MD020-C - Nine demonstration rehearsals (3 demonstrations x 3 modes).

Each demonstration is run in cold-start, warm-start and reset-and-repeat modes
through the real application in Edge. Captures timings, financial results,
console errors and screenshots, and fetches the generated report.

Outputs: md020c_rehearsals.json and .deploy/rehearsal_<demo>_<mode>.png
"""

from __future__ import annotations

import json
import os
import time

from playwright.sync_api import sync_playwright

BASE = os.environ.get("CRR_BASE_URL", "http://127.0.0.1:8390")
KEY = os.environ.get("CRR_API_KEY", "crr_demo_synthetic_only")
OUT_DIR = "H:/CRR/.deploy"

DEMOS = {
    "date_processing": {
        "dataset": "H_multi_demand_ranking",
        "label": "Date-processing by-products (illustrative)",
    },
    "hdpe_offcuts": {
        "dataset": "A_hdpe_pellet",
        "label": "HDPE industrial offcuts (qualified workflow)",
    },
    "aluminium": {"dataset": "B_aluminum_contrast", "label": "Aluminium recovery (illustrative)"},
}
MODES = ("cold", "warm", "reset")
TARGET_TOTAL_S = 180
TARGET_FIRST_S = 60

results: list[dict] = []


def one(page, demo: str, cfg: dict, mode: str) -> dict:
    console_errors: list[str] = []
    page.on("console", lambda m: console_errors.append(m.text) if m.type == "error" else None)
    t0 = time.perf_counter()
    actions = 0
    # load scenario
    page.goto(f"{BASE}/workspace/datasets")
    actions += 1
    if mode in ("cold", "reset"):
        page.click(f"form[action='/workspace/datasets/{cfg['dataset']}/load'] button")
        page.wait_for_load_state("domcontentloaded")
        actions += 1
    load_s = time.perf_counter() - t0
    # run assessment - search a few state/demand pairs for a meaningful result
    page.goto(f"{BASE}/workspace/run")
    actions += 1
    states = [
        o
        for o in page.eval_on_selector_all(
            "select[name='resource_state_id'] option", "els => els.map(e => e.value)"
        )
    ][:6]
    demands = [
        o
        for o in page.eval_on_selector_all(
            "select[name='demand_id'] option", "els => els.map(e => e.value)"
        )
    ][:6]
    best = None
    chosen = None
    t_submit = time.perf_counter()
    for st in states:
        for dm in demands:
            page.goto(f"{BASE}/workspace/run")
            page.select_option("select[name='resource_state_id']", st)
            page.select_option("select[name='demand_id']", dm)
            page.click("form button[type='submit']")
            page.wait_for_load_state("domcontentloaded")
            actions += 4
            rid = page.url.rstrip("/").split("/")[-1]
            rep = page.request.get(f"{BASE}/workspace/runs/{rid}/export.json")
            if not rep.ok:
                continue
            doc = json.loads(rep.text())
            cands = (doc.get("data") or {}).get("candidates") or []
            feas = [c for c in cands if c.get("status") == "FEASIBLE"]
            if best is None or len(feas) > best[0]:
                best = (len(feas), st, dm, rid)
            if feas:
                chosen = (len(feas), st, dm, rid)
                break
        if chosen:
            break
    if chosen is None and best is not None:
        chosen = best
    first_result_s = time.perf_counter() - t_submit
    _, sel_state, sel_demand, run_id = chosen if chosen else (0, states[0], demands[0], "")
    actions += 1
    # report generation
    rep = page.request.get(f"{BASE}/workspace/runs/{run_id}/export.json")
    report_ok = rep.ok
    doc = json.loads(rep.text()) if report_ok else {}
    cands = (doc.get("data") or {}).get("candidates") or []
    feasible = [c for c in cands if c.get("status") == "FEASIBLE"]
    totals = []
    for c in feasible:
        eco = c.get("economics") or {}
        if eco.get("status") == "COMPARABLE" and eco.get("total"):
            t = eco["total"]
            totals.append(t["amount"] if isinstance(t, dict) else t)
    total_s = time.perf_counter() - t0
    shot = f"{OUT_DIR}/rehearsal_{demo}_{mode}.png"
    page.screenshot(path=shot, full_page=True)
    return {
        "demo": demo,
        "label": cfg["label"],
        "mode": mode,
        "run_id": run_id,
        "resource_state": sel_state,
        "demand": sel_demand,
        "scenario_load_s": round(load_s, 2),
        "assessment_s": round(first_result_s, 2),
        "time_to_first_result_s": round(first_result_s, 2),
        "total_s": round(total_s, 2),
        "user_actions": actions,
        "candidates": len(cands),
        "feasible": len(feasible),
        "economic_totals": totals[:3],
        "report_ok": report_ok,
        "console_errors": console_errors[:5],
        "screenshot": shot,
        "within_3min": total_s <= TARGET_TOTAL_S,
        "first_result_within_60s": first_result_s <= TARGET_FIRST_S,
    }


def main() -> int:
    os.makedirs(OUT_DIR, exist_ok=True)
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="msedge", headless=True)
        page = browser.new_page(viewport={"width": 1280, "height": 900})
        page.goto(f"{BASE}/workspace/login")
        page.fill("input[name='api_key']", KEY)
        page.click("button[type='submit']")
        page.wait_for_load_state("load")
        for demo, cfg in DEMOS.items():
            for mode in MODES:
                r = one(page, demo, cfg, mode)
                results.append(r)
                print(
                    f"  {demo:16s} {mode:6s} total={r['total_s']:6.2f}s "
                    f"first_result={r['time_to_first_result_s']:5.2f}s "
                    f"cand={r['candidates']} feas={r['feasible']} "
                    f"report={r['report_ok']} err={len(r['console_errors'])}"
                )
        browser.close()
    open("H:/CRR/md020c_rehearsals.json", "w").write(
        json.dumps(
            {
                "base_url": BASE,
                "targets": {
                    "primary_demo_max_s": TARGET_TOTAL_S,
                    "first_result_max_s": TARGET_FIRST_S,
                },
                "rehearsals": results,
                "completed": len(results),
                "within_3min": sum(1 for r in results if r["within_3min"]),
                "first_result_within_60s": sum(1 for r in results if r["first_result_within_60s"]),
                "unhandled_errors": sum(len(r["console_errors"]) for r in results),
                "note": "synthetic demonstrations; timings are lab measurements on this machine",
            },
            indent=2,
        )
    )
    print(
        f"\nREHEARSALS: {len(results)}/9 executed, "
        f"{sum(1 for r in results if r['within_3min'])}/9 within 3 minutes, "
        f"{sum(1 for r in results if r['first_result_within_60s'])}/9 first result within 60s"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
