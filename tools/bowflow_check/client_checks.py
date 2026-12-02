"""Prüft eine verbundene App (z. B. Scoring App, Spotter App): Das Tool spielt die Verwaltungs-App."""
from __future__ import annotations

import copy
import random
import time

from .common import API, Report, Schemas, Spec, wait_until
from .mock import MockManagement, serve

CODE_CHARS = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"


def new_code() -> str:
    return "".join(random.choice(CODE_CHARS) for _ in range(6))


def split_list(value: str | None) -> list[str] | None:
    return [v.strip() for v in value.split(",") if v.strip()] if value is not None else None


class ClientChecker:
    def __init__(self, a, schemas: Schemas, report: Report) -> None:
        self.a, self.schemas, self.r = a, schemas, report
        self.spec = Spec()

    def run(self) -> None:
        r, a = self.r, self.a
        code = a.code or new_code()
        formats = split_list(getattr(a, "formats", None))
        functions = split_list(getattr(a, "functions", None))
        unknown = [f for f in (formats or []) if f not in self.spec.formats] + \
                  [f for f in (functions or []) if f not in self.spec.functions]
        if unknown:
            raise SystemExit(f"Unbekannte Formate oder Funktionen: {', '.join(unknown)} "
                             f"(bekannt: {', '.join(self.spec.formats)}; {', '.join(self.spec.functions)})")
        mgmt = MockManagement(self.spec, self.schemas, codes=[code], retry=[1, 1, 1], deliver=False,
                              formats=formats, functions=functions)
        host, _, port = a.listen.rpartition(":")
        srv = serve(mgmt, host or "0.0.0.0", int(port))  # noqa: S104
        public = (a.public_url or f"http://localhost:{port}").rstrip("/")
        print(f"\nMock-Verwaltungs-App läuft (Wettkampf {mgmt.event_id}).")
        print(f"Bedarf: Formate {', '.join(mgmt.needs['formats'])}; Funktionen {', '.join(mgmt.needs['functions']) or '-'}")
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
        req = app.request
        r.section("Beitritt und Abgleich")
        errs = self.schemas.errors("join.schema.json", req, "JoinRequest")
        r.check(not errs, "POST /join entspricht JoinRequest", "; ".join(errs))
        if errs:
            return
        for f in req["formats"]:
            if f not in self.spec.formats:
                r.warn(f"Format '{f}'", "dieses Repo kennt das Format nicht")
        for f in req["functions"]:
            if f not in self.spec.functions:
                r.warn(f"Funktion '{f}'", "dieses Repo kennt die Funktion nicht")
        r.info("App kann", f"Formate {', '.join(req['formats']) or '-'}; Funktionen {', '.join(req['functions']) or '-'}")
        r.info("Gewährt", ", ".join(app.granted) or "keine Funktion (die App liest nur)")
        by_admin = [f for f in mgmt.needs["functions"] if f not in app.granted]
        if by_admin:
            r.info("Erledigt die Verwaltungs-App", ", ".join(by_admin))
        not_needed = [f for f in req["functions"] if f not in mgmt.needs["functions"]]
        if not_needed:
            r.info("Angefordert, aber heute nicht im Bedarf", ", ".join(not_needed))
        common = set(req["formats"]) & set(mgmt.needs["formats"])
        usable = bool(common)
        if not usable:
            r.info("Kein Format passt", "die App sollte jetzt abbrechen und dem Nutzer den Grund zeigen")
        lt = req.get("link_templates")
        if lt is not None:
            for key, tpl in lt.items():
                if key not in self.spec.link_templates:
                    r.warn(f"link_templates['{key}']", f"unbekannter Schlüssel (bekannt: {sorted(self.spec.link_templates)})")
                else:
                    placeholders = self.spec.link_templates[key]
                    miss = [p for p in placeholders if "{" + p + "}" not in tpl]
                    r.check(not miss, f"link_templates['{key}'] enthält die Platzhalter {placeholders}", f"fehlt: {miss}")
        else:
            r.info("link_templates", "nicht angegeben (optional)")
        webhook = bool(app.webhook_url)
        r.info("webhook_url", "angegeben" if webhook else "nicht angegeben: die App arbeitet nur mit Abruf und Schreiben (zulässig)")

        r.section("Abruf")
        got = wait_until(lambda: mgmt.count("snapshot") > 0 or mgmt.count("object") > 0, 15)
        if not usable:
            r.check(not got, "Ohne passendes Format ruft die App nichts ab (sie ist nicht lauffähig)",
                    "die App ruft trotzdem Daten ab")
        elif webhook:
            r.check(bool(got), "Die App holt nach dem Beitritt ihren Stand (Snapshot oder Objekte)", "innerhalb von 15 s kein Abruf")
        elif not got:
            r.info("Abruf nach dem Beitritt", "kein Abruf in 15 s (in Ordnung, wenn die App nur auf Nutzeraktion abruft oder nur schreibt)")
        else:
            r.ok("Die App ruft ab, auch ohne Webhook")
        r.check(not any(e["status"] == 401 for e in mgmt.log if e["kind"] != "join"),
                "Jeder Aufruf trägt das Token (Authorization: Bearer)", "mindestens ein Aufruf wurde mit 401 abgewiesen")
        forbidden = [e for e in mgmt.log if e["status"] == 403]
        r.check(not forbidden, "Die App schreibt nur Objekte ihrer gewährten Funktionen",
                f"{len(forbidden)} Aufrufe mit 403 abgewiesen: {[e['path'].replace(API, '') for e in forbidden][:3]}")

        if webhook and usable:
            self.webhook_checks(mgmt, app)
        else:
            r.section("Webhooks empfangen")
            r.skip("Webhook-Prüfungen", "die App hat keine webhook_url angegeben" if not webhook else "die App ist hier nicht lauffähig")

        r.section("Beobachtung")
        if a.observe > 0:
            print(f"  Beobachte {a.observe} s lang Aufrufe der App. Löse jetzt Aktionen in der App aus (z. B. eine Meldung speichern) ...", flush=True)
            start = len(mgmt.log)
            time.sleep(a.observe)
            for e in mgmt.log[start:]:
                if e["method"] in ("PUT", "DELETE"):
                    ok = e["status"] in (200, 204)
                    (r.ok if ok else r.fail)(f"{e['method']} {e['path'].replace(API, '')} -> {e['status']}",
                                              "" if ok else "von der Mock-Verwaltungs-App abgelehnt (Schema, Pfad, Schlüsselfelder oder Funktion)")
            if not any(e["method"] in ("PUT", "DELETE") for e in mgmt.log[start:]):
                r.info("Schreibzugriffe", "die App hat in dieser Zeit nichts geschrieben")
        else:
            r.skip("Schreibzugriffe der App", "mit --observe SEKUNDEN kannst du in der App Aktionen auslösen, die das Tool prüft")

    def webhook_checks(self, mgmt: MockManagement, app) -> None:
        r, a = self.r, self.a
        r.section("Webhooks empfangen")
        ntype = "official_section.updated"
        state = copy.deepcopy(mgmt.data["official_sections"][0])
        base = {"sent_at": "2026-11-29T10:14:07+00:00", "event_id": mgmt.event_id}
        r.info("Test-Benachrichtigungen", f"Typ {ntype}")

        def note(seq, t=None, obj=None, **extra):
            return dict(base, sequence=seq, type=t or ntype, object=state if obj is None else obj, **extra)

        def post(n, **kw):
            app.seq = max(app.seq, n["sequence"])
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
        st = post(dict(note(3), zusatzfeld="egal"))
        r.check(200 <= st < 300, "Unbekannte Felder im Body werden ignoriert (2xx)", f"Status {st}")

        before = mgmt.count("snapshot")
        st = post(note(9))
        r.info(f"Lücke: sequence 9 statt 4 gesendet, Status {st}")
        r.check(bool(wait_until(lambda: mgmt.count("snapshot") > before, 15)),
                "Bei einer Lücke in der sequence ruft die App den Snapshot ab", "innerhalb von 15 s kein GET /snapshot")
        looped = [e for e in mgmt.log if e["method"] == "PUT"][puts_before:]
        r.check(not looped, "Empfangene Objekte werden nicht zurückgeschrieben (Regel gegen Schleifen)",
                f"{len(looped)} PUT nach den Webhooks: {[e['path'] for e in looped][:3]}")

        r.section("Sicherheitsnetz")
        if a.slow:
            before = mgmt.count("snapshot")
            r.info(f"Warte bis zu {a.safety_net} s auf den Snapshot-Abruf des Sicherheitsnetzes ...")
            r.check(bool(wait_until(lambda: mgmt.count("snapshot") > before, a.safety_net, 0.5)),
                    f"Die App ruft den Snapshot spätestens alle 60 s ab (gewartet {a.safety_net} s)", "kein Abruf")
        else:
            r.skip("Snapshot alle 60 Sekunden", "nur mit --slow (wartet bis zu 65 s)")
