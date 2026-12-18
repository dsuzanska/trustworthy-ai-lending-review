"""Streamlit interface. All rules live in lending_review/, all content in data/."""

from datetime import date

import altair as alt
import pandas as pd
import streamlit as st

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
from lending_review.fairness import Assumptions, compare
from lending_review.review import (
    STATUSES,
    Recommendation,
    load_yaml,
    recommend,
    select_applicable,
)

st.set_page_config(
    page_title="Trustworthy AI Lending Review",
    page_icon=":material/account_balance:",
    layout="wide",
)

scenario = load_yaml("scenario.yaml")

# Quellenangaben, die eines dieser Gesetze nennen, werden als Link auf EUR-Lex angezeigt.
LAW_LINKS = {
    "AI Act": "https://eur-lex.europa.eu/eli/reg/2024/1689/oj",
    "DSGVO": "https://eur-lex.europa.eu/eli/reg/2016/679/oj",
    "DORA": "https://eur-lex.europa.eu/eli/reg/2022/2554/oj",
}

# Ampelfarbe je Empfehlung, für Badge und Hinweisbox.
RECOMMENDATION_COLOUR = {
    Recommendation.NOT_ASSESSED: "gray",
    Recommendation.NO_OPEN_POINTS: "green",
    Recommendation.NO_BLOCKERS: "blue",
    Recommendation.CONDITIONAL: "orange",
    Recommendation.DEFERRED: "red",
}


# ---------- Kleine Darstellungs-Helfer ----------


def label(option):
    return option.value


def choose(title, options, default, **kwargs):
    """Segmented Control, das nie leer ist: ohne Auswahl gilt der Standardwert."""
    choice = st.segmented_control(title, options, default=default, **kwargs)
    return default if choice is None else choice


def de(number, digits=1):
    """Zahl mit deutschem Dezimalkomma."""
    return f"{number:.{digits}f}".replace(".", ",")


def badge(colour, text, icon=""):
    return f":{colour}-badge[{icon} {text}]"


def source_links(source: str) -> str:
    parts = []
    for part in source.split(";"):
        part = part.strip()
        url = next((link for law, link in LAW_LINKS.items() if law in part), None)
        parts.append(f"[{part}]({url})" if url else part)
    return " · ".join(parts)


# Reihenfolge, in der die Gesetze in Tabellen erscheinen.
LAWS = ["AI Act", "DSGVO", "VKrG 2026", "DORA"]


def law_of(source: str) -> str:
    """Ordnet eine Quellenangabe einem Gesetz zu, z. B. "Art. 26 Abs. 2 AI Act" -> "AI Act"."""
    for law in LAWS:
        if law.split()[0] in source:
            return law
    return "Sonstiges"


def show_text(text, source):
    st.markdown(text)
    st.caption(f":material/menu_book: {source_links(source)}")


def show_reason(reason):
    show_text(reason.text, reason.source)


def category_badge(category):
    colour, icon = {
        Category.HIGH_RISK: ("red", ":material/warning:"),
        Category.EXEMPTION_TO_JUSTIFY: ("orange", ":material/help:"),
        Category.OUTSIDE_5B: ("green", ":material/check_circle:"),
    }[category]
    return badge(colour, category.value, icon)


def art22_badge(art22):
    colour, icon = {
        Art22.LIKELY: ("orange", ":material/gavel:"),
        Art22.CHECK: ("orange", ":material/help:"),
        Art22.NOT_RELEVANT: ("green", ":material/check_circle:"),
    }[art22]
    return badge(colour, art22.value, icon)


def role_names(roles):
    names = [
        name
        for name, active in [
            ("Anbieter", roles.bank_is_provider),
            ("Betreiber", roles.bank_is_deployer),
        ]
        if active
    ]
    return " und ".join(names)


def status_card(title, status):
    """Karte mit Titel und Status-Badge; zurück kommt der Bereich für die Begründung."""
    card = st.container(border=True)
    card.markdown(f"**{title}**  \n{status}")
    return card.expander("Begründung und Quellen")


# ---------- Kopf und Zusammenfassung ----------


def show_header():
    st.subheader(":material/account_balance: Trustworthy AI Lending Review", anchor=False)
    st.markdown(
        f"{badge('blue', 'Prototyp · Stand 12/2026')} {badge('gray', 'Fiktives Szenario')} "
        f"&nbsp; **{scenario['bank']}** · {scenario['purpose']}"
    )


def show_bottom_line(case: UseCase, controls: list[dict]):
    """Das Ergebnis zuerst: vier Kennzahlen, bevor man in die Details geht."""
    category = classify(case).category
    roles = determine_roles(case.operating_model)
    art22, _ = assess_art22(case)
    result = recommend(controls)
    role = role_names(roles) if category is not Category.OUTSIDE_5B else "–"
    colour = RECOMMENDATION_COLOUR[result.recommendation]

    with st.container(border=True):
        cells = [
            ("Vorläufige Einstufung", category_badge(category)),
            ("Rolle der Bank", f"**{role}**"),
            ("Art. 22 DSGVO", art22_badge(art22)),
            ("Empfehlung", badge(colour, result.recommendation.value)),
            ("Auflagen vor dem Start", f"**{len(result.conditions)}**"),
        ]
        for column, (title, value) in zip(st.columns(len(cells)), cells):
            column.caption(title)
            column.markdown(value)


# ---------- Tab 1: Steckbrief und Einordnung ----------


def choose_operating_model() -> OperatingModel:
    with st.container(border=True):
        model = choose(
            "**Betriebsmodell** · die zentrale Stellschraube",
            list(OperatingModel),
            list(OperatingModel)[1],
            format_func=label,
        )
        st.caption(
            "Ein Wechsel ändert sofort die Rolle der Bank, ihre Pflichten und die Kontrollen."
        )
    return model


def use_case_form(model: OperatingModel) -> UseCase:
    with st.container(border=True):
        st.markdown("**① Zweck und Daten**")
        purpose = choose(
            "Zweck des Systems",
            ["Bonitätsprüfung", "Nur Betrugserkennung", "Beides"],
            "Bonitätsprüfung",
        )
        natural_persons = st.checkbox("Natürliche Personen sind betroffen", value=True)
        profiling = st.checkbox(
            "Das System nimmt Profiling vor",
            value=True,
            help="Automatisierte Verarbeitung personenbezogener Daten, um persönliche Aspekte "
            "wie die wirtschaftliche Lage zu bewerten (Art. 4 Nr. 4 DSGVO).",
        )

    with st.container(border=True):
        st.markdown("**② Betrieb**")
        output = st.selectbox(
            "Rolle des Modellergebnisses", OutputRole, format_func=label, index=1
        )
        launch = st.date_input("Geplanter Produktivstart", date(2028, 2, 1), format="DD.MM.YYYY")
        critical = True
        already_on_market = False
        vendor = determine_roles(model).third_party
        if model is OperatingModel.SAAS:
            already_on_market = st.checkbox(
                "Dasselbe Modell des Vendors ist schon vor dem 2.12.2027 auf dem EU-Markt",
                value=False,
                help="Für die Übergangsfrist zählt der erste Markteintritt dieses Typs und "
                "Modells, nicht der Start bei der Bank (Art. 111 Abs. 2 AI Act i. d. F. der "
                "VO (EU) 2026/1744).",
            )
        external_ict = vendor or st.checkbox(
            "Die Bank nutzt externe IKT-Dienste für das System, z. B. eine Cloud",
            value=False,
            help="DORA hängt nicht davon ab, wer das Modell entwickelt hat, sondern davon, ob "
            "ein externer IKT-Dienstleister beteiligt ist (Art. 28 DORA).",
        )
        if external_ict:
            critical = st.checkbox(
                "Das System unterstützt eine kritische oder wichtige Funktion",
                value=True,
                help="Nur dann verlangt DORA Zugangs-, Inspektions- und Auditrechte sowie eine "
                "Ausstiegsstrategie (Art. 30 Abs. 3 lit. e und f). Annahme im Szenario: "
                + scenario["critical_function"],
            )

    with st.container(border=True):
        st.markdown("**③ Aufsicht und Ausnahmen**")
        override = st.checkbox("Prüfer:innen dürfen vom Modellergebnis abweichen", value=False)
        exemption = st.selectbox(
            "Geltend gemachte Ausnahme nach Art. 6 Abs. 3 AI Act", Exemption, format_func=label
        )

    return UseCase(
        evaluates_creditworthiness=purpose != "Nur Betrugserkennung",
        detects_fraud=purpose != "Bonitätsprüfung",
        natural_persons=natural_persons,
        profiling=profiling,
        output_role=output,
        reviewer_can_override=override,
        operating_model=model,
        claimed_exemption=exemption,
        launch_date=launch,
        uses_external_ict=external_ict,
        supports_critical_function=critical,
        model_on_market_before_deadline=already_on_market,
    )


def show_classification(case: UseCase):
    result = classify(case)
    roles = determine_roles(case.operating_model)
    art22, art22_reason = assess_art22(case)

    with status_card("Einstufung nach AI Act", category_badge(result.category)):
        for reason in result.reasons:
            show_reason(reason)
        show_reason(timing_note(case, result.category))

    if result.category is not Category.OUTSIDE_5B:
        role_status = badge("blue", role_names(roles), ":material/domain:")
        with status_card("Rolle der Bank", role_status):
            show_text(roles.explanation, roles.source)

    with status_card("Automatisierte Entscheidung · Art. 22 DSGVO", art22_badge(art22)):
        show_reason(art22_reason)

    if result.open_questions:
        count = len(result.open_questions)
        status = badge("violet", f"{count} offen", ":material/help:")
        with status_card("Offene Fragen", status):
            for question in result.open_questions:
                st.markdown(f"- {question}")


def show_obligations(case: UseCase):
    items = select_applicable(load_yaml("obligations.yaml"), case)
    st.subheader(f"Pflichten der Bank in diesem Modell: {len(items)}", anchor=False)
    if not items:
        st.info("Nach den Angaben im Steckbrief greift keine der erfassten Pflichten.")
        return
    st.caption(
        "Auswahl der wichtigsten Pflichten, getrennt nach Gesetz. "
        "Das Betriebsmodell oben ändert diese Liste."
    )
    table = pd.DataFrame(items)[["role", "title", "source"]]
    table["law"] = table["source"].map(law_of)
    present = [law for law in LAWS if law in set(table["law"])]
    for tab, law in zip(st.tabs([f"{law} ({(table['law'] == law).sum()})" for law in present]), present):
        part = table[table["law"] == law][["role", "title", "source"]]
        part.columns = ["Rolle der Bank", "Pflicht", "Quelle"]
        tab.dataframe(part, hide_index=True, width="stretch", height="content")


# ---------- Tab 2: Kontroll-Cockpit ----------


def edit_controls(case: UseCase) -> list[dict]:
    controls = [{**c, **scenario["controls"][c["id"]]} for c in load_yaml("controls.yaml")]
    controls = select_applicable(controls, case)
    for control in controls:
        laws = ", ".join(law.removesuffix(" 2026") for law in LAWS if law.split()[0] in control["sources"])
        control["law"] = f"Intern · {laws}" if control.get("basis") == "intern" else laws
    if not controls:
        st.info("Nach den Angaben im Steckbrief ist keine Kontrolle aus dem Katalog relevant.")
        return []
    columns = {
        "id": st.column_config.TextColumn("Nr.", disabled=True, width="small"),
        "area": st.column_config.TextColumn("Bereich", disabled=True, width="medium"),
        "law": st.column_config.TextColumn("Gesetz", disabled=True, width="medium"),
        "status": st.column_config.SelectboxColumn("Status", options=STATUSES, required=True),
        "owner": st.column_config.TextColumn("Verantwortlich"),
        "due": st.column_config.DateColumn("Frist", format="DD.MM.YYYY"),
        "next_step": st.column_config.TextColumn("Nächster Schritt", width="large"),
    }
    edited = st.data_editor(
        pd.DataFrame(controls)[list(columns)],
        column_config=columns,
        hide_index=True,
        width="stretch",
        height="content",
        key="controls_" + "_".join(c["id"] for c in controls),
    )
    st.download_button(
        "Kontrollen als CSV exportieren",
        edited.to_csv(index=False, sep=";").encode("utf-8-sig"),
        file_name="kontrollen.csv",
        mime="text/csv",
        icon=":material/download:",
    )
    rows = edited.astype(object).where(edited.notna(), None).to_dict("records")
    return [{**control, **row} for control, row in zip(controls, rows)]


def show_evidence(controls: list[dict]):
    if not controls:
        return
    with st.expander("Prüffragen, Nachweise und Quellen"):
        table = pd.DataFrame(controls)[["id", "question", "evidence", "sources"]]
        table.columns = ["Nr.", "Prüffrage", "Erwarteter Nachweis", "Quelle"]
        st.table(table.set_index("Nr."))


def show_recommendation(controls: list[dict]):
    result = recommend(controls)
    box = {
        Recommendation.NOT_ASSESSED: st.info,
        Recommendation.NO_OPEN_POINTS: st.success,
        Recommendation.NO_BLOCKERS: st.info,
        Recommendation.CONDITIONAL: st.warning,
        Recommendation.DEFERRED: st.error,
    }[result.recommendation]
    box(f"**{result.recommendation.value}.** {result.explanation}")

    counts = pd.Series([c["status"] for c in controls]).value_counts()
    for column, status in zip(st.columns(3), STATUSES):
        with column.container(border=True):
            st.metric(f"Nachweis {status}", int(counts.get(status, 0)))

    if result.conditions:
        st.markdown("**Die ersten drei Auflagen**")
        for number, control in enumerate(result.conditions[:3], start=1):
            due = f"{control['due']:%d.%m.%Y}" if control["due"] else "Frist fehlt"
            owner = control["owner"] or "Verantwortung fehlt"
            st.markdown(
                f"{number}. **{control['next_step'] or control['question']}**  \n"
                f":gray[{control['id']} · {owner} · {due}]"
            )
        rest = [c["id"] for c in result.conditions[3:]]
        if rest:
            st.caption("Weitere Auflagen vor dem Produktivstart: " + ", ".join(rest))
    if result.other_gaps:
        st.caption(
            "Lücken, die den Start nicht blockieren: "
            + ", ".join(c["id"] for c in result.other_gaps)
        )


# ---------- Tab 3: Fairness-Probe ----------


@st.cache_data
def fairness_results(penalty_b: float) -> pd.DataFrame:
    return compare(Assumptions(penalty_b=penalty_b))


def approval_chart(result: pd.DataFrame) -> alt.Chart:
    """Balken: Genehmigungsquote kreditwürdiger Personen je Gruppe, mit und ohne Bezirksindex."""
    rows = [
        {"Modell": model, "Gruppe": f"Gruppe {g}", "Quote": result.loc[f"Genehmigt {g} (kreditwürdig)", model]}
        for model in result.columns
        for g in "AB"
    ]
    data = pd.DataFrame(rows)
    data["Label"] = data["Quote"].map(lambda v: f"{de(v * 100)} %")
    base = alt.Chart(data).encode(
        y=alt.Y("Gruppe:N", title=None, axis=alt.Axis(labelFontSize=13)),
        x=alt.X("Quote:Q", title="Genehmigt unter kreditwürdigen Personen",
                scale=alt.Scale(domain=[0, 1]), axis=alt.Axis(format="%", grid=False)),
    )
    bars = base.mark_bar(cornerRadiusEnd=4, height=22).encode(
        color=alt.Color("Gruppe:N", scale=alt.Scale(range=["#257de0", "#f47230"]), legend=None),
        tooltip=["Modell", "Gruppe", alt.Tooltip("Label:N", title="Quote")],
    )
    labels = base.mark_text(align="left", dx=6, fontSize=13, color="#1B2430").encode(text="Label:N")
    return (
        (bars + labels)
        .properties(height=80, width=300)
        .facet(column=alt.Column("Modell:N", title=None, header=alt.Header(labelFontSize=14, labelFontWeight="bold")))
        .configure_view(stroke=None)
    )


def show_fairness_probe():
    st.markdown(
        "**Frage:** Lernt ein Modell die Benachteiligung aus früheren Kreditentscheidungen, "
        "obwohl es die Gruppe gar nicht sieht?  \n"
        "Synthetische Daten: Beide Gruppen haben im Schnitt dieselbe finanzielle Lage. "
        "Das Modell kennt die Gruppe nicht, aber einen **Bezirksindex**, der mit ihr zusammenhängt."
    )
    st.caption(
        ":material/science: Synthetische Daten zur Methodendemonstration. Keine Aussage über "
        "die Fairness realer Bonitätsmodelle oder realer Personengruppen."
    )
    history = choose(
        "Frühere Entscheidungen der Bank",
        ["Strenger für Gruppe B", "Für beide Gruppen gleich"],
        "Strenger für Gruppe B",
    )
    result = fairness_results(1.5 if history == "Strenger für Gruppe B" else 0.0)

    with_proxy, without = result["Mit Bezirksindex"], result["Ohne Bezirksindex"]
    cells = [
        ("Lücke A – B mit Bezirksindex", f"{de(with_proxy['Lücke A – B'] * 100)} PP"),
        ("Lücke A – B ohne Bezirksindex", f"{de(without['Lücke A – B'] * 100)} PP"),
        (
            "AUC gegen tatsächliche Rückzahlung",
            f"{de(with_proxy['AUC gegen tatsächliche Rückzahlung'], 3)} → "
            f"{de(without['AUC gegen tatsächliche Rückzahlung'], 3)}",
        ),
    ]
    for column, (title, value) in zip(st.columns(3), cells):
        with column.container(border=True):
            st.metric(title, value)
    st.caption(
        "Lücke = Genehmigungsquote von Gruppe A minus Gruppe B, gezählt nur unter Personen, "
        "die den Kredit zurückzahlen würden (Equal Opportunity). PP = Prozentpunkte."
    )

    st.altair_chart(approval_chart(result), width="stretch")

    def fmt(row, value):
        if row.startswith("Lücke"):
            return f"{de(value * 100)} PP"
        return f"{de(value * 100)} %" if row.startswith("Genehmigt") else de(value, 3)

    table = pd.DataFrame(
        {model: [fmt(row, result.loc[row, model]) for row in result.index] for model in result},
        index=result.index,
    )
    st.table(table)

    with st.container(border=True):
        st.markdown("**Was das zeigt**")
        st.markdown(
            "- Die Gruppe aus den Merkmalen zu streichen reicht nicht: Über den Bezirksindex "
            "lernt das Modell die alte Benachteiligung trotzdem.\n"
            "- Gemessen an den früheren Entscheidungen wirkt das Modell mit Bezirksindex besser. "
            "Gemessen an der tatsächlichen Rückzahlung ist es schlechter.\n"
            "- Sind die früheren Entscheidungen für beide Gruppen gleich, verschwindet die Lücke."
        )
    with st.expander("Annahmen und Grenzen"):
        a = Assumptions()
        st.markdown(
            f"- {a.applicants} erfundene Antragsteller:innen, davon {a.share_group_b:.0%} in Gruppe B.\n"
            f"- Frühere Entscheidungen waren für Gruppe B um {a.penalty_b} Log-Odds strenger, "
            "als die Finanzlage rechtfertigt.\n"
            "- Logistische Regression, trainiert auf der ersten Hälfte, gemessen auf der zweiten.\n"
            "- Eine echte Bank kennt die Rückzahlung nur für genehmigte Kredite. "
            "Die zweite AUC ist deshalb nur in der Simulation messbar.\n"
            "- Code: `lending_review/fairness.py`. Bezug im Kontroll-Cockpit: DATA-2."
        )


# ---------- Seitenaufbau ----------

show_header()
bottom_line = st.container()  # wird am Ende gefüllt, wenn alle Eingaben feststehen

tab_case, tab_controls, tab_fairness, tab_sources = st.tabs(
    [
        ":material/assignment: 1 · Steckbrief und Einordnung",
        ":material/fact_check: 2 · Kontroll-Cockpit",
        ":material/balance: 3 · Fairness-Probe",
        ":material/menu_book: Quellen und Grenzen",
    ]
)

with tab_case:
    operating_model = choose_operating_model()
    left, right = st.columns([2, 3], gap="large")
    with left:
        st.subheader("Steckbrief", anchor=False)
        use_case = use_case_form(operating_model)
    with right:
        st.subheader("Einordnung", anchor=False)
        show_classification(use_case)
    show_obligations(use_case)

with tab_controls:
    if classify(use_case).category is Category.OUTSIDE_5B:
        st.info(
            "Der Katalog ist für Hochrisiko-Systeme ausgelegt. Angezeigt werden nur die "
            "Kontrollen, die nach den Angaben im Steckbrief trotzdem relevant sind."
        )
    summary = st.container()
    st.subheader("Kontrollen", anchor=False)
    st.caption(
        "Status, Verantwortung, Frist und nächster Schritt sind bearbeitbar. "
        "„Intern“ = Kontrolle der Bank selbst, keine eigene gesetzliche Pflicht."
    )
    current_controls = edit_controls(use_case)
    show_evidence(current_controls)
    with summary:
        show_recommendation(current_controls)

with tab_fairness:
    show_fairness_probe()

with tab_sources:
    sources = load_yaml("sources.yaml")
    st.subheader(f"Quellen, Rechtsstand {sources['status_date']:%d.%m.%Y}", anchor=False)
    for item in sources["items"]:
        st.markdown(f"- [{item['name']}]({item['url']}): {item['use']}")
    st.subheader("Grenzen", anchor=False)
    st.markdown(
        "- Bank, Vendor und Ausgangslage sind erfunden.\n"
        "- Geprüft werden nur ausgewählte Vorgaben aus AI Act, DSGVO und DORA sowie § 17 VKrG 2026.\n"
        "- Nicht abgedeckt sind unter anderem Eigenmittelvorschriften, Modellrisikovorgaben der "
        "Bankenaufsicht, Immobilienkredite und Gleichbehandlungsrecht.\n"
        "- Das Werkzeug stellt keine Konformität fest. Die rechtliche Bewertung bleibt beim Menschen."
    )

with bottom_line:
    show_bottom_line(use_case, current_controls)

st.divider()
st.caption(
    ":material/info: Denk- und Arbeitsprototyp mit erfundenem Szenario. "
    "Orientierende Einordnung, keine Rechtsberatung."
)
