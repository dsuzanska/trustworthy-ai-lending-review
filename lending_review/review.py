"""Obligations, controls and the resulting management recommendation."""

from dataclasses import dataclass
from enum import Enum
from pathlib import Path

import yaml

from lending_review.classification import (
    Art22,
    Category,
    UseCase,
    assess_art22,
    classify,
    determine_roles,
)

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
STATUSES = ["vorhanden", "teilweise", "fehlt"]


class Recommendation(Enum):
    NOT_ASSESSED = "Keine Kontrollen anwendbar"
    NO_OPEN_POINTS = "Keine offenen Punkte im ausgewählten Katalog"
    NO_BLOCKERS = "Freigabe möglich, offene Punkte nachverfolgen"
    CONDITIONAL = "Bedingte Freigabe mit Auflagen"
    DEFERRED = "Zurückgestellt"


@dataclass(frozen=True)
class Result:
    recommendation: Recommendation
    explanation: str
    conditions: list[dict]  # open gate controls, most urgent first
    other_gaps: list[dict]  # open controls that do not block the launch


def load_yaml(name: str):
    with open(DATA_DIR / name, encoding="utf-8") as file:
        return yaml.safe_load(file)


def active_conditions(case: UseCase) -> set[str]:
    """Translate a use case into the tags used in the YAML files."""

    tags = {"always"}
    roles = determine_roles(case.operating_model)
    # An exemption that is only claimed, not yet documented, does not remove obligations.
    if classify(case).category is not Category.OUTSIDE_5B:
        if roles.bank_is_provider:
            tags.add("provider")
        if roles.bank_is_deployer:
            tags.add("deployer")
    if roles.third_party or case.uses_external_ict:
        tags.add("third_party")
        if case.supports_critical_function:
            tags.add("third_party_critical")
    if case.natural_persons:
        tags.add("personal_data")
        if case.evaluates_creditworthiness:
            tags.add("consumer_credit")
    art22_relevant = assess_art22(case)[0] is not Art22.NOT_RELEVANT
    if art22_relevant:
        tags.add("art22")
    # Art. 35 DSGVO: a DPIA is required for likely high-risk processing, e.g. a systematic
    # evaluation incl. profiling that is the basis for significant decisions (Abs. 3 lit. a).
    # Plain use of personal data alone does not trigger it.
    if case.natural_persons and (case.profiling or art22_relevant):
        tags.add("dpia")
    return tags


def select_applicable(items: list[dict], case: UseCase) -> list[dict]:
    """Keep the items where at least one 'applies_if' tag is active."""

    tags = active_conditions(case)
    return [item for item in items if tags & set(item["applies_if"])]


def recommend(controls: list[dict]) -> Result:
    """Derive a recommendation from the control status.

    There is no score and no percentage. The rule is:
    - a gate control that is not fully evidenced becomes a condition;
    - open controls that are not gates are only tracked;
    - a condition without an owner or due date cannot be managed, so the
      launch decision is deferred.
    """

    if not controls:
        return Result(
            Recommendation.NOT_ASSESSED,
            "Nach den Angaben ist keine Kontrolle aus dem Katalog relevant. Das ist keine "
            "Freigabe, sondern bedeutet nur, dass dieses Werkzeug den Fall nicht abdeckt.",
            [],
            [],
        )
    open_controls = [c for c in controls if c["status"] != "vorhanden"]
    urgency = {"fehlt": 0, "teilweise": 1}
    conditions = sorted(
        (c for c in open_controls if c["gate"]),
        key=lambda c: (urgency[c["status"]], c["priority"]),
    )
    other_gaps = [c for c in open_controls if not c["gate"]]
    unmanaged = [c["id"] for c in conditions if not c.get("owner") or not c.get("due")]

    if not open_controls:
        return Result(
            Recommendation.NO_OPEN_POINTS,
            "Alle Kontrollen des ausgewählten Katalogs sind belegt. Das ist keine Aussage über "
            "die vollständige Konformität und ersetzt nicht die Freigabe durch das zuständige Gremium.",
            [],
            [],
        )
    if unmanaged:
        return Result(
            Recommendation.DEFERRED,
            "Für folgende Auflagen fehlt eine verantwortliche Stelle oder eine Frist: "
            + ", ".join(unmanaged)
            + ". Ohne beides ist eine Auflage nicht steuerbar.",
            conditions,
            other_gaps,
        )
    if conditions:
        return Result(
            Recommendation.CONDITIONAL,
            "Das Projekt kann fortgesetzt werden. Der Produktivstart ist erst zulässig, "
            "wenn alle Auflagen mit Nachweisen erfüllt sind.",
            conditions,
            other_gaps,
        )
    return Result(
        Recommendation.NO_BLOCKERS,
        "Es bestehen nur Lücken, die den Produktivstart nicht blockieren.",
        [],
        other_gaps,
    )
