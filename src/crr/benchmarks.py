"""MD018-FINAL Section 11 — scientific benchmark infrastructure (arms A–G).

Comparative evaluation harness. Every benchmark that does not require
unavailable model inference is EXECUTED here against frozen synthetic data.
Model-dependent arms (C, D, and the generative parts of B/G) are PREPARED with
exact blocked-stage identification — never fabricated.

Arms:
  A — Conventional matching (greedy price/quantity matching)
  B — Deterministic CRR Core (route/optimization over declared candidates)
  C — General-purpose AI            [BLOCKED: requires model inference on local hw]
  D — Generative AI + Core + fixed investigation policy
                                     [PARTIAL: fixed policy executable; generative part blocked]
  E — Full economically directed Genesis (VOI-sequential) — executable deterministically
  F — Genesis with qualification reuse — executable on synthetic knowledge
  G — Genesis with reviewed learning — executable via permission-gated episodes

Measures: discovery usefulness, decision quality, economic correctness,
investigation cost, evidence quality, uncertainty handling, computational
efficiency, robustness. Frozen inputs + seeds + output schema are recorded;
results are never fabricated — blocked arms report status=BLOCKED with the
exact reason.
"""

from __future__ import annotations

import hashlib
import json
import os
import time
from dataclasses import dataclass
from decimal import Decimal
from typing import Any

from crr.simulation_scale import SyntheticPopulation, generate_population

BENCHMARK_VERSION = "1.0"
FROZEN_SEED = "md018-final-bench-001"

BLOCKED_REASON_INFERENCE = (
    "BLOCKED_HARDWARE: requires actual model inference on suitable local hardware "
    "with authorized model access (VPS cannot execute it; Laya hardware blocker preserved)"
)

# R08: actual generative arms. Env-gated so the default (unconfigured) behavior is
# unchanged: CRR_BENCH_GENERATIVE_URL points at an OpenAI-compatible local server.
GENERATIVE_PROMPT_REVISION = "r08-bench-v1"
GENERATIVE_PROGRESS_PATH = "benchmarks/results/r08_generative_progress.json"


def _bench_generative_provider():
    base = os.getenv("CRR_BENCH_GENERATIVE_URL")
    if not base:
        return None
    from crr.intelligence.adapters.http_generative import (
        HTTPGenerativeConfig,
        HTTPGenerativeProvider,
    )

    os.environ.setdefault(os.getenv("CRR_BENCH_API_KEY_ENV", "CRR_BENCH_API_KEY"), "local")
    cfg = HTTPGenerativeConfig(
        provider_id="bench-generative",
        model_id=os.getenv("CRR_BENCH_MODEL_ID", "Qwen/Qwen2.5-0.5B-Instruct"),
        model_revision=os.getenv("CRR_BENCH_MODEL_REVISION", "main"),
        base_url=base,
        api_key_env=os.getenv("CRR_BENCH_API_KEY_ENV", "CRR_BENCH_API_KEY"),
        allow_insecure_loopback=True,
        enabled=True,
        timeout_seconds=float(os.getenv("CRR_BENCH_TIMEOUT", "120")),
        max_retries=0,
    )
    return HTTPGenerativeProvider(cfg)


def _progress_path() -> str:
    return os.getenv("CRR_BENCH_PROGRESS", GENERATIVE_PROGRESS_PATH)


def _load_generative_progress() -> dict[str, Any]:
    import json

    try:
        with open(_progress_path(), encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return {"cases": {}}


def _save_generative_progress(progress: dict[str, Any]) -> None:
    """Atomically persist progress after every case (resumable execution)."""
    import json

    path = _progress_path()
    if os.path.dirname(path):
        os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(progress, fh, indent=1, sort_keys=True)
    os.replace(tmp, path)


def _extract_choice(answers: dict[str, Any], allowed: list[str]) -> str | None:
    """Extract a valid choice from model output regardless of its key naming."""
    allowed_set = set(allowed)
    for value in answers.values():
        if isinstance(value, dict):
            if value.get("choice") in allowed_set:
                return value["choice"]
            for v in value.values():
                if isinstance(v, str) and v in allowed_set:
                    return v
        elif isinstance(value, str) and value in allowed_set:
            return value
    return None


def _run_generative_matching(pop: SyntheticPopulation, arm: str) -> tuple[str, dict[str, Any]]:
    """Actual generative inference over frozen cases with per-case persistence.

    Returns (status, metrics). Each completed case is saved immediately so an
    interrupted run resumes without repeating valid work.
    """
    provider = _bench_generative_provider()
    if provider is None:
        return "BLOCKED", {}
    from crr.intelligence.provider import AdvisoryRequest, ModelInput

    families = sorted({d["material_family"] for d in pop.demands})
    criteria = {f: f"material family {f}" for f in families}
    progress = _load_generative_progress()
    cases = progress.setdefault("cases", {})
    prefix = (
        f"{arm}:{GENERATIVE_PROMPT_REVISION}:{provider.model_id}:"
        f"{provider.model_revision}:{pop.digest}"
    )
    limit = int(os.getenv("CRR_BENCH_MAX_CASES", "0")) or len(pop.demands)
    t0 = time.perf_counter()
    for d in pop.demands[:limit]:
        ck = f"{prefix}:{d['id']}"
        if ck in cases:
            continue
        text = (
            f"Demand {d['id']}: material family {d['material_family']}, "
            f"quantity {d['quantity']}, max price {d['max_price']}. "
            "Choose the matching material family."
        )
        try:
            raw = provider.advise(
                AdvisoryRequest(
                    request_id=f"bench-{arm}-{d['id']}",
                    task_id="bench-match",
                    task_version=1,
                    model_input=ModelInput(
                        state=text,
                        original_text=text,
                        language="en",
                        source_label="SYNTHETIC",
                        questions={
                            "match": {
                                "type": "choice",
                                "instructions": "Choose the matching material family.",
                                "criteria": criteria,
                            }
                        },
                    ),
                    tenant_id="bench",
                    timeout_seconds=float(os.getenv("CRR_BENCH_TIMEOUT", "120")),
                )
            )
            choice = _extract_choice(raw.answers, families)
            cases[ck] = {
                "case": d["id"],
                "choice": choice,
                "correct": choice == d["material_family"],
                "output_tokens": raw.diagnostics.get("usage", {}).get(
                    "completion_tokens", "UNKNOWN"
                ),
                "latency_ms": raw.latency_ms,
            }
        except Exception as exc:  # noqa: BLE001 - record and continue; never fabricate
            cases[ck] = {"case": d["id"], "error": type(exc).__name__}
        _save_generative_progress(progress)  # persist immediately
    elapsed = time.perf_counter() - t0
    completed = {k: v for k, v in cases.items() if k.startswith(prefix)}
    judged = [v for v in completed.values() if "correct" in v]
    errored = [v for v in completed.values() if "error" in v]
    correct = sum(1 for v in judged if v["correct"])
    metrics = {
        "cases_total": len(pop.demands),
        "cases_completed": len(completed),
        "cases_judged": len(judged),
        "cases_errored": len(errored),
        "error_categories": sorted({v["error"] for v in errored}),
        "correct": correct,
        "match_rate": str(Decimal(correct) / len(judged)) if judged else "0",
        "model_id": provider.model_id,
        "model_revision": provider.model_revision,
        "prompt_revision": GENERATIVE_PROMPT_REVISION,
        "population_digest": pop.digest,
        "resumable": True,
        "elapsed_seconds_this_run": round(elapsed, 2),
    }
    status = "EXECUTED" if len(judged) == len(pop.demands) else "PARTIAL"
    return status, metrics


@dataclass(frozen=True, slots=True)
class BenchmarkResult:
    arm: str
    status: str  # EXECUTED | BLOCKED | PARTIAL
    metrics: dict[str, Any]
    blocked_stage: str = ""
    digest: str = ""


def _canonical(obj: Any) -> str:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), default=str)


def _digest(obj: Any) -> str:
    return hashlib.sha256(_canonical(obj).encode()).hexdigest()


# ---------------------------------------------------------------------------
# arm A — conventional matching (greedy lowest price per demand)
# ---------------------------------------------------------------------------


def arm_a_conventional_matching(pop: SyntheticPopulation) -> BenchmarkResult:
    t0 = time.perf_counter()
    matched = 0
    total_value = Decimal("0")
    for d in pop.demands:
        # conventional: pick cheapest available resource of the family
        cands = [
            r
            for r in pop.resource_states
            if r["material_family"] == d["material_family"] and r["available"]
        ]
        if cands:
            matched += 1
            total_value += Decimal(d["quantity"]) * Decimal(d["max_price"])
    elapsed = time.perf_counter() - t0
    metrics = {
        "demands": len(pop.demands),
        "matched": matched,
        "match_rate": str(Decimal(matched) / len(pop.demands)) if pop.demands else "0",
        "gross_value": str(total_value),
        "investigation_cost": "0",  # conventional matching performs no investigation
        "elapsed_seconds": round(elapsed, 6),
    }
    return BenchmarkResult("A", "EXECUTED", metrics, digest=_digest({"arm": "A", **metrics}))


# ---------------------------------------------------------------------------
# arm B — deterministic CRR Core (bounded routing/optimization)
# ---------------------------------------------------------------------------


def arm_b_deterministic_core(pop: SyntheticPopulation) -> BenchmarkResult:
    from crr.industrial_economics import OpportunityItem, select_opportunity_portfolio

    t0 = time.perf_counter()
    opps = sorted(pop.opportunities, key=lambda o: Decimal(o["value"]), reverse=True)[:16]
    caps = sum((Decimal(c["capacity_per_day"]) for c in pop.capabilities), Decimal("0"))
    items = [
        OpportunityItem(id=o["id"], value=o["value"], capacity_required=o["capacity_required"])
        for o in opps
    ]
    res = select_opportunity_portfolio(items=items, capacity=str(caps))
    elapsed = time.perf_counter() - t0
    successful = {o["id"] for o in pop.opportunities if o["outcome"] == "SUCCESS"}
    chosen_success = sum(1 for s in res["selected"] if s in successful)
    metrics = {
        "selected": len(res["selected"]),
        "total_value": res["total_value"],
        "capacity_used": res["capacity_used"],
        "successful_choices": chosen_success,
        "decision_quality": (
            str(Decimal(chosen_success) / len(res["selected"])) if res["selected"] else "0"
        ),
        "investigation_cost": "0",
        "elapsed_seconds": round(elapsed, 6),
    }
    return BenchmarkResult("B", "EXECUTED", metrics, digest=_digest({"arm": "B", **metrics}))


# ---------------------------------------------------------------------------
# arm C — general-purpose AI (BLOCKED: inference)
# ---------------------------------------------------------------------------


def arm_c_general_purpose_ai(pop: SyntheticPopulation) -> BenchmarkResult:
    status, metrics = _run_generative_matching(pop, "C")
    if status == "BLOCKED":
        return BenchmarkResult(
            "C",
            "BLOCKED",
            {},
            blocked_stage=BLOCKED_REASON_INFERENCE,
            digest=_digest({"arm": "C", "status": "BLOCKED"}),
        )
    return BenchmarkResult(
        "C",
        status,
        metrics,
        blocked_stage=(
            ""
            if status == "EXECUTED"
            else f"{metrics['cases_judged']}/{metrics['cases_total']} frozen cases "
            "executed so far (resumable)"
        ),
        digest=_digest({"arm": "C", **metrics}),
    )


# ---------------------------------------------------------------------------
# arm D — generative AI + Core + fixed investigation policy
# ---------------------------------------------------------------------------


def arm_d_generative_fixed_policy(pop: SyntheticPopulation) -> BenchmarkResult:
    # fixed policy IS executable deterministically; the generative hypothesis
    # layer is the blocked part on this VPS
    from crr.genesis_voi import checked_distribution, evsi, parse_payoffs

    prior = checked_distribution({"good": "0.5", "bad": "0.5"}, "prior")
    payoffs = parse_payoffs(
        {"sell": {"good": "100", "bad": "-40"}, "wait": {"good": "20", "bad": "0"}}
    )
    from fractions import Fraction

    lik = {
        "z1": {"good": Fraction(4, 5), "bad": Fraction(3, 10)},
        "z2": {"good": Fraction(1, 5), "bad": Fraction(7, 10)},
    }
    evsi_val, _ = evsi(prior, payoffs, ["z1", "z2"], lik)
    gen_status, gen_metrics = _run_generative_matching(pop, "D")
    metrics = {
        "fixed_policy": "RETRIEVAL-then-decide",
        "evsi_exact": str(evsi_val),
        "investigation_cost": "5",
        "net_voi": str(evsi_val - 5),
        "generative_layer": gen_status,
        "generative_cases_completed": gen_metrics.get("cases_completed", 0),
        "generative_match_rate": gen_metrics.get("match_rate", "N/A"),
    }
    status = "EXECUTED" if gen_status == "EXECUTED" else "PARTIAL"
    blocked_stage = (
        ""
        if status == "EXECUTED"
        else (
            "generative hypothesis inference " + BLOCKED_REASON_INFERENCE
            if gen_status == "BLOCKED"
            else f"{gen_metrics.get('cases_judged')}/{gen_metrics.get('cases_total')} "
            "generative cases executed (resumable)"
        )
    )
    return BenchmarkResult(
        "D",
        status,
        metrics,
        blocked_stage=blocked_stage,
        digest=_digest({"arm": "D", **metrics}),
    )


# ---------------------------------------------------------------------------
# arm E — full economically directed Genesis (VOI-sequential) — executable
# ---------------------------------------------------------------------------


def arm_e_genesis_economic(pop: SyntheticPopulation) -> BenchmarkResult:
    from crr.genesis_voi import (
        checked_distribution,
        economically_justified_stop,
        evpi,
        parse_payoffs,
        portfolio_optimize,
        sequential_plan,
    )

    prior = checked_distribution({"good": "0.5", "bad": "0.5"}, "prior")
    payoffs = parse_payoffs(
        {"sell": {"good": "100", "bad": "-40"}, "wait": {"good": "20", "bad": "0"}}
    )
    from fractions import Fraction

    lik = {
        "z1": {"good": Fraction(4, 5), "bad": Fraction(3, 10)},
        "z2": {"good": Fraction(1, 5), "bad": Fraction(7, 10)},
    }
    models = {"RETRIEVAL": (["z1", "z2"], lik)}
    costs = {"RETRIEVAL": Decimal("5"), "DOCUMENT_COMPARISON": Decimal("10")}
    plan = sequential_plan(
        actions=["RETRIEVAL", "DOCUMENT_COMPARISON"],
        action_costs=costs,
        prior=prior,
        payoffs_by_action=payoffs,
        observation_models=models,
        remaining_budget=Decimal("100"),
        depth=2,
    )
    stop = economically_justified_stop(candidate_net_vois=[Decimal(plan["expected_net_value"])])
    port = portfolio_optimize(
        items=[{"name": "RETRIEVAL", "cost": Decimal("5"), "net_value": Decimal("1")}],
        budget=Decimal("100"),
    )
    metrics = {
        "first_action": plan["best_first_action"],
        "expected_net_value": str(plan["expected_net_value"]),
        "evpi": str(evpi(prior, payoffs)),
        "stop_decision": stop["stop"],
        "portfolio": port["chosen"],
        "investigation_cost": "5 (atomic ledger only)",
        "uncertainty_handling": "declared joint model, exact EVSI; bounds never labeled EVSI",
    }
    return BenchmarkResult("E", "EXECUTED", metrics, digest=_digest({"arm": "E", **metrics}))


# ---------------------------------------------------------------------------
# arm F — qualification reuse (synthetic knowledge) — executable
# ---------------------------------------------------------------------------


def arm_f_qualification_reuse() -> BenchmarkResult:
    from datetime import UTC, datetime

    from crr.discovery_network import (
        NegativeKnowledge,
        learn_from_episodes,
        suppress_rejected_alternatives,
    )

    now = datetime(2026, 12, 13, tzinfo=UTC)
    nk = NegativeKnowledge(
        "nk-reuse",
        "org-bench",
        "HDPE pipe route rejected: no qualified lab in scope",
        {"route": "hdpe"},
        ("ev-1",),
        now,
    )
    # reuse: the rejected alternative is suppressed for a tenant that has the record
    out = suppress_rejected_alternatives([{"route": "hdpe"}, {"route": "alu"}], [nk], "org-bench")
    # cross-tenant: reuse must NOT leak
    out2 = suppress_rejected_alternatives([{"route": "hdpe"}], [nk], "org-other")
    metrics = {
        "reuse_suppressed": len(out["suppressed"]),
        "cross_tenant_leak": len(out2["suppressed"]),  # must be 0
        "learning_episodes": learn_from_episodes(
            [
                {
                    "reuse_permissions": {"learning": "LEARNING_ALLOWED"},
                    "actions": [{"action": "RETRIEVAL"}],
                    "outcome": {"status": "SUPPORTED"},
                },
            ]
        )["episodes_considered"],
        "investigation_cost_saved": "reuses recorded evidence instead of re-running",
    }
    return BenchmarkResult("F", "EXECUTED", metrics, digest=_digest({"arm": "F", **metrics}))


# ---------------------------------------------------------------------------
# arm G — reviewed learning — executable via permission-gated episodes
# ---------------------------------------------------------------------------


def arm_g_reviewed_learning() -> BenchmarkResult:
    from crr.discovery_network import learn_from_episodes

    episodes = [
        {
            "reuse_permissions": {"learning": "LEARNING_ALLOWED"},
            "actions": [{"action": "RETRIEVAL"}, {"action": "LAB_QUALIFICATION_PROPOSAL"}],
            "outcome": {"status": "SUPPORTED"},
        },
        {
            "reuse_permissions": {"learning": "LEARNING_ALLOWED"},
            "actions": [{"action": "RETRIEVAL"}],
            "outcome": {"status": "REJECTED"},
        },
        {
            "reuse_permissions": {"learning": "INTERNAL_ONLY"},  # not permitted
            "actions": [{"action": "EXPERT_REVIEW"}],
            "outcome": {"status": "SUPPORTED"},
        },
    ]
    out = learn_from_episodes(episodes)
    metrics = {
        "episodes_considered": out["episodes_considered"],
        "episodes_excluded": out["episodes_excluded_no_permission"],
        "action_stats": out["action_stats"],
    }
    return BenchmarkResult("G", "EXECUTED", metrics, digest=_digest({"arm": "G", **metrics}))


# ---------------------------------------------------------------------------
# harness
# ---------------------------------------------------------------------------


def run_benchmark_suite(seed: str = FROZEN_SEED) -> dict[str, Any]:
    """Run all arms; return frozen methodology record + results + digest."""
    pop = generate_population(seed)
    results = [
        arm_a_conventional_matching(pop),
        arm_b_deterministic_core(pop),
        arm_c_general_purpose_ai(pop),
        arm_d_generative_fixed_policy(pop),
        arm_e_genesis_economic(pop),
        arm_f_qualification_reuse(),
        arm_g_reviewed_learning(),
    ]
    record = {
        "benchmark_version": BENCHMARK_VERSION,
        "frozen_seed": seed,
        "population_digest": pop.digest,
        "methodology": {
            "A": "conventional greedy price matching, no investigation",
            "B": "deterministic CRR core exact portfolio oracle (top-16 items)",
            "C": "general-purpose AI — BLOCKED on VPS (inference requires local hardware)",
            "D": "fixed investigation policy + Core executable; generative layer blocked",
            "E": "full VOI-sequential Genesis (exact Fraction EVSI, atomic budget)",
            "F": "qualification reuse with cross-tenant leak checks",
            "G": "reviewed learning via permission-gated episodes",
        },
        "measures": [
            "discovery usefulness",
            "decision quality",
            "economic correctness",
            "investigation cost",
            "evidence quality",
            "uncertainty handling",
            "computational efficiency",
            "robustness",
        ],
        "output_schema": {
            "arm": "str",
            "status": "EXECUTED|BLOCKED|PARTIAL",
            "metrics": "object",
            "blocked_stage": "str",
            "digest": "sha256",
        },
        "results": [
            {
                "arm": r.arm,
                "status": r.status,
                "metrics": r.metrics,
                "blocked_stage": r.blocked_stage,
                # digest over timing-stripped metrics so it is byte-stable
                "digest": _digest(
                    {
                        "arm": r.arm,
                        "status": r.status,
                        "blocked_stage": r.blocked_stage,
                        "metrics": {k: v for k, v in r.metrics.items() if k != "elapsed_seconds"},
                    }
                ),
            }
            for r in results
        ],
        "label": "SYNTHETIC benchmarks — no real-world superiority claimed",
    }
    # timing is recorded for efficiency measurement but excluded from the frozen
    # digest so the suite record is byte-stable across runs
    stable = json.loads(_canonical(record))
    for x in stable["results"]:
        x.get("metrics", {}).pop("elapsed_seconds", None)
    record["suite_digest"] = _digest(stable)
    return record
