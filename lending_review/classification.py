"""Rule-based pre-classification of an AI use case.

No AI is used here on purpose: the same input always gives the same result,
and every result carries the legal source it is based on.
"""

from dataclasses import dataclass, field
from datetime import date
from enum import Enum

# Application date of the Annex III high-risk obligations
# (Art. 113 AI Act as amended by Regulation (EU) 2026/1744, "AI Omnibus").
HIGH_RISK_APPLICATION_DATE = date(2027, 12, 2)


class OperatingModel(Enum):
    INHOUSE = "Eigenentwicklung durch die Bank"
    SAAS = "Einkauf einer fertigen Lösung (SaaS)"
    SAAS_MODIFIED = "Einkauf, danach Eigenmarke oder wesentliche Änderung"


class OutputRole(Enum):
    RECOMMENDATION = "Empfehlung an Sachbearbeitung"
    SCORE = "Score, auf den sich die Entscheidung stützt"
    AUTOMATED = "Vollautomatische Entscheidung"


class Exemption(Enum):
    """Conditions of Art. 6(3) AI Act that a provider could rely on."""

    NONE = "Keine"
    NARROW_TASK = "lit. a – eng gefasste Verfahrensaufgabe"
    IMPROVES_HUMAN_WORK = "lit. b – verbessert abgeschlossene menschliche Tätigkeit"
    DETECTS_PATTERNS = "lit. c – erkennt Abweichungen von Entscheidungsmustern"
    PREPARATORY = "lit. d – vorbereitende Aufgabe"


class Category(Enum):
    HIGH_RISK = "Grundsätzlich Hochrisiko"
    EXEMPTION_TO_JUSTIFY = "Ausnahme denkbar – Begründung erforderlich"
    OUTSIDE_5B = "Nicht von Anhang III Nr. 5 lit. b erfasst"


class Art22(Enum):
    LIKELY = "Wahrscheinlich anwendbar"
    CHECK = "Im Einzelfall zu prüfen"
    NOT_RELEVANT = "Nach den Angaben nicht betroffen"


@dataclass(frozen=True)
class UseCase:
    evaluates_creditworthiness: bool = True
    detects_fraud: bool = False
    natural_persons: bool = True
    profiling: bool = True
    output_role: OutputRole = OutputRole.SCORE
    reviewer_can_override: bool = False
    operating_model: OperatingModel = OperatingModel.SAAS
    claimed_exemption: Exemption = Exemption.NONE
    launch_date: date = date(2028, 2, 1)
    # Does the bank use an external ICT provider for this system (SaaS vendor, cloud)?
    # Independent of who built the model: an in-house model can run in an external cloud.
    uses_external_ict: bool = False
    # Only relevant with an external ICT provider (Art. 3 Nr. 22, Art. 30 Abs. 3 DORA).
    supports_critical_function: bool = True
    # Was the same type and model of the vendor's system already on the EU market before
    # the application date? (Art. 111 Abs. 2 AI Act as amended by Regulation (EU) 2026/1744)
    model_on_market_before_deadline: bool = False


@dataclass(frozen=True)
class Reason:
    text: str
    source: str


@dataclass
class Classification:
    category: Category
    reasons: list[Reason] = field(default_factory=list)
    open_questions: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class Roles:
    bank_is_provider: bool
    bank_is_deployer: bool
    third_party: bool
    explanation: str
    source: str


def classify(case: UseCase) -> Classification:
    """Check the use case against Annex III no. 5(b) and Art. 6(3) AI Act."""

    if not case.evaluates_creditworthiness:
        if case.detects_fraud:
            reason = Reason(
                "Das System dient nach den Angaben ausschließlich der Erkennung von "
                "Finanzbetrug. Solche Systeme sind von lit. b ausdrücklich ausgenommen.",
                "Anhang III Nr. 5 lit. b AI Act",
            )
            question = (
                "Wird das Ergebnis der Betrugserkennung später doch für die "
                "Kreditentscheidung verwendet? Dann ist die Einordnung neu vorzunehmen."
            )
        else:
            reason = Reason(
                "Das System bewertet nach den Angaben weder Kreditwürdigkeit noch Kreditscore.",
                "Anhang III Nr. 5 lit. b AI Act",
            )
            question = "Was ist die genaue Zweckbestimmung des Systems?"
        return Classification(
            Category.OUTSIDE_5B,
            [reason],
            [question, "Fällt das System unter eine andere Nummer des Anhangs III oder unter Art. 50?"],
        )

    if not case.natural_persons:
        return Classification(
            Category.OUTSIDE_5B,
            [
                Reason(
                    "Lit. b erfasst nur die Bewertung natürlicher Personen. Nach den Angaben "
                    "werden ausschließlich juristische Personen bewertet.",
                    "Anhang III Nr. 5 lit. b AI Act",
                )
            ],
            ["Sind Einzelunternehmer:innen oder persönlich haftende Personen betroffen?"],
        )

    reasons = [
        Reason(
            "Das System bewertet die Kreditwürdigkeit natürlicher Personen.",
            "Art. 6 Abs. 2 i. V. m. Anhang III Nr. 5 lit. b AI Act",
        )
    ]
    if case.detects_fraud:
        reasons.append(
            Reason(
                "Die Ausnahme für Betrugserkennung greift nicht, weil das System "
                "zusätzlich die Kreditwürdigkeit bewertet.",
                "Anhang III Nr. 5 lit. b AI Act",
            )
        )

    if case.profiling:
        reasons.append(
            Reason(
                "Das System nimmt Profiling vor. Eine Ausnahme nach Art. 6 Abs. 3 ist "
                "damit ausgeschlossen.",
                "Art. 6 Abs. 3 letzter Unterabsatz AI Act",
            )
        )
        return Classification(Category.HIGH_RISK, reasons, [])

    if case.claimed_exemption is not Exemption.NONE:
        reasons.append(
            Reason(
                f"Geltend gemachte Ausnahme: {case.claimed_exemption.value}. Der Anbieter muss "
                "seine Bewertung vor dem Inverkehrbringen dokumentieren und sich sowie das System "
                "in der EU-Datenbank registrieren. Bis die Bewertung vorliegt, zeigt das Werkzeug "
                "vorsorglich die Hochrisiko-Pflichten an.",
                "Art. 6 Abs. 3 und 4, Art. 49 Abs. 2 AI Act",
            )
        )
        return Classification(
            Category.EXEMPTION_TO_JUSTIFY,
            reasons,
            [
                "Trifft es zu, dass kein Profiling vorliegt? Die Bewertung der wirtschaftlichen "
                "Lage einer Person anhand personenbezogener Daten ist typischerweise Profiling.",
                "Beeinflusst das System das Ergebnis der Entscheidung tatsächlich nicht wesentlich?",
            ],
        )

    return Classification(
        Category.HIGH_RISK,
        reasons,
        ["Warum liegt kein Profiling vor? Bei einer Bonitätsprüfung wäre das ungewöhnlich."],
    )


def determine_roles(model: OperatingModel) -> Roles:
    """Who is provider and who is deployer depends on the operating model."""

    if model is OperatingModel.INHOUSE:
        return Roles(
            True,
            True,
            False,
            "Die Bank entwickelt das System und nimmt es unter eigenem Namen in Betrieb. "
            "Sie ist daher in der Regel Anbieter und Betreiber zugleich.",
            "Art. 3 Nr. 3 und 4 AI Act",
        )
    if model is OperatingModel.SAAS:
        return Roles(
            False,
            True,
            True,
            "Der Vendor ist in der Regel Anbieter, die Bank Betreiber.",
            "Art. 3 Nr. 3 und 4 AI Act",
        )
    return Roles(
        True,
        True,
        True,
        "Durch Eigenmarke oder wesentliche Änderung gilt die Bank selbst als Anbieter, "
        "obwohl sie das System eingekauft hat. Sie bleibt zugleich Betreiber.",
        "Art. 25 Abs. 1 lit. a und b AI Act",
    )


def assess_art22(case: UseCase) -> tuple[Art22, Reason]:
    """Indicate whether Art. 22 GDPR (automated individual decisions) is in play."""

    if not (case.natural_persons and case.evaluates_creditworthiness):
        return Art22.NOT_RELEVANT, Reason(
            "Es wird keine Kreditentscheidung über natürliche Personen unterstützt.",
            "Art. 22 DSGVO",
        )
    if case.output_role is OutputRole.AUTOMATED:
        return Art22.LIKELY, Reason(
            "Über den Kreditantrag wird ohne menschliches Eingreifen entschieden.",
            "Art. 22 Abs. 1 DSGVO",
        )
    if not case.reviewer_can_override:
        return Art22.LIKELY, Reason(
            "Die menschliche Prüfung ist nur formal: Ohne Befugnis zur Abweichung "
            "bestimmt faktisch das Modell das Ergebnis.",
            "Art. 22 Abs. 1 DSGVO; vgl. EuGH C-634/21 (SCHUFA)",
        )
    if case.output_role is OutputRole.SCORE:
        return Art22.CHECK, Reason(
            "Bereits die Score-Berechnung kann eine automatisierte Entscheidung sein, "
            "wenn die Kreditentscheidung maßgeblich auf dem Score beruht.",
            "EuGH C-634/21 (SCHUFA)",
        )
    return Art22.CHECK, Reason(
        "Entscheidend ist, ob Prüfer:innen die Empfehlung in der Praxis tatsächlich "
        "hinterfragen und davon abweichen.",
        "Art. 22 Abs. 1 DSGVO",
    )


def timing_note(case: UseCase, category: Category) -> Reason:
    """Compare the planned launch with the application date of the obligations."""

    if category is Category.OUTSIDE_5B:
        return Reason(
            "Für diese Einordnung ist der Stichtag für Hochrisiko-Systeme nicht maßgeblich.",
            "Art. 113 AI Act",
        )
    if (
        case.operating_model is OperatingModel.SAAS
        and case.model_on_market_before_deadline
    ):
        return Reason(
            "Dasselbe Modell des Vendors war schon vor dem 2. Dezember 2027 auf dem Markt. "
            "Maßgeblich ist der erste Markteintritt dieses Typs und Modells, nicht der Start "
            "bei der Bank. Die Hochrisiko-Pflichten greifen dann grundsätzlich erst, wenn die "
            "Konzeption des Systems erheblich verändert wird. Der Vendor sollte das belegen.",
            "Art. 111 Abs. 2 AI Act i. d. F. der VO (EU) 2026/1744 und deren Erwägungsgründe",
        )
    if case.launch_date >= HIGH_RISK_APPLICATION_DATE:
        return Reason(
            "Der geplante Start liegt nach dem 2. Dezember 2027. Die Hochrisiko-Pflichten "
            "gelten ab dem ersten Tag.",
            "Art. 113 AI Act i. d. F. der VO (EU) 2026/1744",
        )
    return Reason(
        "Der geplante Start liegt vor dem 2. Dezember 2027. Zu prüfen ist die "
        "Übergangsregelung: Die Pflichten greifen dann grundsätzlich erst bei einer "
        "erheblichen Änderung der Konzeption nach dem Stichtag.",
        "Art. 111 Abs. 2 AI Act i. d. F. der VO (EU) 2026/1744",
    )
