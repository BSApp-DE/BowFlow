# Liga 2 · Varianten: nicht jede App ist dabei

Die Liga App gibt es immer. Scoring App und Spotter App sind optional und frei kombinierbar. Jede App fordert beim Beitritt nur die [Gruppen](../core/docs/02-gruppen.md) an, die sie braucht (siehe unten).

| Variante | Apps | Was ist anders |
|---|---|---|
| A | Liga, Scoring, Spotter | Vollausbau, so wie in [Wettkampftag](01-liga-wettkampftag.md) beschrieben. |
| B | Liga, Scoring | Keine vorläufigen Abschnitte, die Scoring App füllt den Schusszettel nicht vor. Die Anzeige läuft über die Handys der Schützen und die Liga. |
| C | Liga, Spotter | Kein Schusszettel digital. Die Spotter App gibt Matches frei und schreibt auch die offiziellen Abschnitte. |
| D | nur Liga | Alles wird in der Liga erfasst, es gibt nichts auszutauschen. |

## Variante C im Detail

- **Freigabe:** Der Veranstalter gibt das Match in der Verwaltung der Spotter App frei. Sie schreibt den Freigabe-Stand.
- **Meldung:** Es gibt keine. Die Displays zeigen keine Schützen. Es gelten die Startnummern 1, 2, 3.
- **Offizielle Abschnitte:** Der Spotter bzw. die Schützen bestätigen am Ende des Satzes das Ergebnis. Die Spotter App schreibt den **offiziellen Abschnitt** an die Liga.
- **Zuordnung der Pfeile zu Schützen:** Das Wettkampfbüro korrigiert sie nachträglich in der Liga, während das nächste Match läuft.
- **Tagesende:** Der Veranstalter schließt den Wettkampftag in der Spotter App ab.

Welche App offizielle Abschnitte schreibt, entscheidet die App über ihre Einstellung („keine Scoring App, meine Werte sind offiziell"). Das Protokoll verlangt dafür nichts Besonderes: Es gilt der letzte Schreibzugriff.

## Kombi-Apps

Eine App, die mehrere Aufgaben vereint, fordert einfach alle Gruppen an, die sie braucht, schreibt die Objekte, die sie erzeugt, und liest die, die sie braucht. Das Protokoll kennt keine Rollen.

## Welche Gruppen fordert welche App an?

| App | Gruppen (Zugriff) |
|---|---|
| Scoring App | `scoresheet` (schreiben), `competition-plan` (schreiben, für die Freigabe), `results-sets` (lesen), `ranking` (lesen), `knockout` (schreiben, nur KO-Modus) |
| Spotter App | `scoresheet` (schreiben), `competition-plan` (lesen, bei Variante C schreiben), `results-sets` (lesen), `ranking` (lesen) |
| Reiner Anzeige- oder Export-Dienst | `ranking` (lesen), ohne Webhook; er ruft ab, wenn ein Nutzer es auslöst |

`participants` kommt als Voraussetzung automatisch dazu. Hat die Liga App zum Beispiel keine `knockout`-Gruppe im Angebot (Ligamodus), bleibt die Scoring App voll nutzbar: Sie hatte `knockout` nicht als `required` angefordert.
