# Liga 1 · Ablauf eines Wettkampftags

Beispiel mit Liga App (L), Scoring App (S) und Spotter App (P). Die Liga App ist die Verwaltungs-App und bietet für den Ligawettkampf diese [Gruppen](../core/docs/02-gruppen.md) an: [`participants`](../groups/participants/README.md), [`competition-plan`](../groups/competition-plan/README.md), [`scoresheet`](../groups/scoresheet/README.md), [`results-sets`](../groups/results-sets/README.md) und [`ranking`](../groups/ranking/README.md) (im KO-Modus zusätzlich [`knockout`](../groups/knockout/README.md)). Jeder Pfeil zwischen Apps läuft über die Liga.

## Vorbereitung

```mermaid
sequenceDiagram
    autonumber
    actor VA as Veranstalter
    participant L as Liga App
    participant S as Scoring App
    participant P as Spotter App

    VA->>L: Wettkampftag anlegen, Wettkampfplan pflegen
    VA->>S: Beitrittscode eingeben
    S->>L: POST /join (Gruppen, Webhook-URL, URL-Vorlage für QR-Codes)
    L-->>S: Token, Katalog, Webhook-Geheimnis
    VA->>P: Beitrittscode eingeben
    P->>L: POST /join (Gruppen, Webhook-URL)
    L-->>P: Token, Katalog, Webhook-Geheimnis
    Note over S,P: Jede App prüft den Katalog: alles, teilweise oder nichts
    S->>L: GET /groups/…/snapshot je Gruppe
    P->>L: GET /groups/…/snapshot je Gruppe
    L->>L: QR-Codes aus der URL-Vorlage auf Schusszettel drucken
    Note over S,P: Alle Matches stehen auf LOCKED
```

## Freigabe und Meldung

```mermaid
sequenceDiagram
    autonumber
    actor KR as Kampfrichter
    actor SC as Scorer
    participant S as Scoring App
    participant L as Liga App
    participant P as Spotter App

    SC->>S: QR-Code des Schusszettels scannen
    KR->>S: Match 1 freigeben
    S->>L: PUT /state (Match 1 ACTIVE)
    L--)P: event_state.updated
    SC->>S: 3 Athleten melden und bestätigen
    S->>L: PUT /scoresheets/ss_101/lineup
    L--)P: lineup.updated
    Note over P: Display zeigt die gemeldeten Schützen
    opt Meldung falsch
        KR->>S: Meldung zurücksetzen
        S->>L: DELETE /scoresheets/ss_101/lineup
        L--)P: lineup.deleted
    end
```

## Ein Satz (Abschnitt)

```mermaid
sequenceDiagram
    autonumber
    actor SP as Spotter
    actor SC as Scorer
    participant S as Scoring App
    participant L as Liga App
    participant P as Spotter App

    loop jeder Pfeil
        SP->>P: Pfeilwert eintippen
        P->>L: PUT /scoresheets/ss_101/provisional-sections/2 (arrows wächst)
        L--)S: provisional_section.updated
        Note over P: Display zeigt den Pfeil sofort
    end
    SP->>P: Satzende bestätigen (closed = true)
    Note over SC: Pfeile an der Scheibe werten
    SC->>S: Pfeile athletenbezogen eintragen und speichern
    S->>L: PUT /scoresheets/ss_101/official-sections/2
    L--)P: official_section.updated
    Note over L: Wartet, bis beide Mannschaften der Begegnung gespeichert haben
    L->>L: Ringsummen, Satzpunkte, Matchstand, Tabelle berechnen
    L--)S: set_result.updated
    L--)P: set_result.updated
    L--)S: ranking.updated
    L--)P: ranking.updated
    Note over S,P: Handys und Displays zeigen Satzsumme und Satzpunkte
```

Strafpunkte trägt der Kampfrichter in der Scoring App ein. Sie gehen als `extensions.penalty_points` mit dem offiziellen Abschnitt an die Liga (Erweiterungsfeld der Gruppe [`results-sets`](../groups/results-sets/README.md)).

## Nächstes Match und Tagesende

```mermaid
sequenceDiagram
    autonumber
    actor KR as Kampfrichter
    participant S as Scoring App
    participant L as Liga App
    participant P as Spotter App

    Note over S: Alle Begegnungen des Matches entschieden
    S->>L: PUT /state (Match 1 COMPLETED)
    KR->>S: Match 2 freigeben
    S->>L: PUT /state (Match 2 ACTIVE)
    L--)P: event_state.updated
    Note over KR,P: Wiederholt, bis alle Matches des Spielplans geschossen sind
    KR->>S: Wettkampftag abschließen
    S->>L: PUT /state (FINISHED)
    L--)P: event_state.updated
    L->>L: Tag abschließen
    P->>P: Displays auf Rangliste
```

## Stechen (nur Modus `KNOCKOUT`)

```mermaid
sequenceDiagram
    autonumber
    actor KR as Kampfrichter
    participant S as Scoring App
    participant L as Liga App
    participant P as Spotter App

    L--)S: set_result.updated (shoot_off_pending = true)
    L--)P: set_result.updated (shoot_off_pending = true)
    Note over KR: Stechen wird geschossen
    KR->>S: Sieger des Stechens eintragen
    S->>L: PUT /scoresheets/ss_101/shoot-off { won: true }
    L--)P: shoot_off.updated
    L->>L: Match entscheiden, Rangliste berechnen
    L--)S: set_result.updated (decided = true)
    L--)P: set_result.updated (decided = true)
    Note over S: Match darf jetzt COMPLETED werden
```

Im Modus `LEAGUE` entfällt das Stechen: Bei 5:5 nach allen Sätzen ist das Match unentschieden und sofort entschieden.

## Korrektur

```mermaid
sequenceDiagram
    autonumber
    actor WB as Wettkampfbüro
    participant L as Liga App
    participant S as Scoring App
    participant P as Spotter App

    WB->>L: Schusszettel korrigieren
    L->>L: Abschnitt speichern, neu berechnen
    L--)S: official_section.updated
    L--)P: official_section.updated
    L--)S: set_result.updated
    L--)P: set_result.updated
    L--)S: ranking.updated
    L--)P: ranking.updated
```

Eine App, die keine Webhooks bekommt, sieht die Korrektur beim nächsten Abruf des Snapshots der Gruppe.
