# Kern 3 · Objekte

Alle geteilten Objekte auf einer Seite, jedes mit einem Beispiel. Pfade relativ zu `{base_url}/bowflow/v1/events/{event_id}`. Vollständige Beispiele liegen in [core/examples](../examples/), die genauen Regeln in den [Schemas](../schemas/).

**Lesen** darf jede verbundene App jedes Objekt. **Schreiben** (`PUT`, bei manchen auch `DELETE`) darf eine App nur, wenn ihr die genannte Funktion gewährt ist. Die Verwaltungs-App darf alles schreiben.

| Objekt | Pfad | Schreiben mit Funktion | Formate |
|---|---|---|---|
| [Wettkampfplan](#wettkampfplan) | `/competition-plan` | – (nur Verwaltung) | alle |
| [Freigabe-Stand](#freigabe-stand) | `/state` | `release` | alle |
| [Schützenliste](#schutzenliste) | `/teams/{team_id}/roster` | – (nur Verwaltung) | `TEAM_SETS` |
| [Meldung](#meldung) | `/scoresheets/{scoresheet_id}/lineup` | `lineup` (auch `DELETE`) | `TEAM_SETS` |
| [Vorläufiger Abschnitt](#vorlaufiger-abschnitt) | `/scoresheets/{scoresheet_id}/provisional-sections/{section_number}` | `live-arrows` | alle |
| [Offizieller Abschnitt](#offizieller-abschnitt) | `/scoresheets/{scoresheet_id}/official-sections/{section_number}` | `official-sections` | alle |
| [Strafpunkte](#strafpunkte) | `/scoresheets/{scoresheet_id}/penalties/{section_number}` | `penalties` | `TEAM_SETS` |
| [Stechen](#stechen) | `/scoresheets/{scoresheet_id}/shoot-off` | `shoot-off` (auch `DELETE`) | alle |
| [Satz-Ergebnisse](#satz-ergebnisse) | `/scoresheets/{scoresheet_id}/set-result` | – (Verwaltung rechnet) | `TEAM_SETS`, `INDIVIDUAL_SETS` |
| [Ringsummen-Ergebnis](#ringsummen-ergebnis) (geplant) | `/scoresheets/{scoresheet_id}/cumulative-result` | – (Verwaltung rechnet) | `INDIVIDUAL_ENDS` |
| [Ranglisten](#ranglisten) | `/ranking` | – (Verwaltung rechnet) | alle |
| Snapshot | `/snapshot` | – | alle Objekte auf einmal, siehe [Zustellung](05-zustellung.md) |

Jede Änderung eines Objekts erzeugt die Benachrichtigung `<objekt>.updated`, jedes Löschen `<objekt>.deleted`, zum Beispiel `lineup.updated` oder `shoot_off.deleted`.

Beim Schreiben müssen die Schlüsselfelder im Objekt (`scoresheet_id`, `section_number`) gleich den Werten im Pfad sein, siehe [Konventionen](06-konventionen.md).

## Gemeinsame Bausteine

**IDs** (`id`, `athlete_id`, `scoresheet_id` …) sind Texte der Verwaltungs-App. Eine App speichert und vergleicht sie, zerlegt sie aber nie.

**Startnummer** `bib` ist Text und dient nur der Anzeige und Eingabe. Technisch zugeordnet wird immer über die `id`.

| Wettkampf | `bib` |
|---|---|
| Liga | laufende Nummer im Team: `"1"`, `"2"`, `"3"` |
| Meisterschaft | Scheibe und Position: `"12A"`, `"12B"` |

**Pfeilwert** ist Text: `"X"` (Innenzehn), `"10"` bis `"1"`, `"M"` (Fehlschuss). Groß- und Kleinschreibung ist egal (`"x"` = `"X"`), gesendet wird in Großbuchstaben. Zum Rechnen zählt X als 10 und M als 0.

**Team** (`id`, `name`) ist eine Mannschaft in der Liga und ein Verein bei der Meisterschaft.

## Wettkampfplan

Objekt `competition_plan`, nur die Verwaltungs-App schreibt ihn. Er sagt, wer wann an welcher Scheibe schießt und wie die Schusszettel aussehen.

```http
GET /bowflow/v1/events/ev_42/competition-plan
```

```json
{
  "event": {
    "id": "ev_42",
    "name": "Testliga Recurve, Wettkampftag 4",
    "date": "2026-11-29",
    "series_name": "Testliga Recurve",
    "season_name": "Runde 2026",
    "location": { "name": "Schützenhaus Musterstadt", "city": "Musterstadt" }
  },
  "slots": [
    {
      "number": 1,
      "scoresheets": [
        {
          "id": "ss_101",
          "target_number": 1,
          "format": "TEAM_SETS",
          "athletes": 3,
          "sections": 5,
          "arrows_per_athlete": 2,
          "points_to_win": 6,
          "shoot_off": false,
          "opponent": "ss_102",
          "team": {
            "id": "t_1",
            "name": "SV Adler Testheim 1"
          }
        },
        {
          "id": "ss_102",
          "target_number": 2,
          "format": "TEAM_SETS",
          "athletes": 3,
          "sections": 5,
          "arrows_per_athlete": 2,
          "points_to_win": 6,
          "shoot_off": false,
          "opponent": "ss_101",
          "team": {
            "id": "t_8",
            "name": "Bogensportclub Weißtal 8"
          }
        }
      ]
    }
  ]
}
```

- `event`: `id`, `name` und `date` sind Pflicht. `series_name` (Liga oder Meisterschaft), `season_name` und `location` (`name`, `street`, `postal_code`, `city`, `info`) sind optional und für Anzeige und Berichte gedacht, zum Beispiel den Kampfrichterbericht.
- `slots`: die **Zeitslots** des Tages mit `number` und ihren Schusszetteln. In der Liga ist ein Slot ein Match, in der Quali ein Durchgang, im KO eine Runde.

Ein Schusszettel beschreibt sich selbst. Eine App baut ihr Raster aus diesen Feldern und muss nichts herleiten:

| Feld | Bedeutung |
|---|---|
| `id` | Schlüssel für alle Pfade unter `/scoresheets/{scoresheet_id}` |
| `target_number` | Scheibe. Die Position an der Scheibe (A, B …) steckt bei Einzelschützen in der `bib`. |
| `format` | `TEAM_SETS`, `INDIVIDUAL_ENDS` oder `INDIVIDUAL_SETS`, siehe [Formate](02-formate-und-funktionen.md#formate) |
| `athletes` | Schützen auf dem Schusszettel (Liga: 3, Einzel: 1) |
| `sections` | Abschnitte. Im Satzsystem höchstens so viele (Liga: 5 Sätze, ein Match kann früher entschieden sein), bei Ringsumme genau so viele |
| `arrows_per_athlete` | Pfeile je Schütze und Abschnitt (Liga: 2) |
| `points_to_win` | Satzpunkte zum Sieg. Nur und immer bei `*_SETS` (Liga: 6) |
| `shoot_off` | `true`: Bei Gleichstand wird gestochen (KO). `false`: Gleichstand bleibt unentschieden (Liga) oder es gibt keinen Gegner (Quali) |
| `opponent` | ID des gegnerischen Schusszettels. Fehlt, wenn es keinen Gegner gibt (Quali) |
| `team` oder `athlete` | Besitzer: bei `TEAM_*` die Mannschaft, bei `INDIVIDUAL_*` der Schütze |

Ein Einzelschütze steht direkt am Schusszettel, eine Schützenliste gibt es für ihn nicht:

```json
"athlete": {
  "id": "a_4711",
  "bib": "12A",
  "first_name": "Anna",
  "last_name": "Muster",
  "team": {
    "id": "v_17",
    "name": "BSC Musterstadt"
  }
}
```

`team` ist hier der Verein und optional.

**Der Plan darf sich im Laufe des Tages ändern.** Im KO ergeben sich die Paarungen erst aus den Ergebnissen: Die Verwaltungs-App ergänzt dann Slots und Schusszettel und schickt `competition_plan.updated`. Apps laden den Plan neu (per Webhook oder Abruf).

## Freigabe-Stand

Objekt `event_state`, Funktion `release`. Damit gibt der Kampfrichter Slots frei und schließt sie ab.

```http
PUT /bowflow/v1/events/ev_42/state
Authorization: Bearer <token>
Content-Type: application/json
```

```json
{
  "state": "RUNNING",
  "slot_states": [
    { "number": 1, "state": "COMPLETED" },
    { "number": 2, "state": "ACTIVE" },
    { "number": 3, "state": "LOCKED" }
  ]
}
```

- `state` ist der Tag: `PLANNED`, `RUNNING` oder `FINISHED`. `FINISHED` wird ausdrücklich gesetzt (Kampfrichter oder Veranstalter).
- `slot_states` ist je Slot `number` und `state`. Jede Nummer kommt höchstens einmal vor, höchstens ein Slot ist `ACTIVE`.

| Zustand | Bedeutung |
|---|---|
| `LOCKED` | noch nicht freigegeben. Apps zeigen den Slot an, Pfeile werden nicht angenommen. |
| `ACTIVE` | Es wird geschossen. Pfeile, Abschnitte und Strafpunkte dürfen geschrieben werden. |
| `COMPLETED` | abgeschlossen, von Hand gesetzt. Korrekturen macht danach die Verwaltungs-App, oder die Freigabe-Stelle setzt den Slot wieder auf `ACTIVE`. |

- Schreibt eine App Abschnitte oder Strafpunkte eines Slots, der nicht `ACTIVE` ist, antwortet die Verwaltungs-App mit `403 OUTSIDE_TIME_WINDOW`.
- Das Objekt wird immer als Ganzes geschrieben. Das geht gut, weil genau eine Stelle freigibt.

## Schützenliste

Objekt `roster` je Mannschaft, nur die Verwaltungs-App schreibt sie. Aus ihr wählt die Scoring App die Schützen für die Meldung.

```http
GET /bowflow/v1/events/ev_42/teams/t_5/roster
```

```json
{
  "team": { "id": "t_5", "name": "TSV Haselbach 5" },
  "members": [
    { "id": "a_501", "bib": "1", "first_name": "Uwe", "last_name": "Köhler" },
    { "id": "a_502", "bib": "2", "first_name": "Vera", "last_name": "Mayer" },
    { "id": "a_503", "bib": "3", "first_name": "Walter", "last_name": "Fuchs" }
  ]
}
```

- Jeder Schütze hat eine `id` (technischer Schlüssel) und eine `bib` (Anzeige).
- Vor- und Nachname sind getrennt, damit jede App die Anzeige selbst wählt.
- Nur bei Mannschaften. Bei Einzel-Formaten stehen die Schützen im Wettkampfplan.

## Meldung

Objekt `lineup`, Funktion `lineup`, nur bei Mannschafts-Schusszetteln. Wer schießt in welcher Reihenfolge?

```http
PUT /bowflow/v1/events/ev_42/scoresheets/ss_201/lineup
```

```json
{
  "scoresheet_id": "ss_201",
  "athletes": [
    { "position": 1, "athlete_id": "a_104", "bib": "4", "first_name": "Sofia", "last_name": "Lenz" },
    { "position": 2, "athlete_id": "a_101", "bib": "1", "first_name": "Jonas", "last_name": "Berger" },
    { "position": 3, "athlete_id": "a_103", "bib": "3", "first_name": "Murat", "last_name": "Yildiz" }
  ]
}
```

- Es werden genau so viele Schützen gemeldet, wie `athletes` am Schusszettel steht. Während des Matches wird nicht gewechselt.
- **Maßgeblich ist `athlete_id`.** `bib` und Namen stehen mit drin, damit Apps ohne Schützenliste (zum Beispiel eine Spotter App) sie anzeigen können. Bei einem Widerspruch gilt die Schützenliste.
- Zurücksetzen (`DELETE`) ist nur sinnvoll, solange noch keine Pfeile erfasst sind. Das prüft die schreibende App.
- **Ohne Meldung** gelten die ersten Schützen der Schützenliste (so viele, wie `athletes` am Schusszettel steht). Das gilt auch für abwesende Mannschaften.

## Vorläufiger Abschnitt

Objekt `provisional_section`, Funktion `live-arrows`. Das sind die Pfeile live, so wie der Spotter sie an der Scheibe sieht.

```http
PUT /bowflow/v1/events/ev_42/scoresheets/ss_203/provisional-sections/3
```

```json
{
  "scoresheet_id": "ss_203",
  "section_number": 3,
  "arrows": ["8", "9", "10", "7", null, null],
  "closed": false
}
```

- `arrows` wächst mit jedem Pfeil, **in der Reihenfolge, in der die Pfeile erfasst wurden**. Höchstens `athletes × arrows_per_athlete` Pfeile, `null` heißt noch nicht geschossen.
- Die Pfeile sind **keinem Schützen zugeordnet**, denn der Spotter sieht den Treffer, nicht den Schützen.
- `closed = true`, wenn das Ende des Abschnitts bestätigt ist.
- Ein vorläufiger Abschnitt ist nie Grundlage für Ergebnisse. Ob eine Scoring App die Werte zum Vorbefüllen nutzt, entscheidet sie selbst.

## Offizieller Abschnitt

Objekt `official_section`, Funktion `official-sections`. Das ist der unterschriebene Satz oder die unterschriebene Passe.

```http
PUT /bowflow/v1/events/ev_42/scoresheets/ss_204/official-sections/2
```

```json
{
  "scoresheet_id": "ss_204",
  "section_number": 2,
  "athletes": [
    { "athlete_id": "a_602", "arrows": ["X", "6"] },
    { "athlete_id": "a_605", "arrows": ["9", "M"] },
    { "athlete_id": "a_601", "arrows": ["8", "7"] }
  ]
}
```

- Je Schütze `athlete_id` und `arrows`, **absteigend sortiert**: X, 10, 9 … 1, M.
- **Der Abschnitt muss vollständig sein:** genau `athletes` Schützen mit je `arrows_per_athlete` Pfeilen. Ein nicht geschossener Pfeil (zum Beispiel weil ein Schütze ausgefallen ist) wird als `"M"` eingetragen. Ein unvollständiger Abschnitt wird mit `422 VALIDATION_FAILED` abgelehnt, und `null` gibt es hier nicht.
- Mit dem Speichern ist der Abschnitt gültig, und die Verwaltungs-App rechnet neu.
- Übernimmt eine Spotter App die Funktion ohne Scoring App, schreibt sie mit den Schützen aus der Meldung bzw. der Regel „ohne Meldung“. Die richtige Zuordnung korrigiert das Wettkampfbüro in der Verwaltungs-App.
- Korrekturen macht die Verwaltungs-App und schickt `official_section.updated`.

## Strafpunkte

Objekt `penalty`, Funktion `penalties`, nur in der Liga (`TEAM_SETS`). Der Mannschaft werden Ringe abgezogen, nicht einem Schützen.

```http
PUT /bowflow/v1/events/ev_42/scoresheets/ss_204/penalties/2
```

```json
{ "scoresheet_id": "ss_204", "section_number": 2, "penalty_points": 10 }
```

- `penalty_points` ist der Abzug von der Ringsumme der Mannschaft in diesem Abschnitt. In der Liga sind das derzeit Schritte von 10, praktisch fast immer 10.
- Höchstens die Ringsumme des Abschnitts (bei 55 Ringen höchstens 55), sonst antwortet die Verwaltungs-App mit `422`.
- Fehlt das Objekt, gilt 0. Zurücksetzen heißt `0` schreiben.
- Strafpunkte sind ein eigenes Objekt, damit sie beim Neuschreiben eines Abschnitts nicht verloren gehen und damit sichtbar ist, wer sie erfasst.

## Stechen

Objekt `shoot_off`, Funktion `shoot-off`, nur auf Schusszetteln mit `shoot_off = true`.

```http
PUT /bowflow/v1/events/ev_43/scoresheets/ss_102/shoot-off
```

```json
{ "scoresheet_id": "ss_102", "won": true }
```

- Erfasst wird nur der **Sieger**, keine Pfeile.
- Die Verwaltungs-App setzt den Gegner automatisch auf das Gegenteil (`won: false`). Schreiben beide Seiten, gilt der letzte Schreibzugriff.
- Fällig ist ein Stechen, wenn in den [Satz-Ergebnissen](#satz-ergebnisse) `status = SHOOT_OFF` steht.
- Übernimmt keine App die Funktion, trägt die Verwaltungs-App den Sieger ein.

## Satz-Ergebnisse

Objekt `set_result` je Schusszettel im Satzsystem, die Verwaltungs-App rechnet.

```http
GET /bowflow/v1/events/ev_42/scoresheets/ss_101/set-result
```

```json
{
  "scoresheet_id": "ss_101",
  "sets": [
    { "section_number": 1, "ring_sum": 44, "set_points": 0 },
    { "section_number": 2, "ring_sum": 39, "set_points": 0 },
    { "section_number": 3, "ring_sum": 48, "set_points": 0 }
  ],
  "set_points_total": 0,
  "status": "DECIDED",
  "outcome": "LOSS",
  "match_points": 0
}
```

| Feld | Bedeutung |
|---|---|
| `sets` | je gewertetem Satz `section_number`, `ring_sum` (nach Abzug der Strafpunkte) und `set_points` |
| `set_points_total` | Summe der Satzpunkte |
| `status` | `OPEN` (läuft), `SHOOT_OFF` (Gleichstand, Sieger des Stechens fehlt), `DECIDED` (entschieden) |
| `outcome` | `WIN`, `DRAW` oder `LOSS` aus Sicht dieses Schusszettels; `null`, solange nicht `DECIDED` |
| `match_points` | nur in der Liga: 2 / 1 / 0, sobald entschieden. Fehlt bei Meisterschaften. |

- Satzpunkte: mehr Ringe 2, gleich 1, weniger 0. Ein Satz wird erst gewertet, wenn beide Schusszettel der Begegnung ihren offiziellen Abschnitt haben.
- Entschieden ist ein Match, sobald `points_to_win` erreicht oder alle Sätze geschossen sind. Bei Gleichstand gilt `shoot_off` am Schusszettel: `false` → `DRAW`, `true` → `SHOOT_OFF`, bis der Sieger feststeht.

Beispiel im KO bei 5:5, das Stechen fehlt noch:

```json
{ "scoresheet_id": "ss_101", "sets": ["…"], "set_points_total": 5, "status": "SHOOT_OFF", "outcome": null }
```

## Ringsummen-Ergebnis

Objekt `cumulative_result` je Schusszettel für `INDIVIDUAL_ENDS` (Quali, Compound-KO über 5 Passen). Geplant sind Ringsumme je Abschnitt und gesamt, Zehner und X, dazu `status` und `outcome` wie bei den Satz-Ergebnissen. Das Objekt wird mit dem Format festgelegt.

## Ranglisten

Objekt `ranking`, die Verwaltungs-App rechnet. Ein Wettkampf kann mehrere Ranglisten haben, bei der Meisterschaft zum Beispiel eine je Klasse. Die Liga hat eine.

```http
GET /bowflow/v1/events/ev_42/ranking
```

```json
{
  "rankings": [
    {
      "id": "r_liga",
      "title": "Testliga Recurve",
      "columns": [
        { "key": "match_points", "label": "Matchpunkte" },
        { "key": "set_points", "label": "Satzpunkte" },
        { "key": "set_points_diff", "label": "Satzpunkte Differenz" }
      ],
      "rows": [
        {
          "rank": 1,
          "rank_change": 0,
          "participant": {
            "kind": "TEAM",
            "name": "Schützenverein Eichwald 3",
            "team_id": "t_3"
          },
          "values": {
            "match_points": "22:14",
            "set_points": "91:73",
            "set_points_diff": 18
          }
        },
        {
          "rank": 2,
          "rank_change": 0,
          "participant": {
            "kind": "TEAM",
            "name": "SV Schwarzwald-Bogner 7",
            "team_id": "t_7"
          },
          "values": {
            "match_points": "20:18",
            "set_points": "82:80",
            "set_points_diff": 2
          }
        }
      ]
    }
  ]
}
```

- Je Rangliste `id`, `title` (Anzeigename, zum Beispiel „Herren Recurve“), `columns` und `rows`.
- `columns`: Spalten in Anzeigereihenfolge mit `key` und `label`. Die Verwaltungs-App legt sie fest, eine App zeigt sie einfach an.
- `rows`: je Teilnehmer `rank` (gleiche Plätze sind erlaubt), optional `rank_change` (seit Tagesbeginn), `participant` und `values`.
- `participant`: `kind` (`TEAM` oder `ATHLETE`), `name`, optional `team_id`, `athlete_id` und `bib`.
- `values`: je Spalte eine Zahl oder ein Text.

## Link-Vorlagen

Schlüssel `scoresheet` mit dem Platzhalter `{scoresheet_id}`. Die Verwaltungs-App druckt daraus zum Beispiel den QR-Code auf den Schusszettel, siehe [Beitritt](04-beitritt.md#link-vorlagen).
