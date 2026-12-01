# Governance

Die Spezifikation wird von einem kleinen Gremium betreut, möglichst einfach und ohne Bürokratie.

- **Gremium:** je eine Person pro beteiligter App-Art (Liga, Scoring, Spotter) plus eine maintainende Person.
- **Änderungen:** Als Vorschlag (Issue oder Merge Request) mit Begründung und Beispiel. Gibt es innerhalb von 7 Tagen keinen Einspruch aus dem Gremium, wird er übernommen.
- **Kompatibilität des Kerns:** Innerhalb von `v1` nur additive Änderungen (neue optionale Felder, neue Benachrichtigungs-Typen). Empfänger ignorieren unbekannte Felder, Typen und Gruppen. Brechende Änderungen gibt es nur in einer neuen Hauptversion (`v2`), die alte Version läuft mindestens eine Saison weiter.
- **Kompatibilität einer Gruppe:** Jede Gruppe hat eine eigene Version (ganze Zahl). Ohne neue Version erlaubt: neue optionale Felder, neue Schlüssel in `extensions`. Neue Version nötig: ein neues Objekt, neue Pflichtfelder, entfernte oder umbenannte Felder, geänderte Bedeutung. Eine alte Gruppenversion läuft nach Erscheinen der neuen mindestens eine Saison weiter.
- **Neue Gruppen:** Eine neue Gruppe wird als Vorschlag mit `group.yaml`, Schemas, OpenAPI, Beispielen und README eingebracht, die Struktur steht in [core/docs/02-gruppen.md](core/docs/02-gruppen.md). Der Vorschlag nennt, welche Objekte bestehender Gruppen er wiederverwendet (`requires`), und begründet, warum die Objekte nicht in eine bestehende Gruppe gehören. Das Gremium ergänzt eine Person aus der betroffenen Wettkampfart.
- **Neue Funktionen:** Ein Vorschlag, der ein neues geteiltes Objekt einführt, enthält Schema, Beispiel und einen Eintrag in der README der Gruppe, und ist eine neue Version dieser Gruppe. `python tools/validate.py` muss grün sein.
- **Datenschutz:** Nur das Nötigste teilen (Name und Startnummer von Schützen, keine weiteren Personendaten).
