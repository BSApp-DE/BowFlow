#!/usr/bin/env python3
"""Prüft die BowFlow-Spezifikation auf innere Konsistenz.

Geprüft werden:
  1. Alle JSON Schemas (Meta-Schema) und ihre $ref-Auflösung
  2. Alle Beispiele gegen das in core/examples/index.yaml genannte Schema
  3. Die OpenAPI gegen die OpenAPI-3.1-Spezifikation, und dass sie aktuell aus core/spec.yaml erzeugt ist
  4. core/spec.yaml: Formate und Funktionen stimmen mit den Schemas überein, jedes Objekt hat Schema, Pfad und
     Methoden in der OpenAPI, der Snapshot hat ein Feld je Objekt, die Doku nennt Pfade, Funktionen und Typen
  5. Interne Markdown-Links zeigen auf vorhandene Dateien

Aufruf:  python tools/validate.py     (Abhängigkeiten: jsonschema, pyyaml, openapi-spec-validator)
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import yaml
from jsonschema import Draft202012Validator
from referencing import Registry, Resource

ROOT = Path(__file__).resolve().parent.parent
CORE = ROOT / "core"
sys.path.insert(0, str(ROOT))
errors: list[str] = []


def fail(msg: str) -> None:
    errors.append(msg)
    print(f"  FEHLER: {msg}")


def section(title: str) -> None:
    print(f"\n== {title}")


def rel(p: Path) -> str:
    return p.relative_to(ROOT).as_posix()


def read(p: Path) -> str:
    return p.read_text(encoding="utf-8")


# --- 1. Schemas -----------------------------------------------------------------------------
section("Schemas")
schemas: dict[str, dict] = {}
resources = []
for f in sorted((CORE / "schemas").glob("*.schema.json")):
    s = json.loads(read(f))
    try:
        Draft202012Validator.check_schema(s)
    except Exception as e:  # noqa: BLE001
        fail(f"{rel(f)}: {e}")
        continue
    if not s.get("$id", "").endswith("/core/schemas/" + f.name):
        fail(f"{rel(f)}: $id passt nicht zum Dateinamen")
    schemas[f.name] = s
    resources.append((s["$id"], Resource.from_contents(s)))
registry = Registry().with_resources(resources)
for name, s in schemas.items():
    for ref in re.findall(r'"\$ref": "([^"#]+)', json.dumps(s)):
        if ref not in schemas:
            fail(f"core/schemas/{name}: $ref auf unbekannte Datei {ref}")
print(f"  {len(schemas)} Schemas gültig")


def validate(instance, ref: str) -> list[str]:
    fname, _, frag = ref.partition("#")
    if fname not in schemas:
        return [f"unbekanntes Schema {fname}"]
    v = Draft202012Validator({"$ref": schemas[fname]["$id"] + ("#" + frag if frag else "")}, registry=registry)
    return [f"{'/'.join(map(str, e.absolute_path)) or '<root>'}: {e.message}" for e in v.iter_errors(instance)]


# --- 2. Beispiele ---------------------------------------------------------------------------
section("Beispiele")
examples: dict[str, object] = {}
listed = set()
for entry in yaml.safe_load(read(CORE / "examples/index.yaml")):
    f, ref = entry["file"], entry["schema"]
    listed.add(f)
    path = CORE / "examples" / f
    if not path.exists():
        fail(f"core/examples: Beispiel fehlt: {f}")
        continue
    examples[f] = json.loads(read(path))
    for err in validate(examples[f], ref):
        fail(f"{rel(path)}: {err}")
for p in (CORE / "examples").glob("*.json"):
    if p.name not in listed:
        fail(f"{rel(p)}: nicht in index.yaml")
print(f"  {len(listed)} Beispiele geprüft")

# --- 3. OpenAPI -----------------------------------------------------------------------------
section("OpenAPI")
api_file = CORE / "api/openapi.yaml"
openapi = yaml.safe_load(read(api_file))
try:
    from openapi_spec_validator import validate as validate_openapi
    from openapi_spec_validator.readers import read_from_filename

    spec_dict, base_uri = read_from_filename(str(api_file))
    validate_openapi(spec_dict, base_uri=base_uri)
    print(f"  {rel(api_file)} ok")
except ImportError:
    print("  Prüfung gegen OpenAPI 3.1 übersprungen (openapi-spec-validator nicht installiert)")
except Exception as e:  # noqa: BLE001
    fail(f"{rel(api_file)}: {str(e)[:300]}")
from tools.make_openapi import build  # noqa: E402

if build() != openapi:
    fail(f"{rel(api_file)} ist nicht aktuell: python tools/make_openapi.py ausführen")

# --- 4. spec.yaml ---------------------------------------------------------------------------
section("Formate, Funktionen, Objekte")
spec = yaml.safe_load(read(CORE / "spec.yaml"))
common = schemas["common.schema.json"]["$defs"]
formats = [f["name"] for f in spec["formats"]]
functions = [f["name"] for f in spec["functions"]]
objects = {o["name"]: o for o in spec["objects"]}
docs_formats = read(CORE / "docs/02-formate-und-funktionen.md")
docs_objects = read(CORE / "docs/03-objekte.md")

if len(set(formats)) != len(formats) or len(set(functions)) != len(functions) or len(objects) != len(spec["objects"]):
    fail("core/spec.yaml: Namen von Formaten, Funktionen oder Objekten doppelt")
if set(common["Format"]["enum"]) != set(formats):
    fail(f"common.schema.json Format {common['Format']['enum']} weicht von core/spec.yaml ab {formats}")
for f in formats:
    if f"`{f}`" not in docs_formats:
        fail(f"Format {f} fehlt in core/docs/02-formate-und-funktionen.md")
for fn in spec["functions"]:
    if not re.fullmatch(common["Function"]["pattern"], fn["name"]):
        fail(f"Funktion {fn['name']}: Name passt nicht zum Muster")
    fs = fn["formats"]
    if fs != "all" and not set(fs) <= set(formats):
        fail(f"Funktion {fn['name']}: unbekannte Formate {sorted(set(fs) - set(formats))}")
    if not any(o.get("function") == fn["name"] for o in spec["objects"]):
        fail(f"Funktion {fn['name']}: kein Objekt wird mit ihr geschrieben")
    if f"`{fn['name']}`" not in docs_formats:
        fail(f"Funktion {fn['name']} fehlt in core/docs/02-formate-und-funktionen.md")

paths = openapi.get("paths", {})
types: set[str] = set()
for name, obj in objects.items():
    if obj["schema"] not in schemas:
        fail(f"Objekt {name}: Schema {obj['schema']} fehlt")
    fn = obj.get("function")
    if fn is not None and fn not in functions:
        fail(f"Objekt {name}: unbekannte Funktion {fn}")
    if obj.get("deletable") and not fn:
        fail(f"Objekt {name}: deletable ohne function")
    ops = paths.get("/events/{event_id}" + obj["path"])
    if ops is None:
        fail(f"Objekt {name}: Pfad {obj['path']} fehlt in der OpenAPI")
    else:
        want = {"get"} | ({"put"} if fn else set()) | ({"delete"} if obj.get("deletable") else set())
        have = set(ops) - {"parameters"}
        if want != have:
            fail(f"Objekt {name}: Methoden {sorted(have)} statt {sorted(want)}")
    if f"`{obj['path']}`" not in docs_objects:
        fail(f"Objekt {name}: Pfad {obj['path']} fehlt in core/docs/03-objekte.md")
    if f"`{name}`" not in docs_objects:
        fail(f"Objekt {name}: Name fehlt in core/docs/03-objekte.md")
    types.add(f"{name}.updated")
    if obj.get("deletable"):
        types.add(f"{name}.deleted")

snap_props = set(schemas["snapshot.schema.json"]["properties"])
keys = spec["snapshot_keys"]
if set(keys) != set(objects):
    fail(f"core/spec.yaml: snapshot_keys passt nicht zu den Objekten ({sorted(set(keys) ^ set(objects))})")
expected = {"sequence", "needs", "granted"} | set(keys.values())
if snap_props != expected:
    fail(f"snapshot.schema.json: Felder weichen ab ({sorted(snap_props ^ expected)})")
for name, key in keys.items():
    prop = schemas["snapshot.schema.json"]["properties"].get(key, {})
    is_list = "{" in objects.get(name, {}).get("path", "")
    target = (prop.get("items") or {}).get("$ref") if is_list else prop.get("$ref")
    if target != objects.get(name, {}).get("schema"):
        fail(f"snapshot.schema.json: Feld {key} verweist nicht auf {objects.get(name, {}).get('schema')}")

for f, ex in examples.items():
    if f.startswith("notification-") and ex.get("type") not in types:
        fail(f"core/examples/{f}: Typ {ex.get('type')} gehört zu keinem Objekt")
snap = examples.get("snapshot.json", {})
if snap and not set(snap.get("granted", [])) <= set(snap.get("needs", {}).get("functions", [])):
    fail("core/examples/snapshot.json: granted ist keine Teilmenge von needs.functions")
for key, placeholders in spec["link_templates"].items():
    if f"`{key}`" not in docs_objects or any("{" + p + "}" not in docs_objects for p in placeholders):
        fail(f"Link-Vorlage {key} oder ihre Platzhalter fehlen in core/docs/03-objekte.md")
print(f"  {len(formats)} Formate, {len(functions)} Funktionen, {len(objects)} Objekte, {len(types)} Benachrichtigungs-Typen")

# --- 5. Markdown-Links -----------------------------------------------------------------------
section("Markdown-Links")
checked = 0
for md in ROOT.rglob("*.md"):
    if any(part.startswith(".") or part in ("node_modules", "_site") for part in md.relative_to(ROOT).parts):
        continue
    for m in re.finditer(r"\]\(([^)#\s]+)(#[^)]*)?\)", read(md)):
        target = m.group(1)
        if re.match(r"[a-z]+:", target):
            continue
        checked += 1
        if not (md.parent / target).resolve().exists():
            fail(f"{rel(md)}: Link ins Leere: {target}")
print(f"  {checked} Links geprüft")

print()
if errors:
    print(f"{len(errors)} Fehler")
    sys.exit(1)
print("Alles in Ordnung.")
