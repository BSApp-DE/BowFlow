# Gruppe `scoresheet` · Scoresheet

Der Schusszettel: eine oder mehrere Athleten schießen eine festgelegte Zahl von Pfeilen je Abschnitt (Satz, Passe oder Serie). Die Gruppe enthält nur, was in jeder Wettkampfart gleich ist: wer schießt, und welche Pfeilwerte pro Abschnitt fallen. Alles, was die Wertung betrifft (Strafpunkte, Satzpunkte, Stechen, Summen), steht in anderen Gruppen.

- Version: 1 · Voraussetzt: [`competition-plan`](../competition-plan/README.md) (Schusszettel-IDs), [`participants`](../participants/README.md) (Startnummern)
- Beitritt, Katalog, Webhooks und Snapshot kommen aus dem [Kern](../../core/docs/02-gruppen.md).

Pfade relativ zu `{base_url}/bowflow/v1/events/{event_id}`.

Beim Schreiben müssen `scoresheet_id` und `section_number` im Objekt gleich den Werten im Pfad sein, siehe [Konventionen](../../core/docs/05-konventionen.md).

| Objekt | Pfad | Verbundene App | Schema |
|---|---|---|---|
| Meldung | `/scoresheets/{scoresheet_id}/lineup` | lesen, schreiben, löschen | [lineup](schemas/lineup.schema.json) |
| Vorläufiger Abschnitt | `/scoresheets/{scoresheet_id}/provisional-sections/{section_number}` | lesen, schreiben | [provisional-section](schemas/provisional-section.schema.json) |
| Offizieller Abschnitt | `/scoresheets/{scoresheet_id}/official-sections/{section_number}` | lesen, schreiben | [official-section](schemas/official-section.schema.json) |
| Snapshot | `/groups/scoresheet/snapshot` | lesen | [snapshot](schemas/snapshot.schema.json) |

Gemeinsame Typen (`SectionNumber`, `ArrowValue`, `SectionRingSum`) stehen in [common.schema.json](schemas/common.schema.json).

## Benachrichtigungen

| Typ | Objekt | Wer löst aus |
|---|---|---|
| `lineup.updated` | Meldung | verbundene App oder Verwaltungs-App |
| `lineup.deleted` | Meldung zurückgesetzt | verbundene App oder Verwaltungs-App |
| `provisional_section.updated` | Vorläufiger Abschnitt | verbundene App |
| `official_section.updated` | Offizieller Abschnitt | verbundene App oder Verwaltungs-App (Korrektur) |

## Link-Vorlagen

Schlüssel `scoresheet` mit dem Platzhalter `{scoresheet_id}`. Die Verwaltungs-App druckt daraus zum Beispiel den QR-Code auf den Schusszettel.

## Aufbau

- Ein **Schusszettel** (`scoresheet`) hat eine ID, die der [Wettkampfplan](../competition-plan/README.md) vergibt.
- Er hat **Athleten** in Schussreihenfolge (die Meldung) und **Abschnitte** (`section_number` ab 1). Wie viele Abschnitte es gibt und wie viele Pfeile je Athlet und Abschnitt, legt der Wettkampf fest (in der Liga der Plan).
- Ein Abschnitt enthält je Athlet die Pfeilwerte in Schussreihenfolge.

### Zwei Wahrheitsstufen bei Pfeilen

- **Vorläufig** (`provisional_section`): Der Spotter trägt Pfeil für Pfeil ein, damit Zuschauer sofort etwas sehen.
- **Offiziell** (`official_section`): Wird erst durch das Speichern des Abschnitts gültig. Mit Scoring App speichern die Schützen, ohne Scoring App bestätigt der Spotter.

Die Verwaltungs-App rechnet nur aus offiziellen Abschnitten. Wer nur anzeigt oder nur den offiziellen Stand liefert, braucht den vorläufigen Typ nicht, er gehört trotzdem zur Gruppe.

## Meldung

Objekt `lineup`: `scoresheet_id` und `athletes` mit `position` (Schussreihenfolge), `bib`, `first_name` und `last_name`.

- Ein Athlet ist über Mannschaft (steckt im Schusszettel) und `bib` eindeutig. Startnummern laufen immer ab 1 ohne Lücken.
- Zurücksetzen (`DELETE`) ist nur sinnvoll, solange noch keine Pfeile erfasst sind. Das prüft die schreibende App.
- **Ohne Meldung** gelten die Startnummern 1, 2, 3 (so viele wie `athletes_per_team` im Plan). Das gilt auch für abwesende Mannschaften.

## Vorläufiger Abschnitt

Objekt `provisional_section`: `scoresheet_id`, `section_number`, `arrows` und `closed`.

- `arrows` wächst mit jedem Pfeil: Wert 0 bis 10, `0` = Fehlschuss, `null` = noch nicht geschossen.
- Reihenfolge: die ersten Pfeile gehören dem Athleten auf Position 1, die nächsten Position 2 usw. (in der Liga 2 Pfeile je Athlet).
- `closed = true`, wenn der Spotter das Ende des Abschnitts bestätigt hat.
- Nie Grundlage für Ergebnisse. Die Verwaltungs-App rechnet nur aus offiziellen Abschnitten.
- Ob die Scoring App die vorläufigen Werte zum Vorbefüllen nutzt, entscheidet sie selbst (Einstellung der App).

## Offizieller Abschnitt

Objekt `official_section`: `scoresheet_id`, `section_number`, `athletes` (je `bib` und `arrows`) und optional `extensions`.

- Mit dem Speichern ist der Abschnitt fixiert, und die Verwaltungs-App rechnet neu.
- `extensions` trägt Zusatzfelder, die andere Gruppen definieren. Zum Beispiel definiert [`results-sets`](../results-sets/README.md) den Schlüssel `penalty_points`. Wer die Schlüssel nicht kennt, ignoriert sie.
- Ohne Scoring App schreibt die Spotter App den Abschnitt mit den Startnummern 1, 2, 3. Die richtige Zuordnung der Pfeile zu den Athleten korrigiert das Wettkampfbüro nachträglich in der Verwaltungs-App.
- Korrekturen macht die Verwaltungs-App selbst und schickt `official_section.updated` an alle Apps mit dem Scoresheet.
