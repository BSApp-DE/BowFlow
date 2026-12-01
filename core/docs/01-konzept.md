# Kern 1 · Konzept

Der Kern beschreibt, **wie** Apps bei einem Wettkampf Daten austauschen. **Was** ausgetauscht wird, legen [Gruppen](02-gruppen.md) fest: kleine, in sich geschlossene Sammlungen von Objekten wie Scoresheet, Wettkampfplan oder Ergebnisse.

## Teilnehmer

| Teilnehmer | Aufgabe |
|---|---|
| **Verwaltungs-App** | Gibt es bei jedem Wettkampf genau einmal. Sie ist die Wahrheit für Planung und Ergebnisse, speichert alle geteilten Objekte, bietet Gruppen an und verteilt Änderungen. Bei einem Ligawettkampf ist das die Liga App (Beispiele: Bennu, BuLiBowApp). |
| **Verbundene App** | Jede andere App, die an einem Wettkampf teilnimmt, zum Beispiel eine Scoring App (SiaScore) oder eine Spotter App (Fawkes). Eine App kann mehrere Aufgaben vereinen. |

Es gibt keine festen Rollen für verbundene Apps. Das Protokoll unterscheidet nur zwischen Verwaltungs-App und verbundener App.

## Grundregeln

1. **Alles läuft über die Verwaltungs-App.** Verbundene Apps reden nie direkt miteinander.
2. **Objekte statt Befehle.** Apps tauschen Objekte aus (zum Beispiel einen Abschnitt oder eine Meldung). Jede Änderung ist ein neuer Stand des Objekts.
3. **Objekte sind in Gruppen gebündelt.** Die Gruppe ist die Einheit, über die sich Apps beim Beitritt verständigen: Die Verwaltungs-App sagt, welche Gruppen sie anbietet, die App sagt, welche sie braucht. Danach weiß jede Seite, ob alles, nur Teile oder nichts funktioniert.
4. **Zugriff pro Gruppe.** Eine App bekommt eine Gruppe zum Lesen (`read`) oder zum Lesen und Schreiben (`read_write`). Welche Objekte einer Gruppe schreibbar sind, legt die Gruppe fest.
5. **Letzter Schreibzugriff gilt.** Es gibt keine Versionsnummern an Objekten. Die Verwaltungs-App speichert den zuletzt geschriebenen Stand.
6. **Nur die Verwaltungs-App rechnet.** Verbundene Apps erfassen und zeigen an. Das vermeidet doppelte Logik.
7. **Ereignisse sind optional.** Eine App kann Änderungen per Webhook bekommen. Sie kann stattdessen auch nur dann abrufen und schreiben, wenn ein Nutzer es in der App auslöst. Der Abruf (Snapshot je Gruppe) gilt in beiden Fällen. Siehe [Zustellung](04-zustellung.md).

## Wettkampf (`event`)

Der Wettkampf (ein Wettkampftag, eine Veranstaltung) ist die Klammer für alles: Beitritt, Token, Katalog, Objekte und Benachrichtigungen gelten immer für genau einen `event`. Was ein Wettkampf kann, ergibt sich allein aus den Gruppen, die seine Verwaltungs-App anbietet. Einen Wettkampftyp wie „Liga“ oder „Meisterschaft“ kennt das Protokoll nicht.

## Mehrere Wettkämpfe

Eine verbundene App kann gleichzeitig an mehreren Wettkämpfen teilnehmen, auch bei verschiedenen Verwaltungs-Apps und mit verschiedenen Gruppen, zum Beispiel eine Scoring App, die einmal einen Ligawettkampf und einmal eine Meisterschaft erfasst. Sie tritt jedem Wettkampf einzeln bei (eigener Code, eigenes Token) und hält die Verbindungen getrennt.
