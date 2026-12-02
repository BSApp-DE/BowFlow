# Kern 7 · Entscheidungen

Stand: 2026-12-02. Die Entscheidungen zur Liga stehen in [docs/05-liga-entscheidungen.md](../../docs/05-liga-entscheidungen.md).

| Nr. | Entscheidung | Begründung |
|---|---|---|
| K1 | Alle Kommunikation läuft über die Verwaltungs-App. Keine direkte Verbindung zwischen verbundenen Apps. | Eine Vertrauensbeziehung pro App, einfache Absicherung, bessere Liveanzeige für Zuhause. Der Ausfall der Verwaltungs-App wird in Kauf genommen. |
| K2 | Nur zwei Arten von Teilnehmern: Verwaltungs-App und verbundene App. Keine festen Rollen. | Flexibel für Kombi-Apps und neue App-Typen. |
| K3 | Lesen darf jede verbundene App alles. Schreiben ist an gewährte Funktionen gebunden. | Die geteilten Daten sind nicht schutzbedürftig (nur Name und Startnummer). Rechte nur dort, wo Fehler Schaden anrichten. Ersetzt den Zugriff je Gruppe. |
| K4 | Letzter Schreibzugriff gilt, keine Versionsnummern an Objekten. Ob eine Funktion einer oder mehreren Apps gewährt wird, entscheidet die Verwaltungs-App, ohne die Spezifikation zu brechen. | Einfach, passt zu „Stand ersetzen“. Wer Zuständigkeiten festlegen will, kann es. |
| K5 | Webhook mit vollständigem Objekt, nie an den Absender, Laufnummer je Empfänger. Der Webhook ist optional. | Keine Schleifen, Lücken erkennbar. Apps, die nur auf Nutzeraktion holen oder senden, brauchen keinen Empfänger. |
| K6 | Ein Snapshot je Wettkampf (mit `since` und `304`). Apps mit Webhook rufen beim Start, nach Ausfall, bei Lücke und alle 60 Sekunden ab. | Webhooks können unbemerkt ausfallen. Ein Wettkampftag ist klein genug für einen Snapshot. Ersetzt den Snapshot je Gruppe. |
| K7 | Beitritt per 6-stelligem Code, Token für den Wettkampftag, signierte Webhooks. Kein Widerruf in der Spezifikation. | Entspricht der bestehenden Anbindung der Scoring App. |
| K8 | Die URL-Vorlage für QR-Codes wird beim Beitritt gemeldet, die Verwaltungs-App druckt sie. | So heute schon bei der Scoring App. |
| K9 | Das Protokoll kennt keinen Wettkampftyp (Liga, Meisterschaft). Ein Wettkampf ergibt sich aus seinem Plan: Formate der Schusszettel und benötigte Funktionen. | Ein Schusszettel mit Pfeilwerten ist überall gleich aufgebaut. |
| K10 | Lizenz: MIT für alles im Repo. | Einfach, offen, bekannt. |
| K11 | **Formate** beschreiben die Art eines Schusszettels (`TEAM_SETS`, `INDIVIDUAL_ENDS`, `INDIVIDUAL_SETS`). Die Maße (Schützen, Abschnitte, Pfeile) sind Daten am Schusszettel. | Ein Entwickler sieht an jedem Schusszettel, wie das Raster aussieht. Neue Pfeil- und Passenzahlen brauchen kein Gremium. |
| K12 | **Funktionen** beschreiben, was eine verbundene App übernimmt. Wer eine Funktion übernimmt, darf ihre Objekte schreiben. | In der Sprache des Veranstalters („Meldung erfassen“) und genau die Einheit, die beim Abgleich zählt. |
| K13 | Die **Verwaltungs-App ist immer der Rückfall.** Mit ihr allein lässt sich jeder Wettkampf durchführen. Verbundene Apps sind Erweiterungen. | Eine fehlende Funktion ist nie ein Ausschluss, nur mehr Handarbeit. |
| K14 | Der **Bedarf** (Formate und Funktionen von heute) steht beim Beitritt fest und wächst nicht. | Die App entscheidet mit vollständigem Wissen, vor dem Wettkampf statt mittendrin. Ersetzt den wachsenden Katalog. |
| K15 | **Die verbundene App entscheidet**, ob sie lauffähig ist. Die Verwaltungs-App lehnt nicht ab, zeigt dem Veranstalter aber den Abgleich. | Jede Seite kennt ihre Grenzen selbst. Der Veranstalter sieht Probleme beim Einrichten. |
| K16 | Keine Gruppen und keine Erweiterungsfelder. Formatbezogene Daten sind feste Felder oder eigene Objekte (Strafpunkte). | Weniger Begriffe für Entwickler. Keine Daten, die beim Neuschreiben still verloren gehen. Ersetzt K11 bis K17 vom 2026-12-01. |
| K17 | Der K.-o.-Modus ist kein eigenes Konzept: Der Plan wird im Laufe des Tages ergänzt, dazu kommt die Funktion `shoot-off`. | Im Datenaustausch unterscheidet sich K.-o. nur darin, dass der Plan öfter neu geladen wird. |
| K18 | **Labels** nennen Art der App, Formate und Funktionen. Einreichen kann jeder mit dem Bericht des Prüfwerkzeugs, vergeben werden sie vom Gremium. „BowFlow“ allein ist kein Label. | Veranstalter erkennen ohne Technikwissen, ob Apps zusammenpassen. |
| K19 | Technischer Schlüssel eines Schützen ist seine `id` (`athlete_id` in Verweisen). Die Startnummer `bib` ist Text und nur zur Anzeige: Liga `"1"`, Meisterschaft Scheibe und Position `"12A"`. | Eine Startnummer gilt nur im Team bzw. am Tag. Die Position an der Scheibe braucht so kein eigenes Feld. |
| K20 | Pfeilwerte sind Text: `X`, `10` bis `1`, `M`, Groß- und Kleinschreibung egal. Offizielle Abschnitte sind vollständig und absteigend sortiert, vorläufige in Erfassungsreihenfolge ohne Zuordnung zu Schützen. | Entspricht dem Schusszettel auf Papier; X zählt bei Gleichstand. Der Spotter sieht Treffer, nicht Schützen. |
| K21 | Der Plan besteht aus **Slots** (Liga: Match, Quali: Durchgang, KO: Runde). Ablaufregeln stehen am Schusszettel (`points_to_win`, `shoot_off`, `opponent`), es gibt kein `rules.mode`. | An einem Tag können Quali und KO wechseln. Der Gegner steht ausdrücklich drin, auch bei zwei Schützen an einer Scheibe. |
| K22 | Ein Einzelschütze hat `id`, `bib`, Namen und optional `team`. Ein Team ist eine Mannschaft (Liga) oder ein Verein (Meisterschaft). | Ein Typ für beides, Ranglisten nach Mannschaft und Verein gehen gleich. |
| K23 | Ergebnisse haben `status` (`OPEN`, `SHOOT_OFF`, `DECIDED`) und `outcome` (`WIN`, `DRAW`, `LOSS`). Matchpunkte sind optional (nur Liga). Das Stechen gibt es in allen Formaten, erfasst wird nur der Sieger. | Leicht zu lesen, ohne Felder zu kombinieren. Compound-KO wird über die Ringsumme geschossen und kann ebenfalls gestochen werden. |
| K24 | Ein Wettkampf hat mehrere Ranglisten (`rankings[]` mit `id` und `title`). Werte in Spalten sind Zahl oder Text. | Meisterschaften haben eine Rangliste je Klasse. |

## Offene Punkte

- Format `INDIVIDUAL_ENDS`: Ergebnis-Objekt `cumulative_result` (Ringsumme, Zehner, X, `status`, `outcome`).
- Format `INDIVIDUAL_SETS` für Finalrunden.
- Format `TEAM_ENDS`, falls es Compound-Ligen mit Mannschaften gibt.
- Turnierbaum im K.-o.-Modus als Teil des Plans.
- Name des Repos.
