# Governance

Die Spezifikation wird von einem kleinen Gremium betreut, möglichst einfach und ohne Bürokratie.

- **Gremium:** je eine Person pro beteiligter App-Art (Liga, Scoring, Spotter) plus eine maintainende Person.
- **Änderungen:** Als Vorschlag (Issue oder Merge Request) mit Begründung und Beispiel. Gibt es innerhalb von 7 Tagen keinen Einspruch aus dem Gremium, wird er übernommen.
- **Kompatibilität:** Innerhalb von `v1` nur additive Änderungen: neue optionale Felder, neue Objekte, neue Formate, neue Funktionen, neue Benachrichtigungs-Typen. Empfänger ignorieren Unbekanntes. Brechende Änderungen (entfernte oder umbenannte Felder, neue Pflichtfelder, geänderte Bedeutung) gibt es nur in einer neuen Hauptversion (`v2`), die alte Version läuft mindestens eine Saison weiter.
- **Neue Formate:** Ein neues Format braucht es nur, wenn sich ändert, wem ein Schusszettel gehört oder wie gewertet wird. Andere Pfeil- oder Passenzahlen sind Daten und kein neues Format. Der Vorschlag enthält das Ergebnis-Objekt, Schemas, Beispiele und begründet, warum ein bestehendes Format nicht reicht. Das Gremium ergänzt eine Person aus der betroffenen Wettkampfart.
- **Neue Funktionen und Objekte:** Ein Vorschlag enthält den Eintrag in [core/spec.yaml](core/spec.yaml), Schema, Beispiel, die neu erzeugte OpenAPI (`python tools/make_openapi.py`) und die Beschreibung in [core/docs/03-objekte.md](core/docs/03-objekte.md) und [core/docs/02-formate-und-funktionen.md](core/docs/02-formate-und-funktionen.md). `python tools/validate.py` muss grün sein.
- **Labels:** Einreichen kann jeder, der eine App entwickelt, mit dem Bericht von `python tools/check.py` für eine bestimmte Version der App. Das Gremium prüft und vergibt das Label, zum Beispiel „BowFlow Verwaltung · TEAM_SETS“ oder „BowFlow App · TEAM_SETS · Freigabe, Meldung, offizielle Abschnitte“. Ein Label gilt für die geprüfte Hauptversion der App. Vergebene Labels stehen in einer öffentlichen Liste. Den Namen „BowFlow“ darf eine App nur zusammen mit ihrem Label führen.
- **Datenschutz:** Nur das Nötigste teilen (Name und Startnummer von Schützen, keine weiteren Personendaten).
