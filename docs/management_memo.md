---
title: "Management Memo: KI-gestützte Bonitätsprüfung"
---

**An:** Vorstand und Kreditausschuss, Regionalbank Musterland (fiktiv)\
**Von:** Daria Suzanska\
**Datum:** 17.12.2026\
**Betreff:** Einführung eines KI-Scorings für Konsumkredite, Stand der Vorbereitung

> Fiktives Szenario und synthetische Daten. Orientierende Einordnung, keine Rechtsberatung.

## 1. Empfehlung

**Bedingte Freigabe mit Auflagen.** Das Projekt kann weiterlaufen. Der geplante Start am
1. Februar 2028 ist realistisch, aber nur, wenn **acht Auflagen** bis spätestens Oktober 2027
mit Nachweisen erfüllt sind. Drei davon sind besonders dringend, weil der Nachweis noch ganz fehlt:

1. **Grundrechte-Folgenabschätzung durchführen** (RISK-1, Risikomanagement, bis 30.09.2027).
2. **Prüfer:innen die Befugnis geben, vom Score abzuweichen** (HUM-1, Kreditabteilung, bis 31.08.2027).
3. **Zugangs- und Auditrechte im Vertrag mit dem Vendor nachverhandeln** (TPR-1, Einkauf, bis 31.07.2027).

Punkt 2 ist der wichtigste Hebel: Solange die Sachbearbeitung den Score nicht überstimmen darf,
entscheidet faktisch das Modell. Damit greift voraussichtlich Art. 22 DSGVO.

## 2. Ausgangslage und Annahmen

- Die Bank kauft ein fertiges Scoring-Modell als SaaS ein und verändert es nicht.
- Das Modell bewertet die Kreditwürdigkeit von Privatpersonen und liefert einen Score sowie
  eine Empfehlung zum Kreditlimit. Die Entscheidung stützt sich auf diesen Score.
- Das System nimmt Profiling vor (Bewertung der wirtschaftlichen Lage anhand personenbezogener Daten).
- Nahezu alle Konsumkreditanträge laufen über das System. Es unterstützt daher eine kritische
  oder wichtige Funktion im Sinne von DORA.
- Prüfstand: AI Act in der Fassung der VO (EU) 2026/1744, DSGVO, DORA und § 17 VKrG 2026.
  Rechtsstand 16.12.2026.

## 3. Regulatorische Einordnung

| Frage | Ergebnis | Grundlage |
|---|---|---|
| Risikoklasse | Grundsätzlich Hochrisiko. Eine Ausnahme scheidet wegen Profiling aus. | Art. 6 Abs. 2 und 3, Anhang III Nr. 5 lit. b AI Act |
| Ab wann? | Pflichten gelten ab 2.12.2027, also ab dem ersten Tag des Betriebs. Ausnahme: Dasselbe Modell des Vendors war schon vorher auf dem Markt. Das ist beim Vendor zu erfragen. | Art. 113 und Art. 111 Abs. 2 AI Act i. d. F. der VO (EU) 2026/1744 |
| Rolle der Bank | Betreiber. Anbieter ist der Vendor. | Art. 3 Nr. 3 und 4 AI Act |
| Automatisierte Entscheidung | Wahrscheinlich anwendbar, solange Prüfer:innen nicht abweichen dürfen. | Art. 22 DSGVO; EuGH C-634/21 |
| Abhängigkeit vom Vendor | IKT-Drittparteienrisiko mit erweiterten Vertragspflichten. | Art. 28 und 30 DORA |
| Kreditrecht | Kund:innen können menschliches Eingreifen und eine Erläuterung verlangen. | § 17 Abs. 5 und 8 VKrG 2026 |

**Das Betriebsmodell bestimmt den Aufwand.** Beim reinen Einkauf hat die Bank 14 der erfassten
Pflichten. Bei Eigenentwicklung wären es 20, bei Einkauf mit eigener Marke oder wesentlicher
Änderung 23, weil die Bank dann selbst als Anbieter gilt (Art. 25 AI Act). Änderungen am
eingekauften Modell sollten deshalb nur nach vorheriger Prüfung erfolgen.

## 4. Lücken und Auflagen

Von 14 relevanten Kontrollen sind 3 belegt, 8 teilweise belegt und 3 nicht belegt.

| Nr. | Auflage vor dem Start | Status | Verantwortlich | Frist |
|---|---|---|---|---|
| RISK-1 | Grundrechte-Folgenabschätzung und Meldung | fehlt | Risikomanagement | 30.09.2027 |
| HUM-1 | Befugnis zur Abweichung in der Kompetenzordnung | fehlt | Kreditabteilung | 31.08.2027 |
| TPR-1 | Zugangs- und Auditrechte gegenüber dem Vendor | fehlt | Einkauf | 31.07.2027 |
| GOV-1 | Rollen Anbieter und Betreiber schriftlich festlegen | teilweise | Compliance | 30.06.2027 |
| DATA-1 | Herkunft und Qualität der Daten belegen | teilweise | Data Office | 31.07.2027 |
| TPR-4 | Ausstiegsplan ergänzen und testen | teilweise | Auslagerungsmanagement | 30.09.2027 |
| DATA-2 | Fairness- und Proxy-Test des Modells | teilweise | Data Office | 31.08.2027 |
| TRAN-2 | Ablehnungen verständlich erklären können | teilweise | Kreditabteilung | 31.10.2027 |

Nicht blockierend, aber nachzuverfolgen: KI-Schulung der Beschäftigten (GOV-2), Monitoring
mit Schwellenwerten (ROB-1), Eintrag im Informationsregister (TPR-2).

Jede Auflage hat eine verantwortliche Stelle und eine Frist. Fehlt eines davon, empfehle ich,
die Entscheidung zurückzustellen, weil die Auflage dann nicht steuerbar ist.

## 5. Ergebnis des Fairness-Tests

Ziel war zu zeigen, warum DATA-2 mehr ist als eine Formalie. Auf synthetischen Daten
(6 000 erfundene Anträge, 35 % in Gruppe B) wurde eine logistische Regression auf
früheren Kreditentscheidungen trainiert. Diese Entscheidungen waren für Gruppe B strenger,
als es die finanzielle Lage rechtfertigt. Die Gruppe selbst kennt das Modell nicht, wohl aber
einen Bezirksindex, der mit ihr zusammenhängt.

| | Mit Bezirksindex | Ohne Bezirksindex |
|---|---|---|
| Genehmigungsquote Gruppe A (unter Kreditwürdigen) | 72,6 % | 68,4 % |
| Genehmigungsquote Gruppe B (unter Kreditwürdigen) | 58,3 % | 68,0 % |
| Lücke A – B | 14,3 PP | 0,5 PP |
| AUC gegen frühere Entscheidungen | 0,949 | 0,933 |
| AUC gegen tatsächliche Rückzahlung | 0,816 | 0,826 |

**Was daraus folgt:**

- Die Gruppe aus den Merkmalen zu streichen reicht nicht. Über ein Proxy-Merkmal übernimmt
  das Modell die alte Benachteiligung.
- Das Modell mit Bezirksindex wirkt nur besser, wenn man es an den alten Entscheidungen misst.
  An der tatsächlichen Rückzahlung gemessen ist es schlechter. Fairness und Treffsicherheit
  stehen hier nicht im Widerspruch.
- Für den Einkauf heißt das: Die Bank sollte vom Vendor die Liste der Eingangsmerkmale und
  einen Testbericht zu Gruppenunterschieden verlangen, bevor der Vertrag unterschrieben wird.

Die Zahlen beruhen auf erfundenen Annahmen. Sie zeigen einen Mechanismus, keine Eigenschaft
realer Modelle oder Personengruppen.

## 6. Nächste Schritte

| Wann | Was | Wer |
|---|---|---|
| Q1 2027 | Vertrag mit dem Vendor nachverhandeln: Auditrechte, Merkmalsliste, Fairness-Bericht | Einkauf, Compliance |
| Q2 2027 | Rollen festlegen, Befugnis zur Abweichung in der Kompetenzordnung verankern | Compliance, Kreditabteilung |
| Q3 2027 | Grundrechte-Folgenabschätzung, Datenschutz-Folgenabschätzung aktualisieren, Fairness-Test mit echten Daten | Risikomanagement, Data Office |
| Q4 2027 | Erläuterungen für Ablehnungen, Ausstiegsplan testen, Abnahme durch Kreditausschuss | Kreditabteilung, Auslagerungsmanagement |
| Nach dem Start | Monitoring von Genauigkeit, Drift und Gruppenunterschieden; jährliche Überprüfung | IT, Data Office |

## 7. Grenzen dieser Einschätzung

- Bank, Vendor und alle Fakten sind erfunden.
- Geprüft wurden nur ausgewählte Vorgaben aus AI Act, DSGVO, DORA und § 17 VKrG 2026.
  Nicht abgedeckt sind unter anderem Eigenmittelvorschriften, Vorgaben der Bankenaufsicht
  zum Modellrisiko und das Gleichbehandlungsrecht.
- Welche Normen am Originaltext geprüft wurden, steht im Prüfprotokoll (`docs/pruefprotokoll.md`).
- Die rechtliche Bewertung und die Freigabeentscheidung bleiben bei den zuständigen Personen der Bank.
