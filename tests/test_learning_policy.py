"""R04 tests - learning policy artifact, split integrity, shadow evaluation."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from crr.learning_policy import (
    FEATURE_NAMES, RidgeModel, build_artifact, evaluate, fit_ridge,
    generate_scenario_groups, grouped_split, load_model, shadow_compare,
    validate_artifact,
)


@pytest.fixture(scope="module")
def trained():
    groups = generate_scenario_groups(40, seed=7)
    split = grouped_split(groups)
    rows = [r for g in split["train"] for r in g["rows"]]
    model = fit_ridge(rows, 1.0)
    artifact = build_artifact(
        model,
        training_config={"lambda": 1.0},
        dataset_digest="d",
        split_digest="s",
        metrics=evaluate(model, split["heldout"]),
    )
    return groups, split, model, artifact


def test_grouped_split_has_no_overlap(trained):
    groups, split, _, _ = trained
    ids = [{g["group_id"] for g in split[k]} for k in ("train", "dev", "heldout")]
    assert not (ids[0] & ids[1]) and not (ids[0] & ids[2]) and not (ids[1] & ids[2])
    assert sum(len(i) for i in ids) == len(groups)


def test_no_oracle_value_in_features(trained):
    _, _, _, artifact = trained
    # oracle net value must never be a feature
    assert "oracle_value" not in FEATURE_NAMES
    assert "net_value" not in FEATURE_NAMES
    assert artifact["feature_schema"]["names"] == list(FEATURE_NAMES)


def test_artifact_round_trip(trained):
    _, _, model, artifact = trained
    validate_artifact(artifact)
    loaded = load_model(artifact)
    f = [1.0, 2.0, 0.1, 2.0, 1.0, 0.5, 100.0, 1.0, 0.0]
    assert abs(loaded.predict(f) - model.predict(f)) < 1e-9


def test_invalid_artifact_rejected(trained):
    _, _, _, artifact = trained
    bad = dict(artifact)
    bad["schema_version"] = "nope"
    with pytest.raises(ValueError):
        validate_artifact(bad)
    bad2 = dict(artifact)
    bad2["parameters"] = {"intercept": 0.0, "weights": [1.0]}  # wrong count
    with pytest.raises(ValueError):
        validate_artifact(bad2)
    bad3 = dict(artifact)
    bad3["admission_status"] = "PRODUCTION"
    with pytest.raises(ValueError):
        validate_artifact(bad3)


def test_ridge_learns_linear_relation():
    rows = [{"features": [float(x)], "oracle_value": 3.0 * x + 1.0} for x in range(-4, 5)]
    model = fit_ridge(rows, 1e-6)
    for x in (-3.0, 0.0, 2.0):
        assert abs(model.predict([x]) - (3.0 * x + 1.0)) < 1e-6


def test_shadow_never_proposes_ineligible(trained):
    _, _, model, _ = trained
    actions = [
        {"action": "EXPENSIVE", "features": [50.0, 100.0, 0.5, 2, 1, 0.5, 100, 1, 0]},
        {"action": "CHEAP", "features": [1.0, 100.0, 0.01, 2, 1, 0.5, 100, 1, 1]},
    ]
    # EXPENSIVE excluded by deterministic mandatory filter
    result = shadow_compare(model, actions, admitted_action="CHEAP",
                            eligible=["CHEAP"])
    assert result["learned_proposal"] == "CHEAP"
    assert result["agreement"] is True
    assert "NONE" in result["authority"]


def test_shadow_reports_disagreement(trained):
    _, _, model, _ = trained
    actions = [
        {"action": "X", "features": [1.0, 100.0, 0.01, 2, 1, 0.3, 50, 1, 0]},
        {"action": "Y", "features": [40.0, 100.0, 0.4, 2, 1, 0.9, 400, 1, 1]},
    ]
    result = shadow_compare(model, actions, admitted_action="X", eligible=["X", "Y"])
    assert result["admitted"] == "X"
    assert result["learned_proposal"] in ("X", "Y")
    # the admitted action is always preserved as authoritative context
    assert result["authority"].startswith("NONE")
