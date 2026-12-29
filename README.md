# Trustworthy AI Lending Review

**Live demo: https://trustworthy-lending-review.streamlit.app/** · no installation needed, opens in the browser

A small governance prototype: how can a bank turn legal requirements for an AI credit check into
controls, evidence and a launch decision?

**In 30 seconds**

- **Input:** a short profile of an AI credit-scoring system (purpose, operating model, role of the score).
- **Output:** a reasoned pre-classification under the EU AI Act, the bank's role and obligations, and a
  launch recommendation with conditions. Every result links to its legal source.
- **Built with:** Python, Streamlit, scikit-learn, rule-based logic in YAML, 48 automated tests.

![First screen of the app](docs/screenshot.png)

> **Kurz auf Deutsch:** Prototyp, der für eine fiktive Bank prüft, wie ein KI-gestütztes Kreditscoring
> nach AI Act, DSGVO und DORA einzuordnen ist und welche Kontrollen vor dem Produktivstart fehlen.
> Die Oberfläche ist auf Deutsch.

The bank and all facts in the scenario are fictional. This is an independent student project, not
legal advice and not a production system. The interface is in German.

## What it does

1. **Use case and classification.** A short form leads to a reasoned pre-classification under the
   EU AI Act. Every result shows its legal source. Switching the operating model (built in-house,
   bought as SaaS, bought and modified) changes the role of the bank and its list of obligations,
   shown separately for AI Act, GDPR, the Austrian Consumer Credit Act and DORA.
   DORA is checked independently of who built the model: an in-house model running in an
   external cloud still involves an ICT third-party provider. The form also asks whether the
   service supports a critical or important function: only then are audit rights and an exit
   strategy required (Art. 30(3)(e) and (f) DORA). A claimed Art. 6(3) exemption does not remove
   any obligations until it is documented.
2. **Control cockpit.** 15 controls in six areas, each with a legal source, expected evidence,
   status, owner, due date and next step. Internal controls of the bank are marked as such, so
   they are not mistaken for statutory duties. The result is a recommendation with conditions,
   not a compliance score, and an empty catalogue is never reported as a pass. The table can be
   exported as CSV.
3. **Fairness probe.** A model is trained on synthetic past credit decisions that were stricter
   for group B. It never sees the group, only a district index linked to it. The tab compares the
   model with and without that index: the approval gap between groups among creditworthy
   applicants, and the AUC against past decisions and against actual repayment.

![Fairness probe](docs/fairness.png)

**Why rule-based and not an LLM?** The classification must give the same result for the same
input and point to a legal source for every step. Which provisions were checked against the
official text, and which are still open, is logged in
[docs/pruefprotokoll.md](docs/pruefprotokoll.md).

**Management memo (German, 3 pages):** [docs/management_memo.pdf](docs/management_memo.pdf), the
recommendation for the fictional bank's board, written bottom line first.

## Run it

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py
```

Run the tests:

```bash
pip install -r requirements-dev.txt
pytest
```

Tested with Python 3.12 to 3.14.

## Structure

```
app.py                             Streamlit interface, no legal logic
lending_review/classification.py   risk category, roles, Art. 22 GDPR, timing
lending_review/review.py           applicable obligations, recommendation
lending_review/fairness.py         synthetic data, model and fairness metrics
data/                              obligations, controls, scenario, sources (YAML)
docs/                              screenshots, review log of checked legal provisions
tests/                             tests of the rules and the data files
```

## Design decisions

- **Rules instead of an LLM.** The same input always gives the same result, and each result can be
  traced to a provision.
- **No compliance percentage.** A missing fundamental rights impact assessment cannot be balanced
  out by good training records. Some controls are gates that must be evidenced before launch.
- **A condition needs an owner and a due date.** Otherwise the recommendation is "deferred".
- **Checked against the original text.** Provisions verified against EUR-Lex are recorded in
  `docs/pruefprotokoll.md`, together with what is still open.

## Legal status and limits

Legal status: 16 December 2026, including Regulation (EU) 2026/1744 (AI Omnibus), which moved the
application date for Annex III high-risk systems to 2 December 2027.

Covered: selected provisions of the EU AI Act, GDPR and DORA, and section 17 of the Austrian
Consumer Credit Act 2026 (VKrG 2026). Not covered, among others: capital requirements, supervisory
guidance on model risk, mortgage credit and equal treatment law. Sources are listed in
`data/sources.yaml`.

## AI-Assisted Development

AI tools (ChatGPT) were used as development aids during the project, particularly for exploring implementation approaches, drafting selected code components, debugging and improving technical documentation.

The project author defined the project scope and requirements, evaluated implementation alternatives, adapted and integrated suggested code, and reviewed the regulatory logic against relevant legal sources.

AI-generated suggestions were reviewed, tested and validated before being incorporated into the final implementation.

## License

MIT, see [LICENSE](LICENSE).
