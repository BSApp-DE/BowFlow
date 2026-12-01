# Gruppe `knockout` · K.-o.-Runde

Was bei einer K.-o.-Runde zusätzlich nötig ist: das Stechen bei Satzgleichstand. Die Paarungen und der Turnierbaum kommen später dazu.

- Version: 1 · Voraussetzt: [`scoresheet`](../scoresheet/README.md), [`results-sets`](../results-sets/README.md) (`shoot_off_pending`)
- Beitritt, Katalog, Webhooks und Snapshot kommen aus dem [Kern](../../core/docs/02-gruppen.md).

Pfade relativ zu `{base_url}/bowflow/v1/events/{event_id}`.

| Objekt | Pfad | Verbundene App | Schema |
|---|---|---|---|
| Stechen | `/scoresheets/{scoresheet_id}/shoot-off` | lesen, schreiben, löschen | [shoot-off](schemas/shoot-off.schema.json) |
| Snapshot | `/groups/knockout/snapshot` | lesen | [snapshot](schemas/snapshot.schema.json) |

## Benachrichtigungen

| Typ | Objekt | Wer löst aus |
|---|---|---|
| `shoot_off.updated` | Ergebnis des Stechens | verbundene App oder Verwaltungs-App |
| `shoot_off.deleted` | Ergebnis des Stechens zurückgenommen | verbundene App oder Verwaltungs-App |

## Stechen

Objekt `shoot_off`: `scoresheet_id` und `won`. Nur im Modus `KNOCKOUT` des Wettkampfplans. Erfasst wird ausschließlich der **Sieger**, keine Pfeile.

- Ein Stechen ist fällig, wenn nach allen Sätzen Satzgleichstand herrscht. Das erkennen die Apps an `shoot_off_pending = true` in den Satz-Ergebnissen.
- Die App meldet den Sieger für einen der beiden Schusszettel der Begegnung (`won: true`). Die Verwaltungs-App leitet daraus den Verlierer ab.
- Solange das Stechen aussteht, ist das Match nicht entschieden (`decided = false`) und darf nicht `COMPLETED` werden.
- Eingetragen wird das Stechen in der Scoring App (durch den Kampfrichter). Die Verwaltungs-App hat die Hoheit und kann es korrigieren, auch zurücknehmen (`DELETE`); sie schickt dann `shoot_off.updated` bzw. `shoot_off.deleted` an alle Apps mit der Gruppe.

## Offene Punkte

- Paarungen und Turnierbaum einer K.-o.-Runde sind noch nicht standardisiert. Sie kommen als Objekte in einer neuen Version dieser Gruppe dazu.
