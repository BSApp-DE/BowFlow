# Liga 0 · Konzept

Die Liga ist die erste Wettkampfart, für die BowFlow beschrieben wird. Sie ist kein eigener Typ im Protokoll, sondern ein Wettkampf, dessen Verwaltungs-App (die Liga App) bestimmte [Gruppen](../core/docs/02-gruppen.md) anbietet. Die Seiten dieses Ordners beschreiben, wie die Gruppen bei einem Ligawettkampf zusammenspielen.

| Seite | Inhalt |
|---|---|
| [00-liga-konzept.md](00-liga-konzept.md) | Teilnehmer, Zugriff je Gruppe, Rahmen eines Liga-Wettkampfs |
| [01-liga-wettkampftag.md](01-liga-wettkampftag.md) | Ablauf eines Wettkampftags in Diagrammen |
| [02-liga-varianten.md](02-liga-varianten.md) | Mit und ohne Scoring App oder Spotter App |
| [03-glossar.md](03-glossar.md) | Begriffe |
| [04-liga-und-meisterschaft.md](04-liga-und-meisterschaft.md) | Was Liga und Meisterschaft teilen |
| [05-liga-entscheidungen.md](05-liga-entscheidungen.md) | Entscheidungen und offene Punkte |

## Teilnehmer

| Teilnehmer | Aufgabe bei der Liga |
|---|---|
| **Liga App** | Gibt es bei jedem Liga-Wettkampf. Ist die Verwaltungs-App: hält den Wettkampfplan, rechnet Ergebnisse und Rangliste, speichert alle geteilten Objekte. Beispiele: Bennu, BuLiBowApp. |
| **Verbundene App** | Zum Beispiel die Scoring App (digitaler Schusszettel, Kampfrichter) oder die Spotter App (Pfeile live, Displays). Beispiele: SiaScore, Fawkes. Kombi-Apps sind möglich. |

## Gruppen der Liga

| Gruppe | Inhalt bei der Liga | Verbundene App |
|---|---|---|
| [`participants`](../groups/participants/README.md) | Mannschaften und Schützenlisten | lesen |
| [`competition-plan`](../groups/competition-plan/README.md) | Wettkampfplan; Freigabe-Stand | Plan lesen, Freigabe lesen und schreiben |
| [`scoresheet`](../groups/scoresheet/README.md) | Meldung, vorläufige und offizielle Abschnitte | lesen und schreiben |
| [`results-sets`](../groups/results-sets/README.md) | Ringsummen, Satzpunkte, Matchpunkte | lesen (die Liga rechnet) |
| [`ranking`](../groups/ranking/README.md) | Tabelle | lesen (die Liga rechnet) |
| [`knockout`](../groups/knockout/README.md) | Stechen (nur im Modus `KNOCKOUT`) | lesen und schreiben |

Schreiben zwei Apps dasselbe Objekt, gilt der **letzte Schreibzugriff**. Welche Gruppe eine App mit welchem Zugriff anfordert, zeigt [Varianten](02-liga-varianten.md#welche-gruppen-fordert-welche-app-an).

## Wer rechnet

Nur die Liga App rechnet: Ringsumme nach Strafpunkten, Satzpunkte, Matchpunkte, Rangliste. Verbundene Apps zeigen die Ergebnisse der Liga an.

## Rahmen eines Liga-Wettkampfs

- Ein **Match** ist ein Zeitslot, in dem 2 bis 4 Begegnungen gleichzeitig laufen, also 4, 6 oder 8 Scheiben. Match 1, dann Match 2 usw.
- Eine **Begegnung** ergibt sich aus den Scheiben: Scheibe 1 gegen 2, 3 gegen 4, 5 gegen 6, 7 gegen 8.
- Ein **Schusszettel** (`scoresheet`) gehört einer Mannschaft an einer Scheibe in einem Match und hat eine eigene ID.
- Ein **Satz** ist ein Abschnitt des Schusszettels: 3 Schützen mit je 2 Pfeilen, 6 Pfeile pro Mannschaft. Ein Match geht über bis zu 5 Sätze.

Die Spielregeln (Anzahl Sätze, Schützen, Pfeile, Punkte zum Sieg) stehen als Parameter im Wettkampfplan.

## Link-Vorlagen

Schlüssel `scoresheet` mit dem Platzhalter `{scoresheet_id}`, definiert von der Gruppe `scoresheet`. Die Liga App druckt daraus den QR-Code auf den Schusszettel.
