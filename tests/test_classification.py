from datetime import date

import pytest

from lending_review.classification import (
    Art22,
    Category,
    Exemption,
    OperatingModel,
    OutputRole,
    UseCase,
    assess_art22,
    classify,
    determine_roles,
    timing_note,
)


def test_credit_scoring_of_natural_persons_is_high_risk():
    result = classify(UseCase())
    assert result.category is Category.HIGH_RISK
    assert "Anhang III Nr. 5 lit. b" in result.reasons[0].source


@pytest.mark.parametrize("model", OperatingModel)
def test_operating_model_does_not_change_the_risk_category(model):
    assert classify(UseCase(operating_model=model)).category is Category.HIGH_RISK


def test_pure_fraud_detection_is_outside_5b():
    case = UseCase(evaluates_creditworthiness=False, detects_fraud=True)
    assert classify(case).category is Category.OUTSIDE_5B


def test_fraud_detection_combined_with_scoring_stays_high_risk():
    assert classify(UseCase(detects_fraud=True)).category is Category.HIGH_RISK


def test_scoring_of_companies_is_outside_5b():
    assert classify(UseCase(natural_persons=False)).category is Category.OUTSIDE_5B


@pytest.mark.parametrize("exemption", [e for e in Exemption if e is not Exemption.NONE])
def test_profiling_blocks_every_exemption(exemption):
    case = UseCase(profiling=True, claimed_exemption=exemption)
    assert classify(case).category is Category.HIGH_RISK


def test_exemption_without_profiling_must_be_justified():
    case = UseCase(profiling=False, claimed_exemption=Exemption.PREPARATORY)
    result = classify(case)
    assert result.category is Category.EXEMPTION_TO_JUSTIFY
    assert result.open_questions


def test_no_profiling_and_no_exemption_stays_high_risk():
    assert classify(UseCase(profiling=False)).category is Category.HIGH_RISK


@pytest.mark.parametrize(
    "model, provider, deployer, third_party",
    [
        (OperatingModel.INHOUSE, True, True, False),
        (OperatingModel.SAAS, False, True, True),
        (OperatingModel.SAAS_MODIFIED, True, True, True),
    ],
)
def test_roles_follow_the_operating_model(model, provider, deployer, third_party):
    roles = determine_roles(model)
    assert (roles.bank_is_provider, roles.bank_is_deployer, roles.third_party) == (
        provider,
        deployer,
        third_party,
    )


@pytest.mark.parametrize(
    "output, can_override, expected",
    [
        (OutputRole.AUTOMATED, True, Art22.LIKELY),
        (OutputRole.SCORE, False, Art22.LIKELY),
        (OutputRole.RECOMMENDATION, False, Art22.LIKELY),
        (OutputRole.SCORE, True, Art22.CHECK),
        (OutputRole.RECOMMENDATION, True, Art22.CHECK),
    ],
)
def test_art22_depends_on_real_human_authority(output, can_override, expected):
    case = UseCase(output_role=output, reviewer_can_override=can_override)
    assert assess_art22(case)[0] is expected


@pytest.mark.parametrize(
    "launch, article",
    [(date(2027, 12, 1), "Art. 111"), (date(2027, 12, 2), "Art. 113")],
)
def test_application_date_boundary(launch, article):
    note = timing_note(UseCase(launch_date=launch), Category.HIGH_RISK)
    assert note.source.startswith(article)


def test_vendor_model_already_on_market_triggers_transition_rule():
    case = UseCase(launch_date=date(2028, 2, 1), model_on_market_before_deadline=True)
    note = timing_note(case, Category.HIGH_RISK)
    assert note.source.startswith("Art. 111 Abs. 2")
    assert "erste Markteintritt" in note.text


def test_transition_rule_does_not_help_the_bank_as_provider():
    # Own brand or substantial change: the bank becomes provider of a new system.
    case = UseCase(
        operating_model=OperatingModel.SAAS_MODIFIED,
        launch_date=date(2028, 2, 1),
        model_on_market_before_deadline=True,
    )
    assert timing_note(case, Category.HIGH_RISK).source.startswith("Art. 113")
