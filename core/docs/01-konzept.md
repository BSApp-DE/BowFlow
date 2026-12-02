# Kern 1 · Konzept

BowFlow beschreibt, wie Apps bei einem Bogensport-Wettkampf Daten austauschen. Das ganze Modell kommt mit vier Begriffen aus: **Wettkampf**, **Objekt**, **Format** und **Funktion**.

## Teilnehmer

| Teilnehmer | Aufgabe |
|---|---|
| **Verwaltungs-App** | Gibt es bei jedem Wettkampf genau einmal. Sie führt den Wettkampf, speichert alle geteilten Objekte, rechnet Ergebnisse und verteilt Änderungen. Mit ihr allein lässt sich jeder Wettkampf durchführen. Bei einem Ligawettkampf ist das die Liga App (Beispiele: Bennu, BuLiBowApp). |
| **Verbundene App** | Jede andere App, zum Beispiel eine Scoring App (SiaScore) oder eine Spotter App (Fawkes). Sie ist eine **Erweiterung**: Sie übernimmt Aufgaben, die sonst die Verwaltungs-App erledigt, und macht sie einfacher. Eine App kann mehrere Aufgaben vereinen. |

Es gibt keine festen Rollen für verbundene Apps. Was eine App tut, ergibt sich aus den Funktionen, die sie übernimmt.

## Die vier Begriffe

| Begriff | Bedeutung | Mehr dazu |
|---|---|---|
| **Wettkampf** (`event`) | Ein Wettkampftag mit einer Verwaltungs-App. Beitritt, Token, Objekte und Benachrichtigungen gelten immer für genau einen Wettkampf. | unten |
| **Objekt** | Ein Stück geteilter Daten, zum Beispiel der Wettkampfplan, eine Meldung oder ein Abschnitt eines Schusszettels. | [Objekte](03-objekte.md) |
| **Format** | Die Art eines Schusszettels: Mannschaft oder Einzel, Satzsystem oder Ringsumme. Die Maße (Schützen, Abschnitte, Pfeile) stehen als Zahlen am Schusszettel. | [Formate und Funktionen](02-formate-und-funktionen.md) |
| **Funktion** | Eine Aufgabe, die eine verbundene App übernimmt, zum Beispiel „Meldung erfassen“. Wer eine Funktion übernimmt, darf die zugehörigen Objekte schreiben. | [Formate und Funktionen](02-formate-und-funktionen.md#funktionen) |

## Grundregeln

1. **Alles läuft über die Verwaltungs-App.** Verbundene Apps reden nie direkt miteinander.
2. **Die Verwaltungs-App ist immer der Rückfall.** Jede Funktion, die keine verbundene App übernimmt, erledigt die Verwaltungs-App selbst. Fehlt eine App, wird es umständlicher, aber der Wettkampf geht weiter.
3. **Objekte statt Befehle.** Apps tauschen Objekte aus. Jede Änderung ist ein neuer Stand des Objekts.
4. **Lesen darf jede verbundene App alles.** Schreiben darf sie nur die Objekte der Funktionen, die ihr gewährt sind.
5. **Letzter Schreibzugriff gilt.** Es gibt keine Versionsnummern an Objekten. Ob die Verwaltungs-App eine Funktion mehreren Apps oder nur einer gewährt, entscheidet sie selbst.
6. **Nur die Verwaltungs-App rechnet.** Verbundene Apps erfassen und zeigen an.
7. **Der Bedarf steht zu Beginn fest.** Beim Beitritt sagt die Verwaltungs-App, welche Formate und Funktionen der Wettkampf heute nutzt. Das ändert sich während des Wettkampfs nicht.
8. **Die verbundene App entscheidet**, ob sie lauffähig ist. Die Verwaltungs-App lehnt keine App ab, sie zeigt dem Veranstalter aber, was die App übernimmt und was nicht.
9. **Ereignisse sind optional.** Eine App kann Änderungen per Webhook bekommen oder einfach abrufen, wenn ein Nutzer es auslöst. Siehe [Zustellung](05-zustellung.md).

```mermaid
flowchart LR
    S["Scoring App<br/>Funktionen: Freigabe, Meldung,<br/>offizielle Abschnitte"]
    P["Spotter App<br/>Funktion: Pfeile live"]
    E["Anzeige-App<br/>keine Funktion, nur lesen"]
    L[("Verwaltungs-App<br/>speichert alle Objekte<br/>rechnet Ergebnisse<br/>erledigt alles Übrige")]
    S -- schreibt --> L
    P -- schreibt --> L
    L -- "Webhook (optional)" --> S
    L -- "Webhook (optional)" --> P
    E -. "Abruf" .-> L
```

## Wettkampf (`event`)

Der Wettkampf ist die Klammer für alles. Was er heute braucht, ergibt sich aus seinem Plan: welche Formate die Schusszettel haben und welche Funktionen überhaupt vorkommen (zum Beispiel ein Stechen nur, wenn ein Schusszettel `shoot_off = true` hat). Einen Wettkampftyp wie „Liga“ oder „Meisterschaft“ kennt das Protokoll nicht.

## Mehrere Wettkämpfe

Eine verbundene App kann gleichzeitig an mehreren Wettkämpfen teilnehmen, auch bei verschiedenen Verwaltungs-Apps. Sie tritt jedem Wettkampf einzeln bei (eigener Code, eigenes Token) und hält die Verbindungen getrennt.

## Labels

Ob zwei Apps zusammenpassen, soll ein Veranstalter ohne Technikwissen erkennen können. Dafür vergibt das Gremium **Labels**, zum Beispiel „BowFlow Verwaltung · TEAM_SETS“ oder „BowFlow App · TEAM_SETS“ mit der Liste der Funktionen. Der Name „BowFlow“ allein ist kein Label. Siehe [Formate und Funktionen](02-formate-und-funktionen.md#labels) und [GOVERNANCE.md](../../GOVERNANCE.md).
