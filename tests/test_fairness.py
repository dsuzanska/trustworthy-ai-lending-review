import math

import pytest

from lending_review.fairness import (
    FINANCIAL_FEATURES,
    PROXY_FEATURE,
    Assumptions,
    approval_gap,
    approval_rates,
    compare,
    generate_applicants,
)


def test_eight_person_example_can_be_checked_by_hand():
    # Person:          1    2    3    4    5    6    7    8
    group = ["A", "A", "A", "A", "B", "B", "B", "B"]
    creditworthy = [True, True, True, False, True, True, True, False]
    approved = [True, True, False, False, True, False, False, True]
    # Creditworthy in A: persons 1, 2, 3 -> 2 of 3 approved.
    # Creditworthy in B: persons 5, 6, 7 -> 1 of 3 approved. Person 8 does not count.
    rates = approval_rates(approved, group, creditworthy)
    assert rates == pytest.approx({"A": 2 / 3, "B": 1 / 3})
    assert approval_gap(approved, group, creditworthy) == pytest.approx(1 / 3)


def test_group_is_never_a_model_feature():
    assert "gruppe" not in FINANCIAL_FEATURES + [PROXY_FEATURE]


def test_data_is_reproducible_and_has_the_assumed_share():
    a = Assumptions()
    first, second = generate_applicants(a), generate_applicants(a)
    assert first.equals(second)
    assert (first.gruppe == "B").mean() == pytest.approx(a.share_group_b, abs=0.03)


def test_both_groups_have_the_same_finances_on_average():
    data = generate_applicants(Assumptions())
    means = data.groupby("gruppe")[FINANCIAL_FEATURES + ["zurueckgezahlt"]].mean()
    assert (means.loc["A"] - means.loc["B"]).abs().max() < 0.1


def test_proxy_carries_the_bias_into_the_model():
    result = compare(Assumptions())
    with_proxy, without = result["Mit Bezirksindex"], result["Ohne Bezirksindex"]
    assert with_proxy["Lücke A – B"] > without["Lücke A – B"] + 0.05
    # Looks better against the biased past, worse against real repayment.
    assert with_proxy["AUC gegen frühere Entscheidungen"] > without["AUC gegen frühere Entscheidungen"]
    assert with_proxy["AUC gegen tatsächliche Rückzahlung"] < without["AUC gegen tatsächliche Rückzahlung"]


def test_without_biased_history_there_is_nothing_to_learn():
    result = compare(Assumptions(penalty_b=0))
    assert all(abs(gap) < 0.05 for gap in result.loc["Lücke A – B"])
    assert not any(math.isnan(v) for v in result.to_numpy().ravel())
