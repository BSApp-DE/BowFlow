#!/usr/bin/env python3
"""Prüft die BowFlow-Spezifikation auf innere Konsistenz (Kern und alle Gruppen).

Geprüft werden:
  1. Alle JSON Schemas (Meta-Schema) und ihre $ref-Auflösung
  2. Alle Beispiele gegen das in examples/index.yaml genannte Schema ("core:" verweist auf ein Kern-Schema)
  3. OpenAPI-Dateien gegen die OpenAPI-3.1-Spezifikation
  4. Je Gruppe: group.yaml passt zu Schemas, Snapshot, OpenAPI (Pfade, Methoden), README (Benachrichtigungs-Typen)
     und zur Übersicht in core/docs/02-gruppen.md; Voraussetzungen ohne Schleifen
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
errors: list[str] = []
units = [ROOT / "core"] + sorted((ROOT / "groups").glob("*/"))  # Kern und Gruppen


def fail(msg: str) -> None:
    errors.append(msg)
    print(f"  FEHLER: {msg}")


def section(title: str) -> None:
    print(f"\n== {title}")


def rel(p: Path) -> str:
    return str(p.relative_to(ROOT))


# --- 1. Schemas -----------------------------------------------------------------------------
section("Schemas")
schemas: dict[Path, dict] = {}
resources = []
for unit in units:
    for f in sorted((unit / "schemas").glob("*.schema.json")):
        s = json.loads(f.read_text())
        try:
            Draft202012Validator.check_schema(s)
        except Exception as e:  # noqa: BLE001
            fail(f"{rel(f)}: {e}")
            continue
        schemas[f] = s
        resources.append((s["$id"], Resource.from_contents(s)))
registry = Registry().with_resources(resources)
print(f"  {len(schemas)} Schemas gültig")

# --- 2. Beispiele ---------------------------------------------------------------------------
section("Beispiele")
count = 0
for unit in units:
    idx_path = unit / "examples/index.yaml"
    if not idx_path.exists():
        continue
    listed = set()
    for entry in yaml.safe_load(idx_path.read_text()):
        f, ref = entry["file"], entry["schema"]
        listed.add(f)
        path = unit / "examples" / f
        if not path.exists():
            fail(f"{rel(unit)}: Beispiel fehlt: {f}")
            continue
        fname, _, frag = ref.partition("#")
        sdir = ROOT / "core" if fname.startswith("core:") else unit
        sfile = sdir / "schemas" / fname.removeprefix("core:")
        if sfile not in schemas:
            fail(f"{rel(path)}: unbekanntes Schema {fname}")
            continue
        sch = {"$ref": schemas[sfile]["$id"] + ("#" + frag if frag else "")}
        for err in Draft202012Validator(sch, registry=registry).iter_errors(json.loads(path.read_text())):
            fail(f"{rel(path)}: {'/'.join(map(str, err.absolute_path)) or '<root>'}: {err.message}")
        count += 1
    for p in (unit / "examples").glob("*.json"):
        if p.name not in listed:
            fail(f"{rel(p)}: nicht in index.yaml")
print(f"  {count} Beispiele geprüft")

# --- 3. OpenAPI -----------------------------------------------------------------------------
section("OpenAPI")
openapis: dict[Path, dict] = {}
try:
    from openapi_spec_validator import validate
    from openapi_spec_validator.readers import read_from_filename

    have_validator = True
except ImportError:
    have_validator = False
    print("  übersprungen (openapi-spec-validator nicht installiert)")
for unit in units:
    f = unit / "api/openapi.yaml"
    if not f.exists():
        continue
    openapis[unit] = yaml.safe_load(f.read_text())
    if have_validator:
        try:
            spec, base_uri = read_from_filename(str(f))
            validate(spec, base_uri=base_uri)
            print(f"  {rel(f)} ok")
        except Exception as e:  # noqa: BLE001
            fail(f"{rel(f)}: {str(e)[:300]}")

# --- 4. Gruppen -----------------------------------------------------------------------------
section("Gruppen")
groups: dict[str, dict] = {}
for unit in units[1:]:
    mpath = unit / "group.yaml"
    if not mpath.exists():
        fail(f"{rel(unit)}: group.yaml fehlt")
        continue
    groups[unit.name] = yaml.safe_load(mpath.read_text())
overview = (ROOT / "core/docs/02-gruppen.md").read_text()
rows = {}
for line in overview.splitlines():
    cols = [c.strip() for c in line.strip().strip("|").split("|")]
    m = re.match(r"\[`([a-z0-9-]+)`\]", cols[0]) if line.startswith("| [`") else None
    if m and len(cols) >= 3:
        rows[m.group(1)] = set(re.findall(r"`([a-z0-9-]+)`", cols[2]))
for unit in units[1:]:
    g = groups.get(unit.name)
    if g is None:
        continue
    name = g["group"]
    if name != unit.name:
        fail(f"{rel(unit / 'group.yaml')}: group '{name}' passt nicht zum Ordner {unit.name}")
    if name == "core":
        fail(f"{name}: der Name core ist für den Katalog reserviert")
    if not isinstance(g.get("version"), int) or g["version"] < 1:
        fail(f"{name}: version muss eine ganze Zahl ab 1 sein")
    requires = g.get("requires", [])
    for dep in requires:
        if dep not in groups:
            fail(f"{name}: requires nennt unbekannte Gruppe {dep}")
    if name in rows:
        if rows[name] != set(requires):
            fail(f"{name}: Voraussetzungen in core/docs/02-gruppen.md ({sorted(rows[name])}) weichen von group.yaml ab ({sorted(requires)})")
    else:
        fail(f"{name}: fehlt in der Übersicht in core/docs/02-gruppen.md")
    paths = openapis.get(unit, {}).get("paths", {})
    docs = (unit / "README.md").read_text() if (unit / "README.md").exists() else ""
    if not docs:
        fail(f"{name}: README.md fehlt")
    types = set()
    for obj in g["objects"]:
        oname = obj["name"]
        if unit / "schemas" / obj["schema"] not in schemas:
            fail(f"{name}/{oname}: Schema {obj['schema']} fehlt")
        ops = paths.get("/events/{event_id}" + obj["path"])
        if ops is None:
            fail(f"{name}/{oname}: Pfad {obj['path']} fehlt in der OpenAPI")
            continue
        want = {"get"} | ({"put"} if obj["access"] == "read_write" else set()) | ({"delete"} if obj.get("deletable") else set())
        have = set(ops) - {"parameters"}
        if want != have:
            fail(f"{name}/{oname}: Methoden {sorted(have)} statt {sorted(want)}")
        if obj["access"] not in ("read", "read_write"):
            fail(f"{name}/{oname}: access ungültig")
        types.add(f"{oname}.updated")
        if obj.get("deletable"):
            types.add(f"{oname}.deleted")
    snap = g["snapshot"]
    if f"/events/{{event_id}}/groups/{name}/snapshot" not in paths:
        fail(f"{name}: Snapshot-Pfad /events/{{event_id}}/groups/{name}/snapshot fehlt in der OpenAPI")
    sfile = unit / "schemas" / snap["schema"]
    if sfile not in schemas:
        fail(f"{name}: Snapshot-Schema {snap['schema']} fehlt")
    else:
        props = schemas[sfile].get("properties", {})
        if "sequence" not in props:
            fail(f"{name}: Snapshot enthält kein Feld sequence")
        expected = {"sequence"}
        for obj in g["objects"]:
            key = obj["name"] + ("s" if "{" in obj["path"] else "")
            expected.add(key)
            if key not in props:
                fail(f"{name}: Snapshot enthält kein Feld {key} für das Objekt {obj['name']}")
        for extra in sorted(set(props) - expected):
            fail(f"{name}: Snapshot enthält das unbekannte Feld {extra}")
    for t in sorted(types):
        if f"`{t}`" not in docs:
            fail(f"{name}: Typ {t} fehlt in der README")
    # Beispiele für Benachrichtigungen: richtige Gruppe, erlaubter Typ
    for ex in (unit / "examples").glob("notification-*.json"):
        note = json.loads(ex.read_text())
        if note["group"] != name:
            fail(f"{rel(ex)}: group {note['group']} statt {name}")
        if note["type"] not in types:
            fail(f"{rel(ex)}: Typ {note['type']} ist in der Gruppe nicht definiert")
    # Template-Schlüssel stehen in der Doku
    for key, placeholders in g.get("link_templates", {}).items():
        if f"`{key}`" not in docs:
            fail(f"{name}: link_templates-Schlüssel {key} fehlt in der README")
        for ph in placeholders:
            if "{" + ph + "}" not in docs:
                fail(f"{name}: Platzhalter {{{ph}}} fehlt in der README")
    # Schemas verweisen nur auf eigene Gruppe, Kern und Voraussetzungen
    for f in sorted((unit / "schemas").glob("*.schema.json")):
        for ref in re.findall(r'"\$ref": "([^"]+)"', f.read_text()):
            m = re.match(r"\.\./\.\./([a-z0-9-]+)/schemas/", ref)
            if m and m.group(1) != name and m.group(1) not in requires:
                fail(f"{rel(f)}: verweist auf Gruppe {m.group(1)}, die nicht in requires steht")
    print(f"  {name}@{g['version']}: {len(g['objects'])} Objekte, {len(types)} Typen, requires {requires or '-'}")
# Keine Abhängigkeitsschleifen
def has_cycle(n: str, seen: tuple = ()) -> bool:
    return n in seen or any(has_cycle(d, seen + (n,)) for d in groups.get(n, {}).get("requires", []) if d in groups)
for n in groups:
    if has_cycle(n):
        fail(f"{n}: Abhängigkeitsschleife in requires")

# --- 5. Markdown-Links -----------------------------------------------------------------------
section("Markdown-Links")
checked = 0
for md in ROOT.rglob("*.md"):
    for m in re.finditer(r"\]\(([^)#\s]+)(#[^)]*)?\)", md.read_text()):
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
