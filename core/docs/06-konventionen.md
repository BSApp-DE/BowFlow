# Kern 6 · Konventionen

## Namen und Formate

- Feldnamen `snake_case`, Enum-Werte `UPPER_SNAKE_CASE`, Pfade `kebab-case`, alles Englisch.
- Objektnamen `snake_case` (`official_section`), Funktionen `kebab-case` (`official-sections`), Formate `UPPER_SNAKE_CASE` (`TEAM_SETS`).
- Benachrichtigungs-Typen: `<objekt>.updated` oder `<objekt>.deleted`.
- IDs sind opake Zeichenketten der Verwaltungs-App (höchstens 64 Zeichen). Nie parsen, nie annehmen, dass sie Zahlen sind.
- Natürliche Schlüssel (Scheiben-, Slot- und Abschnittsnummer) sind ganze Zahlen ab 1. Die Startnummer `bib` ist Text (`"1"`, `"12A"`) und nur zur Anzeige; Schützen werden über ihre `id` zugeordnet.
- Zeitstempel: ISO 8601 mit Zeitzone. Datum: `YYYY-MM-DD`.
- Unbekannte Felder, Benachrichtigungs-Typen, Formate und Funktionen ignorieren Empfänger.
- Basis-Pfad: `{base_url}/bowflow/v1`. `{base_url}` ist die Adresse der Verwaltungs-App, also `https://<host>`. Der Wettkampf steckt im Pfad: `/events/{event_id}/...`.

## Schlüsselfelder im Pfad und im Objekt

Ein Objekt trägt seine Schlüsselfelder (zum Beispiel `scoresheet_id`, `section_number`) auch im Inhalt, weil es in Webhooks und im Snapshot ohne Pfad vorkommt. Beim Schreiben (`PUT`) müssen diese Felder **gleich den Werten im Pfad** sein. Weichen sie ab, lehnt die Verwaltungs-App mit `422 VALIDATION_FAILED` ab und speichert nichts.

## Keine Erweiterungsfelder

Es gibt kein offenes Feld für Zusatzinformationen. Was zu einem Format gehört, ist ein festes Feld oder ein eigenes Objekt (zum Beispiel die [Strafpunkte](03-objekte.md#strafpunkte)). So weiß jede App, was sie lesen und schreiben muss, und beim Neuschreiben geht nichts verloren.

## Fehler

HTTP-Status plus Körper `{ "code": "...", "message": "..." }` ([Schema](../schemas/problem.schema.json)).

| Status | Code | Bedeutung |
|---|---|---|
| 401 | `JOIN_CODE_INVALID` | Beitrittscode ungültig, abgelaufen oder benutzt (nur beim Beitritt) |
| 401 | `UNAUTHORIZED` | Token fehlt, ist ungültig, abgelaufen oder wurde getrennt |
| 403 | `FORBIDDEN` | Schreiben ohne die passende gewährte Funktion, oder das Objekt ist nur lesbar |
| 403 | `OUTSIDE_TIME_WINDOW` | Aktion ist jetzt nicht erlaubt, zum Beispiel Abschnitte oder Strafpunkte eines Slots, der nicht `ACTIVE` ist, oder Schreiben außerhalb des Wettkampfdatums |
| 404 | `NOT_FOUND` | Wettkampf oder Objekt unbekannt oder noch nicht vorhanden |
| 422 | `VALIDATION_FAILED` | Anfrage oder Objekt entspricht nicht dem Schema, oder Schlüsselfelder weichen vom Pfad ab |
| 429 | `RATE_LIMITED` | Zu viele Anfragen oder Fehlversuche, später erneut versuchen |

Reihenfolge der Prüfung: Token (`401`), Wettkampf (`404`), Funktion (`403`), Inhalt (`422`).

Eine App, die mitten im Wettkampf `UNAUTHORIZED` erhält, wurde getrennt oder das Token ist abgelaufen. Sie braucht einen neuen Beitrittscode.

## Versionierung

- Die Version der Spezifikation steht im Pfad (`/bowflow/v1`).
- Innerhalb von `v1` sind nur additive Änderungen erlaubt: neue optionale Felder, neue Objekte, neue Formate, neue Funktionen. Eine App, die ein neues Format oder eine neue Funktion nicht kennt, sieht das im [Abgleich](02-formate-und-funktionen.md#der-abgleich).
- Brechende Änderungen nur in einer neuen Hauptversion, siehe [GOVERNANCE.md](../../GOVERNANCE.md).
