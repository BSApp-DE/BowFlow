# Kern 2 · Formate und Funktionen

Zwei Fragen muss jede Verbindung beantworten:

1. **Verstehen wir dieselben Daten?** Das beantwortet das **Format**.
2. **Wer macht was?** Das beantworten die **Funktionen**.

Passt das Format nicht, kann die App die Schusszettel nicht bedienen. Fehlt eine Funktion, erledigt sie die Verwaltungs-App.

## Formate

Ein Schusszettel ist ein Raster: **Schützen × Abschnitte × Pfeile**. Das Format sagt, wem der Schusszettel gehört und wie gewertet wird. Die Maße stehen als Zahlen am Schusszettel im [Wettkampfplan](03-objekte.md#wettkampfplan).

| Format | Gehört | Wertung | Ergebnis-Objekt | Beispiel | Status |
|---|---|---|---|---|---|
| `TEAM_SETS` | einer Mannschaft | Satzpunkte | `set_result` | Liga: 3 Schützen, 2 Pfeile je Schütze, bis zu 5 Sätze | Entwurf |
| `INDIVIDUAL_ENDS` | einem Schützen | Ringsumme | `cumulative_result` | Meisterschaft, Qualifikation: 1 Schütze, 3 oder 6 Pfeile, 10 bis 20 Passen | geplant |
| `INDIVIDUAL_SETS` | einem Schützen | Satzpunkte | `set_result` | Finalrunden im Satzsystem | geplant |

Ein Schusszettel im Wettkampfplan sieht so aus:

```json
{ "id": "ss_101", "target_number": 1, "format": "TEAM_SETS",
  "athletes": 3, "sections": 5, "arrows_per_athlete": 2,
  "team": { "id": "t_7", "name": "BSV Musterstadt" } }
```

- **Die Zahlen sind Daten, kein Format.** „Einzel, 3 Pfeile, 20 Passen“ und „Einzel, 6 Pfeile, 12 Passen“ sind dasselbe Format `INDIVIDUAL_ENDS`. Eine App liest die Maße am Schusszettel und baut daraus ihr Raster.
- Ein Wettkampftag kann mehrere Formate haben, zum Beispiel Qualifikation (`INDIVIDUAL_ENDS`) und Finale (`INDIVIDUAL_SETS`).
- Neue Formate kommen selten dazu, nämlich nur, wenn sich Besitz oder Wertung ändern.

## Funktionen

Eine Funktion ist eine Aufgabe, die eine verbundene App übernehmen kann. Wer sie übernimmt, darf die genannten Objekte schreiben. Was keine App übernimmt, erledigt die Verwaltungs-App.

| Funktion | Bedeutung | Die App schreibt | Formate |
|---|---|---|---|
| `release` | Slots (Match, Durchgang, Runde) freigeben und abschließen, Wettkampftag beenden | [`event_state`](03-objekte.md#freigabe-stand) | alle |
| `lineup` | Die Schützen eines Schusszettels melden | [`lineup`](03-objekte.md#meldung) | `TEAM_SETS` |
| `live-arrows` | Pfeile sofort anzeigen, vor der offiziellen Wertung | [`provisional_section`](03-objekte.md#vorlaufiger-abschnitt) | alle |
| `official-sections` | Die gewerteten Pfeile eines Abschnitts erfassen | [`official_section`](03-objekte.md#offizieller-abschnitt) | alle |
| `penalties` | Strafpunkte erfassen | [`penalty`](03-objekte.md#strafpunkte) | `TEAM_SETS` |
| `shoot-off` | Den Sieger eines Stechens eintragen | [`shoot_off`](03-objekte.md#stechen) | alle |

Eine App, die nur anzeigt, übernimmt keine Funktion und liest einfach.

## Bedarf des Wettkampfs

Die Verwaltungs-App leitet aus dem Plan ab, was der Wettkampf heute nutzt, und nennt es beim [Beitritt](04-beitritt.md) als `needs`:

```json
"needs": {
  "formats": ["TEAM_SETS"],
  "functions": ["release", "lineup", "live-arrows", "official-sections", "penalties"]
}
```

- Der Bedarf steht zu Beginn fest und ändert sich während des Wettkampfs nicht.
- Er enthält nur, was heute vorkommt. Kann die Verwaltungs-App zum Beispiel K.-o.-Runden, hat heute aber kein Schusszettel `shoot_off = true`, fehlt `shoot-off`. Dann ist es egal, ob eine verbundene App Stechen kann.

## Der Abgleich

Beim Beitritt meldet die App, welche Formate sie kann und welche Funktionen sie übernehmen möchte. Die Verwaltungs-App antwortet mit dem Bedarf und den gewährten Funktionen. Beide Seiten zeigen dem Nutzer daraus dieselbe Übersicht:

```
Wettkampf heute                      SiaScore 2.3
  Formate
    TEAM_SETS                        ✓
  Funktionen
    Freigeben                        ✓ App
    Meldung erfassen                 ✓ App
    Offizielle Abschnitte            ✓ App
    Strafpunkte                      ↩ Verwaltung
    Pfeile live                      ↩ Verwaltung (oder eine andere App)
```

| Ergebnis | Bedeutung |
|---|---|
| Format ✓ | Die App versteht die Schusszettel. |
| Format ✗ | Die App kann Schusszettel dieses Formats nicht bedienen. Betrifft das alle Schusszettel, ist sie hier nicht lauffähig. |
| Funktion ✓ App | Die App übernimmt die Funktion. |
| Funktion ↩ Verwaltung | Die Verwaltungs-App erledigt sie. Das ist kein Fehler, nur umständlicher. |

**Die App entscheidet**, ob sie lauffähig ist. Sie kennt ihren eigenen Mindestumfang: Eine Scoring App ohne `official-sections` ist zum Beispiel sinnlos. Die Verwaltungs-App lehnt keine App ab, sondern zeigt dem Veranstalter den Abgleich in ihrer Verbindungsliste.

## Labels

Ein Label sagt einem Veranstalter ohne Technikwissen, ob zwei Apps zusammenpassen. Es nennt die Art der App, die Formate und die Funktionen:

- „BowFlow Verwaltung · TEAM_SETS“ mit den Funktionen, die sie verbundenen Apps überlassen kann.
- „BowFlow App · TEAM_SETS · Freigabe, Meldung, offizielle Abschnitte“.

Für den Veranstalter gilt: **Das Format muss auf beiden Labels stehen.** Alles andere ist Komfort.

Labels kann jeder mit dem Bericht des [Prüfwerkzeugs](08-pruefung.md) einreichen, vergeben werden sie vom Gremium. Der Name „BowFlow“ allein ist kein Label. Siehe [GOVERNANCE.md](../../GOVERNANCE.md).
