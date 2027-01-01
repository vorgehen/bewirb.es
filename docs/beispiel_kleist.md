# Beispiel: Heinrich von Kleist bewirbt sich

Ein Profil, zwei Ausschreibungen: Für die eine schneidet das Werkzeug das Profil zu,
von der anderen rät es ab. Kleist ist historisch, seine Lebensdaten sind belegt (Quellen im
Kopf von [`kleist.profile`](https://github.com/vorgehen/bewirb.es/blob/develop/data/example/kleist.profile)).
Die Ausschreibungen und die Kontaktdaten sind erfunden.

Die Lage: Frühjahr 1811. Die „Berliner Abendblätter“, Kleists Tageszeitung, sind gerade
eingestellt worden. Er sucht etwas Neues.

## Das Ergebnis

| | Chefredaktion einer Tageszeitung | Java-Architekt |
|---|---|---|
| **Empfehlung** | ✓ Bewerbung empfohlen | ✗ nicht empfohlen |
| **Match-Score** | 100 % (4 von 4 Anforderungen) | 0 % (0 von 5) |
| **Selbst zu prüfen** | mindestens 3 Jahre Berufserfahrung | – |
| **Nicht belegt** | Kaufmännische Verlagsführung (nur Wunsch) | Java, Spring Boot, Microservices, REST, Kubernetes |
| **Berliner Abendblätter** | ausführlich | ausführlich |
| **Phöbus** | gekürzt | ausführlich |
| **Erzählungen** | gekürzt | ausführlich |
| **Die Hermannsschlacht** | weggelassen | ausführlich |
| **Der zerbrochne Krug** | weggelassen | ausführlich |

Dieselbe Seite „Projekterfahrung“ aus beiden Word-Profilen:

| Chefredaktion: zugeschnitten | Java-Architekt: nichts zuzuschneiden |
|---|---|
| ![Projekterfahrung für die Chefredaktion, drei Projekte](assets/kleist_chefredaktion.png) | ![Projekterfahrung für den Java-Architekten, alle fünf Projekte](assets/kleist_java_architekt.png) |

## Was daran zu sehen ist

- **Jede Aussage ist begründet.** Das Werkzeug nennt zu jedem Treffer den Grund und zu
  jeder Lücke, warum sie eine ist.
- **Zuschneiden heißt auswählen, nicht umdichten.** Projekte erscheinen ausführlich, gekürzt
  oder gar nicht. Das Profil selbst bleibt unverändert ([ADR-015](adr/ADR-015-projektauswahl-im-dialog.md)).
- **Ohne Treffer wird nichts zurechtgebogen.** Belegt kein Projekt eine Anforderung, gibt es
  keinen Maßstab zum Kürzen. Das Profil bleibt vollständig, und die Empfehlung lautet: lassen.
- **Was kein Programm entscheiden sollte, bleibt beim Menschen.** Ob anderthalb Jahre als
  Herausgeber für „mindestens 3 Jahre Berufserfahrung“ reichen, muss Kleist selbst beurteilen.

Fachbegriffe aus dem Journalismus kennt der Knowledge Layer nicht, er ist auf IT ausgelegt.
Sie zählen deshalb nur, wenn sie wörtlich im Profil stehen.

## Selbst ausprobieren

Ohne API-Key, nach dem [Setup](kochbuch.md):

```powershell
python scripts/advise.py data/example/kleist.profile data/example/kleist_chefredaktion.req
python scripts/advise.py data/example/kleist.profile data/example/kleist_java_architekt.req

python scripts/generate.py data/example/kleist.profile data/example/kleist_chefredaktion.req `
    --format word --template data/example/kleist_vorlage.docx -o profil_kleist.docx
```

`kleist_vorlage.docx` ist die Standardvorlage, nur heißt der Abschnitt „IT-Know-How“ dort
„Fachwissen“. Zu jeder `.req` liegt der Ausschreibungstext als `.txt` daneben. Die beiden
`.req`-Dateien sind von Hand geschrieben; `scripts/extract.py` erzeugt sie sonst über die Claude API.
