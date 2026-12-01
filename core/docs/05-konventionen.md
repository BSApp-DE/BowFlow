# Kern 5 · Konventionen

## Namen und Formate

- Feldnamen `snake_case`, Enum-Werte `UPPER_SNAKE_CASE`, Pfade `kebab-case`, alles Englisch.
- Gruppennamen `kebab-case` (`competition-plan`), Objektnamen `snake_case` (`official_section`).
- Benachrichtigungs-Typen: `<objekt>.updated` oder `<objekt>.deleted` mit dem Objektnamen in `snake_case`.
- IDs sind opake Zeichenketten der Verwaltungs-App (höchstens 64 Zeichen). Nie parsen, nie annehmen, dass sie Zahlen sind.
- Natürliche Schlüssel (zum Beispiel Scheibennummer, Abschnittsnummer) sind Ganzzahlen und gehören zur Gruppe.
- Zeitstempel: ISO 8601 mit Zeitzone. Datum: `YYYY-MM-DD`.
- Unbekannte Felder, unbekannte Benachrichtigungs-Typen und unbekannte Gruppen im Katalog ignorieren Empfänger.
- Basis-Pfad: `{base_url}/bowflow/v1`. `{base_url}` ist die Adresse der Verwaltungs-App, also `https://<host>`. Der Wettkampf steckt im Pfad: `/events/{event_id}/...`.

## Schlüsselfelder im Pfad und im Objekt

Ein Objekt trägt seine Schlüsselfelder (zum Beispiel `scoresheet_id`, `section_number`) auch im Inhalt, weil es in Webhooks und im Snapshot ohne Pfad vorkommt. Beim Schreiben (`PUT`) müssen diese Felder im Inhalt **gleich den Werten im Pfad** sein. Weichen sie ab, lehnt die Verwaltungs-App mit `422 VALIDATION_FAILED` ab und speichert nichts.

## Erweiterungsfelder

Ein Objekt, das offen für Zusatzinformationen ist, hat ein optionales Feld `extensions` (ein Objekt). Welche Schlüssel es gibt, definiert eine [Gruppe](02-gruppen.md). Wer einen Schlüssel nicht kennt, ignoriert ihn und gibt ihn beim Schreiben unverändert weiter, wenn er das Objekt als Ganzes zurückschreibt.

## Fehler

HTTP-Status plus Körper `{ "code": "...", "message": "..." }` ([Schema](../schemas/problem.schema.json)).

| Status | Code | Bedeutung |
|---|---|---|
| 401 | `JOIN_CODE_INVALID` | Beitrittscode ungültig, abgelaufen oder benutzt (nur beim Beitritt) |
| 401 | `UNAUTHORIZED` | Token fehlt, ist ungültig, abgelaufen oder wurde von der Verwaltungs-App getrennt |
| 403 | `GROUP_NOT_GRANTED` | Die Gruppe des Objekts oder Snapshots ist der App nicht gewährt |
| 403 | `FORBIDDEN` | Objekt ist nur lesbar, oder die Gruppe ist der App nur mit `read` gewährt |
| 403 | `OUTSIDE_TIME_WINDOW` | Aktion ist jetzt nicht erlaubt, zum Beispiel Schreiben außerhalb des Wettkampfdatums; die Verwaltungs-App darf das verlangen |
| 404 | `NOT_FOUND` | Wettkampf, Gruppe oder Objekt unbekannt oder noch nicht vorhanden |
| 422 | `VALIDATION_FAILED` | Anfrage oder Objekt entspricht nicht dem Schema, oder seine Schlüsselfelder weichen vom Pfad ab |
| 429 | `RATE_LIMITED` | Zu viele Anfragen oder Fehlversuche, später erneut versuchen |

Reihenfolge der Prüfung: Token (`401`), Wettkampf (`404`), Gruppe gewährt (`403 GROUP_NOT_GRANTED`), Zugriff (`403 FORBIDDEN`), Inhalt (`422`).

Eine App, die mitten im Wettkampf `UNAUTHORIZED` erhält, wurde getrennt oder das Token ist abgelaufen. Sie braucht einen neuen Beitrittscode.

## Versionierung

- **Kern:** Die Version steht im Pfad (`/bowflow/v1`). Innerhalb einer Hauptversion sind nur additive Änderungen erlaubt, siehe [GOVERNANCE.md](../../GOVERNANCE.md).
- **Gruppen:** Jede Gruppe hat ihre eigene Version (`version` im Katalog), siehe [Gruppen](02-gruppen.md#regeln-fur-gruppen).
