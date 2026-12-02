# Liga 5 · Entscheidungen und offene Punkte

Stand: 2026-12-02 (Überarbeitung für Formate und Funktionen), ursprünglich 2026-11-23 aus dem Durchgang mit dem Maintainer anhand der Abläufe von Scoring App und Spotter App. Allgemeine Entscheidungen zum Protokoll stehen im [Kern](../core/docs/07-entscheidungen.md).

| Nr. | Entscheidung | Begründung |
|---|---|---|
| L1 | Die Liga App gibt es immer, sie ist Verwaltungs-App und Wahrheit für Wettkampfplan, Ergebnisse und Rangliste. | Nur die Liga rechnet, keine doppelte Logik. |
| L2 | Schützen haben eine `id` (technischer Schlüssel); die Startnummer ist Text zur Anzeige. Meldung und Namen in der Meldung reichen der Spotter App. | Ersetzt „über Mannschaft und Startnummer eindeutig“ (2026-12-02), siehe K19. |
| L3 | Vorläufige Pfeile kommen vom Spotter, offizielle werden mit dem Speichern des Abschnitts gültig. Ohne Scoring App sind die bestätigten Spotter-Werte offiziell. | Entspricht dem tatsächlichen Ablauf. |
| L4 | Ein Satz wird erst gewertet, wenn beide Mannschaften der Begegnung ihren offiziellen Abschnitt gespeichert haben. | Entspricht dem tatsächlichen Ablauf. |
| L5 | Im Liga-System (`shoot_off = false`) gibt es kein Stechen: Bei 5:5 ist das Match unentschieden. Im KO-System (`shoot_off = true`) wird bei Satzgleichstand gestochen. | Entspricht den zwei Systemen der Liga App (Liga-System und KO-System). |
| L11 | Beim Stechen wird nur der Sieger erfasst, als eigenes Objekt `shoot_off` je Schusszettel (Funktion `shoot-off`). Bis dahin gilt `status = SHOOT_OFF`. Die Liga setzt die Gegenseite auf das Gegenteil. | Bestätigt durch den Maintainer. Es braucht keine Pfeile. Die Scoring App kann das Stechen eintragen, muss aber nicht: Die Liga kann es immer selbst. |
| L6 | Korrekturen macht die Liga. Sie schickt sie als Webhook an alle Apps. | Der Schusszettel ist in der Liga jederzeit korrigierbar. |
| L7 | Der Wettkampftag wird ausdrücklich abgeschlossen (`FINISHED`). | Der Kampfrichter bestätigt. |
| L8 | Kampfrichterbericht und abwesende Mannschaften bleiben in der Scoring App, sie sind keine geteilten Objekte. | Verlassen die App nicht. |
| L9 | Spielregeln stehen als Felder am Schusszettel im Wettkampfplan (`points_to_win`, `shoot_off`). | An einem Tag können sich die Regeln ändern (Quali, KO). |
| L12 | Die Liga liefert die Schützenliste je Mannschaft (`roster`, nur lesen). Die Meldung wählt daraus 3 Schützen aus. | Die Scoring App braucht die Schützen zum Melden, die Spotter App nicht. |
| L10 | Begriffe: Match = Zeitslot (im Plan `slot`), Begegnung = Mannschaft gegen Mannschaft (`opponent`), Schusszettel = Mannschaft an einer Scheibe. | Entspricht dem Sprachgebrauch des Maintainers. |
| L13 | Die Liga ist kein Profil und keine Gruppe, sondern ein Wettkampf mit Schusszetteln im Format `TEAM_SETS`. | Dieselben Objekte gelten für andere Wettkampfarten, siehe [Liga und Meisterschaft](04-liga-und-meisterschaft.md). |
| L14 | Strafpunkte sind ein eigenes Objekt `penalty` je Schusszettel und Satz (Funktion `penalties`). | Sie gehen beim Neuschreiben eines Abschnitts nicht verloren, und es ist sichtbar, wer sie erfasst. |
| L15 | Im KO-System ergänzt die Liga den Plan im Laufe des Tages um neue Paarungen. Sonst unterscheidet er sich nur durch das Stechen. | Der K.-o.-Modus braucht kein eigenes Konzept. |

## Offene Punkte

- Anzeige von Schützennamen auf den Displays ist neu in der Spotter App (die Meldung wird dafür gelesen).
- Mehrere schreibende Apps für dieselben offiziellen Abschnitte: aktuell gilt der letzte Schreibzugriff, es gibt keine Warnung.
- Display-Steuerung (Modus Ergebnisse oder Tabelle, Scheibenpaar) bleibt Sache der Spotter App und ist nicht standardisiert.
- Eine Liveanzeige für Zuhause nutzt den Freigabe-Stand, ist aber nicht Teil von v1.
- Strafpunkte in Schritten von 10 stehen nur in der Doku, nicht im Schema.
- Ein zweiter Lieferant für vorläufige Pfeile (Kameraerkennung) nutzt dieselbe Schnittstelle wie die Tablet-Eingabe, daher keine Änderung nötig.
