# Schnellstart: eine App anbinden

Diese Seite reicht, um eine verbundene App (zum Beispiel eine Scoring App oder eine Anzeige) an eine BowFlow-Verwaltungs-App anzubinden. Die Einzelheiten stehen in den Kapiteln des Kerns.

## 1. Was baue ich?

Entscheide zwei Dinge:

- **Welche Formate versteht meine App?** Für die Liga ist das `TEAM_SETS`. Siehe [Formate](02-formate-und-funktionen.md#formate).
- **Welche Funktionen übernimmt meine App?** Zum Beispiel `lineup` und `official-sections`. Eine reine Anzeige übernimmt keine. Siehe [Funktionen](02-formate-und-funktionen.md#funktionen).

Alles, was deine App nicht übernimmt, erledigt die Verwaltungs-App. Du musst also nicht alles können.

## 2. Beitreten

Der Veranstalter gibt dir die Adresse der Verwaltungs-App und einen 6-stelligen Code.

```http
POST https://liga.example.org/bowflow/v1/join
Content-Type: application/json

{
  "code": "AB3K7M",
  "app": { "name": "MeineApp", "version": "1.0.0" },
  "formats": ["TEAM_SETS"],
  "functions": ["lineup", "official-sections"]
}
```

Die Antwort enthält `token`, `event_id`, den Bedarf des Wettkampfs (`needs`) und deine gewährten Funktionen (`granted`). Details: [Beitritt](04-beitritt.md).

## 3. Prüfen, ob es passt

Diesen Schritt nie auslassen:

1. Steht in `needs.formats` ein Format, das deine App nicht kann? Dann zeige das dem Nutzer. Kann sie keines davon, brich ab.
2. Fehlt in `granted` eine Funktion, ohne die deine App keinen Sinn ergibt? Dann zeige das und brich ab.
3. Zeige dem Nutzer, welche Funktionen deine App übernimmt und welche die Verwaltungs-App erledigt.

## 4. Daten holen

```http
GET https://liga.example.org/bowflow/v1/events/ev_42/snapshot
Authorization: Bearer <token>
```

Der Snapshot enthält alle Objekte. Jeder Schusszettel im Wettkampfplan nennt sein Format und seine Maße (`athletes`, `sections`, `arrows_per_athlete`). Daraus baust du dein Raster. Hole den Snapshot erneut, wenn der Nutzer aktualisiert, oder in einem festen Takt. Mit `?since=<sequence>` bekommst du `304`, wenn sich nichts geändert hat.

## 5. Schreiben

```http
PUT https://liga.example.org/bowflow/v1/events/ev_42/scoresheets/ss_101/official-sections/2
Authorization: Bearer <token>
Content-Type: application/json

{ "scoresheet_id": "ss_101", "section_number": 2,
  "athletes": [ { "athlete_id": "a_104", "arrows": ["X", "9"] },
                { "athlete_id": "a_101", "arrows": ["10", "8"] },
                { "athlete_id": "a_103", "arrows": ["9", "M"] } ] }
```

Pfeilwerte sind Text (`"X"`, `"10"` bis `"1"`, `"M"`), absteigend je Schütze. Die `athlete_id` steht in der Meldung des Schusszettels.

Du darfst nur die Objekte deiner gewährten Funktionen schreiben, siehe [Objekte](03-objekte.md). Die Ergebnisse rechnet die Verwaltungs-App, hole sie danach mit dem Snapshot.

## 6. Optional: Webhooks

Willst du Änderungen sofort bekommen, gib beim Beitritt eine `webhook_url` an. Dann gelten zusätzliche Regeln (Signatur prüfen, Lücken erkennen, alle 60 Sekunden abrufen), siehe [Zustellung](05-zustellung.md). Für den Anfang geht es ohne.

## 7. Prüfen und Label

Teste deine App mit `python tools/check.py client`, siehe [Implementierungen prüfen](08-pruefung.md). Mit dem Bericht kannst du beim Gremium ein [Label](02-formate-und-funktionen.md#labels) beantragen. Erst mit Label darf deine App „BowFlow“ auf sich schreiben.
