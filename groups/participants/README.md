# Gruppe `participants` · Teilnehmer

Wer an einem Wettkampf teilnimmt: Mannschaften und ihre Schützen (Athleten). Die Gruppe ist die Grundlage für alle anderen: Plan, Schusszettel und Ranglisten verweisen auf ihre Teams und Startnummern.

- Version: 1 · Voraussetzt: nichts
- Beitritt, Katalog, Webhooks und Snapshot kommen aus dem [Kern](../../core/docs/02-gruppen.md).

Pfade relativ zu `{base_url}/bowflow/v1/events/{event_id}`.

| Objekt | Pfad | Verbundene App | Schema |
|---|---|---|---|
| Schützenliste | `/teams/{team_id}/roster` | lesen | [roster](schemas/roster.schema.json) |
| Snapshot | `/groups/participants/snapshot` | lesen | [snapshot](schemas/snapshot.schema.json) |

Gemeinsame Typen (`Team`, `Bib`) stehen in [common.schema.json](schemas/common.schema.json) und werden von anderen Gruppen genutzt.

## Benachrichtigungen

| Typ | Objekt | Wer löst aus |
|---|---|---|
| `roster.updated` | Schützenliste einer Mannschaft | Verwaltungs-App |

## Schützenliste

Objekt `roster`: `team` (`id`, `name`) und `members` mit `bib`, `first_name` und `last_name`.

- Die Liste enthält alle Schützen, die für die Mannschaft gemeldet werden können. Die Scoring App wählt daraus beim Melden die Athleten des Schusszettels aus (siehe [Scoresheet](../scoresheet/README.md)).
- Ein Schütze ist über Mannschaft und `bib` eindeutig. Es gibt keine Mitglieds-IDs. Startnummern laufen immer ab 1 ohne Lücken.
- Vor- und Nachname sind getrennte Felder, damit jede App die Anzeige nach Region wählen kann („Vorname Nachname“ oder „Nachname, Vorname“). Beide sind Pflicht.
- Nur die Verwaltungs-App schreibt die Liste, verbundene Apps lesen sie. Ändert sie sie, schickt sie `roster.updated`.
- Die Spotter App braucht die Liste nicht: Sie bekommt Namen und Startnummern mit der Meldung des Scoresheets.

## Offene Punkte

- Einzelathleten ohne Mannschaft (zum Beispiel Meisterschaften) sind noch nicht abgebildet. Dafür kommt in einer neuen Version ein Objekt `athletes` dazu, siehe [Liga und Meisterschaft](../../docs/04-liga-und-meisterschaft.md).
