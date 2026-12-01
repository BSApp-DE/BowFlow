"""Prüft eine Verwaltungs-App (z. B. Liga App) gegen Kern und Gruppen."""
from __future__ import annotations

import itertools
import re

from .common import (API, CATALOG_PATH, CORE_GROUP, Groups, Report, Schemas, WebhookReceiver, http, key_object,
                     snapshot_path, wait_until)

PROBLEM = ("core", "problem.schema.json")
ACCESS_RANK = {"read": 1, "read_write": 2}


class ServerChecker:
    def __init__(self, a, schemas: Schemas, report: Report) -> None:
        self.a, self.schemas, self.r = a, schemas, report
        self.groups = Groups()
        self.base = a.url.rstrip("/")
        if not self.base.endswith(API):
            self.base += API
        self.receiver: WebhookReceiver | None = None
        self.snaps: dict[str, dict] = {}

    # -- Hilfen
    def req(self, method, path, token=None, **kw):
        return http(method, self.base + path, token=token, insecure=self.a.insecure, **kw)

    def problem_ok(self, resp, status: int, code: str, name: str) -> bool:
        errs = self.schemas.errors(*PROBLEM, resp.json) if resp.json is not None else ["kein JSON-Körper"]
        good = resp.status == status and not errs and resp.json.get("code") == code
        detail = f"erwartet {status} {code}, bekommen {resp.status or resp.error} {resp.text[:120]}" + (f" ({errs[0]})" if errs else "")
        return self.r.check(good, name, detail)

    def join(self, code: str, label: str, groups: list[dict], webhook: bool = True):
        body = {"code": code, "app": {"name": "bowflow-check", "version": "1"}, "device_name": f"Prüfung {label}",
                "groups": groups}
        if webhook:
            body["webhook_url"] = f"{self.a.webhook_url.rstrip('/')}/hook/{label}"
        return self.req("POST", "/join", body=body)

    def all_groups(self, access: str = "read_write") -> list[dict]:
        return [{"group": g, "version": self.groups.version(g), "access": access} for g in self.groups.names()]

    @staticmethod
    def snapshot_url(ev: str, group: str) -> str:
        return ev + (CATALOG_PATH if group == CORE_GROUP else snapshot_path(group))

    # -- Ablauf
    def run(self) -> None:
        host, _, port = self.a.webhook_listen.rpartition(":")
        self.receiver = WebhookReceiver(host or "0.0.0.0", int(port)).start()  # noqa: S104
        try:
            self.run_checks()
        finally:
            self.receiver.stop()

    def run_checks(self) -> None:
        r = self.r
        r.section("Beitritt und Katalog")
        requested = self.all_groups()
        resp = self.join(self.a.code, "A", requested)
        if resp.status != 201:
            r.fail("POST /join mit gültigem Code ergibt 201", f"bekommen {resp.status or resp.error} {resp.text[:160]}")
            r.info("Abbruch", "ohne Beitritt sind keine weiteren Prüfungen möglich (Code abgelaufen oder schon benutzt?)")
            return
        j = resp.json or {}
        errs = self.schemas.errors("core", "join.schema.json", j, "JoinResponse")
        r.check(not errs, "Antwort entspricht JoinResponse", "; ".join(errs))
        if errs:
            return
        r.check(bool(j.get("webhook_secret")), "Mit webhook_url im Beitritt kommt ein webhook_secret zurück")
        token, event = j["token"], j["event_id"]
        self.receiver.secrets["A"] = j.get("webhook_secret", "")
        ev = f"/events/{event}"
        self.check_catalog(j["catalog"], requested, "Beitritt")
        granted = {g["group"]: g for g in j["catalog"]["granted"]}
        if not granted:
            r.fail("Dem Beitritt mit allen bekannten Gruppen wird mindestens eine Gruppe gewährt")
            return

        self.problem_ok(self.join(self.a.code, "A2", requested), 401, "JOIN_CODE_INVALID",
                        "Code ist nur einmal benutzbar (zweiter Beitritt: 401 JOIN_CODE_INVALID)")
        self.problem_ok(self.join("ZZZZZZ", "A3", requested), 401, "JOIN_CODE_INVALID",
                        "Unbekannter Code ergibt 401 JOIN_CODE_INVALID (zählt als Fehlversuch)")

        r.section("Absicherung")
        self.problem_ok(self.req("GET", ev + CATALOG_PATH), 401, "UNAUTHORIZED", "Aufruf ohne Token ergibt 401 UNAUTHORIZED")
        self.problem_ok(self.req("GET", ev + CATALOG_PATH, token="falsch"), 401, "UNAUTHORIZED", "Aufruf mit falschem Token ergibt 401 UNAUTHORIZED")
        self.problem_ok(self.req("GET", "/events/gibt-es-nicht" + CATALOG_PATH, token=token), 404, "NOT_FOUND", "Unbekannter Wettkampf ergibt 404 NOT_FOUND")

        r.section("Katalog abrufen")
        cat = self.req("GET", ev + CATALOG_PATH, token=token)
        if cat.status != 200:
            r.fail("GET /catalog ergibt 200", f"bekommen {cat.status or cat.error}")
        else:
            errs = self.schemas.errors("core", "catalog.schema.json", cat.json, "CatalogSnapshot")
            r.check(not errs, "Katalog entspricht CatalogSnapshot", "; ".join(errs))
            if not errs:
                self.check_since(ev, CORE_GROUP, token, cat.json["sequence"], "core", "catalog.schema.json", "CatalogSnapshot")

        r.section("Snapshot je Gruppe")
        for g in sorted(granted):
            if g not in self.groups:
                r.skip(f"Snapshot der Gruppe {g}", "Gruppe ist in diesem Repo nicht bekannt")
                continue
            snap = self.req("GET", self.snapshot_url(ev, g), token=token)
            if snap.status != 200:
                r.fail(f"GET {snapshot_path(g)} ergibt 200", f"bekommen {snap.status or snap.error}")
                continue
            sfile = self.groups.meta[g]["snapshot"]["schema"]
            errs = self.schemas.errors(g, sfile, snap.json)
            r.check(not errs, f"Snapshot der Gruppe {g} entspricht dem Schema", "; ".join(errs))
            if errs or not isinstance(snap.json.get("sequence"), int):
                continue
            self.snaps[g] = snap.json
            self.check_since(ev, g, token, snap.json["sequence"], g, sfile, None)

        r.section("Objekte lesen")
        self.read_objects(granted, ev, token)

        self.readonly_app_checks(ev, token)

        r.section("Schreibschutz")
        ro = next(((g, o) for g in granted if g in self.groups for o in self.groups.objects(g)
                   if o["access"] == "read" and "{" not in o["path"]), None)
        if ro:
            g, o = ro
            if self.a.write:
                self.problem_ok(self.req("PUT", ev + o["path"], token=token, body={}), 403, "FORBIDDEN",
                                f"PUT auf das nur lesbare Objekt {o['name']} ergibt 403 FORBIDDEN")
            else:
                r.skip(f"PUT auf nur lesbares Objekt {o['name']} ergibt 403", "nur mit --write (ein fehlerhafter Server könnte das Objekt überschreiben)")

        if not self.a.write:
            r.section("Schreiben und Benachrichtigungen")
            r.skip("PUT, DELETE und Webhooks", "nur mit --write (ändert Daten der Anwendung; nur gegen eine Entwicklungs- oder Testinstanz verwenden)")
            return
        self.write_checks(granted, ev, token)

    # -- Katalog
    def check_catalog(self, cat: dict, requested: list[dict], label: str) -> None:
        r = self.r
        offered = {o["group"]: o["version"] for o in cat["offered"]}
        granted = {g["group"]: g for g in cat["granted"]}
        asked = {x["group"]: x for x in requested}
        unknown = sorted(g for g in offered if g not in self.groups)
        if unknown:
            r.info(f"{label}: Gruppen, die dieses Repo nicht kennt (nicht geprüft)", ", ".join(unknown))
        bad = [g for g, e in granted.items() if offered.get(g) != e["version"]]
        r.check(not bad, f"{label}: gewährte Gruppen werden auch angeboten (gleiche Version)", f"abweichend: {bad}")
        miss = [(g, d) for g in offered if g in self.groups for d in self.groups.requires(g) if d not in offered]
        r.check(not miss, f"{label}: angebotene Gruppen haben alle ihre Voraussetzungen im Angebot", f"fehlt: {miss}")
        miss = [(g, d) for g in granted if g in self.groups for d in self.groups.requires(g) if d not in granted]
        r.check(not miss, f"{label}: zu jeder gewährten Gruppe sind ihre Voraussetzungen gewährt", f"fehlt: {miss}")
        high = [g for g, e in granted.items() if g in asked and ACCESS_RANK[e["access"]] > ACCESS_RANK[asked[g]["access"]]]
        r.check(not high, f"{label}: kein höherer Zugriff als angefordert", f"zu hoch: {high}")
        bad = [g for g, e in granted.items() if g in asked and e["version"] != asked[g]["version"]]
        r.check(not bad, f"{label}: gewährte Version entspricht der angeforderten", f"abweichend: {bad}")
        implied = [g for g, e in granted.items() if g not in asked]
        wrong = [g for g in implied if granted[g].get("access") != "read" or not granted[g].get("implied_by")]
        r.check(not wrong, f"{label}: nicht angeforderte (implizite) Gruppen sind `read` und tragen implied_by", f"falsch: {wrong}")
        wrong = [g for g, e in granted.items() if g in asked and e.get("implied_by")]
        r.check(not wrong, f"{label}: angeforderte Gruppen tragen kein implied_by", f"falsch: {wrong}")
        missing = [g for g in asked if g in self.groups and g not in granted]
        if missing:
            r.info(f"{label}: angefordert, aber nicht gewährt (nicht angeboten oder andere Version)", ", ".join(missing))

    def check_since(self, ev: str, group: str, token: str, seq: int, unit: str, sfile: str, defname) -> None:
        r = self.r
        url = self.snapshot_url(ev, group)
        name = "/catalog" if group == CORE_GROUP else snapshot_path(group)
        s304 = self.req("GET", f"{url}?since={seq}", token=token)
        r.check(s304.status == 304 and not s304.body, f"{name}?since={seq} (aktuelle sequence) ergibt 304 ohne Body",
                f"bekommen {s304.status} mit {len(s304.body)} Bytes")
        other = seq + 1000
        s200 = self.req("GET", f"{url}?since={other}", token=token)
        r.check(s200.status == 200 and not self.schemas.errors(unit, sfile, s200.json, defname),
                f"{name}?since={other} (andere Nummer) ergibt den vollständigen Snapshot", f"bekommen {s200.status}")

    # -- Lesen
    def candidates(self, params: list[str]):
        plan = (self.snaps.get("competition-plan") or {}).get("competition_plan") or {}
        scoresheets = [s for m in plan.get("matches", []) for s in m.get("scoresheets", [])]
        pools = {"scoresheet_id": [s["id"] for s in scoresheets[:1]],
                 "team_id": sorted({s["team"]["id"] for s in scoresheets})[:1],
                 "section_number": ["1"]}
        lists = [pools.get(p, []) for p in params]
        return [dict(zip(params, combo)) for combo in itertools.product(*lists)]

    def read_objects(self, granted: dict, ev: str, token: str) -> None:
        r = self.r
        for g in sorted(granted):
            if g not in self.groups:
                continue
            for obj in self.groups.objects(g):
                names = re.findall(r"\{([a-z_]+)\}", obj["path"])
                combos = self.candidates(names) if names else [{}]
                if not combos:
                    r.skip(f"GET {obj['path']} ({g})", "keine passenden IDs im Snapshot des Wettkampfplans")
                    continue
                params = combos[0]
                path = obj["path"]
                for k, v in params.items():
                    path = path.replace("{" + k + "}", v)
                resp = self.req("GET", ev + path, token=token)
                label = f"GET {path} ({g}/{obj['name']})"
                if resp.status == 200:
                    errs = self.schemas.errors(g, obj["schema"], resp.json)
                    r.check(not errs, label + " entspricht dem Schema", "; ".join(errs))
                    for k, v in params.items():
                        if isinstance(resp.json, dict) and k in resp.json and str(resp.json[k]) != v:
                            r.fail(label + f": {k} im Objekt weicht vom Pfad ab")
                elif resp.status == 404:
                    self.problem_ok(resp, 404, "NOT_FOUND", label + " (noch nicht vorhanden): 404 NOT_FOUND")
                else:
                    r.fail(label, f"erwartet 200 oder 404, bekommen {resp.status or resp.error}")

    # -- App ohne Webhook mit nur lesendem Zugriff
    def readonly_app_checks(self, ev: str, token_a: str) -> None:
        r = self.r
        r.section("App ohne Webhook, nur lesend (dritter Code)")
        if not self.a.code3:
            r.skip("Beitritt ohne webhook_url, Zugriff nur `read`", "nur mit --code3 (dritter Beitrittscode)")
            return
        asked = [{"group": "scoresheet", "version": self.groups.version("scoresheet"), "access": "read"}]
        resp = self.join(self.a.code3, "C", asked, webhook=False)
        if resp.status != 201:
            r.fail("Beitritt ohne webhook_url ergibt 201", f"bekommen {resp.status or resp.error} {resp.text[:120]}")
            return
        j = resp.json or {}
        errs = self.schemas.errors("core", "join.schema.json", j, "JoinResponse")
        r.check(not errs, "Antwort ohne webhook_url entspricht JoinResponse", "; ".join(errs))
        if errs:
            return
        r.check("webhook_secret" not in j, "Ohne webhook_url kommt kein webhook_secret zurück")
        self.check_catalog(j["catalog"], asked, "App ohne Webhook")
        token = j["token"]
        granted = {g["group"]: g for g in j["catalog"]["granted"]}
        if "scoresheet" not in granted:
            r.skip("Zugriff nur `read` auf scoresheet", "scoresheet wird nicht angeboten")
            return
        r.check(granted["scoresheet"]["access"] == "read", "Angeforderter Zugriff `read` wird gewährt", f"bekommen {granted['scoresheet']['access']}")
        snap = self.req("GET", self.snapshot_url(ev, "scoresheet"), token=token)
        r.check(snap.status == 200, "Snapshot der gewährten Gruppe ist abrufbar", f"bekommen {snap.status or snap.error}")
        other = next((g for g in j["catalog"]["offered"] if g["group"] not in granted and g["group"] in self.groups), None)
        if other:
            g = other["group"]
            self.problem_ok(self.req("GET", self.snapshot_url(ev, g), token=token), 403, "GROUP_NOT_GRANTED",
                            f"Snapshot der nicht gewährten Gruppe {g} ergibt 403 GROUP_NOT_GRANTED")
        else:
            r.skip("Nicht gewährte Gruppe ergibt 403 GROUP_NOT_GRANTED", "alle angebotenen Gruppen sind gewährt")
        lineup = next((o for o in self.groups.objects("scoresheet") if o["name"] == "lineup"), None)
        sid = self.candidates(["scoresheet_id"])
        if self.a.write and lineup and sid:
            path = ev + lineup["path"].replace("{scoresheet_id}", sid[0]["scoresheet_id"])
            had = self.req("GET", path, token=token_a).status == 200
            body = self.groups.example("scoresheet", "lineup.json")
            body["scoresheet_id"] = sid[0]["scoresheet_id"]
            put = self.req("PUT", path, token=token, body=body)
            self.problem_ok(put, 403, "FORBIDDEN", "PUT bei nur lesend gewährter Gruppe ergibt 403 FORBIDDEN")
            if put.status == 200 and not had:
                self.req("DELETE", path, token=token_a)  # aufräumen
        else:
            r.skip("PUT bei nur lesend gewährter Gruppe ergibt 403", "nur mit --write")

    # -- Schreiben
    def write_checks(self, granted: dict, ev: str, token: str) -> None:
        r = self.r
        r.section("Schreiben")
        lineup = next((o for o in self.groups.objects("scoresheet") if o["name"] == "lineup"), None)
        state = next((o for o in self.groups.objects("competition-plan") if o["name"] == "event_state"), None)
        if state and granted.get("competition-plan", {}).get("access") == "read_write":
            cur = self.req("GET", ev + state["path"], token=token).json
            if cur is not None:
                put = self.req("PUT", ev + state["path"], token=token, body=cur)
                r.check(put.status == 200 and put.json == cur, "PUT /state mit dem unveränderten Objekt ergibt 200 und liefert es zurück",
                        f"bekommen {put.status or put.error}")
                bad = self.req("PUT", ev + state["path"], token=token, body={"state": "UNGUELTIG"})
                self.problem_ok(bad, 422, "VALIDATION_FAILED", "PUT /state mit ungültigem Objekt ergibt 422 VALIDATION_FAILED")
        plan = (self.snaps.get("competition-plan") or {}).get("competition_plan") or {}
        scoresheets = [s["id"] for m in plan.get("matches", []) for s in m.get("scoresheets", [])]
        if not (lineup and scoresheets and granted.get("scoresheet", {}).get("access") == "read_write"):
            r.skip("Meldung schreiben", "Gruppe scoresheet (read_write) oder Schusszettel im Wettkampfplan fehlt")
            return
        sid = next((i for i in scoresheets if self.req("GET", ev + lineup["path"].replace("{scoresheet_id}", i), token=token).status == 404), None)
        if sid is None:
            r.skip("Meldung anlegen und löschen", "für alle Schusszettel ist schon eine Meldung vorhanden, sie bleiben unangetastet")
            return
        path = ev + lineup["path"].replace("{scoresheet_id}", sid)
        body = self.groups.example("scoresheet", "lineup.json")
        body["scoresheet_id"] = sid
        wrong = dict(body, scoresheet_id=sid + "-x")
        self.problem_ok(self.req("PUT", path, token=token, body=wrong), 422, "VALIDATION_FAILED", "PUT mit abweichender scoresheet_id im Objekt ergibt 422 VALIDATION_FAILED")
        self.problem_ok(self.req("PUT", path, token=token, body={"athletes": []}), 422, "VALIDATION_FAILED", "PUT mit ungültiger Meldung ergibt 422 VALIDATION_FAILED")

        observer = self.join_observer(ev) if self.a.code2 else None

        put = self.req("PUT", path, token=token, body=body)
        r.check(put.status == 200 and put.json == body, "PUT Meldung ergibt 200 und liefert das Objekt zurück", f"bekommen {put.status or put.error} {put.text[:120]}")
        got = self.req("GET", path, token=token)
        r.check(got.status == 200 and got.json == body, "GET liefert danach die geschriebene Meldung")
        if observer:
            self.observe(observer, "lineup.updated", body, "Webhook nach PUT")
        dele = self.req("DELETE", path, token=token)
        r.check(dele.status == 204, "DELETE Meldung ergibt 204", f"bekommen {dele.status or dele.error}")
        self.problem_ok(self.req("GET", path, token=token), 404, "NOT_FOUND", "GET nach DELETE ergibt 404 NOT_FOUND")
        if observer:
            self.observe(observer, "lineup.deleted", key_object({"scoresheet_id": sid}), "Webhook nach DELETE")
            self.observer_checks(observer, ev, token, path, body)

    # -- Zweite App: Webhooks beobachten
    def join_observer(self, ev: str):
        r = self.r
        r.section("Zweite App (Webhooks)")
        asked = [{"group": "scoresheet", "version": self.groups.version("scoresheet"), "access": "read"}]
        resp = self.join(self.a.code2, "B", asked)
        if resp.status != 201:
            r.fail("Beitritt der zweiten App", f"bekommen {resp.status or resp.error} {resp.text[:120]}")
            return None
        j = resp.json
        self.receiver.secrets["B"] = j["webhook_secret"]
        snap = self.req("GET", self.snapshot_url(ev, "scoresheet"), token=j["token"]).json or {}
        return {"token": j["token"], "last": snap.get("sequence", 0), "n": 0}

    def observe(self, obs: dict, ntype: str, obj, label: str) -> None:
        r = self.r
        d = self.receiver.wait_for("B", lambda d: True, 10, start=obs["n"])
        if not d:
            r.fail(f"{label}: zweite App bekommt eine Benachrichtigung ({ntype})", "innerhalb von 10 s nichts angekommen")
            return
        obs["n"] = len(self.receiver.for_label("B"))
        r.check(d["sig_ok"], f"{label}: Signatur X-BowFlow-Signature gültig", f"Header: {d['sig_header'][:40]!r}")
        note = d["json"]
        errs = self.schemas.errors("core", "notification.schema.json", note) if note is not None else ["kein JSON"]
        r.check(not errs, f"{label}: Benachrichtigung entspricht dem Schema", "; ".join(errs))
        if errs or not note:
            return
        r.check(note["group"] == "scoresheet", f"{label}: group ist scoresheet", f"bekommen {note['group']}")
        r.check(note["type"] == ntype, f"{label}: type ist {ntype}", f"bekommen {note['type']}")
        r.check(note["object"] == obj, f"{label}: object entspricht dem geschriebenen Objekt", f"bekommen {str(note['object'])[:120]}")
        r.check(note["sequence"] == obs["last"] + 1, f"{label}: sequence der Gruppe ist lückenlos (erwartet {obs['last'] + 1})", f"bekommen {note['sequence']}")
        obs["last"] = note["sequence"]

    def observer_checks(self, obs: dict, ev: str, token: str, path: str, body) -> None:
        r = self.r
        a_hooks = self.receiver.for_label("A")
        r.check(not a_hooks, "Die schreibende App bekommt keine eigene Benachrichtigung", f"{len(a_hooks)} Webhooks an die Schreiberin")
        snap = self.req("GET", f"{self.snapshot_url(ev, 'scoresheet')}?since={obs['last']}", token=obs["token"])
        r.check(snap.status == 304, f"Snapshot ?since={obs['last']} ergibt 304, wenn alles zugestellt ist", f"bekommen {snap.status}")
        if self.a.slow:
            self.queue_discard_check(obs, ev, token, path, body)
        else:
            r.skip("Warteschlange nach Snapshot verwerfen", "nur mit --slow (wartet auf Wiederholungen, dauert etwa 15 s)")

    def queue_discard_check(self, obs, ev, token, path, body) -> None:
        """B nimmt Webhooks nicht an, A schreibt dreimal, B holt den Snapshot -> wartende Webhooks müssen entfallen."""
        r = self.r
        self.receiver.modes["B"] = "fail"
        for _ in range(3):
            self.req("PUT", path, token=token, body=body)
            self.req("DELETE", path, token=token)
        snap = self.req("GET", self.snapshot_url(ev, "scoresheet"), token=obs["token"])
        seq = (snap.json or {}).get("sequence")
        if snap.status != 200 or not isinstance(seq, int):
            r.fail("Snapshot der zweiten App", f"bekommen {snap.status}")
            return
        self.receiver.modes["B"] = "ok"
        marker = len(self.receiver.for_label("B"))
        wait_until(lambda: False, 9)  # erste Wiederholung nach 5 s abwarten
        late = [d["json"]["sequence"] for d in self.receiver.for_label("B")[marker:] if isinstance(d["json"], dict)
                and d["json"].get("group") == "scoresheet" and isinstance(d["json"].get("sequence"), int) and d["json"]["sequence"] <= seq]
        r.check(not late, f"Nach dem Snapshot (sequence {seq}) werden wartende Benachrichtigungen der Gruppe ≤ {seq} nicht mehr zugestellt",
                f"trotzdem zugestellt: {late}")
