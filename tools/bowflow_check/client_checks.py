"""Prüft eine verbundene App (z. B. Scoring App, Spotter App): Das Tool spielt die Verwaltungs-App."""
from __future__ import annotations

import copy
import random
import time

from .common import API, CORE_GROUP, Groups, Report, Schemas, snapshot_key, wait_until
from .mock import MockManagement, serve

CODE_CHARS = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"


def new_code() -> str:
    return "".join(random.choice(CODE_CHARS) for _ in range(6))


class ClientChecker:
    def __init__(self, a, schemas: Schemas, report: Report) -> None:
        self.a, self.schemas, self.r = a, schemas, report
        self.groups = Groups()

    def run(self) -> None:
        r, a = self.r, self.a
        code = a.code or new_code()
        offer = [g.strip() for g in a.offer.split(",")] if getattr(a, "offer", None) else None
        unknown = [g for g in (offer or []) if g not in self.groups]
        if unknown:
            raise SystemExit(f"--offer nennt unbekannte Gruppen: {', '.join(unknown)} (bekannt: {', '.join(self.groups.names())})")
        mgmt = MockManagement(self.groups, self.schemas, codes=[code], retry=[1, 1, 1], deliver=False, offered=offer)
        host, _, port = a.listen.rpartition(":")
        srv = serve(mgmt, host or "0.0.0.0", int(port))  # noqa: S104
        public = (a.public_url or f"http://localhost:{port}").rstrip("/")
        print(f"\nMock-Verwaltungs-App läuft (Wettkampf {mgmt.event_id}).")
        print(f"Angebotene Gruppen: {', '.join(mgmt.offered_groups())}")
        print("Trage in der zu prüfenden App ein:")
        print(f"    Adresse der Verwaltungs-App: {public}")
        print(f"    Beitrittscode:               {code}")
        print(f"    (Basis-Pfad der API: {public}{API})")
        print(f"Warte bis zu {a.wait_join} s auf den Beitritt ...", flush=True)
        try:
            if not mgmt.joined.wait(a.wait_join):
                r.section("Beitritt")
                r.fail("Die App ist beigetreten", f"innerhalb von {a.wait_join} s kein POST /join angekommen")
                return
            self.run_checks(mgmt)
        finally:
            mgmt.stop()
            srv.shutdown()
            srv.server_close()

    def run_checks(self, mgmt: MockManagement) -> None:
        r, a = self.r, self.a
        app = next(iter(mgmt.apps.values()))
        r.section("Beitritt und Gruppen")
        errs = self.schemas.errors("core", "join.schema.json", app.request, "JoinRequest")
        r.check(not errs, "POST /join entspricht JoinRequest", "; ".join(errs))
        asked = {x["group"]: x for x in app.request.get("groups", [])}
        for g, x in asked.items():
            if g not in self.groups:
                r.warn(f"Gruppe '{g}'", "dieses Repo kennt die Gruppe nicht (nicht geprüft)")
            elif x["version"] != self.groups.version(g):
                r.warn(f"Gruppe '{g}' in Version {x['version']} angefordert", f"dieses Repo kennt Version {self.groups.version(g)}; die Mock-Verwaltungs-App gewährt sie deshalb nicht")
        granted = app.granted
        r.info("Angefordert", ", ".join(f"{g} ({x['access']}{', required' if x.get('required') else ''})" for g, x in asked.items()) or "keine Gruppen")
        r.info("Gewährt", ", ".join(f"{g} ({e['access']})" for g, e in granted.items()) or "keine Gruppen")
        missing = [g for g, x in asked.items() if x.get("required") and g not in granted]
        if missing:
            r.info("Pflicht-Gruppen nicht verfügbar", f"{', '.join(missing)}: die App sollte jetzt abbrechen und dem Nutzer den Grund zeigen (Prüfung mit --offer {','.join(sorted(set(self.groups.names()) - set(missing)))} nachstellen)")
        lt = app.request.get("link_templates")
        if lt is not None:
            known = self.groups.link_templates()
            for key, tpl in lt.items():
                if key not in known:
                    r.warn(f"link_templates['{key}']", f"keine Gruppe kennt diesen Schlüssel (bekannt: {sorted(known)})")
                else:
                    g, placeholders = known[key]
                    miss = [p for p in placeholders if "{" + p + "}" not in tpl]
                    r.check(not miss, f"link_templates['{key}'] enthält die Platzhalter {placeholders}", f"fehlt: {miss}")
                    if g not in asked:
                        r.warn(f"link_templates['{key}']", f"gehört zur Gruppe {g}, die die App nicht angefordert hat")
        else:
            r.info("link_templates", "nicht angegeben (optional)")
        webhook = bool(app.webhook_url)
        r.info("webhook_url", "angegeben" if webhook else "nicht angegeben: die App arbeitet nur mit Abruf und Schreiben (zulässig)")

        r.section("Abruf")
        sync = [g for g in granted if g in self.groups]
        r.info("Katalog", f"Beitritt lieferte catalog.sequence {app.seq[CORE_GROUP]}")
        got = wait_until(lambda: mgmt.count("snapshot") > 0 or mgmt.count("object") > 0, 15)
        if webhook:
            r.check(bool(got), "Die App holt nach dem Beitritt ihren Stand (Snapshot oder Objekte)", "innerhalb von 15 s kein Abruf")
        elif not got:
            r.info("Abruf nach dem Beitritt", "kein Abruf in 15 s (in Ordnung, wenn die App nur auf Nutzeraktion abruft oder nur schreibt)")
        else:
            r.ok("Die App ruft ab, auch ohne Webhook")
        r.check(not any(e["status"] == 401 for e in mgmt.log if e["kind"] != "join"),
                "Jeder Aufruf trägt das Token (Authorization: Bearer)", "mindestens ein Aufruf wurde mit 401 abgewiesen")
        r.check(not any(e["status"] == 403 and e["method"] == "GET" for e in mgmt.log),
                "Die App ruft nur Gruppen ab, die ihr gewährt sind", "mindestens ein Abruf wurde mit 403 abgewiesen")

        if webhook and sync:
            self.webhook_checks(mgmt, app, sync)
        else:
            r.section("Webhooks empfangen")
            r.skip("Webhook-Prüfungen", "die App hat keine webhook_url angegeben" if not webhook else "keine gewährte Gruppe")

        r.section("Beobachtung")
        if a.observe > 0:
            print(f"  Beobachte {a.observe} s lang Aufrufe der App. Löse jetzt Aktionen in der App aus (z. B. eine Meldung speichern) ...", flush=True)
            start = len(mgmt.log)
            time.sleep(a.observe)
            for e in mgmt.log[start:]:
                if e["method"] in ("PUT", "DELETE"):
                    ok = e["status"] in (200, 204)
                    (r.ok if ok else r.fail)(f"{e['method']} {e['path'].replace(API, '')} -> {e['status']}",
                                              "" if ok else "von der Mock-Verwaltungs-App abgelehnt (Schema, Pfad, Schlüsselfelder oder Zugriff)")
        else:
            r.skip("Schreibzugriffe der App", "mit --observe SEKUNDEN kannst du in der App Aktionen auslösen, die das Tool prüft")
        writes = [e for e in mgmt.log if e["method"] in ("PUT", "DELETE")]
        if not writes and a.observe > 0:
            r.info("Schreibzugriffe", "die App hat in dieser Zeit nichts geschrieben")

    def sample_object(self, mgmt: MockManagement, group: str):
        """Ein Objekt der Gruppe für eine Test-Benachrichtigung: (Typ, Objekt)."""
        obj = self.groups.objects(group)[0]
        value = mgmt.data[group].get(snapshot_key(mgmt.data[group], obj["name"]))
        if isinstance(value, list):
            value = value[0] if value else {}
        return f"{obj['name']}.updated", copy.deepcopy(value)

    def webhook_checks(self, mgmt: MockManagement, app, sync: list[str]) -> None:
        r, a = self.r, self.a
        r.section("Webhooks empfangen")
        g = sorted(sync)[0]
        ntype, state = self.sample_object(mgmt, g)
        base = {"sent_at": "2026-11-29T10:14:07+00:00", "event_id": mgmt.event_id}
        r.info(f"Test-Benachrichtigungen für die Gruppe {g}", f"Typ {ntype}")

        def note(seq, t=None, obj=None, group=None, **extra):
            return dict(base, group=group or g, sequence=seq, type=t or ntype, object=state if obj is None else obj, **extra)

        def post(n, **kw):
            app.seq[n["group"]] = max(app.seq[n["group"]], n["sequence"])
            return mgmt.send_status(app, n, **kw)

        st = post(note(1))
        r.check(200 <= st < 300, "Gültige signierte Benachrichtigung (sequence 1) wird mit 2xx quittiert", f"Status {st or 'keine Verbindung'}")
        puts_before = sum(1 for e in mgmt.log if e["method"] == "PUT")
        st = mgmt.send_status(app, note(2), signature="sha256=" + "0" * 64)
        if 200 <= st < 300:
            r.warn("Ungültige Signatur wird mit 2xx beantwortet", "die Spezifikation verlangt, solche Webhooks zu verwerfen; ob die App es tut, ist von außen nicht prüfbar. Besser mit 401 abweisen.")
        else:
            r.ok(f"Ungültige Signatur wird abgewiesen (Status {st or 'keine Verbindung'})")
        st = mgmt.send_status(app, note(2), signature="")
        r.check(not (200 <= st < 300), "Fehlende Signatur wird abgewiesen", f"Status {st}")
        st = post(note(1))
        r.check(200 <= st < 300, "Doppelte Zustellung (sequence 1 nochmal) wird mit 2xx quittiert", f"Status {st}")
        st = post(note(2, "unbekannt_xyz.updated", {"x": 1}))
        r.check(200 <= st < 300, "Unbekannter Benachrichtigungs-Typ wird ignoriert und mit 2xx quittiert", f"Status {st}")
        st = post(note(1, group="unbekannte-gruppe"))
        r.check(200 <= st < 300, "Unbekannte Gruppe wird ignoriert und mit 2xx quittiert", f"Status {st}")
        st = post(dict(note(3), zusatzfeld="egal"))
        r.check(200 <= st < 300, "Unbekannte Felder im Body werden ignoriert (2xx)", f"Status {st}")
        cat = mgmt.catalog(app)
        st = post(dict(base, group=CORE_GROUP, sequence=1, type="catalog.updated", object=cat))
        r.check(200 <= st < 300, "catalog.updated (Gruppe core) wird mit 2xx quittiert", f"Status {st}")

        before = mgmt.count("snapshot", g)
        st = post(note(9))
        r.info(f"Lücke: sequence 9 statt 4 in der Gruppe {g} gesendet, Status {st}")
        r.check(bool(wait_until(lambda: mgmt.count("snapshot", g) > before, 15)),
                f"Bei einer Lücke in der sequence ruft die App den Snapshot der Gruppe {g} ab", f"innerhalb von 15 s kein GET /groups/{g}/snapshot")
        looped = [e for e in mgmt.log if e["method"] == "PUT"][puts_before:]
        r.check(not looped, "Empfangene Objekte werden nicht zurückgeschrieben (Regel gegen Schleifen)",
                f"{len(looped)} PUT nach den Webhooks: {[e['path'] for e in looped][:3]}")

        r.section("Sicherheitsnetz")
        if a.slow:
            before = mgmt.count("snapshot", g)
            r.info(f"Warte bis zu {a.safety_net} s auf den Snapshot-Abruf des Sicherheitsnetzes ...")
            r.check(bool(wait_until(lambda: mgmt.count("snapshot", g) > before, a.safety_net, 0.5)),
                    f"Die App ruft den Snapshot der Gruppe {g} spätestens alle 60 s ab (gewartet {a.safety_net} s)", "kein Abruf")
        else:
            r.skip("Snapshot alle 60 Sekunden", "nur mit --slow (wartet bis zu 65 s)")
