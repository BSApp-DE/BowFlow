# Kern 5 · Zustellung: Abruf, Schreiben und optionale Webhooks

Eine App hält ihren Stand auf einem von zwei Wegen aktuell, und sie kann beide mischen.

| Weg | Wann | Was die App braucht |
|---|---|---|
| **Abruf** | beim Start, auf Nutzeraktion („aktualisieren“), in einem Takt, den die App selbst wählt | nur das Token |
| **Webhook** | Änderungen kommen von selbst | beim Beitritt eine `webhook_url` |

Auch das **Schreiben** braucht keine Ereignisse: Eine App ruft einfach `PUT` auf, wenn ein Nutzer etwas auslöst.

## Abruf: Snapshot

`GET /events/{event_id}/snapshot` liefert alle Objekte des Wettkampfs auf einmal, dazu den Bedarf (`needs`), die gewährten Funktionen (`granted`) und die aktuelle `sequence` dieser App. Einzelne Objekte kann die App auch direkt abrufen (`GET` auf ihren Pfad).

Eine App mit Webhook ruft den Snapshot ab

1. beim Start,
2. nach jedem Verbindungsabriss,
3. wenn sie eine Lücke in der `sequence` bemerkt,
4. als Sicherheitsnetz **alle 60 Sekunden**.

Eine App ohne Webhook ruft ab, wann sie will. Sie ersetzt danach ihren Stand und merkt sich die `sequence`.

### Die `sequence`

- Sie zählt **je App**. Die Verwaltungs-App erhöht sie, sobald sich ein Objekt ändert, das diese App nicht selbst geschrieben hat.
- Sie zählt auch bei Apps ohne Webhook, damit `since` funktioniert.

### Ohne Änderung: `since` und `304`

Die App schickt ihre zuletzt verarbeitete Nummer mit: `GET /events/{event_id}/snapshot?since=130`. Ist `130` genau die aktuelle `sequence` dieser App, hat sich nichts geändert, und die Verwaltungs-App antwortet mit `304 Not Modified` ohne Body. Bei jeder anderen Nummer liefert sie den vollständigen Snapshot mit `200`.

## Webhook (optional)

### Prinzip

1. Eine verbundene App schreibt ein Objekt an die Verwaltungs-App (`PUT`).
2. Die Verwaltungs-App speichert es und schickt es per Webhook an **alle anderen** Apps mit `webhook_url`. Nicht an die App, die geschrieben hat.
3. Der Empfänger ersetzt seinen Stand durch das Objekt aus dem Webhook.
4. Apps ignorieren Typen, die sie nicht brauchen.

Ändert die Verwaltungs-App selbst etwas (Ergebnisse, Korrekturen, neue Paarungen), geht der Webhook an alle Apps.

**Regel gegen Schleifen:** Eine App schreibt einen empfangenen Stand nie zurück. Sie sendet nur, wenn ein Mensch oder ihre eigene Logik etwas ändert.

### Aufbau

```json
{
  "sequence": 118,
  "sent_at": "2026-11-29T10:14:07+01:00",
  "event_id": "ev_42",
  "type": "official_section.updated",
  "object": { "scoresheet_id": "ss_101", "section_number": 2, "...": "..." }
}
```

- `type`: `<objekt>.updated` oder `<objekt>.deleted`, siehe [Objekte](03-objekte.md).
- `sequence`: fortlaufend **je Empfänger**, beginnt bei 1. Wiederholungen derselben Benachrichtigung tragen dieselbe Nummer.
- `object`: das vollständige geänderte Objekt. Bei `*.deleted` nur die Schlüsselfelder.
- Header `X-BowFlow-Signature`, siehe [Beitritt](04-beitritt.md#webhook-signatur).

### Zustellung

- Die App antwortet mit `2xx`. Alles andere zählt als Fehler.
- Die Verwaltungs-App wiederholt nach 5 s, 30 s, 2 min, 10 min, 30 min und 1 h.
- Die Reihenfolge je Empfänger bleibt erhalten: Eine neue Benachrichtigung wartet hinter einer fehlgeschlagenen.
- Ruft die App den Snapshot ab, verwirft die Verwaltungs-App alle wartenden Benachrichtigungen dieser App mit `sequence` ≤ der `sequence` des Snapshots. Sie sind im Snapshot enthalten.
- Doppelte Zustellung ist möglich. Empfänger erkennen sie an der `sequence` und ignorieren sie.

### Lücken

Die App merkt sich die erwartete Nummer. Kommt eine höhere an, fehlt etwas: Sie ruft den Snapshot ab, ersetzt ihren Stand und setzt die erwartete Nummer auf `sequence + 1`.

- Die `sequence` im Snapshot ist die höchste Nummer, die für diese App vergeben wurde, auch wenn die Benachrichtigung noch wartet.
- Kommt eine bereits verworfene Benachrichtigung trotzdem an, ist sie ein Duplikat und wird mit `2xx` quittiert und ignoriert.

```mermaid
sequenceDiagram
    autonumber
    participant V as Verwaltungs-App
    participant P as Verbundene App

    V--)P: sequence 117 (angenommen)
    V--xP: sequence 118 (Timeout)
    V--xP: sequence 119 (wartet hinter 118)
    Note over P: nach 60 s Sicherheitsnetz
    P->>V: GET /snapshot?since=117
    V-->>P: alle Objekte, sequence 119
    Note over V: wartende 118 und 119 verworfen
    V--)P: sequence 120
    P->>V: GET /snapshot?since=120
    V-->>P: 304 Not Modified
```
