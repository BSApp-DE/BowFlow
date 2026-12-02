#!/usr/bin/env python3
"""Erzeugt core/api/openapi.yaml aus core/spec.yaml.

Beitritt, Snapshot und Webhook sind hier fest beschrieben, die Pfade der Objekte entstehen aus `objects` in
core/spec.yaml. So passen Spezifikation und OpenAPI immer zusammen.

Aufruf:  python tools/make_openapi.py      (danach: python tools/validate.py)
"""
from __future__ import annotations

import re
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
SPEC = yaml.safe_load((ROOT / "core/spec.yaml").read_text(encoding="utf-8"))
SCHEMAS = "../schemas/"

PARAMS = {
    "event_id": {"name": "event_id", "in": "path", "required": True, "schema": {"type": "string", "maxLength": 64}},
    "scoresheet_id": {"name": "scoresheet_id", "in": "path", "required": True, "schema": {"type": "string", "maxLength": 64},
                      "description": "ID des Schusszettels aus dem Wettkampfplan."},
    "team_id": {"name": "team_id", "in": "path", "required": True, "schema": {"type": "string", "maxLength": 64},
                "description": "ID der Mannschaft aus dem Wettkampfplan."},
    "section_number": {"name": "section_number", "in": "path", "required": True, "schema": {"type": "integer", "minimum": 1},
                       "description": "Nummer des Abschnitts (Satz, Passe), ab 1."},
}
PARAM_NAMES = {"event_id": "EventId", "scoresheet_id": "ScoresheetId", "team_id": "TeamId", "section_number": "SectionNumber"}


def resp(name: str) -> dict:
    return {"$ref": f"#/components/responses/{name}"}


def json_body(schema_ref: str, description: str = "OK") -> dict:
    return {"description": description, "content": {"application/json": {"schema": {"$ref": schema_ref}}}}


def object_paths() -> dict:
    paths = {}
    for obj in SPEC["objects"]:
        names = ["event_id"] + re.findall(r"\{([a-z_]+)\}", obj["path"])
        params = [{"$ref": f"#/components/parameters/{PARAM_NAMES[n]}"} for n in names]
        schema = SCHEMAS + obj["schema"]
        fn = obj.get("function")
        common = {"tags": ["Objekte"], "security": [{"bearerAuth": []}], "parameters": params}
        ops = {"get": dict(common, summary=f"{obj['title']} lesen",
                           description="Jede verbundene App darf lesen.",
                           responses={"200": json_body(schema), "401": resp("Unauthorized"), "404": resp("NotFound")})}
        if fn:
            ops["put"] = dict(common, summary=f"{obj['title']} schreiben",
                              description=f"Nur mit der gewährten Funktion `{fn}`. Schlüsselfelder im Objekt müssen gleich den "
                                          f"Werten im Pfad sein. Es gilt der letzte Schreibzugriff.",
                              requestBody={"required": True, "content": {"application/json": {"schema": {"$ref": schema}}}},
                              responses={"200": json_body(schema), "401": resp("Unauthorized"), "403": resp("Forbidden"),
                                         "404": resp("NotFound"), "422": resp("ValidationFailed")})
        if obj.get("deletable"):
            ops["delete"] = dict(common, summary=f"{obj['title']} löschen",
                                 description=f"Nur mit der gewährten Funktion `{fn}`.",
                                 responses={"204": {"description": "Gelöscht"}, "401": resp("Unauthorized"),
                                            "403": resp("Forbidden"), "404": resp("NotFound")})
        paths["/events/{event_id}" + obj["path"]] = ops
    return paths


def build() -> dict:
    paths = {
        "/join": {"post": {
            "summary": "Mit dem 6-stelligen Code beitreten", "tags": ["Beitritt"],
            "description": "Einmaliger Code, 30 Minuten gültig. Die App meldet ihre Formate und die Funktionen, die sie übernehmen "
                           "möchte. Die Antwort enthält das Token, den Bedarf des Wettkampfs (`needs`), die gewährten Funktionen "
                           "(`granted`) und, wenn die App eine `webhook_url` angegeben hat, das Webhook-Geheimnis. Die "
                           "Verwaltungs-App lehnt keine App ab; die App entscheidet anhand von `needs` und `granted`, ob sie "
                           "lauffähig ist.",
            "requestBody": {"required": True, "content": {"application/json": {"schema": {"$ref": SCHEMAS + "join.schema.json#/$defs/JoinRequest"}}}},
            "responses": {"201": json_body(SCHEMAS + "join.schema.json#/$defs/JoinResponse", "Beigetreten"),
                          "401": {"description": "Code ungültig, abgelaufen oder bereits benutzt (zählt als Fehlversuch)",
                                  "content": {"application/json": {"schema": {"$ref": SCHEMAS + "problem.schema.json"}}}},
                          "422": resp("ValidationFailed"),
                          "429": {"description": "Zu viele Fehlversuche, später erneut versuchen",
                                  "content": {"application/json": {"schema": {"$ref": SCHEMAS + "problem.schema.json"}}}}}}},
        "/events/{event_id}/snapshot": {"get": {
            "summary": "Snapshot: alle Objekte auf einmal", "tags": ["Snapshot"], "security": [{"bearerAuth": []}],
            "description": "Alle Objekte des Wettkampfs, dazu Bedarf, gewährte Funktionen und die `sequence` dieser App. Für Start, "
                           "Verbindungsabriss, Lücke in der Laufnummer, Sicherheitsnetz (alle 60 s bei Apps mit Webhook) und Abruf "
                           "auf Nutzeraktion. Wartende Benachrichtigungen bis zur `sequence` des Snapshots werden verworfen.",
            "parameters": [{"$ref": "#/components/parameters/EventId"}, {"$ref": "#/components/parameters/Since"}],
            "responses": {"200": json_body(SCHEMAS + "snapshot.schema.json"), "304": resp("NotModified"),
                          "401": resp("Unauthorized"), "404": resp("NotFound")}}},
    }
    paths.update(object_paths())
    problem = {"application/json": {"schema": {"$ref": SCHEMAS + "problem.schema.json"}}}
    params = {PARAM_NAMES[k]: v for k, v in PARAMS.items()}
    params["Since"] = {"name": "since", "in": "query", "required": False, "schema": {"type": "integer", "minimum": 0},
                       "description": "Zuletzt verarbeitete `sequence` der App. Ist sie gleich der aktuellen `sequence` dieser App, "
                                      "antwortet die Verwaltungs-App mit `304`, sonst mit dem vollständigen Snapshot."}
    return {
        "openapi": "3.1.0",
        "info": {"title": "BowFlow API", "version": f"{SPEC['version']}.0.0-draft",
                 "description": "Beitritt, Snapshot, Objekte und Webhook. Erzeugt aus core/spec.yaml mit tools/make_openapi.py. "
                                "Lesen darf jede verbundene App alles, schreiben nur die Objekte ihrer gewährten Funktionen."},
        "servers": [{"url": "https://{host}/bowflow/v1", "variables": {"host": {
            "default": "league.example.org", "description": "Adresse der Verwaltungs-App (`base_url` in der Doku ist `https://{host}`)."}}}],
        "paths": paths,
        "webhooks": {"notification": {"post": {
            "summary": "Benachrichtigung der Verwaltungs-App an eine verbundene App",
            "description": "Optional: nur an Apps, die beim Beitritt eine `webhook_url` angegeben haben. Nie an die App, die die "
                           "Änderung geschrieben hat. Header `X-BowFlow-Signature: sha256=<HMAC-SHA256 des Bodys mit dem "
                           "webhook_secret, hexadezimal>`. Antwort `2xx` quittiert; sonst Wiederholung nach 5 s, 30 s, 2 min, "
                           "10 min, 30 min, 1 h.",
            "requestBody": {"required": True, "content": {"application/json": {"schema": {"$ref": SCHEMAS + "notification.schema.json"}}}},
            "responses": {"200": {"description": "Angenommen"}}}}},
        "components": {
            "securitySchemes": {"bearerAuth": {"type": "http", "scheme": "bearer",
                                               "description": "Token aus dem Beitritt; gilt bis zum Ende des Wettkampftags."}},
            "parameters": params,
            "responses": {
                "NotModified": {"description": "Nichts geändert seit `since`. Kein Body."},
                "Unauthorized": {"description": "Token fehlt oder ist ungültig", "content": problem},
                "Forbidden": {"description": "Schreiben ohne die passende gewährte Funktion (`FORBIDDEN`) oder außerhalb des "
                                            "erlaubten Zeitfensters (`OUTSIDE_TIME_WINDOW`)", "content": problem},
                "NotFound": {"description": "Wettkampf oder Objekt unbekannt oder noch nicht vorhanden", "content": problem},
                "ValidationFailed": {"description": "Objekt entspricht nicht dem Schema oder seine Schlüsselfelder weichen vom Pfad ab",
                                     "content": problem}}},
    }


def main() -> None:
    out = ROOT / "core/api/openapi.yaml"
    text = "# Erzeugt von tools/make_openapi.py aus core/spec.yaml. Nicht von Hand ändern.\n"
    text += yaml.safe_dump(build(), sort_keys=False, allow_unicode=True, width=120)
    out.write_text(text, encoding="utf-8", newline="\n")
    print(f"geschrieben: {out.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
