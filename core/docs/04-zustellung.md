# Kern 4 · Zustellung: Abruf, Schreiben und optionale Webhooks

Eine App hält ihren Stand auf einem von zwei Wegen aktuell. Beide gelten je [Gruppe](02-gruppen.md), und eine App kann sie mischen.

| Weg | Wann | Was die App braucht |
|---|---|---|
| **Abruf** | beim Start, auf Nutzeraktion („aktualisieren“, Seite öffnen), in einem Takt, den die App selbst wählt | nichts, nur das Token |
| **Webhook** | Änderungen kommen von selbst | beim Beitritt eine `webhook_url` |

Auch das **Schreiben** ist ein Weg, ohne Ereignisse zu brauchen: Eine App kann einfach `PUT` aufrufen, wenn ein Nutzer in der App etwas auslöst. Apps, die nur auf Nutzeraktion holen und senden, melden beim Beitritt keine `webhook_url`.

## Abruf: Snapshot je Gruppe

`GET /events/{event_id}/groups/<gruppe>/snapshot` liefert alle Objekte der Gruppe auf einmal plus die aktuelle `sequence` dieser App für die Gruppe. Das Schema legt die Gruppe fest. Die einzelnen Objekte kann die App auch direkt abrufen (`GET` auf ihren Pfad).

Eine App mit Webhook ruft den Snapshot einer Gruppe ab, die sie nutzt,

1. beim Start,
2. nach jedem Verbindungsabriss,
3. wenn sie eine Lücke in der `sequence` der Gruppe bemerkt,
4. als Sicherheitsnetz **alle 60 Sekunden**.

Eine App ohne Webhook ruft ab, wann sie will. Sie ersetzt danach ihren Stand der Gruppe und merkt sich die `sequence`.

### Die `sequence`

- Sie zählt **je App und Gruppe**. Die Verwaltungs-App erhöht sie, sobald sich ein Objekt der Gruppe ändert, das diese App nicht selbst geschrieben hat.
- Sie zählt auch bei Apps ohne Webhook, damit `since` funktioniert.
- Die Gruppe `core` (der Katalog) zählt ebenfalls.

### Ohne Änderung: `since` und `304`

Die App schickt ihre zuletzt verarbeitete Nummer mit: `GET /events/{event_id}/groups/<gruppe>/snapshot?since=130`. Ist `130` genau die aktuelle `sequence` dieser App für die Gruppe, hat sich nichts geändert, und die Verwaltungs-App antwortet mit `304 Not Modified` ohne Body. Bei jeder anderen Nummer (höher oder niedriger) liefert sie den vollständigen Snapshot mit `200`. Wiederholter Abruf kostet so im Normalfall fast keine Daten.

## Webhook (optional)

### Prinzip

1. Eine verbundene App schreibt ein Objekt an die Verwaltungs-App (`PUT`).
2. Die Verwaltungs-App speichert es und schickt es per Webhook an **alle anderen** Apps, die einen Webhook angegeben haben und denen die Gruppe gewährt ist. Nicht an die App, die geschrieben hat.
3. Der Empfänger ersetzt seinen Stand durch das Objekt aus dem Webhook.
4. Apps ignorieren Typen und Gruppen, die sie nicht brauchen.

Ändert die Verwaltungs-App selbst etwas (berechnete Ergebnisse, Korrekturen), geht der Webhook an alle Apps, die die Gruppe haben.

**Regel gegen Schleifen:** Eine App schreibt einen empfangenen Stand nie zurück. Sie sendet nur, wenn ein Mensch oder ihre eigene Logik etwas ändert.

### Aufbau

```json
{
  "group": "scoresheet",
  "sequence": 118,
  "sent_at": "2026-11-29T10:14:07+01:00",
  "event_id": "ev_42",
  "type": "official_section.updated",
  "object": { "scoresheet_id": "ss_101", "section_number": 2, "...": "..." }
}
```

- `group`: die Gruppe des Objekts. Für den Katalog ist es `core`.
- `type`: `<objekt>.updated` oder `<objekt>.deleted`. Die erlaubten Typen legt die [Gruppe](02-gruppen.md) fest, für den Katalog gilt `catalog.updated`.
- `sequence`: fortlaufend **je Empfänger und Gruppe**, beginnt bei 1. Wiederholungen derselben Benachrichtigung tragen dieselbe Nummer.
- `object`: das vollständige geänderte Objekt. Bei `*.deleted` nur die Schlüsselfelder.
- Header `X-BowFlow-Signature`, siehe [Beitritt](03-beitritt.md).

### Zustellung

- Die App antwortet mit `2xx`. Alles andere zählt als Fehler.
- Die Verwaltungs-App wiederholt nach 5 s, 30 s, 2 min, 10 min, 30 min und 1 h.
- Die Reihenfolge je Empfänger und Gruppe bleibt erhalten: Eine neue Benachrichtigung einer Gruppe wartet hinter einer fehlgeschlagenen derselben Gruppe. Andere Gruppen sind davon nicht betroffen.
- Ausnahme: Ruft die App den [Snapshot](#abruf-snapshot-je-gruppe) einer Gruppe ab, verwirft die Verwaltungs-App alle wartenden Benachrichtigungen dieser App und dieser Gruppe mit `sequence` ≤ der `sequence` des Snapshots, auch laufende Wiederholungen. Sie sind im Snapshot enthalten.
- Doppelte Zustellung ist möglich. Empfänger erkennen sie an der `sequence` (bereits gesehen) und ignorieren sie.

### Lücken und Fallback

Die App merkt sich je Gruppe die erwartete Nummer. Kommt eine höhere an, fehlt etwas: Sie ruft den Snapshot dieser Gruppe ab, ersetzt ihren Stand der Gruppe und setzt die erwartete Nummer auf `sequence + 1`.

- Die `sequence` im Snapshot ist die höchste Nummer, die für diese App und Gruppe vergeben wurde, auch wenn die Benachrichtigung noch wartet. Der Snapshot enthält mindestens den Stand aller Benachrichtigungen bis zu dieser Nummer.
- Die Verwaltungs-App erkennt die App am Token. Sobald sie den Snapshot ausliefert, verwirft sie die wartenden Benachrichtigungen der Gruppe mit `sequence` ≤ der `sequence` des Snapshots. Es müssen also nicht erst alle verpassten Benachrichtigungen nacheinander zugestellt werden.
- Kommt eine bereits verworfene Benachrichtigung trotzdem an (sie war schon unterwegs), ist sie ein Duplikat und wird mit `2xx` quittiert und ignoriert.

```mermaid
sequenceDiagram
    autonumber
    participant V as Verwaltungs-App
    participant P as Verbundene App

    V--)P: scoresheet, sequence 117 (angenommen)
    V--xP: scoresheet, sequence 118 (Timeout)
    V--xP: scoresheet, sequence 119 (wartet hinter 118)
    V--)P: ranking, sequence 41 (angenommen, andere Gruppe)
    Note over P: nach 60 s Sicherheitsnetz
    P->>V: GET /groups/scoresheet/snapshot?since=117
    V-->>P: alle Objekte der Gruppe, sequence 119
    Note over V: wartende 118 und 119 verworfen
    V--)P: scoresheet, sequence 120
    P->>V: GET /groups/scoresheet/snapshot?since=120
    V-->>P: 304 Not Modified
```
