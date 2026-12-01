# Gruppe `ranking` · Rangliste

Eine allgemeine Rangliste für jede Wertungsart: Rang, Teilnehmer und benannte Spalten. Die Verwaltungs-App berechnet sie, verbundene Apps lesen und zeigen sie an, ohne die Wertungsart zu kennen.

- Version: 1 · Voraussetzt: nichts (Verweise auf Mannschaften und Startnummern sind nur Hinweise)
- Beitritt, Katalog, Webhooks und Snapshot kommen aus dem [Kern](../../core/docs/02-gruppen.md).

Pfade relativ zu `{base_url}/bowflow/v1/events/{event_id}`.

| Objekt | Pfad | Verbundene App | Schema |
|---|---|---|---|
| Rangliste | `/ranking` | lesen | [ranking](schemas/ranking.schema.json) |
| Snapshot | `/groups/ranking/snapshot` | lesen | [snapshot](schemas/snapshot.schema.json) |

## Benachrichtigungen

| Typ | Objekt | Wer löst aus |
|---|---|---|
| `ranking.updated` | Rangliste | Verwaltungs-App |

## Rangliste

Objekt `ranking`: `columns` und `rows`.

- `columns`: die Spalten in Anzeigereihenfolge, je mit `key` (Schlüssel, `snake_case`) und `label` (Anzeigetext in der Sprache der Verwaltungs-App).
- `rows`: je Teilnehmer `rank`, optional `rank_change` (positiv = Plätze gewonnen seit Tagesbeginn), `participant` und `values` (Zahl je Spalte, über den `key`).
- `participant`: `kind` (`TEAM` oder `ATHLETE`), `name` (Anzeigename) und optional `team_id` und `bib`. Eine Mannschaft hat `team_id`, ein Athlet `team_id` und `bib`, falls er einer Mannschaft zugeordnet ist.
- Die Reihenfolge der Zeilen ist die Anzeigereihenfolge. Wer Spalten nicht kennt, zeigt sie unter dem `label` an.

Die Liga füllt sie zum Beispiel mit den Spalten `match_points_won`, `match_points_lost`, `set_points_won` und `set_points_lost`, eine Meisterschaft mit Ringsumme, Zehnern und X-Wert.

## Offene Punkte

- Mehrere Ranglisten je Wettkampf (zum Beispiel je Klasse) sind noch nicht vorgesehen. Das Objekt bekäme dann einen Schlüssel im Pfad, das wäre eine neue Version.
