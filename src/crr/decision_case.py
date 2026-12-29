"""Read-only single-load view. Authority stays with the scoped planner and network services."""

from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal

from crr.network_planning import Network
from crr.opportunity_planner import Plan, Route, Supply

CONCRETE = "demo-material-construction"
ROAD = "demo-application-mining"
REFERENCE = "road-base-v1"


def percentage(numerator, denominator) -> int:
    """Round once after comparing amounts on the same basis."""
    if Decimal(denominator) <= 0:
        raise ValueError("A percentage needs a positive baseline.")
    return int(
        (100 * Decimal(numerator) / Decimal(denominator)).quantize(
            Decimal("1"), rounding=ROUND_HALF_UP
        )
    )


@dataclass(frozen=True)
class DecisionCase:
    """A versioned input snapshot, never a client claim of eligibility or permission."""

    demo: bool
    supply: Supply
    route: Route

    @classmethod
    def from_plan(cls, plan: Plan):
        if len(plan.supplies) != 1 or len(plan.routes) != 1 or plan.routes[0].shared:
            raise ValueError("Use network planning for multiple loads or shared transport.")
        return cls(plan.demo, plan.supplies[0], plan.routes[0])

    def network(self) -> Network:
        route = self.route
        return Network.model_validate(
            dict(
                demo=self.demo,
                lots=[dict(**self.supply.model_dump(), supplier="S1")],
                plants=[dict(processor="P1", capacity_t=route.max_input_t, extra_t="0")],
                needs=[
                    dict(
                        buyer="B1", application_id=route.application_id, demand_t=route.max_output_t
                    )
                ],
                bids=[dict(**route.model_dump(), processor="P1", lots=[self.supply.material_id])],
            )
        )

    def version(self) -> str | None:
        if not self.demo or (self.supply.material_id, self.route.application_id) != (
            CONCRETE,
            ROAD,
        ):
            return None
        if self == road_case():
            return REFERENCE
        if self == road_case(extra_fee=True):
            return REFERENCE + "-dispatch"
        return "edited"


def road_case(*, extra_fee=False) -> DecisionCase:
    """Use the same bid and supplier as the public network. Vary only the fee."""
    from crr.network_api import example
    from crr.planner_workspace import sample

    network = example()
    lot = next(item for item in network.lots if item.material_id == CONCRETE)
    bid = next(item for item in network.bids if item.name == "B")
    terms = bid.model_dump(exclude={"processor", "lots"})
    if extra_fee:
        terms["dispatch_sar"] = sample().routes[-1].dispatch_sar
    return DecisionCase(
        True,
        Supply.model_validate(lot.model_dump(exclude={"supplier"})),
        Route.model_validate(terms),
    )


def label(version, t):
    if version == REFERENCE:
        return t("Road aggregate · no extra dispatch fee", "أساس الطريق · دون رسم إرسال إضافي")
    if version == REFERENCE + "-dispatch":
        return t("Road aggregate · extra dispatch fee", "أساس الطريق · رسم إرسال إضافي")
    return t("Road aggregate · edited terms", "أساس الطريق · شروط معدلة")
