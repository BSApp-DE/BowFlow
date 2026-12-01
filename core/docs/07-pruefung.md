# Kern 7 · Implementierungen prüfen

`tools/check.py` prüft, ob eine Anwendung der Spezifikation entspricht. Es gibt zwei Rollen, die unterschiedlich geprüft werden.

```bash
pip install -r tools/requirements.txt
```

## Verwaltungs-App (Liga App) prüfen

Das Tool spielt eine verbundene App. Es braucht die Adresse der Anwendung und einen Beitrittscode (einmalig, 30 Minuten gültig). Beim Beitritt fordert es alle Gruppen dieses Repos an.

```bash
python tools/check.py server --url https://liga.example.org --code AB3K7M
```

Ohne weitere Optionen werden nur Lesezugriffe geprüft, die nichts verändern:

| Bereich | Geprüft |
|---|---|
| Beitritt und Katalog | `201` mit gültiger `JoinResponse` und `webhook_secret`, Code nur einmal benutzbar, unbekannter Code ergibt `401 JOIN_CODE_INVALID`; der Katalog ist stimmig: gewährte Gruppen werden angeboten, Voraussetzungen sind angeboten und gewährt, kein höherer Zugriff als angefordert, nicht angeforderte Gruppen sind `read` mit `implied_by` |
| Absicherung | ohne oder mit falschem Token `401 UNAUTHORIZED`, unbekannter Wettkampf `404 NOT_FOUND` |
| Katalog abrufen | `GET /catalog` entspricht dem Schema, `?since=<sequence>` ergibt `304` ohne Body, andere Nummern den vollständigen Katalog |
| Snapshot je Gruppe | für jede gewährte Gruppe: entspricht dem Schema, `?since=<sequence>` ergibt `304` ohne Body, andere Nummern den vollständigen Snapshot |
| Objekte | jedes lesbare Objekt jeder gewährten Gruppe entspricht seinem Schema (oder `404 NOT_FOUND`, wenn es noch fehlt) |
| Zugriff | mit `--code3`: Eine App ohne `webhook_url` und mit nur `read` bekommt kein `webhook_secret`, kann ihre Gruppe lesen, bekommt für nicht gewährte Gruppen `403 GROUP_NOT_GRANTED` und beim Schreiben `403 FORBIDDEN` |

Mit `--write` kommen Schreibzugriffe dazu. **Nur gegen eine Entwicklungs- oder Testinstanz verwenden**, denn das Tool legt eine Meldung an und löscht sie wieder.

- `PUT` auf ein nur lesbares Objekt ergibt `403 FORBIDDEN`.
- `PUT` mit ungültigem Objekt oder abweichender Schlüsselangabe im Pfad ergibt `422 VALIDATION_FAILED`.
- `PUT`, `GET` und `DELETE` einer Meldung (Gruppe `scoresheet`) verhalten sich wie beschrieben.

Mit `--code2 <zweiter Code>` tritt das Tool ein zweites Mal bei, startet einen kleinen Empfänger für Webhooks (`--webhook-listen`, Standard `0.0.0.0:8099`; `--webhook-url` ist die Adresse, unter der die Anwendung ihn erreicht) und prüft:

- Signatur, Schema, `group`, `type`, `object` und lückenlose `sequence` je Gruppe der Benachrichtigungen
- die schreibende App bekommt keine eigene Benachrichtigung
- `?since=<sequence>` ergibt nach vollständiger Zustellung `304` (Snapshot der Gruppe)

Mit `--slow` wird zusätzlich geprüft, dass wartende Benachrichtigungen der Gruppe nach einem Snapshot dieser Gruppe verworfen werden (dauert etwa 15 Sekunden).

## Verbundene App (Scoring App, Spotter App) prüfen

Das Tool spielt die Verwaltungs-App. Es gibt Adresse und Beitrittscode aus, die du in der App einträgst.

```bash
python tools/check.py client --public-url http://192.168.1.20:8080
```

Die Adresse muss von der App aus erreichbar sein (bei einem Handy also nicht `localhost`). Geprüft wird:

- der Beitritt entspricht `JoinRequest`, die angeforderten Gruppen sind bekannt, `link_templates` passen zu den Gruppen; `webhook_url` ist optional
- die App ruft danach ihren Stand ab (mit Webhook Pflicht, ohne Webhook nur Hinweis), sendet das Token bei jedem Aufruf und ruft nur gewährte Gruppen ab
- Webhooks (nur wenn die App eine `webhook_url` angegeben hat): gültige Benachrichtigungen werden mit `2xx` quittiert, ungültige oder fehlende Signaturen abgewiesen, Duplikate, unbekannte Typen, unbekannte Gruppen und unbekannte Felder ignoriert, `catalog.updated` quittiert
- bei einer Lücke in der `sequence` einer Gruppe ruft die App den Snapshot dieser Gruppe ab
- empfangene Objekte werden nicht zurückgeschrieben

Mit `--offer ranking,scoresheet` bietet die Mock-Verwaltungs-App nur diese Gruppen an (Standard: alle). Damit lässt sich prüfen, wie die App mit fehlenden Gruppen umgeht: Fehlt eine Pflicht-Gruppe, sollte sie abbrechen und dem Nutzer den Grund zeigen. Mit `--slow` wird auch das 60-Sekunden-Sicherheitsnetz geprüft (wartet bis zu 65 s). Mit `--observe 60` beobachtet das Tool 60 Sekunden lang, was die App schreibt, während du in ihr Aktionen auslöst. Jeder `PUT` und `DELETE` wird gegen Schema und Pfad geprüft.

## Selbsttest

```bash
python tools/check.py selftest
```

Das Tool prüft sich gegen eine eingebaute Mock-Verwaltungs-App und zwei Referenz-Apps (mit und ohne Webhook). Das hilft, wenn du das Tool selbst änderst. Die Mock-Verwaltungs-App kann als Gegenstelle zum Entwickeln einer verbundenen App dienen.

## Grenzen

- Das Tool prüft nur, was von außen sichtbar ist. Ob eine App eine ungültig signierte Benachrichtigung wirklich verwirft, sieht es nur am Status (`401` ist die empfohlene Antwort).
- Berechnungen der Verwaltungs-App (Ringsummen, Satzpunkte, Rangliste) werden nicht geprüft, nur die Form der Ergebnisse.
- Das Tool kennt die Gruppen aus diesem Repo (`groups/<name>/group.yaml`). Für eine neue Gruppe gelten dieselben Prüfungen, sobald sie dort liegt. Die Zuordnung von Pfadparametern zu Objektfeldern (`scoresheet_id`, `section_number`, `team_id`) steht in `tools/bowflow_check/common.py`.
- Das Wachsen des Katalogs während des Wettkampfs lässt sich von außen nicht auslösen und wird deshalb nur bei der verbundenen App geprüft (`catalog.updated` wird quittiert).
