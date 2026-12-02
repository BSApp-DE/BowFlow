# BowFlow

Offene Schnittstellen-Definition, über die Apps bei Bogensport-Wettkämpfen Daten austauschen, zum Beispiel Liga App, Scoring App (digitaler Schusszettel) und Spotter App (Pfeilwerte live). Die Spezifikation beschreibt den technischen Ablauf und die Objekte, die zwischen den Apps ausgetauscht werden. Namen wie Bennu und BuLiBowApp (Liga), SiaScore (Scoring) und Fawkes (Spotter) stehen nur als Beispiele.

Status: Entwurf 1.0. Arbeitstitel „BowFlow".

Online lesen: **<https://bsapp-de.github.io/BowFlow/>** mit [Dokumentation](https://bsapp-de.github.io/BowFlow/doku/) und API-Referenz.

Eine Implementierung lässt sich mit `python tools/check.py` auf Konformität prüfen, siehe [Implementierungen prüfen](core/docs/08-pruefung.md).

## Aufbau: vier Begriffe

| Begriff | Bedeutung |
|---|---|
| **Wettkampf** | Ein Wettkampftag mit genau einer Verwaltungs-App. |
| **Objekt** | Geteilte Daten: Wettkampfplan, Meldung, Abschnitte mit Pfeilwerten, Ergebnisse, Rangliste. |
| **Format** | Die Art eines Schusszettels: `TEAM_SETS` (Liga), `INDIVIDUAL_ENDS` (Einzel, Ringsumme), `INDIVIDUAL_SETS` (Einzel, Satzsystem). Die Maße (Schützen, Abschnitte, Pfeile) stehen am Schusszettel. |
| **Funktion** | Eine Aufgabe, die eine verbundene App übernimmt, zum Beispiel „Meldung erfassen“. Was keine App übernimmt, erledigt die Verwaltungs-App. |

Es gibt keine Wettkampftypen wie „Liga“ oder „Meisterschaft“ im Protokoll. Beim Beitritt nennt die Verwaltungs-App den Bedarf des Wettkampfs (Formate und Funktionen), die App nennt, was sie kann. Die App entscheidet, ob sie lauffähig ist. Labels des Gremiums zeigen Veranstaltern, welche Apps zusammenpassen.

Gestartet wird mit der Liga, weil es dort schon umfangreiche Software gibt, die miteinander kommunizieren soll ([Liga im Überblick](docs/00-liga-konzept.md)). Meisterschaften nutzen dieselben Objekte mit anderen Formaten, siehe [Liga und Meisterschaft](docs/04-liga-und-meisterschaft.md).

## Kernidee

1. Bei jedem Wettkampf gibt es eine **Verwaltungs-App** (bei der Liga: die Liga App) und beliebig viele **verbundene Apps**. Mit der Verwaltungs-App allein lässt sich jeder Wettkampf durchführen, verbundene Apps sind Erweiterungen.
2. Die Apps reden **nie direkt miteinander**, sondern nur mit der Verwaltungs-App. Sie speichert alle geteilten Objekte.
3. Eine verbundene App tritt mit einem 6-stelligen Code bei, meldet ihre **Formate** und **Funktionen** und bekommt ein Token, den **Bedarf** des Wettkampfs und die gewährten Funktionen. Dann entscheidet sie selbst, ob sie lauffähig ist.
4. **Lesen** darf jede verbundene App alles, **schreiben** nur die Objekte ihrer Funktionen. Es gilt der letzte Schreibzugriff.
5. **Ereignisse sind optional.** Eine App kann Änderungen per **Webhook** bekommen oder einfach den Snapshot abrufen, wenn ein Nutzer es auslöst.
6. Nur die Verwaltungs-App rechnet. Verbundene Apps erfassen und zeigen an.

```mermaid
flowchart LR
    S["Scoring App<br/>(Schusszettel, Kampfrichter)"]
    P["Spotter App<br/>(Pfeile live, Displays)"]
    E["Export-Dienst<br/>(ohne Webhook)"]
    L[("Verwaltungs-App<br/>speichert alle Objekte<br/>rechnet Ergebnisse<br/>erledigt alles Übrige")]
    S -- "schreibt Freigabe, Meldung,<br/>offizielle Abschnitte" --> L
    P -- "schreibt vorläufige Pfeile" --> L
    L -- "Webhook: geändertes Objekt" --> S
    L -- "Webhook: geändertes Objekt" --> P
    E -. "Abruf auf Nutzeraktion" .-> L
```

## Inhalt

| Ordner / Datei | Inhalt |
|---|---|
| [core/docs/](core/docs/01-konzept.md) | Kern: [Schnellstart](core/docs/00-schnellstart.md), [Konzept](core/docs/01-konzept.md), [Formate und Funktionen](core/docs/02-formate-und-funktionen.md), [Objekte](core/docs/03-objekte.md), [Beitritt](core/docs/04-beitritt.md), [Zustellung](core/docs/05-zustellung.md), [Konventionen](core/docs/06-konventionen.md), [Entscheidungen](core/docs/07-entscheidungen.md), [Prüfen](core/docs/08-pruefung.md) |
| [core/spec.yaml](core/spec.yaml) | Formate, Funktionen und Objekte, maschinenlesbar |
| [core/schemas/](core/schemas/), [core/api/openapi.yaml](core/api/openapi.yaml), [core/examples/](core/examples/) | Schemas, OpenAPI (erzeugt aus `spec.yaml`), Beispiele |
| [docs/](docs/00-liga-konzept.md) | Liga als Anwendungsbeispiel: Konzept, Wettkampftag, Varianten, Glossar, Liga und Meisterschaft |
| [GOVERNANCE.md](GOVERNANCE.md) | Wie sich die Spezifikation weiterentwickelt, Labels |
| [tools/](tools/) | `validate.py` prüft die Spezifikation, `check.py` prüft Implementierungen, `make_openapi.py` und `make_examples.py` erzeugen OpenAPI und Beispiele |

Empfohlene Lesereihenfolge: wer eine App anbinden will, beginnt mit dem [Schnellstart](core/docs/00-schnellstart.md). Sonst: Konzept, Formate und Funktionen, Objekte, Beitritt, Liga im Überblick, Wettkampftag.

## Prüfen

```bash
python tools/validate.py
```

Abhängigkeiten: `jsonschema`, `pyyaml`, `openapi-spec-validator`.

## Lizenz

MIT, siehe [LICENSE](LICENSE). Gilt für Spezifikation, Schemas, Beispiele und Werkzeuge.
