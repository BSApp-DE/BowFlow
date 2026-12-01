# Kern 3 · Beitritt und Absicherung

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
    A->>V: POST /join { code, app, groups, webhook_url?, link_templates? }
    V-->>A: 201 { event_id, app_id, token, expires_at, catalog, webhook_secret? }
    Note over A: Die App prüft den Katalog und entscheidet:<br/>alles, teilweise oder nichts
    A->>V: GET /events/ev_42/groups/scoresheet/snapshot
    V-->>A: alle Objekte der Gruppe
    Note over A,V: Danach: Webhooks empfangen (falls angegeben),<br/>Snapshots abrufen, schreiben
```

## Der Code

- 6 Zeichen, 30 Minuten gültig, nur einmal benutzbar.
- Zeichensatz: `ABCDEFGHJKLMNPQRSTUVWXYZ23456789`, also ohne leicht verwechselbare Zeichen (`0`, `O`, `1`, `I`). Groß- und Kleinschreibung ist egal.
- Er gehört zu genau einem Wettkampf (`event`).
- Ungültig, abgelaufen oder benutzt: `401` mit `JOIN_CODE_INVALID`. Das zählt als Fehlversuch.
- Zu viele Fehlversuche (zum Beispiel von derselben Adresse): `429` mit `RATE_LIMITED`. Die Schwelle legt die Verwaltungs-App fest; sie sollte hoch genug sein, weil bei Wettkämpfen viele legitime Geräte hinter derselben Adresse sitzen.

## Gruppen anfordern

Die App nennt im Beitritt in `groups`, welche [Gruppen](02-gruppen.md) sie braucht:

```json
"groups": [
  { "group": "scoresheet", "version": 1, "access": "read_write", "required": true },
  { "group": "ranking", "version": 1, "access": "read" }
]
```

- `access`: `read` oder `read_write`. Die App fordert nur an, was sie wirklich braucht.
- `required`: Ob die App ohne diese Gruppe unbrauchbar ist. Die Verwaltungs-App wertet das Feld nicht aus. Es dient der App selbst, um die Antwort einzuordnen.
- Jede Gruppe kommt höchstens einmal vor. Die Liste darf leer sein, dann sieht die App nur den Katalog.
- Voraussetzungen muss die App nicht mitfordern. Sie kommen automatisch dazu.

## Antwort: der Katalog

Die Antwort enthält `catalog` ([Schema](../schemas/catalog.schema.json)):

- `offered`: alles, was der Wettkampf anbietet.
- `granted`: was diese App benutzen darf, je Gruppe mit `version` und `access`.

Die Verwaltungs-App gewährt eine angeforderte Gruppe, wenn sie sie in genau dieser Version anbietet. Den Zugriff gewährt sie so, wie angefordert, oder niedriger (`read` statt `read_write`), zum Beispiel wenn der Veranstalter der App das Schreiben nicht erlaubt. Zu jeder gewährten Gruppe kommen ihre Voraussetzungen mit `read` dazu (`implied_by` nennt die angeforderten Gruppen, die sie nach sich ziehen). Alles, was nicht verfügbar ist, fehlt in `granted`.

Der Beitritt gelingt (`201`) auch dann, wenn nicht alles verfügbar ist. **Die App entscheidet** anhand von `granted` und ihren eigenen `required`-Angaben:

| Lage | Entscheidung der App |
|---|---|
| Alle Gruppen mit dem gewünschten Zugriff gewährt | Voll arbeiten. |
| Nur `required`-Gruppen gewährt, optionale fehlen oder sind nur `read` | Mit eingeschränktem Umfang arbeiten und die Einschränkung anzeigen. |
| Eine `required`-Gruppe fehlt oder hat zu wenig Zugriff | Nicht arbeiten, dem Nutzer den Grund zeigen („Die Liga App bietet kein Scoresheet an“) und die Verbindung nicht weiter nutzen. |

Die Verwaltungs-App zeigt dem Veranstalter in ihrer Verbindungsliste, was die App angefordert hat und was gewährt wurde.

## Katalog nach dem Beitritt

Der Katalog kann wachsen, siehe [Gruppen](02-gruppen.md#der-katalog). Die App ruft ihn ab (`GET /events/{event_id}/catalog`, mit `since` und `304` wie jeder Snapshot) oder bekommt `catalog.updated` per Webhook. Eine App, die später eine Gruppe braucht, die sie beim Beitritt nicht angefordert hat, tritt mit einem neuen Code erneut bei.

## Token

- Die Verwaltungs-App gibt der App ein **Token**. Es gilt bis `expires_at` aus der Antwort, mindestens bis zum Ende des Wettkampfs. Üblich ist das Ende des Folgetags.
- Das Token trägt die gewährten Gruppen und Zugriffsarten. Die Verwaltungs-App prüft sie bei jedem Aufruf:
  - Gruppe nicht gewährt: `403` mit `GROUP_NOT_GRANTED`.
  - Schreiben, obwohl die Gruppe nur `read` hat oder das Objekt nur lesbar ist: `403` mit `FORBIDDEN`.
- Die App kann beim Beitritt einen `device_name` mitgeben (zum Beispiel „Tablet Halle“), den die Verwaltungs-App in ihrer Verbindungsliste zeigt.
- Die App sendet das Token bei jedem Aufruf als `Authorization: Bearer <token>`.
- Ein Widerruf ist nicht Teil der Spezifikation. Das macht die Verwaltungs-App selbst.

## Webhook-Signatur

Gilt nur für Apps, die eine `webhook_url` angegeben haben.

- Zusammen mit dem Token bekommt die App ein `webhook_secret`. Ohne `webhook_url` gibt es keins.
- Die Verwaltungs-App signiert jeden Webhook: Header `X-BowFlow-Signature: sha256=<HMAC-SHA256 des Bodys mit dem webhook_secret, hexadezimal>`.
- Die App prüft die Signatur und verwirft Webhooks ohne gültige Signatur.

## Link-Vorlagen

Beim Beitritt kann die App `link_templates` mitgeben: Vorlagen für Links mit Platzhaltern in geschweiften Klammern. Die Verwaltungs-App setzt die Platzhalter ein und nutzt die Links, zum Beispiel für einen QR-Code auf einem Formular.

```json
{ "scoresheet": "https://scoring.example.org/score/9f2c1d7e-0a5b-4c3e-8d2f-6b1a7c9e4f10/{scoresheet_id}" }
```

Welche Schlüssel und Platzhalter es gibt, legt die [Gruppe](02-gruppen.md) fest (`scoresheet` zum Beispiel die Gruppe `scoresheet`). Die Verwaltungs-App ignoriert Schlüssel von Gruppen, die sie der App nicht gewährt. Das Token im Link ist Sache der App und für den Wettkampf immer gleich.
