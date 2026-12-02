"""Mock-Verwaltungs-App (Referenz) und Referenz-App (verbundene App).

Die Mock-Verwaltungs-App setzt die Regeln der Spezifikation um und dient
  * im Modus `client` als Gegenstelle für eine verbundene App und
  * im `selftest` als Referenz, gegen die die Prüfung der Verwaltungs-App läuft.
"""
from __future__ import annotations

import copy
import json
import re
import secrets
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

from .common import (API, SIGNATURE_HEADER, SNAPSHOT_PATH, Schemas, Spec, WebhookReceiver, find_object, http, item_matches,
                     key_object, now_iso, problem, sign)

SPEC_RETRY = [5, 30, 120, 600, 1800, 3600]
ARROW_ORDER = ["X", "10", "9", "8", "7", "6", "5", "4", "3", "2", "1", "M"]  # absteigend


def arrow_value(arrow: str) -> int:
    a = arrow.upper()
    return 10 if a == "X" else 0 if a == "M" else int(a)


class App:
    def __init__(self, app_id: str, token: str, secret: str | None, webhook_url: str | None, request: dict,
                 granted: list[str]) -> None:
        self.app_id, self.token, self.secret, self.webhook_url, self.request = app_id, token, secret, webhook_url, request
        self.granted = granted
        self.seq = 0
        self.discard_upto = 0
        self.queue: list[tuple[int, dict]] = []
        self.worker = False
        self.cv = threading.Condition()


class MockManagement:
    def __init__(self, spec: Spec, schemas: Schemas, *, event_id: str = "ev_42", codes=(), retry=None,
                 deliver: bool = True, formats=None, functions=None) -> None:
        self.spec, self.schemas, self.event_id = spec, schemas, event_id
        snap = spec.example("snapshot.json")
        for k in ("sequence", "needs", "granted"):
            snap.pop(k, None)
        self.data = snap
        fmts = list(formats) if formats is not None else ["TEAM_SETS"]
        self.needs = {"formats": fmts, "functions": list(functions) if functions is not None else spec.functions_for(fmts)}
        self.codes = {c.upper() for c in codes}
        self.retry = retry or SPEC_RETRY
        self.deliver = deliver
        self.apps: dict[str, App] = {}
        self.log: list[dict] = []
        self.joined = threading.Event()
        self.lock = threading.RLock()
        self.stop_flag = False

    # -- Hilfen
    def add_code(self, code: str) -> None:
        self.codes.add(code.upper())

    def _log(self, **kw) -> None:
        kw["time"] = time.time()
        with self.lock:
            self.log.append(kw)

    def count(self, kind: str) -> int:
        with self.lock:
            return sum(1 for e in self.log if e.get("kind") == kind)

    def grant(self, request: dict) -> list[str]:
        """Gewährt jede angeforderte Funktion, die im Bedarf steht."""
        return [f for f in request.get("functions", []) if f in self.needs["functions"]]

    # -- Anfragebearbeitung
    def handle(self, method: str, path: str, query: dict, headers, raw: bytes):
        status, body, app, kind = self._route(method, path, query, headers, raw)
        entry = dict(method=method, path=path, status=status, app=app.app_id if app else None, kind=kind,
                     authorization=bool(headers.get("Authorization")))
        if method in ("PUT", "POST"):
            try:
                entry["body"] = json.loads(raw) if raw else None
            except Exception:  # noqa: BLE001
                entry["body"] = None
        self._log(**entry)
        return status, body

    def _route(self, method, path, query, headers, raw):
        if not path.startswith(API):
            return 404, problem("NOT_FOUND", "Pfad unbekannt"), None, "other"
        p = path[len(API):]
        if method == "POST" and p == "/join":
            s, b = self._join(raw)
            return s, b, None, "join"
        app = self._auth(headers)
        if not app:
            return 401, problem("UNAUTHORIZED", "Token fehlt oder ist ungültig"), None, "other"
        m = re.fullmatch(r"/events/([^/]+)(/.*)", p)
        if not m or m.group(1) != self.event_id:
            return 404, problem("NOT_FOUND", "Wettkampf unbekannt"), app, "other"
        rest = m.group(2)
        if rest == SNAPSHOT_PATH and method == "GET":
            s, b = self._snapshot(app, query)
            return s, b, app, "snapshot"
        hit = self.spec.match(rest)
        if not hit:
            return 404, problem("NOT_FOUND", "Objekt unbekannt"), app, "other"
        obj, params = hit
        s, b = self._object(app, method, obj, params, raw)
        return s, b, app, "object"

    def _auth(self, headers):
        h = headers.get("Authorization", "")
        tok = h[7:] if h.startswith("Bearer ") else ""
        return next((a for a in self.apps.values() if a.token == tok), None) if tok else None

    def _join(self, raw: bytes):
        try:
            req = json.loads(raw)
        except Exception:  # noqa: BLE001
            return 422, problem("VALIDATION_FAILED", "Kein JSON")
        errs = self.schemas.errors("join.schema.json", req, "JoinRequest")
        if errs:
            return 422, problem("VALIDATION_FAILED", "; ".join(errs))
        with self.lock:
            code = req["code"].upper()
            if code not in self.codes:
                return 401, problem("JOIN_CODE_INVALID", "Code ungültig, abgelaufen oder benutzt")
            self.codes.discard(code)
            n = len(self.apps) + 1
            webhook = req.get("webhook_url")
            app = App(f"app_{n}", "tok_" + secrets.token_hex(8), "whs_" + secrets.token_hex(8) if webhook else None, webhook,
                      req, self.grant(req))
            self.apps[app.app_id] = app
        self.joined.set()
        out = {"event_id": self.event_id, "app_id": app.app_id, "token": app.token,
               "expires_at": "2099-12-31T23:59:59+00:00", "needs": copy.deepcopy(self.needs), "granted": list(app.granted)}
        if app.secret:
            out["webhook_secret"] = app.secret
        return 201, out

    def _snapshot(self, app: App, query: dict):
        with self.lock:
            since = (query.get("since") or [None])[0]
            if since is not None:
                try:
                    if int(since) == app.seq:
                        return 304, None
                except ValueError:
                    return 422, problem("VALIDATION_FAILED", "since ist keine Zahl")
            snap = {"sequence": app.seq, "needs": copy.deepcopy(self.needs), "granted": list(app.granted)}
            snap.update(copy.deepcopy(self.data))
        with app.cv:
            app.discard_upto = max(app.discard_upto, snap["sequence"])
            app.cv.notify_all()
        return 200, snap

    def _object(self, app: App, method: str, obj: dict, params: dict, raw: bytes):
        name, fn = obj["name"], obj.get("function")
        key = self.spec.snapshot_key(name)
        with self.lock:
            current = find_object(self.data, key, params)
            if method == "GET":
                return (200, copy.deepcopy(current)) if current is not None else (404, problem("NOT_FOUND", "noch nicht vorhanden"))
            if method not in ("PUT", "DELETE"):
                return 404, problem("NOT_FOUND", "Methode unbekannt")
            if not fn:
                return 403, problem("FORBIDDEN", f"Objekt {name} ist nur lesbar")
            if fn not in app.granted:
                return 403, problem("FORBIDDEN", f"Die Funktion '{fn}' ist dieser App nicht gewährt.")
            if method == "PUT":
                try:
                    body = json.loads(raw)
                except Exception:  # noqa: BLE001
                    return 422, problem("VALIDATION_FAILED", "Kein JSON")
                errs = self.schemas.errors(obj["schema"], body)
                if errs:
                    return 422, problem("VALIDATION_FAILED", "; ".join(errs))
                for k, v in params.items():
                    if str(body.get(k)) != v:
                        return 422, problem("VALIDATION_FAILED", f"{k} im Objekt weicht vom Pfad ab")
                rejected = self._rules(name, body)
                if rejected:
                    return rejected
                self._store(key, params, body)
                self._publish(app, f"{name}.updated", body)
                if name == "shoot_off":
                    self._shoot_off_opponent(body)
                return 200, body
            if not obj.get("deletable"):
                return 403, problem("FORBIDDEN", "Objekt ist nicht löschbar")
            if current is None:
                return 404, problem("NOT_FOUND", "nicht vorhanden")
            self._store(key, params, None)
            self._publish(app, f"{name}.deleted", key_object(params))
            if name == "shoot_off":
                self._shoot_off_opponent({"scoresheet_id": params["scoresheet_id"]}, delete=True)
            return 204, None

    # -- Regeln, die über das Schema hinausgehen (brauchen den Wettkampfplan)
    def _sheet(self, sid: str) -> tuple[int, dict] | tuple[None, None]:
        for slot in (self.data.get("competition_plan") or {}).get("slots", []):
            for s in slot["scoresheets"]:
                if s["id"] == sid:
                    return slot["number"], s
        return None, None

    def _slot_state(self, number: int) -> str | None:
        states = (self.data.get("event_state") or {}).get("slot_states", [])
        return next((s["state"] for s in states if s["number"] == number), None)

    def _rules(self, name: str, body: dict):
        """Gibt (Status, Problem) zurück, wenn das Objekt gegen eine Regel verstößt, sonst None."""
        def invalid(msg):
            return 422, problem("VALIDATION_FAILED", msg)

        if name == "event_state":
            active = [s["number"] for s in body["slot_states"] if s["state"] == "ACTIVE"]
            numbers = [s["number"] for s in body["slot_states"]]
            if len(active) > 1:
                return invalid(f"höchstens ein Slot ACTIVE, bekommen {active}")
            if len(numbers) != len(set(numbers)):
                return invalid("jede Slot-Nummer höchstens einmal")
            return None
        sid = body.get("scoresheet_id")
        if sid is None:
            return None
        slot, sheet = self._sheet(sid)
        if sheet is None:
            return 404, problem("NOT_FOUND", f"Schusszettel {sid} steht nicht im Wettkampfplan")
        if "section_number" in body and body["section_number"] > sheet["sections"]:
            return invalid(f"section_number {body['section_number']} größer als sections ({sheet['sections']})")
        if name in ("provisional_section", "official_section", "penalty") and self._slot_state(slot) != "ACTIVE":
            return 403, problem("OUTSIDE_TIME_WINDOW", f"Slot {slot} ist nicht ACTIVE")
        if name == "lineup":
            if len(body["athletes"]) != sheet["athletes"]:
                return invalid(f"genau {sheet['athletes']} Schützen melden, bekommen {len(body['athletes'])}")
            team = (sheet.get("team") or {}).get("id")
            roster = next((r for r in self.data.get("rosters", []) if r["team"]["id"] == team), None)
            known = {m["id"] for m in roster["members"]} if roster else set()
            unknown = [a["athlete_id"] for a in body["athletes"] if a["athlete_id"] not in known]
            if unknown:
                return invalid(f"athlete_id nicht in der Schützenliste der Mannschaft: {unknown}")
            ids = [a["athlete_id"] for a in body["athletes"]]
            if len(ids) != len(set(ids)):
                return invalid("ein Schütze ist doppelt gemeldet")
        if name == "provisional_section":
            limit = sheet["athletes"] * sheet["arrows_per_athlete"]
            if len(body["arrows"]) > limit:
                return invalid(f"höchstens {limit} Pfeile, bekommen {len(body['arrows'])}")
        if name == "official_section":
            if len(body["athletes"]) != sheet["athletes"]:
                return invalid(f"unvollständig: genau {sheet['athletes']} Schützen, bekommen {len(body['athletes'])}")
            ids = [a["athlete_id"] for a in body["athletes"]]
            if len(ids) != len(set(ids)):
                return invalid("ein Schütze steht doppelt im Abschnitt")
            for a in body["athletes"]:
                if len(a["arrows"]) != sheet["arrows_per_athlete"]:
                    return invalid(f"unvollständig: {a['athlete_id']} braucht {sheet['arrows_per_athlete']} Pfeile, "
                                   f"hat {len(a['arrows'])} (nicht geschossen = M)")
                ranks = [ARROW_ORDER.index(x.upper()) for x in a["arrows"]]
                if ranks != sorted(ranks):
                    return invalid(f"Pfeile von {a['athlete_id']} nicht absteigend sortiert: {a['arrows']}")
        if name == "penalty":
            official = find_object(self.data, "official_sections", {"scoresheet_id": sid, "section_number": str(body["section_number"])})
            if official:
                rings = sum(arrow_value(x) for a in official["athletes"] for x in a["arrows"])
                if body["penalty_points"] > rings:
                    return invalid(f"Strafpunkte {body['penalty_points']} größer als die Ringsumme {rings}")
        if name == "shoot_off" and not sheet.get("shoot_off"):
            return invalid(f"Schusszettel {sid} hat shoot_off = false, ein Stechen gibt es dort nicht")
        return None

    def _shoot_off_opponent(self, body: dict, delete: bool = False) -> None:
        """Die Verwaltungs-App setzt den Gegner auf das Gegenteil (bzw. löscht sein Stechen mit). Benachrichtigt alle Apps."""
        _, sheet = self._sheet(body["scoresheet_id"])
        opp = (sheet or {}).get("opponent")
        if not opp:
            return
        params = {"scoresheet_id": opp}
        if delete:
            if find_object(self.data, "shoot_offs", params) is not None:
                self._store("shoot_offs", params, None)
                self._publish(None, "shoot_off.deleted", params)
            return
        other = {"scoresheet_id": opp, "won": not body["won"]}
        self._store("shoot_offs", params, other)
        self._publish(None, "shoot_off.updated", other)

    def _store(self, key: str, params: dict, body) -> None:
        cur = self.data.get(key)
        if isinstance(cur, list):
            self.data[key] = [i for i in cur if not item_matches(i, params)] + ([body] if body is not None else [])
        else:
            self.data[key] = body

    # -- Benachrichtigungen
    def _publish(self, origin: App | None, ntype: str, obj: dict) -> None:
        for app in list(self.apps.values()):
            if app is origin:
                continue
            with app.cv:
                app.seq += 1
                if app.webhook_url and self.deliver:
                    app.queue.append((app.seq, {"sequence": app.seq, "sent_at": now_iso(), "event_id": self.event_id,
                                                "type": ntype, "object": obj}))
                    if not app.worker:
                        app.worker = True
                        threading.Thread(target=self._worker, args=(app,), daemon=True).start()
                app.cv.notify_all()

    def _worker(self, app: App) -> None:
        attempt = 0

        def prune():
            app.queue = [q for q in app.queue if q[0] > app.discard_upto]

        while not self.stop_flag:
            with app.cv:
                prune()
                while not app.queue and not self.stop_flag:
                    app.cv.wait(0.5)
                    prune()
                if self.stop_flag:
                    return
                seq, note = app.queue[0]
            ok = self.send(app, note)
            with app.cv:
                if ok:
                    app.queue = [q for q in app.queue if q[0] != seq]
                    attempt = 0
                    continue
            delay = self.retry[min(attempt, len(self.retry) - 1)]
            attempt += 1
            end = time.time() + delay
            while time.time() < end and not self.stop_flag:
                time.sleep(0.1)

    def send(self, app: App, note: dict) -> bool:
        return 200 <= self.send_status(app, note) < 300

    def send_status(self, app: App, note: dict, *, signature: str | None = None) -> int:
        """Wie send, gibt aber den HTTP-Status zurück (0 = keine Verbindung). Für Prüfungen der verbundenen App."""
        raw = json.dumps(note).encode()
        r = http("POST", app.webhook_url, raw=raw, timeout=10,
                 headers={SIGNATURE_HEADER: signature if signature is not None else sign(app.secret or "", raw)})
        return r.status

    def stop(self) -> None:
        self.stop_flag = True
        for a in self.apps.values():
            with a.cv:
                a.cv.notify_all()


def serve(mgmt: MockManagement, host: str, port: int) -> ThreadingHTTPServer:
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *a): pass

        def _go(self, method):
            u = urlparse(self.path)
            length = int(self.headers.get("Content-Length") or 0)
            raw = self.rfile.read(length) if length else b""
            status, body = mgmt.handle(method, u.path, parse_qs(u.query), self.headers, raw)
            payload = b"" if body is None else json.dumps(body).encode()
            self.send_response(status)
            if payload:
                self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            if payload and method != "HEAD":
                self.wfile.write(payload)

        def do_GET(self): self._go("GET")
        def do_PUT(self): self._go("PUT")
        def do_POST(self): self._go("POST")
        def do_DELETE(self): self._go("DELETE")

    srv = ThreadingHTTPServer((host, port), Handler)
    srv.daemon_threads = True
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv


class ReferenceApp:
    """Kleine verbundene App, die die Regeln einhält. Für den Selbsttest des Modus `client`.

    Mit webhook=False meldet sie keine webhook_url und holt ihren Stand nur per Abruf.
    """

    FORMATS = ["TEAM_SETS"]
    FUNCTIONS = ["lineup", "official-sections"]

    def __init__(self, base_url: str, code: str, receiver_host: str, receiver_port: int, safety_net: float = 65,
                 webhook: bool = True) -> None:
        self.base, self.code, self.safety_net, self.webhook = base_url.rstrip("/") + API, code, safety_net, webhook
        self.receiver = WebhookReceiver(receiver_host, receiver_port)
        self.receiver.on_delivery = self._on_delivery
        self.url = f"http://127.0.0.1:{receiver_port}"
        self.last: int | None = None
        self.token = self.event = ""
        self.usable = False
        self.stop = threading.Event()

    def start(self):
        if self.webhook:
            self.receiver.start()
        body = {"code": self.code, "app": {"name": "Referenz-App", "version": "1"}, "formats": self.FORMATS,
                "functions": self.FUNCTIONS}
        if self.webhook:
            body["webhook_url"] = self.url + "/hook/app"
        j = http("POST", self.base + "/join", body=body).json
        self.token, self.event = j["token"], j["event_id"]
        if self.webhook:
            self.receiver.secrets["app"] = j["webhook_secret"]
        # Abgleich: Format verstanden und Mindestumfang (offizielle Abschnitte) gewährt?
        self.usable = bool(set(j["needs"]["formats"]) & set(self.FORMATS)) and "official-sections" in j["granted"]
        if not self.usable:
            return self  # nicht lauffähig: dem Nutzer den Grund zeigen, die Verbindung nicht weiter nutzen
        self._snapshot()
        threading.Thread(target=self._loop, daemon=True).start()
        return self

    def _snapshot(self) -> None:
        since = f"?since={self.last}" if self.last is not None else ""
        r = http("GET", f"{self.base}/events/{self.event}{SNAPSHOT_PATH}{since}", token=self.token)
        if r.status == 200:
            self.last = r.json["sequence"]

    def _loop(self) -> None:
        while not self.stop.wait(self.safety_net):
            self._snapshot()

    def _on_delivery(self, label, rec):
        j = rec["json"] or {}
        seq = j.get("sequence")
        if not rec["sig_ok"] or not isinstance(seq, int):
            return None
        last = self.last or 0
        if seq <= last:
            return 200
        if seq > last + 1:
            threading.Thread(target=self._snapshot, daemon=True).start()
        else:
            self.last = seq
        return 200

    def close(self) -> None:
        self.stop.set()
        if self.webhook:
            self.receiver.stop()
