"""CRR Value Scan - one-lot economic comparison for a factory operator.

Compares three mutually exclusive routes for a single recurring lot and reports
the incremental net versus the current arrangement:

- current: keep today's collector/arrangement (net SAR per input tonne)
- direct:  accept a direct offer (net SAR per input tonne)
- sorted:  sort the lot first, then sell accepted tonnes

All arithmetic is exact ``Decimal``; rounding happens only at display
boundaries. A route that cannot be evaluated is excluded (never treated as
zero or free). ''Unknown is distinct from zero'': unknown freight excludes the
sorted route instead of assuming it free.

This is a deterministic calculator. No AI is on the decision path; Jev is not
consulted here. Results are synthetic-data decision support - not a confirmed
buyer, legal approval, guaranteed profit or an executable trade.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
from datetime import date
from decimal import ROUND_HALF_UP, Decimal
from typing import Any

from crr.domain.errors import DomainError
from crr.domain.quantity import exact_decimal

CALCULATION_VERSION = "value-scan-1.0"

# Route order is significant: ties are reported in this order.
ROUTE_ORDER = ("current", "direct", "sorted")


class ValueScanError(DomainError):
    """Invalid Value Scan input or an unrepresentable comparison."""


def _dec(value: Any, name: str) -> Decimal:
    try:
        return exact_decimal(value)
    except DomainError as exc:
        raise ValueScanError(f"{name}: {exc}") from exc


def _opt_dec(value: Any, name: str) -> Decimal | None:
    if value is None:
        return None
    if isinstance(value, str) and not value.strip():
        return None
    return _dec(value, name)


@dataclass(frozen=True, slots=True)
class ValueScanInput:
    """Declared inputs for one lot comparison. Unknown optional values are None."""

    monthly_tonnes: Decimal
    baseline_net_per_tonne: Decimal
    sorted_price_per_accepted_tonne: Decimal
    yield_percent: Decimal
    sorting_per_input_tonne: Decimal
    residue_per_rejected_tonne: Decimal
    direct_net_per_tonne: Decimal | None = None
    freight_per_lot: Decimal | None = None
    capacity_accepted_tonnes: Decimal | None = None
    grade_accepted: bool = True
    sorted_quote_valid: bool = True
    sorted_quote_valid_until: date | None = None
    currency: str = "SAR"
    lot_id: str = ""
    grade: str = ""
    form: str = ""
    contamination: str = ""
    location: str = ""

    def __post_init__(self) -> None:
        # Coerce to exact Decimal (rejects binary floats, NaN, infinity, text).
        object.__setattr__(self, "monthly_tonnes", _dec(self.monthly_tonnes, "monthly tonnes"))
        object.__setattr__(
            self, "baseline_net_per_tonne", _dec(self.baseline_net_per_tonne, "baseline net")
        )
        object.__setattr__(
            self,
            "sorted_price_per_accepted_tonne",
            _dec(self.sorted_price_per_accepted_tonne, "sorted price"),
        )
        object.__setattr__(self, "yield_percent", _dec(self.yield_percent, "yield percent"))
        object.__setattr__(
            self, "sorting_per_input_tonne", _dec(self.sorting_per_input_tonne, "sorting cost")
        )
        object.__setattr__(
            self,
            "residue_per_rejected_tonne",
            _dec(self.residue_per_rejected_tonne, "residue cost"),
        )
        if self.direct_net_per_tonne is not None:
            object.__setattr__(
                self, "direct_net_per_tonne", _dec(self.direct_net_per_tonne, "direct net")
            )
        if self.freight_per_lot is not None:
            object.__setattr__(self, "freight_per_lot", _dec(self.freight_per_lot, "freight"))
        if self.capacity_accepted_tonnes is not None:
            object.__setattr__(
                self,
                "capacity_accepted_tonnes",
                _dec(self.capacity_accepted_tonnes, "capacity"),
            )
        if isinstance(self.sorted_quote_valid_until, str):
            raw = self.sorted_quote_valid_until.strip()
            object.__setattr__(
                self, "sorted_quote_valid_until", date.fromisoformat(raw) if raw else None
            )
        if self.monthly_tonnes <= 0:
            raise ValueScanError("monthly tonnes must be positive.")
        if not (Decimal(0) <= self.yield_percent <= Decimal(100)):
            raise ValueScanError("yield percent must be within [0, 100].")
        if self.sorting_per_input_tonne < 0:
            raise ValueScanError("sorting cost per input tonne must be non-negative.")
        if self.residue_per_rejected_tonne < 0:
            raise ValueScanError("residue cost per rejected tonne must be non-negative.")
        if self.freight_per_lot is not None and self.freight_per_lot < 0:
            raise ValueScanError("freight per lot must be non-negative when known.")
        if self.capacity_accepted_tonnes is not None and self.capacity_accepted_tonnes < 0:
            raise ValueScanError("capacity in accepted tonnes must be non-negative when known.")
        if not self.currency or len(self.currency) != 3:
            raise ValueScanError("currency must be a 3-letter code.")

    @property
    def yield_fraction(self) -> Decimal:
        return self.yield_percent / Decimal(100)

    def canonical(self) -> dict[str, Any]:
        return {
            "monthly_tonnes": str(self.monthly_tonnes),
            "baseline_net_per_tonne": str(self.baseline_net_per_tonne),
            "direct_net_per_tonne": (
                None if self.direct_net_per_tonne is None else str(self.direct_net_per_tonne)
            ),
            "sorted_price_per_accepted_tonne": str(self.sorted_price_per_accepted_tonne),
            "yield_percent": str(self.yield_percent),
            "sorting_per_input_tonne": str(self.sorting_per_input_tonne),
            "freight_per_lot": None if self.freight_per_lot is None else str(self.freight_per_lot),
            "residue_per_rejected_tonne": str(self.residue_per_rejected_tonne),
            "capacity_accepted_tonnes": (
                None
                if self.capacity_accepted_tonnes is None
                else str(self.capacity_accepted_tonnes)
            ),
            "grade_accepted": self.grade_accepted,
            "sorted_quote_valid": self.sorted_quote_valid,
            "sorted_quote_valid_until": (
                None
                if self.sorted_quote_valid_until is None
                else self.sorted_quote_valid_until.isoformat()
            ),
            "currency": self.currency,
            "lot_id": self.lot_id,
            "grade": self.grade,
            "form": self.form,
            "contamination": self.contamination,
            "location": self.location,
        }

    def scenario_digest(self) -> str:
        raw = json.dumps(self.canonical(), sort_keys=True, separators=(",", ":"))
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()

    def scenario_id(self) -> str:
        return "VSCAN-" + self.scenario_digest()[:12].upper()


@dataclass(frozen=True, slots=True)
class RouteOption:
    route: str  # current | direct | sorted
    status: str  # COMPUTED | EXCLUDED
    net: Decimal | None
    reason: str = ""
    details: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True, slots=True)
class ValueScanResult:
    scenario_id: str
    calculation_version: str
    currency: str
    winners: tuple[str, ...]
    best_net: Decimal
    baseline_net: Decimal
    uplift: Decimal
    recommended: str
    recommendation_text: str
    runner_up_gap: Decimal | None
    key_uncertainty: str
    next_action: str
    switch_points: dict[str, Any]
    options: tuple[RouteOption, ...]
    excluded: tuple[str, ...]
    currency_unit: str = "SAR/month"

    def to_dict(self) -> dict[str, Any]:
        def s(value: Decimal | None) -> str | None:
            return None if value is None else str(value)

        return {
            "scenario_id": self.scenario_id,
            "calculation_version": self.calculation_version,
            "currency": self.currency,
            "winners": list(self.winners),
            "winner": "/".join(self.winners),
            "best_net": s(self.best_net),
            "baseline_net": s(self.baseline_net),
            "uplift": s(self.uplift),
            "uplift_sar": s(self.uplift),
            "recommended": self.recommended,
            "recommendation_text": self.recommendation_text,
            "runner_up_gap": s(self.runner_up_gap),
            "key_uncertainty": self.key_uncertainty,
            "next_action": self.next_action,
            "switch_points": _jsonable(self.switch_points),
            "options": [
                {
                    "route": o.route,
                    "status": o.status,
                    "net": s(o.net),
                    "reason": o.reason,
                    "details": _jsonable(o.details),
                }
                for o in self.options
            ],
            "excluded": list(self.excluded),
        }


def _jsonable(obj: Any) -> Any:
    if isinstance(obj, Decimal):
        return str(obj)
    if isinstance(obj, dict):
        return {k: _jsonable(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_jsonable(v) for v in obj]
    return obj


def _display(value: Decimal) -> str:
    return str(value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


def evaluate(inputs: ValueScanInput, *, today: date | None = None) -> ValueScanResult:
    """Evaluate the three routes exactly and rank them."""
    t = inputs.monthly_tonnes
    y = inputs.yield_fraction
    accepted = t * y
    rejected = t - accepted

    current_net = t * inputs.baseline_net_per_tonne
    options: list[RouteOption] = [
        RouteOption("current", "COMPUTED", current_net, "kept as baseline")
    ]

    if inputs.direct_net_per_tonne is None:
        options.append(RouteOption("direct", "EXCLUDED", None, "no direct offer provided"))
    else:
        options.append(
            RouteOption(
                "direct",
                "COMPUTED",
                t * inputs.direct_net_per_tonne,
                "direct net per input tonne applied to the full lot",
            )
        )

    # Sorted route: fail closed on every unknown or invalid condition.
    exclusion = ""
    if not inputs.grade_accepted:
        exclusion = "sorted grade not accepted by the buyer"
    elif not inputs.sorted_quote_valid:
        exclusion = "sorted quote is expired or not valid"
    elif inputs.sorted_quote_valid_until is not None and today is not None:
        if inputs.sorted_quote_valid_until < today:
            exclusion = "sorted quote expired on " + inputs.sorted_quote_valid_until.isoformat()
    elif inputs.freight_per_lot is None:
        exclusion = "freight is unknown (never treated as free)"
    elif inputs.yield_percent <= 0:
        exclusion = "accepted yield is zero"
    elif inputs.capacity_accepted_tonnes is None:
        exclusion = "buyer capacity is unknown"
    elif accepted > inputs.capacity_accepted_tonnes:
        exclusion = (
            f"accepted tonnes {accepted} exceed buyer capacity {inputs.capacity_accepted_tonnes}"
        )

    if exclusion:
        options.append(RouteOption("sorted", "EXCLUDED", None, exclusion))
    else:
        gross = accepted * inputs.sorted_price_per_accepted_tonne
        sorting = t * inputs.sorting_per_input_tonne
        freight = inputs.freight_per_lot
        residue = rejected * inputs.residue_per_rejected_tonne
        net = gross - sorting - freight - residue
        options.append(
            RouteOption(
                "sorted",
                "COMPUTED",
                net,
                "sorted net after sorting, freight and residue",
                details={
                    "accepted_tonnes": str(accepted),
                    "rejected_tonnes": str(rejected),
                    "gross_revenue": str(gross),
                    "less_sorting": str(sorting),
                    "less_freight": str(freight),
                    "less_residue": str(residue),
                },
            )
        )

    computed = [o for o in options if o.status == "COMPUTED" and o.net is not None]
    best = max(o.net for o in computed)
    winners = tuple(o.route for o in computed if o.net == best)
    by_route = {o.route: o for o in options}

    # Runner-up gap: difference to the best value that is strictly worse.
    strictly_worse = sorted({o.net for o in computed if o.net < best}, reverse=True)
    runner_up_gap = (best - strictly_worse[0]) if strictly_worse else None

    # Recommendation: keep current when it is best or tied; otherwise name the
    # winning alternative(s) without arbitrary certainty.
    if "current" in winners:
        recommended = "current"
        best_alt = max([o.net for o in computed if o.route != "current"] or [best])
        if len(winners) == 1:
            recommendation_text = (
                f"Keep the current arrangement: it leads by {_display(best - best_alt)} "
                "per month over the best alternative."
                if any(o.route != "current" for o in computed)
                else "Keep the current arrangement: no alternative is available to compare."
            )
        else:
            tied = "/".join(winners)
            recommendation_text = (
                f"Keep the current arrangement: it ties {tied} at {_display(best)} per month. "
                "The tie is surfaced, not broken arbitrarily."
            )
    else:
        recommended = winners[0]
        others = [w for w in winners if w != recommended]
        if others:
            recommendation_text = (
                f"{recommended.capitalize()} sale ties {('/'.join(others))} at "
                f"{_display(best)} per month - {_display(best - current_net)} better than current."
            )
        else:
            recommendation_text = (
                f"{recommended.capitalize()} sale leads at {_display(best)} per month "
                f"- {_display(best - current_net)} better than current."
            )

    # Key uncertainty: unknown/excluded inputs dominate; else freight sensitivity.
    if "sorted" in [o.route for o in options if o.status == "EXCLUDED"]:
        sorted_opt = by_route["sorted"]
        key_uncertainty = f"sorted route excluded: {sorted_opt.reason}"
    elif inputs.freight_per_lot is not None:
        key_uncertainty = "freight per lot and accepted yield drive the sorted result"
    else:
        key_uncertainty = "freight per lot is unknown"

    # Switch point: freight at which sorted ties the best non-sorted option.
    switch_points: dict[str, Any] = {}
    non_sorted_best = max(
        [o.net for o in computed if o.route in ("current", "direct")] or [current_net]
    )
    if "sorted" in by_route and by_route["sorted"].status == "COMPUTED":
        d = by_route["sorted"].details
        # sorted_net = gross - sorting - freight - residue  => solve for freight
        gross_minus_others = (
            Decimal(d["gross_revenue"]) - Decimal(d["less_sorting"]) - Decimal(d["less_residue"])
        )
        freight_threshold = gross_minus_others - non_sorted_best
        switch_points["freight_per_lot"] = {
            "ties_best_alternative_at": str(freight_threshold),
            "interpretation": (
                "sorted ties the best of current/direct at this freight; a negative "
                "threshold means sorting cannot win even at zero freight"
            ),
        }
    elif y > 0:
        # solve yield at which sorted ties best alternative, holding freight fixed
        h = inputs.freight_per_lot
        if h is not None:
            # net(y) = t*y*p - t*s - h - t*(1-y)*r = y*(t*p + t*r) - t*(s+r) - h
            slope = (
                t * inputs.sorted_price_per_accepted_tonne + t * inputs.residue_per_rejected_tonne
            )
            intercept = (
                -t * (inputs.sorting_per_input_tonne + inputs.residue_per_rejected_tonne) - h
            )
            if slope > 0:
                y_threshold = (non_sorted_best - intercept) / slope
                switch_points["yield_fraction"] = {
                    "ties_best_alternative_at": str(y_threshold),
                    "as_percent": str(y_threshold * Decimal(100)),
                }

    # Next action.
    if not inputs.grade_accepted:
        next_action = "Obtain buyer confirmation that the sorted grade is acceptable."
    elif not inputs.sorted_quote_valid:
        next_action = "Refresh the expired sorted quote before relying on it."
    elif inputs.freight_per_lot is None:
        next_action = "Get a freight quote for the sorted lot (currently unknown)."
    elif inputs.capacity_accepted_tonnes is None:
        next_action = "Confirm the buyer's capacity in accepted tonnes."
    elif "current" in winners:
        next_action = "No change needed; re-check if a quote or price moves."
    else:
        next_action = "Verify the winning offer's terms and expiry before switching."

    return ValueScanResult(
        scenario_id=inputs.scenario_id(),
        calculation_version=CALCULATION_VERSION,
        currency=inputs.currency,
        winners=winners,
        best_net=best,
        baseline_net=current_net,
        uplift=best - current_net,
        recommended=recommended,
        recommendation_text=recommendation_text,
        runner_up_gap=runner_up_gap,
        key_uncertainty=key_uncertainty,
        next_action=next_action,
        switch_points=switch_points,
        options=tuple(options),
        excluded=tuple(o.route for o in options if o.status == "EXCLUDED"),
    )


def sample_inputs() -> ValueScanInput:
    """The launch sample: one monthly Riyadh HDPE offcut lot with two offers."""
    return ValueScanInput(
        monthly_tonnes=Decimal("20"),
        baseline_net_per_tonne=Decimal("700"),
        direct_net_per_tonne=Decimal("760"),
        sorted_price_per_accepted_tonne=Decimal("1100"),
        yield_percent=Decimal("90"),
        sorting_per_input_tonne=Decimal("100"),
        freight_per_lot=Decimal("1800"),
        residue_per_rejected_tonne=Decimal("0"),
        capacity_accepted_tonnes=Decimal("20"),
        grade_accepted=True,
        sorted_quote_valid=True,
        grade="HDPE offcut",
        form="baled",
        contamination="clean",
        location="Riyadh",
        lot_id="sample-hdpe-riyadh",
    )
