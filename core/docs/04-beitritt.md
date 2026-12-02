# Kern 4 · Beitritt und Absicherung

## Ablauf

```mermaid
sequenceDiagram
    autonumber
    actor VA as Veranstalter
    participant V as Verwaltungs-App
    participant A as Verbundene App

    VA->>V: Beitrittscode erzeugen
    V-->>VA: AB3K7M (30 Min., einmalig)
    VA->>A: Code und Adresse der Verwaltungs-App eintragen
    A->>V: POST /join { code, app, formats, functions, webhook_url?, link_templates? }
    V-->>A: 201 { event_id, app_id, token, expires_at, needs, granted, webhook_secret? }
    Note over A: Abgleich: Formate passen?<br/>Welche Funktionen übernehme ich?
    Note over V: Verbindungsliste zeigt dem Veranstalter<br/>denselben Abgleich
    A->>V: GET /events/ev_42/snapshot
    V-->>A: alle Objekte
```

## Der Code

- 6 Zeichen, 30 Minuten gültig, nur einmal benutzbar.
- Zeichensatz: `ABCDEFGHJKLMNPQRSTUVWXYZ23456789`, also ohne leicht verwechselbare Zeichen (`0`, `O`, `1`, `I`). Groß- und Kleinschreibung ist egal.
- Er gehört zu genau einem Wettkampf (`event`).
- Ungültig, abgelaufen oder benutzt: `401` mit `JOIN_CODE_INVALID`. Das zählt als Fehlversuch.
- Zu viele Fehlversuche: `429` mit `RATE_LIMITED`. Die Schwelle sollte hoch genug sein, weil bei Wettkämpfen viele Geräte hinter derselben Adresse sitzen.

## Anfrage

```json
{
  "code": "AB3K7M",
  "app": { "name": "SiaScore", "version": "2.3.0" },
  "device_name": "Tablet Halle",
  "formats": ["TEAM_SETS"],
  "functions": ["release", "lineup", "official-sections", "penalties", "shoot-off"],
  "webhook_url": "https://scoring.example.org/bowflow/v1/webhook",
  "link_templates": { "scoresheet": "https://scoring.example.org/score/9f2c…/{scoresheet_id}" }
}
```

- `formats`: die [Formate](02-formate-und-funktionen.md#formate), die die App versteht.
- `functions`: die [Funktionen](02-formate-und-funktionen.md#funktionen), die die App übernehmen möchte. Leer bei einer App, die nur liest.
- `device_name`, `webhook_url` und `link_templates` sind optional.

## Antwort

```json
{
  "event_id": "ev_42",
  "app_id": "app_7",
  "token": "tok_Qm3x9ZkL0pWvR2yH",
  "expires_at": "2026-11-30T23:59:59+01:00",
  "webhook_secret": "whs_8dKf1Nq5TzXc7BvA",
  "needs": {
    "formats": ["TEAM_SETS"],
    "functions": ["release", "lineup", "live-arrows", "official-sections", "penalties"]
  },
  "granted": ["release", "lineup", "official-sections", "penalties"]
}
```

- `needs`: der [Bedarf](02-formate-und-funktionen.md#bedarf-des-wettkampfs) des Wettkampfs. Er steht zu Beginn fest.
- `granted`: die Funktionen, die diese App übernimmt. Die Verwaltungs-App gewährt eine angeforderte Funktion, wenn sie im Bedarf steht. Sie darf eine Funktion zurückhalten, zum Beispiel wenn der Veranstalter sie nur einer App überlassen will.
- Der Beitritt gelingt (`201`) immer, wenn der Code gültig ist und die Anfrage dem Schema entspricht.

Bedarf und gewährte Funktionen stehen auch im [Snapshot](05-zustellung.md#abruf-snapshot), damit eine App sie nach einem Neustart wieder hat.

## Die App entscheidet

| Lage | Entscheidung der App |
|---|---|
| Alle Formate von `needs` bekannt, eigener Mindestumfang in `granted` | Arbeiten. Funktionen aus `needs`, die nicht in `granted` stehen, erledigt die Verwaltungs-App. |
| Ein Teil der Formate unbekannt | Nur Schusszettel der bekannten Formate bedienen und das anzeigen. |
| Kein Format bekannt, oder der eigene Mindestumfang fehlt | Nicht arbeiten und dem Nutzer den Grund zeigen, zum Beispiel „Dieser Wettkampf nutzt INDIVIDUAL_ENDS, diese App kann nur TEAM_SETS“. |

Die Verwaltungs-App lehnt keine App ab. Sie zeigt dem Veranstalter in ihrer Verbindungsliste den [Abgleich](02-formate-und-funktionen.md#der-abgleich): welche Formate die App kann und welche Funktionen sie übernimmt.

## Token

- Das Token gilt bis `expires_at`, mindestens bis zum Ende des Wettkampfs. Üblich ist das Ende des Folgetags.
- Das Token erlaubt das Lesen aller Objekte des Wettkampfs und das Schreiben der Objekte der gewährten Funktionen. Schreiben ohne passende Funktion ergibt `403 FORBIDDEN`.
- Die App sendet das Token bei jedem Aufruf als `Authorization: Bearer <token>`.
- Ein Widerruf ist nicht Teil der Spezifikation. Das macht die Verwaltungs-App selbst.

## Webhook-Signatur

Gilt nur für Apps, die eine `webhook_url` angegeben haben.

- Zusammen mit dem Token bekommt die App ein `webhook_secret`. Ohne `webhook_url` gibt es keins.
- Die Verwaltungs-App signiert jeden Webhook: Header `X-BowFlow-Signature: sha256=<HMAC-SHA256 des Bodys mit dem webhook_secret, hexadezimal>`.
- Die App prüft die Signatur und verwirft Webhooks ohne gültige Signatur.

## Link-Vorlagen

Beim Beitritt kann die App `link_templates` mitgeben: Vorlagen für Links mit Platzhaltern in geschweiften Klammern. Die Verwaltungs-App setzt die Platzhalter ein und nutzt die Links, zum Beispiel für einen QR-Code auf dem Schusszettel.

| Schlüssel | Platzhalter | Verwendung |
|---|---|---|
| `scoresheet` | `{scoresheet_id}` | QR-Code auf dem Schusszettel |

Das Token im Link ist Sache der App und für den Wettkampf immer gleich.
