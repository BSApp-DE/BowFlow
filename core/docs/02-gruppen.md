# Kern 2 · Gruppen und Katalog

Eine **Gruppe** bündelt Objekte, die fachlich zusammengehören und zusammen angeboten werden. Ein Wettkampf ist die Menge der Gruppen, die seine Verwaltungs-App anbietet.

| Gruppe | Inhalt | Voraussetzt | Status |
|---|---|---|---|
| [`participants`](../../groups/participants/README.md) | Teilnehmer: Mannschaften und ihre Schützen | – | Entwurf |
| [`competition-plan`](../../groups/competition-plan/README.md) | Wettkampfplan und Freigabe-Stand | `participants` | Entwurf |
| [`scoresheet`](../../groups/scoresheet/README.md) | Schusszettel: Meldung, vorläufige und offizielle Abschnitte mit Pfeilwerten | `competition-plan`, `participants` | Entwurf |
| [`results-sets`](../../groups/results-sets/README.md) | Ergebnisse im Satzsystem | `scoresheet` | Entwurf |
| [`ranking`](../../groups/ranking/README.md) | Rangliste (Tabelle) | – | Entwurf |
| [`knockout`](../../groups/knockout/README.md) | K.-o.-Runde: Stechen | `scoresheet`, `results-sets` | Entwurf |

Weitere Gruppen (zum Beispiel `results-cumulative` für die Wertung nach Ringsumme) kommen dazu, wenn sie gebraucht werden. Wie Liga und Meisterschaft sich überschneiden, steht in [Liga und Meisterschaft](../../docs/04-liga-und-meisterschaft.md).

## Regeln für Gruppen

1. **Jedes Objekt gehört zu genau einer Gruppe.** Diese Gruppe besitzt Schema, Pfad und Version des Objekts. Andere Gruppen nutzen es über eine Abhängigkeit, nie über eine Kopie.
2. **Gruppen deklarieren Abhängigkeiten** (`requires`). Ein Schema darf nur auf Schemas der eigenen Gruppe, des Kerns und der Gruppen in `requires` verweisen. Die Verwaltungs-App bietet eine Gruppe nur an, wenn sie auch alle ihre Voraussetzungen anbietet.
3. **Die Gruppe ist die Einheit beim Beitritt.** Eine App fordert eine Gruppe ganz an oder gar nicht. Einzelne Objekte einer Gruppe werden nicht einzeln angeboten.
4. **Eine Version je Gruppe.** Die Version ist eine ganze Zahl. Ein Wettkampf bietet je Gruppe genau eine Version an.
   - Ohne neue Version erlaubt: neue optionale Felder, neue Werte in offenen Feldern (`extensions`).
   - Neue Version nötig: ein neues Objekt, neue Pflichtfelder, entfernte oder umbenannte Felder, geänderte Bedeutung.
5. **Zugriff.** Die Gruppe legt je Objekt fest, ob verbundene Apps es nur lesen (`read`) oder auch schreiben dürfen (`read_write`, optional mit `deletable`). Eine App darf ein Objekt schreiben, wenn ihr die Gruppe mit `read_write` gewährt ist **und** das Objekt `read_write` ist.
6. **Snapshot je Gruppe.** Jede Gruppe hat einen Snapshot unter `/events/{event_id}/groups/<name>/snapshot` mit eigener `sequence`, siehe [Zustellung](04-zustellung.md).
7. **Benachrichtigungs-Typen** sind `<objekt>.updated` und bei löschbaren Objekten `<objekt>.deleted`. Jede Benachrichtigung trägt ihre Gruppe.
8. **Erweiterungsfelder.** Objekte, die offen für Zusatzinformationen sind, haben ein Feld `extensions`. Die Schlüssel darin definiert eine Gruppe (nicht notwendig die Heimat-Gruppe des Objekts), und die Definition steht in deren README. Zum Beispiel definiert `results-sets` den Schlüssel `penalty_points` für die offiziellen Abschnitte des Scoresheets. Unbekannte Schlüssel ignorieren Apps.
9. **Link-Vorlagen** gehören zur Gruppe: Sie legt Schlüssel und Platzhalter fest, siehe [Beitritt](03-beitritt.md#link-vorlagen).

## Aufbau einer Gruppe

```
groups/<name>/
├── README.md        Zweck, Objekte, Benachrichtigungen, Regeln, Begriffe
├── group.yaml       maschinenlesbare Beschreibung (Version, Voraussetzungen, Objekte, Pfade, Zugriff)
├── schemas/         JSON Schemas der Objekte und des Snapshots
├── api/openapi.yaml Pfade der Objekte und des Snapshots
└── examples/        Beispielobjekte, gegen die Schemas geprüft
```

`group.yaml` enthält:

```yaml
group: scoresheet            # Name, kebab-case, gleich dem Ordnernamen
title: Scoresheet
version: 1
requires: [competition-plan, participants]
link_templates:              # Schlüssel und Platzhalter für link_templates beim Beitritt
  scoresheet: [scoresheet_id]
objects:                     # Pfade relativ zu /events/{event_id}
  - {name: lineup, path: "/scoresheets/{scoresheet_id}/lineup", schema: lineup.schema.json, access: read_write, deletable: true}
snapshot:
  schema: snapshot.schema.json
```

Der Snapshot einer Gruppe enthält `sequence` und für jedes Objekt der Gruppe ein Feld: Objekte ohne Parameter im Pfad unter ihrem Namen (`competition_plan`), Objekte mit Parametern als Liste unter dem Namen im Plural (`lineups`).

`python tools/validate.py` prüft, dass `group.yaml`, Schemas, OpenAPI und Doku zusammenpassen.

## Der Katalog

Der Katalog sagt, was ein Wettkampf anbietet und was eine App davon benutzen darf. Er ist Teil der Antwort auf den Beitritt ([Beitritt](03-beitritt.md)) und danach abrufbar (`GET /events/{event_id}/catalog`). Er hat zwei Teile:

- `offered`: alle Gruppen des Wettkampfs, je mit `version`.
- `granted`: die Gruppen, die diese App benutzen darf, je mit `version` und `access`. Das schließt Voraussetzungen ein, die die App nicht selbst angefordert hat (`implied_by`).

Der Katalog gehört zur reservierten Gruppe `core` und verhält sich wie jede Gruppe: eigene `sequence`, `since` und `304`, optional `catalog.updated` per Webhook.

**Der Katalog wächst, Gruppen verschwinden nie.** Kommt eine Gruppe dazu (zum Beispiel `knockout` zu Beginn der K.-o.-Runde), steht sie danach in `offered`. Hatte die App sie beim Beitritt angefordert, aber sie war noch nicht verfügbar, gewährt die Verwaltungs-App sie jetzt mit dem angeforderten Zugriff und meldet das als `catalog.updated`. Eine einmal angebotene Gruppe bleibt bis zum Ende des Wettkampfs im Katalog.

## Überschneidungen zwischen Wettkampfarten

Was in mehreren Wettkampfarten gleich ist (Pfeilwerte, Meldung der Schützen, Rangliste), steht in genau einer Gruppe, die beide Wettkampfarten nutzen. Was sich unterscheidet (zum Beispiel die Wertungsart), steht in eigenen Gruppen. So gibt es keine doppelte Implementierung, und der Beitritt zeigt sofort, welche Teile eine App versteht.
