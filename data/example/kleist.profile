// Demo-Profil: Heinrich von Kleist (1777–1811), Stand Frühjahr 1811, kurz nach
// dem Ende der „Berliner Abendblätter". Historische Person, gemeinfreie Lebensdaten;
// Kontaktdaten sind erfunden. Quellen:
//   NDB         https://www.deutsche-biographie.de/sfz45881.html
//   ADB         https://de.wikisource.org/wiki/ADB:Kleist,_Heinrich_von
//   FU Berlin   https://fu-berlin.de/sites/ub/ueber-uns/ausstellung/archiv/kleist.pdf
//   Wikipedia   https://de.wikipedia.org/wiki/Heinrich_von_Kleist
//               https://de.wikipedia.org/wiki/Berliner_Abendblätter
//   Paris Review https://www.theparisreview.org/blog/?p=44440
// Die Grammatik verlangt Monate. Wo die Quellen nur Jahre nennen oder sich
// widersprechen, steht das als Kommentar am Eintrag.

person Heinrich_von_Kleist {
    title: "Herausgeber, Redakteur und Schriftsteller"
    qualifikation: "Seconde-Lieutenant a. D."
    contact {
        email: "kleist@example.org"
        location: "Berlin"
    }
    kurzprofil: "Herausgeber und Redakteur mit Erfahrung in Tageszeitung und Monatsschrift. Gründer der Berliner Abendblätter, die täglich außer sonntags erscheinen und Nachrichten aus der Stadt mit Literatur verbinden. Zuvor Offizier, Verwaltungsbeamter und Dramatiker."
    persoenlicheDaten {
        geburtsdatum: "1777-10-18"
        geburtsort: "Frankfurt (Oder)"
        staatsangehoerigkeit: "Preußisch"
        familienstand: "Ledig"
    }
}

branche Presse {
    label: "Presse und Verlagswesen"
}

branche Theater {
    label: "Theater"
}

auftraggeber Hitzig {
    label: "Verlag Julius Eduard Hitzig"
    location: "Berlin"
}

auftraggeber Phoebus_Herausgeber {
    label: "Gemeinsam mit Adam Müller"
    location: "Dresden"
}

auftraggeber Reimer {
    label: "Verlag Georg Andreas Reimer"
    location: "Berlin"
}

auftraggeber Eigenes_Vorhaben {
    label: "Eigenes Vorhaben"
}

// Hitzig zog sich 1810 als Verleger zurück; die Zeitung lief bis zum 30.03.1811 weiter.
projekt Berliner_Abendblaetter {
    title: "Berliner Abendblätter: Gründung und Leitung einer Tageszeitung"
    auftraggeber: Hitzig
    branche: Presse
    periode: 1810-10 to 1811-03
    rolle: "Herausgeber und Redakteur"
    uses: [wg_redaktion, wg_tagesjournalismus, wg_erzaehlen]
    keywords: ["Zeitung", "Berlin", "Nachrichten", "Zensur", "Feuilleton"]
    description: "Aufbau einer Zeitung, die täglich außer sonntags mit vier Seiten erscheint. Auszüge aus den Berichten des Berliner Polizeipräsidenten liefern Nachrichten aus der Stadt, dazu kommen Erzählungen, Kritiken und Debatten."
    achievements: ["Erste Ausgabe binnen Stunden vergriffen", "Achim von Arnim, Clemens Brentano und Friedrich de la Motte Fouqué als Autoren gewonnen", "Ein halbes Jahr täglicher Betrieb unter staatlicher Zensur"]
}

// Ende laut ADB Februar 1809, laut FU Berlin März 1809.
projekt Phoebus {
    title: "Phöbus: Aufbau einer Monatsschrift für die Kunst"
    auftraggeber: Phoebus_Herausgeber
    branche: Presse
    periode: 1808-01 to 1809-02
    rolle: "Mitherausgeber"
    uses: [wg_redaktion, wg_erzaehlen]
    keywords: ["Zeitschrift", "Kunst", "Literatur"]
    description: "Gründung und gemeinsame Herausgabe einer Kunstzeitschrift in Dresden. Eigene Texte erscheinen hier zuerst, darunter „Die Marquise von O....“ und ein Fragment des „Robert Guiskard“."
    achievements: ["Ein Jahr lang als Monatsschrift herausgegeben"]
}

// Beginn: Vorabdruck der „Marquise von O....“ im Februar 1808. Endmonat gerundet.
projekt Erzaehlungen {
    title: "Erzählungen, erster Band"
    auftraggeber: Reimer
    branche: Presse
    periode: 1808-02 to 1810-09
    rolle: "Autor"
    uses: [wg_erzaehlen]
    keywords: ["Erzählung", "Prosa", "Buch"]
    description: "Sammlung mit „Michael Kohlhaas“, „Die Marquise von O....“ und „Das Erdbeben in Chili“. Einzelne Texte erschienen vorab in Zeitschriften."
}

projekt Hermannsschlacht {
    title: "Die Hermannsschlacht"
    auftraggeber: Eigenes_Vorhaben
    branche: Theater
    periode: 1808-06 to 1808-12
    rolle: "Dramatiker"
    uses: [wg_drama]
    keywords: ["Drama", "Politik"]
    description: "Politisches Drama in fünf Akten. Es liegt als Manuskript vor."
}

// Begonnen ab 1802 am Thuner See, vollendet um 1806 in Königsberg; Monate gerundet.
projekt Der_zerbrochne_Krug {
    title: "Der zerbrochne Krug"
    auftraggeber: Eigenes_Vorhaben
    branche: Theater
    periode: 1802-04 to 1806-08
    rolle: "Dramatiker"
    uses: [wg_drama]
    keywords: ["Lustspiel", "Bühne", "Justiz"]
    description: "Lustspiel über einen Dorfrichter, der über seine eigene Tat zu Gericht sitzt. Uraufgeführt am 2. März 1808 in Weimar."
}

wissensgebiet wg_drama {
    titel: "Drama"
    reihenfolge: 1
    architekturstil: "Trauerspiel, Lustspiel und historisches Ritterschauspiel"
    Methodik: ["Dialog", "Blankvers", "Dramaturgie"]
}

wissensgebiet wg_erzaehlen {
    titel: "Erzählende Prosa und Essay"
    reihenfolge: 2
    architekturstil: "Dichte, berichtende Sprache"
    Methodik: ["Erzählung", "Anekdote", "Essay"]
}

wissensgebiet wg_redaktion {
    titel: "Redaktion und Herausgabe"
    reihenfolge: 3
    architekturstil: "Gründung und Leitung eigener Blätter"
    Methodik: ["Redaktionsleitung", "Autorengewinnung", "Redigieren"]
    Plattform: ["Monatsschrift"]
}

wissensgebiet wg_tagesjournalismus {
    titel: "Tagesjournalismus"
    reihenfolge: 4
    architekturstil: "Nachricht und Literatur in einem Blatt"
    Methodik: ["Lokalberichterstattung", "Polizeibericht", "Theaterkritik"]
    Plattform: ["Tageszeitung"]
}

schluesselkompetenzen {
    methodenkompetenz: ["Aufbau neuer Blätter", "Redigieren fremder Beiträge", "Umgang mit Zensur"]
    fachkompetenz: ["Presse und Verlagswesen", "Literatur", "Theater"]
}

werdegang Domaenenkammer {
    titel: "Diätar"
    arbeitgeber: "Kriegs- und Domänenkammer Königsberg"
    periode: 1805-05 to 1806-08
    beschreibung: "Vorbereitung auf den höheren preußischen Verwaltungsdienst. Austritt auf eigenen Wunsch."
}

werdegang Garderegiment {
    titel: "Seconde-Lieutenant"
    arbeitgeber: "Preußisches Garderegiment, Potsdam"
    periode: 1792-06 to 1799-04
    beschreibung: "Eintritt mit vierzehn Jahren, Teilnahme am Rheinfeldzug, Abschied auf eigenen Wunsch zugunsten des Studiums."
}

// Beginn Ostern 1799, abgebrochen im Sommer 1800; Endmonat gerundet.
ausbildung Studium {
    title: "Mathematik, Physik und Philosophie"
    institution: "Universität Frankfurt (Oder)"
    periode: 1799-04 to 1800-07
    abschluss: "Ohne Abschluss"
}

// Niveaus geschätzt: Aufenthalte und Briefe auf Französisch, Latein als Studienfach.
sprache deutsch {
    bezeichnung: "Deutsch"
    level: Muttersprache
}

sprache franzoesisch {
    bezeichnung: "Französisch"
    level: Gut
}

sprache latein {
    bezeichnung: "Latein"
    level: Grundkenntnisse
}

publikation krug {
    titel: "Der zerbrochne Krug"
    jahr: 1811
    beschreibung: "Lustspiel, Buchausgabe"
}

publikation erzaehlungen_1 {
    titel: "Erzählungen, erster Band"
    jahr: 1810
    beschreibung: "Prosa"
}

publikation kaethchen {
    titel: "Das Käthchen von Heilbronn"
    jahr: 1810
    beschreibung: "Historisches Ritterschauspiel"
}

publikation penthesilea {
    titel: "Penthesilea"
    jahr: 1808
    beschreibung: "Trauerspiel, erschienen bei Cotta"
}

publikation amphitryon {
    titel: "Amphitryon"
    jahr: 1807
    beschreibung: "Lustspiel, herausgegeben von Adam Müller"
}

publikation schroffenstein {
    titel: "Die Familie Schroffenstein"
    jahr: 1803
    beschreibung: "Trauerspiel, anonym erschienen"
}
