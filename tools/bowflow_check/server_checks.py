"""Prüft eine Verwaltungs-App (z. B. Liga App) gegen die Spezifikation."""
from __future__ import annotations

import itertools
import re

from .common import API, SNAPSHOT_PATH, Report, Schemas, Spec, WebhookReceiver, http, key_object, wait_until


class ServerChecker:
    def __init__(self, a, schemas: Schemas, report: Report) -> None:
        self.a, self.schemas, self.r = a, schemas, report
        self.spec = Spec()
        self.base = a.url.rstrip("/")
        if not self.base.endswith(API):
            self.base += API
        self.receiver: WebhookReceiver | None = None
        self.snap: dict = {}

    # -- Hilfen
    def req(self, method, path, token=None, **kw):
        return http(method, self.base + path, token=token, insecure=self.a.insecure, **kw)

    def problem_ok(self, resp, status: int, code: str, name: str) -> bool:
        errs = self.schemas.errors("problem.schema.json", resp.json) if resp.json is not None else ["kein JSON-Körper"]
        good = resp.status == status and not errs and resp.json.get("code") == code
        detail = f"erwartet {status} {code}, bekommen {resp.status or resp.error} {resp.text[:120]}" + (f" ({errs[0]})" if errs else "")
        return self.r.check(good, name, detail)

    def join(self, code: str, label: str, functions: list[str], webhook: bool = True):
        body = {"code": code, "app": {"name": "bowflow-check", "version": "1"}, "device_name": f"Prüfung {label}",
                "formats": self.spec.formats, "functions": functions}
        if webhook:
            body["webhook_url"] = f"{self.a.webhook_url.rstrip('/')}/hook/{label}"
        return self.req("POST", "/join", body=body)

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
        r.section("Beitritt und Bedarf")
        requested = list(self.spec.functions)
        resp = self.join(self.a.code, "A", requested)
        if resp.status != 201:
            r.fail("POST /join mit gültigem Code ergibt 201", f"bekommen {resp.status or resp.error} {resp.text[:160]}")
            r.info("Abbruch", "ohne Beitritt sind keine weiteren Prüfungen möglich (Code abgelaufen oder schon benutzt?)")
            return
        j = resp.json or {}
        errs = self.schemas.errors("join.schema.json", j, "JoinResponse")
        r.check(not errs, "Antwort entspricht JoinResponse", "; ".join(errs))
        if errs:
            return
        r.check(bool(j.get("webhook_secret")), "Mit webhook_url im Beitritt kommt ein webhook_secret zurück")
        token, event = j["token"], j["event_id"]
        self.receiver.secrets["A"] = j.get("webhook_secret", "")
        ev = f"/events/{event}"
        self.check_needs(j, requested, "Beitritt")
        granted = j["granted"]

        self.problem_ok(self.join(self.a.code, "A2", requested), 401, "JOIN_CODE_INVALID",
                        "Code ist nur einmal benutzbar (zweiter Beitritt: 401 JOIN_CODE_INVALID)")
        self.problem_ok(self.join("ZZZZZZ", "A3", requested), 401, "JOIN_CODE_INVALID",
                        "Unbekannter Code ergibt 401 JOIN_CODE_INVALID (zählt als Fehlversuch)")

        r.section("Absicherung")
        self.problem_ok(self.req("GET", ev + SNAPSHOT_PATH), 401, "UNAUTHORIZED", "Aufruf ohne Token ergibt 401 UNAUTHORIZED")
        self.problem_ok(self.req("GET", ev + SNAPSHOT_PATH, token="falsch"), 401, "UNAUTHORIZED",
                        "Aufruf mit falschem Token ergibt 401 UNAUTHORIZED")
        self.problem_ok(self.req("GET", "/events/gibt-es-nicht" + SNAPSHOT_PATH, token=token), 404, "NOT_FOUND",
                        "Unbekannter Wettkampf ergibt 404 NOT_FOUND")

        r.section("Snapshot")
        snap = self.req("GET", ev + SNAPSHOT_PATH, token=token)
        if snap.status != 200:
            r.fail("GET /snapshot ergibt 200", f"bekommen {snap.status or snap.error}")
        else:
            errs = self.schemas.errors("snapshot.schema.json", snap.json)
            r.check(not errs, "Snapshot entspricht dem Schema", "; ".join(errs))
            if not errs:
                self.snap = snap.json
                r.check(snap.json["needs"] == j["needs"], "Bedarf im Snapshot gleich dem Bedarf beim Beitritt (steht fest)")
                r.check(sorted(snap.json["granted"]) == sorted(granted), "Gewährte Funktionen im Snapshot gleich denen beim Beitritt")
                self.check_since(ev, token, snap.json["sequence"])

        r.section("Objekte lesen")
        self.read_objects(ev, token)

        self.readonly_app_checks(ev, token)

        r.section("Schreibschutz")
        ro = next((o for o in self.spec.objects.values() if not o.get("function") and "{" not in o["path"]), None)
        if ro and self.a.write:
            self.problem_ok(self.req("PUT", ev + ro["path"], token=token, body={}), 403, "FORBIDDEN",
                            f"PUT auf das nur lesbare Objekt {ro['name']} ergibt 403 FORBIDDEN")
        elif ro:
            r.skip(f"PUT auf nur lesbares Objekt {ro['name']} ergibt 403",
                   "nur mit --write (ein fehlerhafter Server könnte das Objekt überschreiben)")

        if not self.a.write:
            r.section("Schreiben und Benachrichtigungen")
            r.skip("PUT, DELETE und Webhooks", "nur mit --write (ändert Daten der Anwendung; nur gegen eine Entwicklungs- oder Testinstanz verwenden)")
            return
        self.write_checks(granted, ev, token)

    # -- Bedarf und gewährte Funktionen
    def check_needs(self, j: dict, requested: list[str], label: str) -> None:
        r = self.r
        needs, granted = j["needs"], j["granted"]
        r.info(f"{label}: Bedarf", f"Formate {', '.join(needs['formats'])}; Funktionen {', '.join(needs['functions']) or '-'}")
        r.info(f"{label}: gewährt", ", ".join(granted) or "keine Funktion")
        unknown = [f for f in needs["formats"] if f not in self.spec.formats] + \
                  [f for f in needs["functions"] if f not in self.spec.functions]
        if unknown:
            r.info(f"{label}: Formate oder Funktionen, die dieses Repo nicht kennt (nicht geprüft)", ", ".join(unknown))
        bad = [f for f in granted if f not in needs["functions"]]
        r.check(not bad, f"{label}: gewährte Funktionen stehen im Bedarf", f"nicht im Bedarf: {bad}")
        bad = [f for f in granted if f not in requested]
        r.check(not bad, f"{label}: nur angeforderte Funktionen werden gewährt", f"nicht angefordert: {bad}")
        wrong = [f for f in needs["functions"] if f in self.spec.functions and f not in self.spec.functions_for(needs["formats"])]
        r.check(not wrong, f"{label}: Funktionen im Bedarf passen zu den Formaten", f"passt nicht: {wrong}")

    def check_since(self, ev: str, token: str, seq: int) -> None:
        r = self.r
        url = ev + SNAPSHOT_PATH
        s304 = self.req("GET", f"{url}?since={seq}", token=token)
        r.check(s304.status == 304 and not s304.body, f"/snapshot?since={seq} (aktuelle sequence) ergibt 304 ohne Body",
                f"bekommen {s304.status} mit {len(s304.body)} Bytes")
        other = seq + 1000
        s200 = self.req("GET", f"{url}?since={other}", token=token)
        r.check(s200.status == 200 and not self.schemas.errors("snapshot.schema.json", s200.json),
                f"/snapshot?since={other} (andere Nummer) ergibt den vollständigen Snapshot", f"bekommen {s200.status}")

    # -- Lesen
    def scoresheets(self) -> list[dict]:
        plan = self.snap.get("competition_plan") or {}
        return [s for m in plan.get("slots", []) for s in m.get("scoresheets", [])]

    def slot_of(self) -> dict[str, int]:
        plan = self.snap.get("competition_plan") or {}
        return {s["id"]: m["number"] for m in plan.get("slots", []) for s in m.get("scoresheets", [])}

    def athlete_ids(self, sid: str) -> list[str]:
        """Schützen eines Schusszettels: aus der Meldung, sonst die ersten der Schützenliste, bei Einzel der Schütze selbst."""
        sheet = next((s for s in self.scoresheets() if s["id"] == sid), {})
        if "athlete" in sheet:
            return [sheet["athlete"]["id"]]
        lineup = next((x for x in self.snap.get("lineups", []) if x["scoresheet_id"] == sid), None)
        if lineup:
            return [a["athlete_id"] for a in lineup["athletes"]]
        team = (sheet.get("team") or {}).get("id")
        roster = next((x for x in self.snap.get("rosters", []) if x["team"]["id"] == team), {"members": []})
        return [m["id"] for m in roster["members"][:sheet.get("athletes", 0)]]

    def lineup_body(self, sid: str) -> dict:
        """Gültige Meldung für den Schusszettel aus der Schützenliste seiner Mannschaft (Beispiel, falls keine vorhanden)."""
        sheet = next((s for s in self.scoresheets() if s["id"] == sid), {})
        team = (sheet.get("team") or {}).get("id")
        roster = next((x for x in self.snap.get("rosters", []) if x["team"]["id"] == team), None)
        if not roster or len(roster["members"]) < sheet.get("athletes", 1):
            return dict(self.spec.example("lineup.json"), scoresheet_id=sid)
        return {"scoresheet_id": sid, "athletes": [
            {"position": i, "athlete_id": m["id"], "bib": m["bib"], "first_name": m["first_name"], "last_name": m["last_name"]}
            for i, m in enumerate(roster["members"][:sheet["athletes"]], start=1)]}

    def section_rule_checks(self, granted: list[str], ev: str, token: str) -> None:
        """Regeln, die nur mit dem Wettkampfplan prüfbar sind. Die Objekte werden abgelehnt, es ändert sich nichts."""
        r = self.r
        if "official-sections" not in granted:
            r.skip("Regeln für offizielle Abschnitte", "Funktion official-sections nicht gewährt (nicht im Bedarf)")
            return
        obj = self.spec.objects["official_section"]
        states = {s["number"]: s["state"] for s in (self.snap.get("event_state") or {}).get("slot_states", [])}
        slots, sheets = self.slot_of(), self.scoresheets()

        def body(sheet: dict, complete: bool = True) -> dict:
            ids = self.athlete_ids(sheet["id"])
            n = sheet["arrows_per_athlete"]
            athletes = [{"athlete_id": i, "arrows": ["10"] * n} for i in ids]
            return {"scoresheet_id": sheet["id"], "section_number": 1, "athletes": athletes if complete else athletes[:1]}

        def path(sheet: dict) -> str:
            return ev + obj["path"].replace("{scoresheet_id}", sheet["id"]).replace("{section_number}", "1")

        locked = next((s for s in sheets if states.get(slots[s["id"]]) == "LOCKED" and len(self.athlete_ids(s["id"])) == s["athletes"]), None)
        if locked:
            self.problem_ok(self.req("PUT", path(locked), token=token, body=body(locked)), 403, "OUTSIDE_TIME_WINDOW",
                            f"PUT offizieller Abschnitt in einem Slot, der nicht ACTIVE ist (Slot {slots[locked['id']]}), "
                            f"ergibt 403 OUTSIDE_TIME_WINDOW")
        else:
            r.skip("Schreiben außerhalb eines aktiven Slots ergibt 403", "kein Slot mit Zustand LOCKED und bekannten Schützen")
        active = next((s for s in sheets if states.get(slots[s["id"]]) == "ACTIVE" and s["athletes"] > 1
                       and self.athlete_ids(s["id"])), None)
        if active:
            self.problem_ok(self.req("PUT", path(active), token=token, body=body(active, complete=False)), 422, "VALIDATION_FAILED",
                            "PUT unvollständiger offizieller Abschnitt (zu wenige Schützen) ergibt 422 VALIDATION_FAILED")
        else:
            r.skip("Unvollständiger offizieller Abschnitt ergibt 422", "kein aktiver Slot mit Mannschafts-Schusszetteln")

    def candidates(self, params: list[str]):
        sheets = self.scoresheets()
        pools = {"scoresheet_id": [s["id"] for s in sheets[:1]],
                 "team_id": sorted({s["team"]["id"] for s in sheets if "team" in s})[:1],
                 "section_number": ["1"]}
        lists = [pools.get(p, []) for p in params]
        return [dict(zip(params, combo)) for combo in itertools.product(*lists)]

    def read_objects(self, ev: str, token: str) -> None:
        r = self.r
        for obj in self.spec.objects.values():
            names = re.findall(r"\{([a-z_]+)\}", obj["path"])
            combos = self.candidates(names) if names else [{}]
            if not combos:
                r.skip(f"GET {obj['path']}", "keine passenden IDs im Wettkampfplan")
                continue
            params = combos[0]
            path = obj["path"]
            for k, v in params.items():
                path = path.replace("{" + k + "}", v)
            resp = self.req("GET", ev + path, token=token)
            label = f"GET {path} ({obj['name']})"
            if resp.status == 200:
                errs = self.schemas.errors(obj["schema"], resp.json)
                r.check(not errs, label + " entspricht dem Schema", "; ".join(errs))
                for k, v in params.items():
                    if isinstance(resp.json, dict) and k in resp.json and str(resp.json[k]) != v:
                        r.fail(label + f": {k} im Objekt weicht vom Pfad ab")
            elif resp.status == 404:
                self.problem_ok(resp, 404, "NOT_FOUND", label + " (noch nicht vorhanden): 404 NOT_FOUND")
            else:
                r.fail(label, f"erwartet 200 oder 404, bekommen {resp.status or resp.error}")

    # -- App ohne Webhook und ohne Funktion
    def readonly_app_checks(self, ev: str, token_a: str) -> None:
        r = self.r
        r.section("App ohne Webhook und ohne Funktion (dritter Code)")
        if not self.a.code3:
            r.skip("Beitritt ohne webhook_url und ohne Funktion", "nur mit --code3 (dritter Beitrittscode)")
            return
        resp = self.join(self.a.code3, "C", [], webhook=False)
        if resp.status != 201:
            r.fail("Beitritt ohne webhook_url und ohne Funktion ergibt 201", f"bekommen {resp.status or resp.error} {resp.text[:120]}")
            return
        j = resp.json or {}
        errs = self.schemas.errors("join.schema.json", j, "JoinResponse")
        r.check(not errs, "Antwort entspricht JoinResponse", "; ".join(errs))
        if errs:
            return
        r.check("webhook_secret" not in j, "Ohne webhook_url kommt kein webhook_secret zurück")
        r.check(j["granted"] == [], "Ohne angeforderte Funktion wird keine gewährt", f"bekommen {j['granted']}")
        token = j["token"]
        snap = self.req("GET", ev + SNAPSHOT_PATH, token=token)
        r.check(snap.status == 200, "Die App ohne Funktion kann den Snapshot lesen", f"bekommen {snap.status or snap.error}")
        lineup = self.spec.objects.get("lineup")
        sid = self.candidates(["scoresheet_id"])
        if self.a.write and lineup and sid:
            path = ev + lineup["path"].replace("{scoresheet_id}", sid[0]["scoresheet_id"])
            had = self.req("GET", path, token=token_a).status == 200
            body = self.lineup_body(sid[0]["scoresheet_id"])
            put = self.req("PUT", path, token=token, body=body)
            self.problem_ok(put, 403, "FORBIDDEN", "PUT ohne gewährte Funktion ergibt 403 FORBIDDEN")
            if put.status == 200 and not had:
                self.req("DELETE", path, token=token_a)  # aufräumen
        else:
            r.skip("PUT ohne gewährte Funktion ergibt 403", "nur mit --write")

    # -- Schreiben
    def write_checks(self, granted: list[str], ev: str, token: str) -> None:
        r = self.r
        r.section("Schreiben")
        state = self.spec.objects["event_state"]
        if "release" in granted:
            cur = self.req("GET", ev + state["path"], token=token).json
            if cur is not None:
                put = self.req("PUT", ev + state["path"], token=token, body=cur)
                r.check(put.status == 200 and put.json == cur, "PUT /state mit dem unveränderten Objekt ergibt 200 und liefert es zurück",
                        f"bekommen {put.status or put.error}")
                bad = self.req("PUT", ev + state["path"], token=token, body={"state": "UNGUELTIG"})
                self.problem_ok(bad, 422, "VALIDATION_FAILED", "PUT /state mit ungültigem Objekt ergibt 422 VALIDATION_FAILED")
        else:
            r.skip("Freigabe-Stand schreiben", "Funktion release nicht gewährt (nicht im Bedarf)")
        self.section_rule_checks(granted, ev, token)
        lineup = self.spec.objects["lineup"]
        sheets = [s["id"] for s in self.scoresheets()]
        if "lineup" not in granted or not sheets:
            r.skip("Meldung schreiben", "Funktion lineup nicht gewährt oder keine Schusszettel im Wettkampfplan")
            return
        sid = next((i for i in sheets if self.req("GET", ev + lineup["path"].replace("{scoresheet_id}", i), token=token).status == 404), None)
        if sid is None:
            r.skip("Meldung anlegen und löschen", "für alle Schusszettel ist schon eine Meldung vorhanden, sie bleiben unangetastet")
            return
        path = ev + lineup["path"].replace("{scoresheet_id}", sid)
        body = self.lineup_body(sid)
        wrong = dict(body, scoresheet_id=sid + "-x")
        self.problem_ok(self.req("PUT", path, token=token, body=wrong), 422, "VALIDATION_FAILED",
                        "PUT mit abweichender scoresheet_id im Objekt ergibt 422 VALIDATION_FAILED")
        self.problem_ok(self.req("PUT", path, token=token, body={"athletes": []}), 422, "VALIDATION_FAILED",
                        "PUT mit ungültiger Meldung ergibt 422 VALIDATION_FAILED")
        if len(body["athletes"]) > 1:
            short = dict(body, athletes=body["athletes"][:1])
            self.problem_ok(self.req("PUT", path, token=token, body=short), 422, "VALIDATION_FAILED",
                            "PUT Meldung mit zu wenigen Schützen (nicht wie athletes am Schusszettel) ergibt 422 VALIDATION_FAILED")

        observer = self.join_observer(ev) if self.a.code2 else None

        put = self.req("PUT", path, token=token, body=body)
        r.check(put.status == 200 and put.json == body, "PUT Meldung ergibt 200 und liefert das Objekt zurück",
                f"bekommen {put.status or put.error} {put.text[:120]}")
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
        else:
            r.section("Zweite App (Webhooks)")
            r.skip("Benachrichtigungen an eine zweite App", "nur mit --code2 (zweiter Beitrittscode)")

    # -- Zweite App: Webhooks beobachten
    def join_observer(self, ev: str):
        r = self.r
        r.section("Zweite App (Webhooks)")
        resp = self.join(self.a.code2, "B", [])
        if resp.status != 201:
            r.fail("Beitritt der zweiten App", f"bekommen {resp.status or resp.error} {resp.text[:120]}")
            return None
        j = resp.json
        self.receiver.secrets["B"] = j["webhook_secret"]
        snap = self.req("GET", ev + SNAPSHOT_PATH, token=j["token"]).json or {}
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
        errs = self.schemas.errors("notification.schema.json", note) if note is not None else ["kein JSON"]
        r.check(not errs, f"{label}: Benachrichtigung entspricht dem Schema", "; ".join(errs))
        if errs or not note:
            return
        r.check(note["type"] == ntype, f"{label}: type ist {ntype}", f"bekommen {note['type']}")
        r.check(note["object"] == obj, f"{label}: object entspricht dem geschriebenen Objekt", f"bekommen {str(note['object'])[:120]}")
        r.check(note["sequence"] == obs["last"] + 1, f"{label}: sequence ist lückenlos (erwartet {obs['last'] + 1})",
                f"bekommen {note['sequence']}")
        obs["last"] = note["sequence"]

    def observer_checks(self, obs: dict, ev: str, token: str, path: str, body) -> None:
        r = self.r
        a_hooks = self.receiver.for_label("A")
        r.check(not a_hooks, "Die schreibende App bekommt keine eigene Benachrichtigung", f"{len(a_hooks)} Webhooks an die Schreiberin")
        snap = self.req("GET", f"{ev}{SNAPSHOT_PATH}?since={obs['last']}", token=obs["token"])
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
        snap = self.req("GET", ev + SNAPSHOT_PATH, token=obs["token"])
        seq = (snap.json or {}).get("sequence")
        if snap.status != 200 or not isinstance(seq, int):
            r.fail("Snapshot der zweiten App", f"bekommen {snap.status}")
            return
        self.receiver.modes["B"] = "ok"
        marker = len(self.receiver.for_label("B"))
        wait_until(lambda: False, 9)  # erste Wiederholung nach 5 s abwarten
        late = [d["json"]["sequence"] for d in self.receiver.for_label("B")[marker:] if isinstance(d["json"], dict)
                and isinstance(d["json"].get("sequence"), int) and d["json"]["sequence"] <= seq]
        r.check(not late, f"Nach dem Snapshot (sequence {seq}) werden wartende Benachrichtigungen ≤ {seq} nicht mehr zugestellt",
                f"trotzdem zugestellt: {late}")
