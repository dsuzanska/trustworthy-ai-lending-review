"""Fairness probe on synthetic data.

The question: if a bank trains a model on its own past credit decisions, and those
decisions were stricter towards one group, does the model learn that bias even
though it never sees the group?

Everything here is invented. The numbers show a mechanism, not a fact about real banks.
"""

from dataclasses import dataclass

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score

FINANCIAL_FEATURES = ["einkommen", "schuldenquote", "zahlungshistorie"]
PROXY_FEATURE = "bezirksindex"


@dataclass(frozen=True)
class Assumptions:
    applicants: int = 6000
    share_group_b: float = 0.35  # share of applicants in group B
    penalty_b: float = 1.5  # how much stricter past decisions were for group B (log-odds)
    proxy_strength: float = 1.5  # how strongly the district index is linked to the group
    seed: int = 7


def sigmoid(x):
    return 1 / (1 + np.exp(-x))


def generate_applicants(a: Assumptions) -> pd.DataFrame:
    """Synthetic applicants. Both groups have the same financial situation on average."""

    rng = np.random.default_rng(a.seed)
    n = a.applicants
    group_b = rng.random(n) < a.share_group_b
    data = pd.DataFrame(
        {
            "gruppe": np.where(group_b, "B", "A"),
            "einkommen": rng.normal(0, 1, n),
            "schuldenquote": rng.normal(0, 1, n),
            "zahlungshistorie": rng.normal(0, 1, n),
            # The district says nothing about the ability to repay, only about the group.
            PROXY_FEATURE: rng.normal(0, 1, n) + a.proxy_strength * group_b,
        }
    )
    # True ability to repay depends only on the financial situation.
    ability = 0.3 + 1.2 * data.einkommen - 1.0 * data.schuldenquote + 0.8 * data.zahlungshistorie
    data["zurueckgezahlt"] = rng.random(n) < sigmoid(ability)
    # Past decisions: the same finances, but stricter for group B.
    past = ability - a.penalty_b * group_b + rng.normal(0, 0.5, n)
    data["frueher_genehmigt"] = past > 0
    return data


def approval_rates(approved, group, creditworthy) -> dict[str, float]:
    """Share approved per group, counted only among people who would repay."""

    frame = pd.DataFrame({"approved": approved, "group": group, "ok": creditworthy})
    rates = frame[frame.ok].groupby("group").approved.mean()
    return {g: float(rates.get(g, float("nan"))) for g in ["A", "B"]}


def approval_gap(approved, group, creditworthy) -> float:
    """Approval rate of group A minus group B among creditworthy people (equal opportunity)."""

    rates = approval_rates(approved, group, creditworthy)
    return rates["A"] - rates["B"]


def evaluate(data: pd.DataFrame, features: list[str], seed: int = 7) -> dict:
    """Train on past decisions (first half), measure on the second half."""

    train, test = data.iloc[: len(data) // 2], data.iloc[len(data) // 2 :]
    model = LogisticRegression().fit(train[features], train.frueher_genehmigt)
    score = model.predict_proba(test[features])[:, 1]
    approved = score >= 0.5
    rates = approval_rates(approved, test.gruppe, test.zurueckgezahlt)
    return {
        "Genehmigt A (kreditwürdig)": rates["A"],
        "Genehmigt B (kreditwürdig)": rates["B"],
        "Lücke A – B": rates["A"] - rates["B"],
        "AUC gegen frühere Entscheidungen": roc_auc_score(test.frueher_genehmigt, score),
        "AUC gegen tatsächliche Rückzahlung": roc_auc_score(test.zurueckgezahlt, score),
    }


def compare(a: Assumptions) -> pd.DataFrame:
    """Same data, two models: with and without the district index."""

    data = generate_applicants(a)
    return pd.DataFrame(
        {
            "Mit Bezirksindex": evaluate(data, FINANCIAL_FEATURES + [PROXY_FEATURE]),
            "Ohne Bezirksindex": evaluate(data, FINANCIAL_FEATURES),
        }
    )
