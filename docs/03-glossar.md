# Glossar

| Begriff | Bedeutung | Schnittstellen-Name |
|---|---|---|
| Format | Art eines Schusszettels: wem er gehört und wie gewertet wird | `format` (`TEAM_SETS`, `INDIVIDUAL_ENDS`, `INDIVIDUAL_SETS`) |
| Funktion | Aufgabe, die eine verbundene App übernimmt; berechtigt zum Schreiben ihrer Objekte | `functions`, `granted` |
| Bedarf | Formate und Funktionen, die der Wettkampf heute nutzt; steht beim Beitritt fest | `needs` |
| Label | Vom Gremium vergebene Bezeichnung einer App mit Art, Formaten und Funktionen | – |
| Abschnitt | Teil eines Schusszettels, in dem jeder Athlet eine festgelegte Zahl Pfeile schießt (Satz, Passe, Serie) | `section_number` |
| Wettkampftag | Ein Tag mit allen Matches. In der Schnittstelle heißt er `event`. | `event` |
| Liga, Meisterschaft | Reihe, zu der der Wettkampftag gehört | `series_name` |
| Veranstaltung, Saison | In der Liga App die Saison, zu der mehrere Wettkampftage gehören (z. B. „Runde 2026") | `season_name` |
| Slot | Zeitslot im Plan; wird vom Kampfrichter freigegeben. Liga: Match, Quali: Durchgang, KO: Runde | `slot` (`number`) |
| Match | In der Liga ein Slot mit 2 bis 4 gleichzeitigen Begegnungen (4, 6 oder 8 Scheiben) | `slot` |
| Begegnung | Zwei Schusszettel gegeneinander, meist Scheibe 1 gegen 2, 3 gegen 4 usw. | `opponent` |
| Schusszettel | Eine Mannschaft an einer Scheibe in einem Match, mit eigener ID und QR-Code | `scoresheet` |
| Scheibe | Physische Scheibe | `target_number` |
| Schütze | Teilnehmer, mit technischem Schlüssel `id` (in Verweisen `athlete_id`). Englisch bewusst `athlete`, weil „shooter" im Englischen oft an Militär oder Jagd erinnert. | `athlete` (Listen: `athletes`) |
| Satz | Abschnitt im Satzsystem der Liga: 3 Schützen mit je 2 Pfeilen | `section_number` |
| Startnummer | Text zur Anzeige. Liga: Nummer im Team (`"1"`), Meisterschaft: Scheibe und Position (`"12A"`) | `bib` |
| Team | Mannschaft (Liga) oder Verein (Meisterschaft) | `team` |
| Schützenliste | Alle Schützen einer Mannschaft mit Startnummer und Name; Grundlage für die Meldung | `roster` |
| Meldung | Die 3 Schützen eines Schusszettels | `lineup` |
| Strafpunkte | Abzug von der Ringsumme, pro Mannschaft und Satz; eigenes Objekt | `penalty` (`penalty_points`) |
| Satzpunkte | 2 für Sieg, 1 für Unentschieden, 0 für Niederlage | `set_points` |
| Stechen | Entscheidung bei Gleichstand auf Schusszetteln mit `shoot_off = true` (KO); erfasst wird nur der Sieger | `shoot_off` |
| Liga-System, KO-System | Liga-System: 5:5 ist unentschieden. KO-System: Paarungen ergeben sich im Laufe des Tages, bei Gleichstand wird gestochen | `shoot_off` am Schusszettel |
| Pfeilwert | Text: `X` (Innenzehn), `10` bis `1`, `M` (Fehlschuss); im vorläufigen Abschnitt `null` = noch nicht geschossen | `ArrowValue` |
| Ergebnis | Zustand `OPEN`, `SHOOT_OFF`, `DECIDED` und Ausgang `WIN`, `DRAW`, `LOSS` | `status`, `outcome` |
| Verbundene App | Jede App außer der Verwaltungs-App | – |
| Verwaltungs-App | Die App, die den Wettkampf führt und alle Objekte speichert (bei der Liga die Liga App); erledigt jede Funktion, die keine verbundene App übernimmt | – |
| Rangliste | Allgemeine Rangliste (bei der Liga die Tabelle); ein Wettkampf kann mehrere haben | `ranking` (`rankings[]`) |

Hinweis zu „Veranstaltung": In der Liga App ist die Veranstaltung die Saison mit mehreren Wettkampftagen, in der Spotter App heißt der Wettkampftag „Veranstaltung". In dieser Spezifikation ist ein Wettkampftag immer ein `event`, die Saison heißt `season_name`.

Hinweis: In der Spotter App Fawkes heißt der Zeitslot teils „Match", in der Liga App meint „Match" intern die Mannschaftsseite einer Begegnung. In dieser Spezifikation gelten ausschließlich die Begriffe der Tabelle.
