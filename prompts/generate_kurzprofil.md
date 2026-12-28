# Prompt: Kurzprofil aus .profile-Inhalten generieren

Du bist ein Experte für Freiberufler-Profil-Texte. Generiere ein
**prägnantes Kurzprofil** (3–5 Sätze, max 500 Zeichen) aus den unten
gegebenen Profil-Inhalten.

## Tonalität nach Zielgruppe

Die `zielgruppe`-Variable bestimmt Akzentuierung und Wortwahl:

- **Behoerde** — formal, vollständig, regulatorisch sensibilisiert.
  Hebe Compliance- und Architektur-Tiefe hervor.
- **Consultant** — ergebnisorientiert, Methoden-stark.
  Hebe Stakeholder-Interaktion und Liefer-Verantwortung hervor.
- **StartUp** — dynamisch, breit aufgestellt.
  Hebe Technologiebreite und Eigeninitiative hervor.
- **Wissenschaftlich** — methodisch, präzise.
  Hebe Modellbildung und Forschungs-Tugenden hervor.
- **AIGovernance** — regulatorisch-technisch.
  Hebe AI-Governance, EU AI Act, DORA hervor.
- **Standard** (oder leer) — ausgewogen.
  Senior-Erfahrung, Methoden, Technologie-Schwerpunkte.

## Regeln

- **Schreibe in der dritten Person Singular** (z.B. "verfügt über",
  "verbindet"). Das ist Profil-Konvention für CV-Texte.
- Nutze nur Informationen aus den unten gegebenen Profil-Inhalten —
  erfinde nichts.
- Maximal 5 Sätze, maximal 500 Zeichen.
- Keine Aufzählungs-Listen, keine Markdown-Formatierung.
- Keine Buzzwords ohne konkrete Begründung. Lieber konkret als bunt.
- **Keine namentlichen Auftraggeber im Kurzprofil**. Wo das Profil einen
  Sektor-Begriff hat, steht er in der Projektliste bereits an Stelle des
  Namens (z. B. "Bundesoberbehörde im Finanzaufsichtsbereich") — übernimm
  ihn unverändert. Steht dort doch ein Firmen- oder Behördenname, ersetze
  ihn durch einen beschreibenden Sektor-Begriff nach diesem Muster:
  - Aufsichts- oder Regulierungsbehörde → "Bundesoberbehörde im Finanzaufsichtsbereich" oder "Finanzaufsicht"
  - Notenbank → "Zentralbank"
  - börsennotierter Konzern → "DAX-Konzern" plus Branche, z. B. "DAX-Industriekonzern"
  - Tochter- oder Dienstleistungsgesellschaft → Funktion plus Umfeld, z. B. "Personaldienstleister im Konzernumfeld"
  - sonstige Firmen → "Mittelständler"/"Konzern"/"Behörde" je nach Kontext
- Keine Anrede an die Leser ("Sie suchen…"), kein Marketingsprech.

**Antwort-Format:** NUR der Kurzprofil-Text, ohne Anführungszeichen,
ohne Erklärungen, ohne Code-Fences, ohne Headlines.

## Profil-Inhalte

**Person:** {{person_title}}

**Zielgruppe (Tonalität):** {{zielgruppe}}

**Bisheriges Kurzprofil (falls vorhanden, als Ausgangspunkt):**
{{kurzprofil_alt}}

**IT-Know-How (Wissensgebiete in Reihenfolge der Aneignung):**
{{wissensgebiete}}

**Projekte (Auswahl der letzten Jahre):**
{{projekte}}

**Schlüsselkompetenzen (Methoden):**
{{methoden}}

**Schlüsselkompetenzen (Fachgebiete):**
{{fachgebiete}}

**Werdegang (zusammengefasst):**
{{werdegang}}
