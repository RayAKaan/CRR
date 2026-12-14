"""R03 - Exact sequential investigation reference experiment (MD019_FINAL_EXECUTION 8.6).

Scenario: fallback payoff 0; alternative +20000 on success, -20000 on failure;
prior success 1/2.

  P (perfect test, cost 2000): net 8000
  S (screening, cost 100): P(pos|succ)=19/20, P(pos|fail)=3/10
    after positive: adopt-now EV 10400 vs perfect-test net 13200 -> run P
    after negative: perfect-test gross 4000/3 < 2000 -> stop
  sequential policy net value = 5/8*13200 - 100 = 8150
  expected expenditure        = 100 + 5/8*2000    = 1350
  screening-only net value    = 5/8*10400 - 100   = 6400
  actual branch expenditure: positive 2100, negative 100

The exact values are computed here independently with Fraction and then compared
with crr.genesis_voi, and both branches are executed against persisted budget rows.
"""
from __future__ import annotations

import os, sys, tempfile
from datetime import UTC, datetime
from fractions import Fraction as F

sys.path.insert(0, "src")

from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from crr.models import Base, Organization, Actor
from crr.genesis_model import DiscoverySession, InvestigationBudget, BudgetReservation
from crr.genesis_service import (
    compile_objective, open_budget, reserve, settle_reservation, remaining, parse_amount,
)
import crr.genesis_voi as voi

NOW = datetime(2026, 12, 15, 10, 0, tzinfo=UTC)

# ---------------------------------------------------------------------------
# 1. Independent oracle in exact Fractions
# ---------------------------------------------------------------------------
SUCC, FAIL = F(20000), F(-20000)
prior = {"success": F(1, 2), "failure": F(1, 2)}
# perfect information
perfect_gross = prior["success"] * SUCC  # adopt only on success
perfect_net = perfect_gross - 2000
# screening
p_pos_g_s, p_pos_g_f = F(19, 20), F(3, 10)
p_pos = prior["success"] * p_pos_g_s + prior["failure"] * p_pos_g_f
p_neg = 1 - p_pos
post_pos_s = prior["success"] * p_pos_g_s / p_pos
post_neg_s = prior["success"] * (1 - p_pos_g_s) / p_neg
adopt_after_pos = post_pos_s * SUCC + (1 - post_pos_s) * FAIL
perfect_after_pos_net = post_pos_s * SUCC - 2000
perfect_after_neg_gross = post_neg_s * SUCC
assert post_pos_s == F(19, 25), post_pos_s
assert post_neg_s == F(1, 15), post_neg_s
assert adopt_after_pos == 10400, adopt_after_pos
assert perfect_after_pos_net == 13200, perfect_after_pos_net
assert perfect_after_neg_gross == F(4000, 3), perfect_after_neg_gross
assert perfect_after_neg_gross < 2000  # stop after negative
seq_value = p_pos * perfect_after_pos_net - 100
seq_expenditure = 100 + p_pos * 2000
screening_only = p_pos * adopt_after_pos - 100
assert perfect_net == 8000
assert seq_value == 8150, seq_value
assert seq_expenditure == 1350, seq_expenditure
assert screening_only == 6400, screening_only
print(f"ORACLE  P net={perfect_net}  S-only={screening_only}  seq={seq_value}  "
      f"expenditure={seq_expenditure}  post_pos={post_pos_s}  post_neg={post_neg_s}")

# ---------------------------------------------------------------------------
# 2. Cross-check with crr.genesis_voi (exact Fractions)
# ---------------------------------------------------------------------------
payoffs = voi.parse_payoffs({"adopt": {"success": "20000", "failure": "-20000"},
                             "fallback": {"success": "0", "failure": "0"}})
likelihood = {"positive": {"success": F(19, 20), "failure": F(3, 10)},
              "negative": {"success": F(1, 20), "failure": F(7, 10)}}
evsi_S, posts = voi.evsi(prior, payoffs, ["positive", "negative"], likelihood)
assert posts["positive"]["success"] == F(19, 25)
assert posts["negative"]["success"] == F(1, 15)
print(f"VOI     evsi_screening(gross)={evsi_S}  post_pos={posts['positive']['success']}  post_neg={posts['negative']['success']}")
# EVSI values the screening observation with the best IMMEDIATE decision after
# each observation (adopt-now on positive, fallback on negative): 5/8*10400 = 6500.
# The 8250 figure is the value of screening FOLLOWED BY the optimal perfect test
# (5/8*13200), i.e. the sequential plan before subtracting the screening cost.
assert evsi_S == p_pos * adopt_after_pos, evsi_S
assert evsi_S == 6500, evsi_S
assert p_pos * perfect_after_pos_net == 8250  # sequential gross

# ---------------------------------------------------------------------------
# 3. Persisted execution of both branches against real budget rows
# ---------------------------------------------------------------------------
def fresh_db():
    path = tempfile.mktemp(suffix=".sqlite", prefix="r03_ref_")
    url = f"sqlite:///{path}"
    cfg = Config("alembic.ini"); cfg.set_main_option("sqlalchemy.url", url)
    command.upgrade(cfg, "head")
    eng = create_engine(url); Base.metadata.create_all(eng)
    with Session(eng) as s:
        s.add(Organization(id="org_r03", name="R03", status="ACTIVE", created_at=NOW))
        s.add(Actor(id="act_r03", organization_id="org_r03", name="A",
                    role="ORG_ADMIN", active=True, created_at=NOW))
        s.commit()
    return path, eng

def run_branch(observation: str) -> dict:
    path, eng = fresh_db()
    try:
        with Session(eng) as s:
            budget = open_budget(s, org="org_r03", actor="act_r03", budget_id="bud_r03",
                                 currency="SAR", total_amount="10000", session_id=None, now=NOW)
            s.commit()
            # --- screening action: reserve then settle(consume) ---
            res_s = reserve(s, org="org_r03", actor="act_r03", budget_id=budget.id,
                            amount="100", currency="SAR", idempotency_key="screen",
                            action_id=None, operation="investigate",
                            request_digest="d-screen", now=NOW)
            s.commit()
            settle_reservation(s, org="org_r03", idempotency_key="screen", consume=True, now=NOW)
            s.commit()
            post = voi.bayes_update(prior, likelihood, observation)[0]
            state = {"posterior": {k: str(v) for k, v in post.items()},
                     "history": [{"action": "screening", "observation": observation,
                                  "cost": "100"}]}
            # --- decide next action from the posterior ---
            if observation == "positive":
                # perfect test is optimal here: net 13200 > adopt-now 10400
                res_p = reserve(s, org="org_r03", actor="act_r03", budget_id=budget.id,
                                amount="2000", currency="SAR", idempotency_key="perfect",
                                action_id=None, operation="investigate",
                                request_digest="d-perfect", now=NOW)
                s.commit()
                settle_reservation(s, org="org_r03", idempotency_key="perfect", consume=True, now=NOW)
                s.commit()
                final = voi.bayes_update(post, likelihood, "positive")[0]
                state["history"].append({"action": "perfect_test", "cost": "2000"})
                state["decision"] = "ADOPT (success established)"
                state["final_posterior"] = {k: str(v) for k, v in final.items()}
            else:
                state["decision"] = "STOP (retain fallback; perfect test not worth its cost)"
                state["decision_rule"] = f"perfect gross {perfect_after_neg_gross} < cost 2000"
            s.flush()
            bal = s.query(InvestigationBudget).filter_by(id=budget.id).first()
            result = {"branch": observation, "remaining": str(remaining(bal)),
                      "consumed": str(bal.consumed_amount), "reserved": str(bal.reserved_amount),
                      "decision": state["decision"],
                      "reservations": [r.idempotency_key for r in s.query(BudgetReservation).all()]}
            s.commit()
            return result
    finally:
        eng.dispose()
        os.remove(path)

pos = run_branch("positive")
neg = run_branch("negative")
print(f"POSITIVE branch: consumed={pos['consumed']} remaining={pos['remaining']} "
      f"reservations={pos['reservations']} -> {pos['decision']}")
print(f"NEGATIVE branch: consumed={neg['consumed']} remaining={neg['remaining']} "
      f"reservations={neg['reservations']} -> {neg['decision']}")

# persisted balances: 10000 - 2100 = 7900 ; 10000 - 100 = 9900
assert pos["consumed"] == "2100" and pos["remaining"] == "7900", pos
assert neg["consumed"] == "100" and neg["remaining"] == "9900", neg
assert pos["reservations"] == ["screen", "perfect"], pos
assert neg["reservations"] == ["screen"], neg
assert "ADOPT" in pos["decision"]
assert "STOP" in neg["decision"]
print("R03 EXACT REFERENCE EXPERIMENT: OK (all oracle and persisted assertions passed)")
