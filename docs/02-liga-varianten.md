# Liga 2 · Varianten: nicht jede App ist dabei

Die Liga App gibt es immer, und mit ihr allein lässt sich ein Wettkampftag durchführen. Scoring App und Spotter App sind Erweiterungen, optional und frei kombinierbar. Jede App übernimmt nur die [Funktionen](../core/docs/02-formate-und-funktionen.md#funktionen), die sie kann. Den Rest erledigt die Liga App.

| Variante | Apps | Was ist anders |
|---|---|---|
| A | Liga, Scoring, Spotter | Vollausbau, so wie in [Wettkampftag](01-liga-wettkampftag.md) beschrieben. |
| B | Liga, Scoring | Niemand übernimmt `live-arrows`: keine vorläufigen Abschnitte, die Scoring App füllt den Schusszettel nicht vor. Die Anzeige läuft über die Handys der Schützen und die Liga. |
| C | Liga, Spotter | Kein Schusszettel digital. Die Spotter App übernimmt zusätzlich `release` und `official-sections`. |
| D | nur Liga | Alles wird in der Liga erfasst, es gibt nichts auszutauschen. |

## Variante C im Detail

- **Freigabe:** Der Veranstalter gibt das Match in der Verwaltung der Spotter App frei. Sie schreibt den Freigabe-Stand (`release`).
- **Meldung:** Niemand übernimmt `lineup`. Die Displays zeigen keine Schützen. Es gelten die ersten drei Schützen der Schützenliste.
- **Offizielle Abschnitte:** Der Spotter bzw. die Schützen bestätigen am Ende des Satzes das Ergebnis. Die Spotter App schreibt den **offiziellen Abschnitt** (`official-sections`).
- **Strafpunkte und Stechen:** trägt das Wettkampfbüro in der Liga ein.
- **Zuordnung der Pfeile zu Schützen:** korrigiert das Wettkampfbüro nachträglich in der Liga, während das nächste Match läuft.
- **Tagesende:** Der Veranstalter schließt den Wettkampftag in der Spotter App ab.

Ob die Spotter App offizielle Abschnitte schreibt, entscheidet sie über ihre Einstellung („keine Scoring App, meine Werte sind offiziell“): Sie fordert dann `official-sections` beim Beitritt an.

## Kombi-Apps

Eine App, die mehrere Aufgaben vereint, fordert einfach alle Funktionen an, die sie übernimmt. Das Protokoll kennt keine Rollen.

## Welche Funktionen übernimmt welche App?

| App | Funktionen |
|---|---|
| Scoring App | `release`, `lineup`, `official-sections`, `penalties`, `shoot-off` (soweit sie sie kann) |
| Spotter App | `live-arrows`; bei Variante C zusätzlich `release` und `official-sections` |
| Anzeige- oder Export-Dienst | keine, er liest nur; ohne Webhook ruft er ab, wenn ein Nutzer es auslöst |

Kann die Scoring App zum Beispiel kein Stechen, ist sie trotzdem voll nutzbar. Im Liga-System kommt `shoot-off` im Bedarf gar nicht vor, im KO-System trägt das Wettkampfbüro den Sieger in der Liga ein.
