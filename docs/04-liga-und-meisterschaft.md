# Liga und Meisterschaft: was sie teilen

Ob Liga oder Meisterschaft: Ein Schusszettel ist ein Raster aus Schützen, Abschnitten und Pfeilen. Deshalb nutzen beide dieselben [Objekte](../core/docs/03-objekte.md). Sie unterscheiden sich im [Format](../core/docs/02-formate-und-funktionen.md#formate) der Schusszettel und darin, welche Funktionen vorkommen. Die Annahmen zur Meisterschaft sind Beispiele und noch nicht abgestimmt.

| | Liga | Meisterschaft (Annahme) |
|---|---|---|
| Format | `TEAM_SETS` | Qualifikation `INDIVIDUAL_ENDS`, Finale `INDIVIDUAL_SETS` |
| Maße am Schusszettel | 3 Schützen, 5 Sätze, 2 Pfeile | 1 Schütze, zum Beispiel 20 Passen mit 3 Pfeilen oder 12 Passen mit 6 Pfeilen |
| Besitzer des Schusszettels | Mannschaft | Schütze |
| Ergebnis | `set_result` | `cumulative_result` (Quali), `set_result` (Finale) |
| Rangliste | `ranking` mit Match- und Satzpunkten | `ranking` mit Ringsumme, Zehnern, X |
| Funktionen | `release`, `lineup`, `live-arrows`, `official-sections`, `penalties`, `shoot-off` (KO) | `release`, `live-arrows`, `official-sections`, `shoot-off` (Finale) |

## Was daraus folgt

- Eine Scoring App, die nur `TEAM_SETS` kann, sieht beim Beitritt zu einer Meisterschaft sofort: Format passt nicht. Sie zeigt das dem Nutzer, statt falsche Daten zu schreiben.
- Eine Scoring App, die `TEAM_SETS` und `INDIVIDUAL_ENDS` kann, arbeitet bei beiden. Die Maße liest sie am Schusszettel.
- Andere Pfeil- oder Passenzahlen sind kein neues Format, nur andere Zahlen.

## Beispiel: Bedarf einer Meisterschaft (Entwurf)

```json
"needs": {
  "formats": ["INDIVIDUAL_ENDS", "INDIVIDUAL_SETS"],
  "functions": ["release", "live-arrows", "official-sections", "shoot-off"]
}
```

Eine Scoring App mit `"formats": ["INDIVIDUAL_ENDS"]` kann hier die Qualifikation bedienen, die Finalrunden nicht. Sie zeigt das an, das Finale wird dann in der Verwaltungs-App erfasst.

## Noch zu tun

- Ergebnis-Objekt `cumulative_result` (Einzelschützen im Plan, Pfeilwert X und mehrere Ranglisten gibt es schon).
- Format `INDIVIDUAL_SETS`.
- Turnierbaum der Finalrunden im Plan (Paarungen stehen über `opponent` schon drin).
