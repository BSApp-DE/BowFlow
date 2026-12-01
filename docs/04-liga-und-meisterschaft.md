# Liga und Meisterschaft: was sie teilen

Ob Liga oder Meisterschaft: Ein Schusszettel hat Athleten, Abschnitte und Pfeilwerte. Deshalb gibt es kein „Liga-Profil“ und kein „Meisterschafts-Profil“, sondern [Gruppen](../core/docs/02-gruppen.md), die beide nutzen. Diese Seite hält fest, wo sich die beiden überschneiden und was dafür noch zu tun ist. Die Annahmen zur Meisterschaft sind Beispiele und noch nicht abgestimmt.

| Gruppe | Liga | Meisterschaft (Annahme) | Gleich oder neu |
|---|---|---|---|
| [`participants`](../groups/participants/README.md) | Mannschaften mit Schützen | Einzelathleten, teils Mannschaften | **Erweitern:** Objekt `athletes` für Athleten ohne Mannschaft, `Team` wird optional. Neue Version. |
| [`competition-plan`](../groups/competition-plan/README.md) | Matches mit je 4 bis 8 Schusszetteln, Regeln des Satzsystems | Qualifikation in Durchgängen mit Scheibenzuteilung, später Finalrunden | **Verallgemeinern:** Die `rules` sind heute auf das Satzsystem zugeschnitten. Neue Version. |
| [`scoresheet`](../groups/scoresheet/README.md) | 3 Athleten, 2 Pfeile je Athlet, bis zu 5 Sätze | 1 oder mehrere Athleten, 3 oder 6 Pfeile je Abschnitt (Passe), mehr Abschnitte | **Gleich.** Nur andere Zahlen, kein neues Objekt. |
| [`results-sets`](../groups/results-sets/README.md) | Satzpunkte und Matchpunkte | Finalrunden im Satzsystem (Einzel) | **Gleich**, wo dasselbe Satzsystem gilt. |
| `results-cumulative` (geplant) | – | Qualifikation nach Gesamtringen mit Zehnern und X-Werten | **Neue Gruppe** auf dem gemeinsamen Baustein `SectionRingSum` des Scoresheets. |
| [`ranking`](../groups/ranking/README.md) | Tabelle mit Match- und Satzpunkten | Qualifikationsrangliste mit Ringsumme, Zehnern, X | **Gleich.** Nur andere Spalten. |
| [`knockout`](../groups/knockout/README.md) | Stechen | Finalrunden mit Stechen, Turnierbaum | **Gleich**, dazu später Paarungen und Baum. |

## Was daraus folgt

- Eine Scoring App, die das Scoresheet beherrscht, arbeitet bei beiden Wettkampfarten. Sie fordert `scoresheet` an und entscheidet über den Katalog, was sie sonst noch zeigen kann.
- Die Wertungsart steckt nicht im Scoresheet, sondern in der Ergebnis-Gruppe. Eine neue Wertungsart ist eine neue Gruppe, kein neues Profil.
- Zusatzfelder wie Strafpunkte laufen über `extensions` ([Regel 8](../core/docs/02-gruppen.md#regeln-fur-gruppen)), die Ergebnis-Gruppe definiert den Schlüssel.

## Beispiel: Katalog einer Meisterschaft (Entwurf)

```json
"offered": [
  { "group": "participants", "version": 2 },
  { "group": "competition-plan", "version": 2 },
  { "group": "scoresheet", "version": 1 },
  { "group": "results-cumulative", "version": 1 },
  { "group": "ranking", "version": 1 }
]
```

Eine Scoring App, die `scoresheet@1` und `competition-plan@1` anfordert, bekommt hier nur das Scoresheet gewährt. `competition-plan` fehlt in der Version, die sie versteht. Sie entscheidet dann selbst, ob das für sie reicht (nicht, wenn sie `competition-plan` als `required` angefordert hat).

## Noch zu tun

- `participants@2` mit `athletes` und optionalem Team.
- `competition-plan@2` mit allgemeinen Regeln, die nicht auf das Satzsystem festgelegt sind.
- Gruppe `results-cumulative`.
- Paarungen und Baum in `knockout`.
