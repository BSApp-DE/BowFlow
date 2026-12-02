# Kern 8 · Implementierungen prüfen

`tools/check.py` prüft, ob eine Anwendung der Spezifikation entspricht. Es gibt zwei Rollen, die unterschiedlich geprüft werden. Der Bericht des Werkzeugs ist die Grundlage für einen Antrag auf ein [Label](02-formate-und-funktionen.md#labels).

```bash
python -m venv .venv
.venv/bin/pip install -r tools/requirements.txt      # Windows: .venv\Scripts\pip
```

Unter Windows vorher `set PYTHONUTF8=1` (bzw. `$env:PYTHONUTF8 = "1"` in PowerShell), damit die Konsole die Ausgabe darstellen kann.

## Verwaltungs-App (Liga App) prüfen

Das Tool spielt eine verbundene App. Es braucht die Adresse der Anwendung und einen Beitrittscode (einmalig, 30 Minuten gültig). Beim Beitritt meldet es alle Formate und fordert alle Funktionen dieses Repos an.

```bash
python tools/check.py server --url https://liga.example.org --code AB3K7M
```

Ohne weitere Optionen werden nur Lesezugriffe geprüft, die nichts verändern:

| Bereich | Geprüft |
|---|---|
| Beitritt und Bedarf | `201` mit gültiger `JoinResponse` und `webhook_secret`, Code nur einmal benutzbar, unbekannter Code ergibt `401 JOIN_CODE_INVALID`; gewährte Funktionen stehen im Bedarf und wurden angefordert; die Funktionen im Bedarf passen zu den Formaten |
| Absicherung | ohne oder mit falschem Token `401 UNAUTHORIZED`, unbekannter Wettkampf `404 NOT_FOUND` |
| Snapshot | entspricht dem Schema, Bedarf und gewährte Funktionen sind dieselben wie beim Beitritt, `?since=<sequence>` ergibt `304` ohne Body, andere Nummern den vollständigen Snapshot |
| Objekte | jedes Objekt entspricht seinem Schema (oder `404 NOT_FOUND`, wenn es noch fehlt) |
| App ohne Funktion | mit `--code3`: Eine App ohne `webhook_url` und ohne Funktion bekommt kein `webhook_secret` und keine Funktion, kann aber den Snapshot lesen; mit `--write` ergibt Schreiben `403 FORBIDDEN` |

Mit `--write` kommen Schreibzugriffe dazu. **Nur gegen eine Entwicklungs- oder Testinstanz verwenden**, denn das Tool legt eine Meldung an und löscht sie wieder.

- `PUT` auf ein nur lesbares Objekt (Wettkampfplan) ergibt `403 FORBIDDEN`.
- `PUT /state` (Funktion `release`) mit unverändertem Objekt ergibt `200`, mit ungültigem Objekt `422 VALIDATION_FAILED`.
- `PUT` mit ungültigem Objekt oder abweichender Schlüsselangabe im Pfad ergibt `422 VALIDATION_FAILED`.
- `PUT`, `GET` und `DELETE` einer Meldung (Funktion `lineup`) verhalten sich wie beschrieben. Eine Meldung mit zu wenigen Schützen ergibt `422 VALIDATION_FAILED`.
- Ein offizieller Abschnitt in einem Slot, der nicht `ACTIVE` ist, ergibt `403 OUTSIDE_TIME_WINDOW`. Ein unvollständiger offizieller Abschnitt ergibt `422 VALIDATION_FAILED` (Funktion `official-sections`). Beide werden abgelehnt, es ändert sich nichts.

Steht eine Funktion nicht im Bedarf des Wettkampfs (zum Beispiel `lineup`), wird die zugehörige Prüfung übersprungen.

Mit `--code2 <zweiter Code>` tritt das Tool ein zweites Mal bei (ohne Funktion, mit Webhook), startet einen kleinen Empfänger für Webhooks (`--webhook-listen`, Standard `0.0.0.0:8099`; `--webhook-url` ist die Adresse, unter der die Anwendung ihn erreicht) und prüft:

- Signatur, Schema, `type`, `object` und lückenlose `sequence` der Benachrichtigungen
- die schreibende App bekommt keine eigene Benachrichtigung
- `?since=<sequence>` ergibt nach vollständiger Zustellung `304`

Mit `--slow` wird zusätzlich geprüft, dass wartende Benachrichtigungen nach einem Snapshot verworfen werden (dauert etwa 15 Sekunden).

## Verbundene App (Scoring App, Spotter App) prüfen

Das Tool spielt die Verwaltungs-App. Es gibt Adresse und Beitrittscode aus, die du in der App einträgst.

```bash
python tools/check.py client --public-url http://192.168.1.20:8080
```

Die Adresse muss von der App aus erreichbar sein (bei einem Handy also nicht `localhost`). Geprüft wird:

- der Beitritt entspricht `JoinRequest`, Formate, Funktionen und `link_templates` sind bekannt; `webhook_url` ist optional
- der Abgleich wird angezeigt: was die App übernimmt, was die Verwaltungs-App erledigt
- die App ruft danach ihren Stand ab (mit Webhook Pflicht, ohne Webhook nur Hinweis) und sendet das Token bei jedem Aufruf
- die App schreibt nur Objekte ihrer gewährten Funktionen
- Webhooks (nur mit `webhook_url`): gültige Benachrichtigungen werden mit `2xx` quittiert, ungültige oder fehlende Signaturen abgewiesen, Duplikate, unbekannte Typen und unbekannte Felder ignoriert
- bei einer Lücke in der `sequence` ruft die App den Snapshot ab
- empfangene Objekte werden nicht zurückgeschrieben

Mit `--formats` und `--functions` legst du den Bedarf der Mock-Verwaltungs-App fest (Standard: `TEAM_SETS` und alle Funktionen dazu). Damit lässt sich prüfen, wie die App mit einem anderen Wettkampf umgeht:

```bash
python tools/check.py client --formats INDIVIDUAL_ENDS                       # Format passt nicht: die App muss abbrechen
python tools/check.py client --functions release,official-sections           # Meldung macht die Verwaltung
```

Passt kein Format, prüft das Tool, dass die App nichts abruft, und erwartet, dass sie dem Nutzer den Grund zeigt. Mit `--slow` wird auch das 60-Sekunden-Sicherheitsnetz geprüft (wartet bis zu 65 s). Mit `--observe 60` beobachtet das Tool 60 Sekunden lang, was die App schreibt, während du in ihr Aktionen auslöst. Jeder `PUT` und `DELETE` wird gegen Schema, Pfad und gewährte Funktion geprüft.

## Selbsttest

```bash
python tools/check.py selftest
```

Das Tool prüft sich gegen eine eingebaute Mock-Verwaltungs-App und drei Läufe einer Referenz-App (mit Webhook, ohne Webhook, mit unpassendem Format). Das hilft, wenn du das Tool selbst änderst. Die Mock-Verwaltungs-App kann als Gegenstelle zum Entwickeln einer verbundenen App dienen. Sie setzt auch die Regeln um, die über das Schema hinausgehen:

- Abschnitte und Strafpunkte nur in einem Slot, der `ACTIVE` ist (sonst `403 OUTSIDE_TIME_WINDOW`), `section_number` höchstens `sections`
- offizielle Abschnitte vollständig und absteigend sortiert, vorläufige höchstens `athletes × arrows_per_athlete` Pfeile
- Meldung mit genau `athletes` Schützen aus der Schützenliste der Mannschaft
- Strafpunkte höchstens die Ringsumme des Abschnitts
- Stechen nur bei `shoot_off = true`. Der Gegner wird auf das Gegenteil gesetzt und alle Apps werden benachrichtigt.
- höchstens ein Slot `ACTIVE`

## Grenzen

- Das Tool prüft nur, was von außen sichtbar ist. Ob eine App eine ungültig signierte Benachrichtigung wirklich verwirft, sieht es nur am Status (`401` ist die empfohlene Antwort). Ob sie dem Nutzer den Abgleich zeigt, sieht es nicht.
- Berechnungen der Verwaltungs-App (Ringsummen, Satzpunkte, Rangliste) werden nicht geprüft, nur die Form der Ergebnisse.
- Das Tool kennt Formate, Funktionen und Objekte aus [core/spec.yaml](../spec.yaml). Die Zuordnung von Pfadparametern zu Objektfeldern (`scoresheet_id`, `section_number`, `team_id`) steht in `tools/bowflow_check/common.py`.
