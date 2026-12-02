# Liga 0 · Konzept

Die Liga ist die erste Wettkampfart, für die BowFlow beschrieben wird. Sie ist kein eigener Typ im Protokoll, sondern ein Wettkampf, dessen Schusszettel das [Format](../core/docs/02-formate-und-funktionen.md#formate) `TEAM_SETS` haben. Die Seiten dieses Ordners beschreiben, wie die Apps bei einem Ligawettkampf zusammenspielen.

| Seite | Inhalt |
|---|---|
| [00-liga-konzept.md](00-liga-konzept.md) | Teilnehmer, Funktionen, Rahmen eines Liga-Wettkampfs |
| [01-liga-wettkampftag.md](01-liga-wettkampftag.md) | Ablauf eines Wettkampftags in Diagrammen |
| [02-liga-varianten.md](02-liga-varianten.md) | Mit und ohne Scoring App oder Spotter App |
| [03-glossar.md](03-glossar.md) | Begriffe |
| [04-liga-und-meisterschaft.md](04-liga-und-meisterschaft.md) | Was Liga und Meisterschaft teilen |
| [05-liga-entscheidungen.md](05-liga-entscheidungen.md) | Entscheidungen und offene Punkte |

## Teilnehmer

| Teilnehmer | Aufgabe bei der Liga |
|---|---|
| **Liga App** | Gibt es bei jedem Liga-Wettkampf. Ist die Verwaltungs-App: hält den Wettkampfplan, rechnet Ergebnisse und Rangliste, speichert alle geteilten Objekte. Mit ihr allein lässt sich ein Wettkampftag durchführen. Beispiele: Bennu, BuLiBowApp. |
| **Verbundene App** | Zum Beispiel die Scoring App (digitaler Schusszettel, Kampfrichter) oder die Spotter App (Pfeile live, Displays). Beispiele: SiaScore, Fawkes. Kombi-Apps sind möglich. |

## Bedarf eines Ligawettkampfs

| Format | Funktionen |
|---|---|
| `TEAM_SETS` | `release`, `lineup`, `live-arrows`, `official-sections`, `penalties`; im KO-System zusätzlich `shoot-off` |

Welche App welche Funktion übernimmt, zeigt [Varianten](02-liga-varianten.md#welche-funktionen-ubernimmt-welche-app). Was keine App übernimmt, erledigt die Liga App. Übernehmen zwei Apps dieselbe Funktion, gilt der **letzte Schreibzugriff**.

## Wer rechnet

Nur die Liga App rechnet: Ringsumme nach Strafpunkten, Satzpunkte, Matchpunkte, Rangliste. Verbundene Apps zeigen die Ergebnisse an.

## Rahmen eines Liga-Wettkampfs

- Ein **Match** ist ein Zeitslot (im Plan ein `slot`), in dem 2 bis 4 Begegnungen gleichzeitig laufen, also 4, 6 oder 8 Scheiben. Match 1, dann Match 2 usw.
- Eine **Begegnung** sind zwei Schusszettel, die sich über `opponent` gegenseitig nennen, meist Scheibe 1 gegen 2, 3 gegen 4 usw.
- Ein **Schusszettel** gehört einer Mannschaft an einer Scheibe in einem Match und hat eine eigene ID.
- Ein **Satz** ist ein Abschnitt des Schusszettels: 3 Schützen mit je 2 Pfeilen, 6 Pfeile pro Mannschaft. Ein Match geht über bis zu 5 Sätze.

Maße und Regeln stehen an jedem Schusszettel im Plan: `athletes: 3`, `sections: 5`, `arrows_per_athlete: 2`, `points_to_win: 6`, `shoot_off` (`false` im Liga-System, `true` im KO-System) und `opponent`.

## KO-System

Im KO-System ergeben sich die Paarungen erst aus den Ergebnissen. Die Liga App ergänzt den Plan im Laufe des Tages und schickt `competition_plan.updated`. Die Schusszettel haben `shoot_off = true`, dazu kommt das Stechen (Funktion `shoot-off`). Sonst läuft alles wie im Liga-System.

## Link-Vorlagen

Schlüssel `scoresheet` mit dem Platzhalter `{scoresheet_id}`. Die Liga App druckt daraus den QR-Code auf den Schusszettel.
