# Gruppe `competition-plan` · Wettkampfplan

Der Ablauf eines Wettkampftags: welche Matches (Zeitslots) es gibt, welche Schusszettel in ihnen liegen, welche Regeln gelten, und welches Match gerade freigegeben ist.

- Version: 1 · Voraussetzt: [`participants`](../participants/README.md) (Teams im Plan)
- Beitritt, Katalog, Webhooks und Snapshot kommen aus dem [Kern](../../core/docs/02-gruppen.md).

Pfade relativ zu `{base_url}/bowflow/v1/events/{event_id}`.

| Objekt | Pfad | Verbundene App | Schema |
|---|---|---|---|
| Wettkampfplan | `/competition-plan` | lesen | [competition-plan](schemas/competition-plan.schema.json) |
| Freigabe-Stand | `/state` | lesen, schreiben | [event-state](schemas/event-state.schema.json) |
| Snapshot | `/groups/competition-plan/snapshot` | lesen | [snapshot](schemas/snapshot.schema.json) |

## Benachrichtigungen

| Typ | Objekt | Wer löst aus |
|---|---|---|
| `competition_plan.updated` | Wettkampfplan | Verwaltungs-App |
| `event_state.updated` | Freigabe-Stand | verbundene App oder Verwaltungs-App |

## Wettkampfplan

Objekt `competition_plan`. Wettkampftag (`event`: `id`, `name`, `date`; optional `league_name`, `season_name` und `location` mit `name`, `street`, `postal_code`, `city`, `info`), Regeln (`rules`) und die Matches mit ihren Schusszettel-Einträgen: `id` des Schusszettels, `target_number`, `team` (`id`, `name`).

- Ort und Namen sind für Berichte gedacht, zum Beispiel für den Kampfrichterbericht der Scoring App (Ort, Liga, Veranstaltung, Datum).
- Begegnungen sind nicht eigens modelliert: Scheibe 1 gegen 2, 3 gegen 4 usw. innerhalb eines Matches.
- Ein Match hat 4, 6 oder 8 Schusszettel. Wie viele Matches es gibt, steht im Plan.
- `rules`: `mode`, `sets_per_match`, `athletes_per_team`, `arrows_per_athlete_per_set`, `points_to_win`. Sie beschreiben das Satzsystem, das [`results-sets`](../results-sets/README.md) auswertet.
- `mode`: `LEAGUE` (bei 5:5 nach allen Sätzen unentschieden) oder `KNOCKOUT` (bei Satzgleichstand wird gestochen, siehe [`knockout`](../knockout/README.md)).
- Heim und Gast gibt es nicht, die Scheibennummer genügt.

## Freigabe-Stand

Objekt `event_state`: `state` (`PLANNED`, `RUNNING`, `FINISHED`) und `match_states`, eine Liste mit `number` (Match-Nummer) und `state` (`LOCKED`, `ACTIVE`, `COMPLETED`) je Match.

- Jede Match-Nummer kommt höchstens einmal vor. Es ist immer höchstens ein Match `ACTIVE`. Das freigegebene Match ist das mit diesem Wert; ist keines `ACTIVE`, ist keines freigegeben.
- `FINISHED` setzt der Kampfrichter bzw. Veranstalter ausdrücklich. Die Verwaltungs-App braucht aktuell nur diesen Wert, die übrigen Felder dienen z. B. einer Liveanzeige.
- Prüfungen wie „nur am Wettkampftag freigeben“ sind Sache der schreibenden App.
- Schreiben darf, wer die Gruppe mit `read_write` hat. Eine App, die nur anzeigt, fordert `read` an.

## Offene Punkte

- Die `rules` sind auf das Satzsystem zugeschnitten. Für andere Wertungsarten (Passen, Serien) werden sie in einer neuen Version verallgemeinert, siehe [Liga und Meisterschaft](../../docs/04-liga-und-meisterschaft.md).
