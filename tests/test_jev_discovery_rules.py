"""Synthetic discovery regressions through the public Jev service."""

import pytest

from crr.intelligence.service import IntelligenceService
from crr.intelligence.tasks import TaskLifecycle


@pytest.fixture
def service(monkeypatch):
    monkeypatch.delenv("CRR_INTELLIGENCE_DISABLED", raising=False)
    monkeypatch.delenv("CRR_INTELLIGENCE_TASKS_EVALUATED", raising=False)
    service = IntelligenceService()
    for task in ("material-classification", "compatibility-advisory"):
        service.tasks.transition(task, 1, TaskLifecycle.EVALUATED)
    return service


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("Copper wire", "metal"),
        ("PP granules", "polymer"),
        ("HDPE_OFFCUT", "polymer"),
        ("PET-G", "polymer"),
        ("PET / PP", "polymer"),
        ("corrugated cardboard", "paper_cardboard"),
        ("supplier offers empty pallets", None),
        ("carpet", None),
        ("steel and HDPE", None),
        ("paper and copper", None),
        ("not plastic", None),
    ],
)
def test_material(service, text, expected):
    reply = service.advise(
        tenant_id="synthetic", task_id="material-classification", payload={"state_text": text}
    )
    answer = reply.answers["material_class"]
    assert reply.provider_id == "deterministic-fallback"
    assert reply.authorization == "NONE" and reply.human_review_required
    assert answer.abstained == (expected is None)
    if expected:
        assert answer.choice == expected


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("Incompatible with this material", "not_compatible"),
        ("not  compatible with this material", "not_compatible"),
        ("similar but incompatible", "not_compatible"),
        ("Compatible with the proposed process", "possibly_compatible"),
        ("not incompatible with this grade", None),
        ("not similar", None),
        ("no evidence it is compatible with the process", None),
        ("dissimilar", None),
    ],
)
def test_compatibility(service, text, expected):
    reply = service.advise(
        tenant_id="synthetic", task_id="compatibility-advisory", payload={"state_text": text}
    )
    answer = reply.answers["compatibility"]
    assert reply.authorization == "NONE" and reply.human_review_required
    assert answer.abstained == (expected is None)
    if expected:
        assert answer.choice == expected
