# Kern 6 · Entscheidungen

Stand: 2026-12-01. Die Entscheidungen zur Liga stehen in [docs/05-liga-entscheidungen.md](../../docs/05-liga-entscheidungen.md).

| Nr. | Entscheidung | Begründung |
|---|---|---|
| K1 | Alle Kommunikation läuft über die Verwaltungs-App. Keine direkte Verbindung zwischen verbundenen Apps. | Eine Vertrauensbeziehung pro App, einfache Absicherung, bessere Liveanzeige für Zuhause. Der Ausfall der Verwaltungs-App wird in Kauf genommen. |
| K2 | Nur zwei Arten von Teilnehmern: Verwaltungs-App und verbundene App. Keine festen Rollen. | Flexibel für Kombi-Apps und neue App-Typen. |
| K3 | Der Zugriff ist pro Gruppe und App festgelegt (`read` oder `read_write`) und steht im Token. Welche Objekte einer Gruppe schreibbar sind, legt die Gruppe fest. | Eine App fordert nur an, was sie braucht (so wenig Rechte wie nötig). Ersetzt die Regel „kein Anmelden von Fähigkeiten“ aus Entwurf 1.0. |
| K4 | Letzter Schreibzugriff gilt, keine Versionsnummern an Objekten. | Einfach, passt zu „Stand ersetzen“. |
| K5 | Webhook mit vollständigem Objekt, nie an den Absender, Laufnummer je Empfänger **und Gruppe**. Der Webhook ist optional. | Kein Abruf nötig, keine Schleifen, Lücken erkennbar. Apps, die nur auf Nutzeraktion holen oder senden, brauchen keinen Empfänger. |
| K6 | Abruf als Snapshot je Gruppe (mit `since` und `304`). Apps mit Webhook rufen beim Start, nach Ausfall, bei Lücke und alle 60 Sekunden ab. | Webhooks können unbemerkt ausfallen. Eine App holt nur, was sie nutzt. |
| K7 | Beitritt per 6-stelligem Code, Token für den Wettkampftag, signierte Webhooks. Kein Widerruf in der Spezifikation. | Entspricht der bestehenden Anbindung der Scoring App. |
| K8 | Die URL-Vorlage für QR-Codes (und ähnliche Links) wird beim Beitritt gemeldet, die Verwaltungs-App druckt sie. Schlüssel und Platzhalter legt die Gruppe fest. | So heute schon bei der Scoring App. |
| K9 | Der Wettkampf kennt kein Profil und keinen Wettkampftyp. Er ist die Menge der Gruppen, die seine Verwaltungs-App anbietet. | Die Profile (Liga, Meisterschaft) waren eine Abstraktionsebene, die mehr hinderte als half: Ein Schusszettel mit Pfeilwerten ist in beiden gleich. Ersetzt K9 aus Entwurf 1.0. |
| K10 | Lizenz: MIT für alles im Repo. | Einfach, offen, bekannt. |
| K11 | Eine **Gruppe** bündelt zusammengehörige Objekte und ist die Einheit beim Beitritt. Sie hat eine Version (ganze Zahl), Voraussetzungen und feste Pfade. | „So fest wie möglich, so variabel wie nötig“: Die Gruppe ist fest, die Auswahl der Gruppen variabel. |
| K12 | Jedes Objekt hat genau eine Heimat-Gruppe. Andere Gruppen nutzen es über `requires`. | Keine Kopien, keine doppelte Implementierung. Ein Objekt hat genau eine Schema-Quelle. |
| K13 | Beim Beitritt melden beide Seiten: Die App fordert Gruppen an (mit `required`), die Verwaltungs-App liefert den Katalog (`offered`, `granted`). **Die App entscheidet**, ob sie mit allem, einem Teil oder gar nicht arbeitet. | Jede Seite kennt ihre Grenzen selbst. Die Verwaltungs-App muss die Fähigkeiten der App nicht bewerten. |
| K14 | Der Katalog ist abrufbar und wächst, Gruppen verschwinden nie. Er gehört zur reservierten Gruppe `core`. | Die K.-o.-Runde kann später dazukommen, ohne dass Apps ihren Zustand um „Gruppe weg“ erweitern müssen. |
| K15 | Pro Wettkampf wird genau eine Version je Gruppe angeboten. Ein neues Objekt in einer Gruppe ist eine neue Version. | Die Gruppe wird als Ganzes angefordert und muss deshalb als Ganzes vorhanden sein. |
| K16 | Abweichungen im Detail (zum Beispiel Strafpunkte im Abschnitt) laufen über `extensions`, die eine Gruppe definiert. | Der Kern des Scoresheets bleibt für jede Wettkampfart gleich. |
| K17 | Ergebnisse gibt es je Wertungsart in eigenen Gruppen (`results-sets`, später `results-cumulative`), die Rangliste ist eine eigene allgemeine Gruppe. | Eine App sieht beim Beitritt, welche Wertung sie versteht. Die Rangliste gilt für jede Wertungsart. |

## Offene Punkte

- Eine App, die später eine Gruppe braucht, die sie beim Beitritt nicht angefordert hat, muss neu beitreten. Eine Nachforderung (`POST /events/{event_id}/groups`) wäre denkbar.
- Mehrere Versionen einer Gruppe gleichzeitig (zum Beispiel `scoresheet@1` und `scoresheet@2`) sind nicht vorgesehen. Die Pfade sind versionslos.
- Einzelathleten ohne Mannschaft (Meisterschaft), siehe [Liga und Meisterschaft](../../docs/04-liga-und-meisterschaft.md).
- Name des Repos.
