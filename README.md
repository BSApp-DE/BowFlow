# BowFlow

Offene Schnittstellen-Definition, über die Apps bei Bogensport-Wettkämpfen Daten austauschen, zum Beispiel Liga App, Scoring App (digitaler Schusszettel) und Spotter App (Pfeilwerte live). Die Spezifikation beschreibt den technischen Ablauf und die Objekte, die zwischen den Apps ausgetauscht werden. Namen wie Bennu und BuLiBowApp (Liga), SiaScore (Scoring) und Fawkes (Spotter) stehen nur als Beispiele.

Status: Entwurf 1.0. Arbeitstitel „BowFlow".

Online lesen: **<https://bsapp-de.github.io/BowFlow/>** mit [Dokumentation](https://bsapp-de.github.io/BowFlow/doku/) und API-Referenz (Kern und je Gruppe).

Eine Implementierung lässt sich mit `python tools/check.py` auf Konformität prüfen, siehe [Implementierungen prüfen](core/docs/07-pruefung.md).

## Aufbau: Kern und Gruppen

Die Spezifikation besteht aus einem **Kern** und **Gruppen**.

- Der **Kern** legt fest, *wie* Apps kommunizieren: Beitritt, Katalog, Token, Abruf, optionale Webhooks, Konventionen. Er gilt für jede Wettkampfart.
- Eine **Gruppe** bündelt Objekte, die fachlich zusammengehören, mit Schemas, Pfaden, Zugriffsarten und Regeln, zum Beispiel `scoresheet` (Meldung, Pfeilwerte je Abschnitt), `competition-plan`, `results-sets` oder `ranking`.

Es gibt keine Wettkampftypen wie „Liga“ oder „Meisterschaft“ im Protokoll. Ein Wettkampf ist die Menge der Gruppen, die seine Verwaltungs-App anbietet. Ein Schusszettel mit Pfeilwerten ist in jeder Wettkampfart gleich und steht deshalb in genau einer Gruppe, die alle nutzen. Beim Beitritt tauschen die Apps aus, welche Gruppen sie anbieten und brauchen. So zeigt sich sofort, ob alles, nur Teile oder nichts funktioniert.

| Gruppe | Inhalt | Voraussetzt |
|---|---|---|
| [`participants`](groups/participants/README.md) | Mannschaften und Schützen | – |
| [`competition-plan`](groups/competition-plan/README.md) | Wettkampfplan, Freigabe-Stand | `participants` |
| [`scoresheet`](groups/scoresheet/README.md) | Meldung, vorläufige und offizielle Abschnitte | `competition-plan`, `participants` |
| [`results-sets`](groups/results-sets/README.md) | Ergebnisse im Satzsystem | `scoresheet` |
| [`ranking`](groups/ranking/README.md) | Rangliste | – |
| [`knockout`](groups/knockout/README.md) | K.-o.-Runde: Stechen | `scoresheet`, `results-sets` |

Gestartet wird mit der Liga, weil es dort schon umfangreiche Software gibt, die miteinander kommunizieren soll ([Liga im Überblick](docs/00-liga-konzept.md)). Meisterschaften nutzen dieselben Gruppen und ergänzen wenige neue, siehe [Liga und Meisterschaft](docs/04-liga-und-meisterschaft.md).

## Kernidee

1. Bei jedem Wettkampf gibt es eine **Verwaltungs-App** (bei der Liga: die Liga App) und beliebig viele **verbundene Apps**.
2. Die Apps reden **nie direkt miteinander**, sondern nur mit der Verwaltungs-App. Sie speichert alle geteilten Objekte.
3. Eine verbundene App tritt mit einem 6-stelligen Code bei, meldet die **Gruppen**, die sie braucht, und bekommt ein Token sowie den **Katalog**: was der Wettkampf anbietet und was sie davon benutzen darf. Dann entscheidet die App selbst, ob sie mit allem, einem Teil oder gar nicht arbeitet.
4. Pro Gruppe ist festgelegt, welche Objekte verbundene Apps nur **lesen** oder auch **schreiben** dürfen. Es gilt der letzte Schreibzugriff.
5. **Ereignisse sind optional.** Eine App kann Änderungen per **Webhook** bekommen. Sie kann auch nur dann abrufen (Snapshot je Gruppe) und schreiben, wenn ein Nutzer es in der App auslöst.
6. Nur die Verwaltungs-App rechnet. Verbundene Apps erfassen und zeigen an.

```mermaid
flowchart LR
    S["Scoring App<br/>(Schusszettel, Kampfrichter)"]
    P["Spotter App<br/>(Pfeile live, Displays)"]
    E["Export-Dienst<br/>(ohne Webhook)"]
    L[("Verwaltungs-App<br/>bietet Gruppen an<br/>speichert alle Objekte<br/>rechnet Ergebnisse")]
    S -- "schreibt Freigabe, Meldung,<br/>offizielle Abschnitte" --> L
    P -- "schreibt vorläufige Pfeile" --> L
    L -- "Webhook: geändertes Objekt" --> S
    L -- "Webhook: geändertes Objekt" --> P
    E -. "Abruf auf Nutzeraktion" .-> L
```

## Inhalt

| Ordner / Datei | Inhalt |
|---|---|
| [core/docs/](core/docs/01-konzept.md) | Kern: [Konzept](core/docs/01-konzept.md), [Gruppen und Katalog](core/docs/02-gruppen.md), [Beitritt](core/docs/03-beitritt.md), [Zustellung](core/docs/04-zustellung.md), [Konventionen](core/docs/05-konventionen.md), [Entscheidungen](core/docs/06-entscheidungen.md) |
| [core/schemas/](core/schemas/), [core/api/openapi.yaml](core/api/openapi.yaml), [core/examples/](core/examples/) | Kern: Schemas, OpenAPI (Beitritt, Katalog, Webhook), Beispiele |
| [groups/](groups/) | Je Gruppe: README, `group.yaml`, Schemas, OpenAPI, Beispiele |
| [docs/](docs/00-liga-konzept.md) | Liga als Anwendungsbeispiel: Konzept, Wettkampftag, Varianten, Glossar, Liga und Meisterschaft |
| [GOVERNANCE.md](GOVERNANCE.md) | Wie sich die Spezifikation weiterentwickelt |
| [tools/validate.py](tools/validate.py) | Prüft Schemas, Beispiele, OpenAPI, Gruppen und Links |

Empfohlene Lesereihenfolge: Kern-Konzept, Gruppen und Katalog, Beitritt, Liga im Überblick, Wettkampftag, danach die Gruppen nach Bedarf.

## Prüfen

```bash
python tools/validate.py
```

Abhängigkeiten: `jsonschema`, `pyyaml`, `openapi-spec-validator`.

## Lizenz

MIT, siehe [LICENSE](LICENSE). Gilt für Spezifikation, Schemas, Beispiele und Werkzeuge.
