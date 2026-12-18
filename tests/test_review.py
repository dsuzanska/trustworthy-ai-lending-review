import copy

import pytest

from lending_review.classification import Exemption, OperatingModel, OutputRole, UseCase
from lending_review.review import (
    STATUSES,
    Recommendation,
    load_yaml,
    recommend,
    select_applicable,
)


def scenario_controls(case=UseCase()):
    facts = load_yaml("scenario.yaml")["controls"]
    controls = [{**c, **facts[c["id"]]} for c in load_yaml("controls.yaml")]
    return copy.deepcopy(select_applicable(controls, case))


def ids(items):
    return {item["id"] for item in items}


def test_every_control_is_complete_and_has_a_scenario_entry():
    controls = load_yaml("controls.yaml")
    facts = load_yaml("scenario.yaml")["controls"]
    assert len(ids(controls)) == len(controls)
    assert ids(controls) == set(facts)
    assert all(c["sources"] and c["evidence"] for c in controls)
    assert all(f["status"] in STATUSES for f in facts.values())


VENDOR_CONTROLS = {"TPR-1", "TPR-2", "TPR-3", "TPR-4"}
CRITICAL_ONLY = {"TPR-1", "TPR-4"}  # Art. 30 Abs. 3 lit. e und f DORA


def test_vendor_controls_only_apply_when_buying():
    assert VENDOR_CONTROLS <= ids(scenario_controls())
    inhouse = ids(scenario_controls(UseCase(operating_model=OperatingModel.INHOUSE)))
    assert not VENDOR_CONTROLS & inhouse
    assert "RISK-3" in inhouse


def test_audit_rights_and_exit_strategy_only_for_critical_functions():
    not_critical = ids(scenario_controls(UseCase(supports_critical_function=False)))
    assert not CRITICAL_ONLY & not_critical
    assert {"TPR-2", "TPR-3"} <= not_critical
    obligations = load_yaml("obligations.yaml")
    sources = {o["source"] for o in select_applicable(obligations, UseCase(supports_critical_function=False))}
    assert not any("Abs. 3" in s for s in sources if "DORA" in s)


def test_critical_function_flag_is_ignored_for_inhouse_development():
    case = UseCase(operating_model=OperatingModel.INHOUSE, supports_critical_function=True)
    assert not VENDOR_CONTROLS & ids(scenario_controls(case))


def test_provider_obligations_disappear_for_plain_saas():
    obligations = load_yaml("obligations.yaml")
    saas = select_applicable(obligations, UseCase())
    assert "Anbieter" not in {o["role"] for o in saas}


def test_fraud_detection_has_no_credit_or_high_risk_obligations():
    case = UseCase(evaluates_creditworthiness=False, detects_fraud=True)
    roles = {o["role"] for o in select_applicable(load_yaml("obligations.yaml"), case)}
    assert roles == {"Verantwortlicher", "Finanzunternehmen"}


def test_base_scenario_gives_conditional_approval_with_expected_top_three():
    result = recommend(scenario_controls())
    assert result.recommendation is Recommendation.CONDITIONAL
    assert [c["id"] for c in result.conditions[:3]] == ["RISK-1", "HUM-1", "TPR-1"]


@pytest.mark.parametrize("missing", ["owner", "due"])
def test_condition_without_owner_or_due_date_defers_the_decision(missing):
    controls = scenario_controls()
    next(c for c in controls if c["id"] == "RISK-1")[missing] = None
    assert recommend(controls).recommendation is Recommendation.DEFERRED


def test_complete_evidence_is_not_called_compliant():
    controls = [{**c, "status": "vorhanden"} for c in scenario_controls()]
    result = recommend(controls)
    assert result.recommendation is Recommendation.NO_OPEN_POINTS
    assert "keine Aussage über die vollständige Konformität" in result.explanation


def test_open_controls_that_are_not_gates_do_not_block():
    controls = [
        {**c, "status": "vorhanden" if c["gate"] else "fehlt"} for c in scenario_controls()
    ]
    result = recommend(controls)
    assert result.recommendation is Recommendation.NO_BLOCKERS
    assert not result.conditions


def test_empty_catalogue_is_not_reported_as_passed():
    result = recommend([])
    assert result.recommendation is Recommendation.NOT_ASSESSED
    assert "keine Freigabe" in result.explanation


def test_inhouse_model_in_external_cloud_still_triggers_dora():
    case = UseCase(operating_model=OperatingModel.INHOUSE, uses_external_ict=True)
    controls = ids(scenario_controls(case))
    assert VENDOR_CONTROLS <= controls
    assert "RISK-3" in controls  # the bank stays provider under the AI Act


def test_claimed_exemption_does_not_remove_obligations_yet():
    case = UseCase(profiling=False, claimed_exemption=Exemption.PREPARATORY)
    obligations = load_yaml("obligations.yaml")
    assert ids(scenario_controls(case)) >= {"RISK-1", "HUM-1"}
    assert any(o["role"] == "Betreiber" for o in select_applicable(obligations, case))


def test_dpia_needs_more_than_personal_data():
    plain = UseCase(profiling=False, output_role=OutputRole.RECOMMENDATION, reviewer_can_override=True,
                    evaluates_creditworthiness=False, detects_fraud=True)
    assert "RISK-2" not in ids(scenario_controls(plain))
    assert "RISK-2" in ids(scenario_controls())


KNOWN_TAGS = {"always", "provider", "deployer", "third_party", "third_party_critical",
              "personal_data", "consumer_credit", "art22", "dpia"}


@pytest.mark.parametrize("name", ["controls.yaml", "obligations.yaml"])
def test_yaml_uses_only_known_tags(name):
    for item in load_yaml(name):
        assert set(item["applies_if"]) <= KNOWN_TAGS, item
        if name == "controls.yaml":
            assert isinstance(item["gate"], bool) and isinstance(item["priority"], int)
            assert item.get("basis", "gesetz") in {"gesetz", "intern"}
