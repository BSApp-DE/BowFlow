# Gruppe `results-sets` · Ergebnisse im Satzsystem

Das Ergebnis eines Schusszettels im Satzsystem: je Satz die Ringsumme und die Satzpunkte, dazu Summe, Matchpunkte und der Zustand „entschieden“. Nur die Verwaltungs-App rechnet, verbundene Apps lesen.

- Version: 1 · Voraussetzt: [`scoresheet`](../scoresheet/README.md)
- Beitritt, Katalog, Webhooks und Snapshot kommen aus dem [Kern](../../core/docs/02-gruppen.md).
- Andere Wertungsarten bekommen eigene Gruppen (zum Beispiel `results-cumulative` für die Summe der Ringe), siehe [Liga und Meisterschaft](../../docs/04-liga-und-meisterschaft.md).

Pfade relativ zu `{base_url}/bowflow/v1/events/{event_id}`.

| Objekt | Pfad | Verbundene App | Schema |
|---|---|---|---|
| Satz-Ergebnisse | `/scoresheets/{scoresheet_id}/set-result` | lesen | [set-result](schemas/set-result.schema.json) |
| Snapshot | `/groups/results-sets/snapshot` | lesen | [snapshot](schemas/snapshot.schema.json) |

## Benachrichtigungen

| Typ | Objekt | Wer löst aus |
|---|---|---|
| `set_result.updated` | Satz-Ergebnisse eines Schusszettels | Verwaltungs-App |

## Satz-Ergebnisse

Objekt `set_result`: `sets` mit `section_number`, `ring_sum` (nach Abzug der Strafpunkte) und `set_points`, dazu `set_points_total`, `match_points` (`null`, bis entschieden), `decided` und `shoot_off_pending`.

- **Gemeinsamer Baustein:** `section_number` und `ring_sum` kommen aus `SectionRingSum` des [Scoresheets](../scoresheet/schemas/common.schema.json). Eine Anzeige-App, die nur Ringsummen zeigen will, liest nur diesen Teil und braucht die Satzpunkte nicht zu kennen.
- Ein Satz entspricht einem Abschnitt des Scoresheets. Es erscheinen nur gewertete Sätze.
- `shoot_off_pending = true`, wenn im KO-Modus nach allen Sätzen Gleichstand herrscht und der Sieger des Stechens noch fehlt (siehe [`knockout`](../knockout/README.md)). Solange gilt `decided = false`.

## Erweiterungsfeld `penalty_points`

Diese Gruppe definiert den Schlüssel `penalty_points` in `extensions` des offiziellen Abschnitts ([Scoresheet](../scoresheet/README.md#offizieller-abschnitt)).

- Ganze Zahl 0 bis 100: Strafpunkte der Mannschaft in diesem Abschnitt.
- Die Verwaltungs-App zieht sie von der Ringsumme ab. Fehlt der Schlüssel, gilt 0.

## Hinweise für die Verwaltungs-App: Berechnung

Nur zur Orientierung, die Berechnung gehört der Verwaltungs-App.

- Ringsumme eines Satzes = Summe aller Pfeile der Mannschaft minus `penalty_points`.
- Satzpunkte: Mehr Ringe = 2, gleich = 1 für beide, weniger = 0.
- Ein Match ist entschieden (`decided`), sobald eine Mannschaft `points_to_win` Satzpunkte erreicht hat oder alle Sätze geschossen sind.
- Bei Satzgleichstand nach allen Sätzen: Im Modus `LEAGUE` ist das Match unentschieden. Im Modus `KNOCKOUT` gilt `shoot_off_pending = true`, bis der Sieger des Stechens gemeldet ist. Danach ist das Match entschieden.
- Ein Satz wird erst gewertet, wenn **beide** Mannschaften der Begegnung ihren offiziellen Abschnitt gespeichert haben.
