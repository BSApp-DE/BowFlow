"""Mock-Verwaltungs-App (Referenz) und Referenz-App (verbundene App).

Die Mock-Verwaltungs-App setzt die Regeln des Kerns und der Gruppen um und dient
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
from collections import defaultdict
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

from .common import (API, CATALOG_PATH, CORE_GROUP, Groups, Schemas, SIGNATURE_HEADER, WebhookReceiver, find_object,
                     http, item_matches, key_object, now_iso, problem, sign, snapshot_key, snapshot_path, wait_until)

SPEC_RETRY = [5, 30, 120, 600, 1800, 3600]


class App:
    def __init__(self, app_id: str, token: str, secret: str | None, webhook_url: str | None, request: dict,
                 granted: dict) -> None:
        self.app_id, self.token, self.secret, self.webhook_url, self.request = app_id, token, secret, webhook_url, request
        self.granted: dict[str, dict] = granted  # Gruppe -> {version, access, implied_by?}
        self.seq: dict[str, int] = defaultdict(int)  # je Gruppe (auch `core`)
        self.discard_upto: dict[str, int] = defaultdict(int)
        self.queues: dict[str, list[tuple[int, dict]]] = defaultdict(list)
        self.workers: set[str] = set()
        self.cv = threading.Condition()


class MockManagement:
    def __init__(self, groups: Groups, schemas: Schemas, *, event_id: str = "ev_42", codes=(), retry=None,
                 deliver: bool = True, offered=None) -> None:
        self.groups, self.schemas, self.event_id = groups, schemas, event_id
        self.data: dict[str, dict] = {}
        for g in groups.names():
            snap = groups.example(g, "snapshot.json")
            snap.pop("sequence", None)
            self.data[g] = snap
        self.offered: list[str] = list(offered) if offered is not None else groups.names()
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

    def count(self, kind: str, group: str | None = None) -> int:
        with self.lock:
            return sum(1 for e in self.log if e.get("kind") == kind and (group is None or e.get("group") == group))

    # -- Katalog
    def offered_groups(self) -> list[str]:
        """Angebotene Gruppen. Eine Gruppe wird nur angeboten, wenn alle ihre Voraussetzungen angeboten werden."""
        return [g for g in self.offered if all(d in self.offered for d in self.groups.closure([g]))]

    def _grants(self, request: dict) -> dict:
        offered = self.offered_groups()
        granted: dict[str, dict] = {}
        for r in request.get("groups", []):
            g = r["group"]
            if g in offered and self.groups.version(g) == r["version"]:
                granted[g] = {"version": r["version"], "access": r["access"]}
        asked = list(granted)
        for g in asked:
            for dep in self.groups.closure([g]) - {g}:
                if dep not in granted:
                    granted[dep] = {"version": self.groups.version(dep), "access": "read", "implied_by": []}
                if "implied_by" in granted[dep] and g not in granted[dep]["implied_by"]:
                    granted[dep]["implied_by"].append(g)
        for entry in granted.values():
            if "implied_by" in entry:
                entry["implied_by"] = sorted(entry["implied_by"])
        return granted

    def catalog(self, app: App) -> dict:
        offered = [{"group": g, "version": self.groups.version(g)} for g in self.offered_groups()]
        granted = []
        for g, e in app.granted.items():
            item = {"group": g, "version": e["version"], "access": e["access"]}
            if e.get("implied_by"):
                item["implied_by"] = e["implied_by"]
            granted.append(item)
        return {"offered": offered, "granted": granted}

    def add_group(self, name: str) -> None:
        """Eine Gruppe kommt zum Katalog dazu; angeforderte Gruppen werden den Apps jetzt gewährt (catalog.updated)."""
        with self.lock:
            if name not in self.offered:
                self.offered.append(name)
            for app in list(self.apps.values()):
                new = self._grants(app.request)
                if new != app.granted:
                    app.granted = new
                    self._publish(None, CORE_GROUP, "catalog.updated", self.catalog(app), only=app)

    # -- Anfragebearbeitung
    def handle(self, method: str, path: str, query: dict, headers, raw: bytes):
        status, body, app, kind, group = self._route(method, path, query, headers, raw)
        entry = dict(method=method, path=path, status=status, app=app.app_id if app else None, kind=kind, group=group,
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
            return 404, problem("NOT_FOUND", "Pfad unbekannt"), None, "other", None
        p = path[len(API):]
        if method == "POST" and p == "/join":
            s, b = self._join(raw)
            return s, b, None, "join", None
        app = self._auth(headers)
        if not app:
            return 401, problem("UNAUTHORIZED", "Token fehlt oder ist ungültig"), None, "other", None
        m = re.fullmatch(r"/events/([^/]+)(/.*)", p)
        if not m or m.group(1) != self.event_id:
            return 404, problem("NOT_FOUND", "Wettkampf unbekannt"), app, "other", None
        rest = m.group(2)
        if rest == CATALOG_PATH and method == "GET":
            s, b = self._snapshot(app, CORE_GROUP, query)
            return s, b, app, "snapshot", CORE_GROUP
        sm = re.fullmatch(r"/groups/([^/]+)/snapshot", rest)
        if sm and method == "GET":
            g = sm.group(1)
            err = self._group_error(app, g)
            if err:
                return err[0], err[1], app, "snapshot", g
            s, b = self._snapshot(app, g, query)
            return s, b, app, "snapshot", g
        hit = self.groups.match(rest)
        if not hit:
            return 404, problem("NOT_FOUND", "Objekt unbekannt"), app, "other", None
        group, obj, params = hit
        err = self._group_error(app, group)
        if err:
            return err[0], err[1], app, "object", group
        s, b = self._object(app, group, method, obj, params, raw)
        return s, b, app, "object", group

    def _group_error(self, app: App, group: str):
        if group not in self.groups or group not in self.offered_groups():
            return 404, problem("NOT_FOUND", "Gruppe unbekannt")
        if group not in app.granted:
            return 403, problem("GROUP_NOT_GRANTED", f"Die Gruppe '{group}' ist für diese App nicht gewährt.")
        return None

    def _auth(self, headers):
        h = headers.get("Authorization", "")
        tok = h[7:] if h.startswith("Bearer ") else ""
        return next((a for a in self.apps.values() if a.token == tok), None) if tok else None

    def _join(self, raw: bytes):
        try:
            req = json.loads(raw)
        except Exception:  # noqa: BLE001
            return 422, problem("VALIDATION_FAILED", "Kein JSON")
        errs = self.schemas.errors("core", "join.schema.json", req, "JoinRequest")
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
                      req, self._grants(req))
            self.apps[app.app_id] = app
        self.joined.set()
        out = {"event_id": self.event_id, "app_id": app.app_id, "token": app.token,
               "expires_at": "2099-12-31T23:59:59+00:00", "catalog": dict(sequence=app.seq[CORE_GROUP], **self.catalog(app))}
        if app.secret:
            out["webhook_secret"] = app.secret
        return 201, out

    def _snapshot(self, app: App, group: str, query: dict):
        with self.lock:
            since = (query.get("since") or [None])[0]
            if since is not None:
                try:
                    if int(since) == app.seq[group]:
                        return 304, None
                except ValueError:
                    return 422, problem("VALIDATION_FAILED", "since ist keine Zahl")
            snap = self.catalog(app) if group == CORE_GROUP else copy.deepcopy(self.data[group])
            snap["sequence"] = app.seq[group]
        with app.cv:
            app.discard_upto[group] = max(app.discard_upto[group], snap["sequence"])
            app.cv.notify_all()
        return 200, snap

    def _object(self, app: App, group: str, method: str, obj: dict, params: dict, raw: bytes):
        name = obj["name"]
        with self.lock:
            current = find_object(self.data[group], name, params)
            if method == "GET":
                return (200, copy.deepcopy(current)) if current is not None else (404, problem("NOT_FOUND", "noch nicht vorhanden"))
            if method in ("PUT", "DELETE") and (obj["access"] == "read" or app.granted[group]["access"] != "read_write"):
                why = "Objekt ist nur lesbar" if obj["access"] == "read" else f"Gruppe '{group}' ist nur mit read gewährt"
                return 403, problem("FORBIDDEN", why)
            if method == "PUT":
                try:
                    body = json.loads(raw)
                except Exception:  # noqa: BLE001
                    return 422, problem("VALIDATION_FAILED", "Kein JSON")
                errs = self.schemas.errors(group, obj["schema"], body)
                if errs:
                    return 422, problem("VALIDATION_FAILED", "; ".join(errs))
                for k, v in params.items():
                    if str(body.get(k)) != v:
                        return 422, problem("VALIDATION_FAILED", f"{k} im Objekt weicht vom Pfad ab")
                self._store(group, name, params, body)
                self._publish(app, group, f"{name}.updated", body)
                return 200, body
            if method == "DELETE":
                if not obj.get("deletable"):
                    return 403, problem("FORBIDDEN", "Objekt ist nicht löschbar")
                if current is None:
                    return 404, problem("NOT_FOUND", "nicht vorhanden")
                self._store(group, name, params, None)
                self._publish(app, group, f"{name}.deleted", key_object(params))
                return 204, None
        return 404, problem("NOT_FOUND", "Methode unbekannt")

    def _store(self, group: str, name: str, params: dict, body) -> None:
        data = self.data[group]
        key = snapshot_key(data, name)
        cur = data.get(key)
        if isinstance(cur, list):
            rest = [i for i in cur if not item_matches(i, params)]
            data[key] = rest + ([body] if body is not None else [])
        else:
            data[key] = body

    # -- Benachrichtigungen
    def _publish(self, origin: App | None, group: str, ntype: str, obj: dict, only: App | None = None) -> None:
        for app in list(self.apps.values()):
            if app is origin or (only is not None and app is not only):
                continue
            if group != CORE_GROUP and group not in app.granted:
                continue
            with app.cv:
                app.seq[group] += 1
                if app.webhook_url and self.deliver:
                    seq = app.seq[group]
                    app.queues[group].append((seq, {"group": group, "sequence": seq, "sent_at": now_iso(),
                                                    "event_id": self.event_id, "type": ntype, "object": obj}))
                    if group not in app.workers:
                        app.workers.add(group)
                        threading.Thread(target=self._worker, args=(app, group), daemon=True).start()
                app.cv.notify_all()

    def _worker(self, app: App, group: str) -> None:
        attempt = 0

        def prune():
            app.queues[group] = [q for q in app.queues[group] if q[0] > app.discard_upto[group]]

        while not self.stop_flag:
            with app.cv:
                prune()
                while not app.queues[group] and not self.stop_flag:
                    app.cv.wait(0.5)
                    prune()
                if self.stop_flag:
                    return
                seq, note = app.queues[group][0]
            ok = self.send(app, note)
            with app.cv:
                if ok:
                    app.queues[group] = [q for q in app.queues[group] if q[0] != seq]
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
    """Kleine verbundene App, die die Regeln des Kerns einhält. Für den Selbsttest des Modus `client`.

    Mit webhook=False meldet sie keine webhook_url und holt ihren Stand nur per Abruf.
    """

    GROUPS = [{"group": "scoresheet", "version": 1, "access": "read_write", "required": True},
              {"group": "ranking", "version": 1, "access": "read"}]

    def __init__(self, base_url: str, code: str, receiver_host: str, receiver_port: int, safety_net: float = 65,
                 webhook: bool = True) -> None:
        self.base, self.code, self.safety_net, self.webhook = base_url.rstrip("/") + API, code, safety_net, webhook
        self.receiver = WebhookReceiver(receiver_host, receiver_port)
        self.receiver.on_delivery = self._on_delivery
        self.url = f"http://127.0.0.1:{receiver_port}"
        self.last: dict[str, int] = {}
        self.granted: set[str] = set()
        self.token = self.event = ""
        self.stop = threading.Event()

    def start(self):
        if self.webhook:
            self.receiver.start()
        body = {"code": self.code, "app": {"name": "Referenz-App", "version": "1"}, "groups": self.GROUPS}
        if self.webhook:
            body["webhook_url"] = self.url + "/hook/app"
        j = http("POST", self.base + "/join", body=body).json
        self.token, self.event = j["token"], j["event_id"]
        if self.webhook:
            self.receiver.secrets["app"] = j["webhook_secret"]
        self.last[CORE_GROUP] = j["catalog"]["sequence"]
        self.granted = {g["group"] for g in j["catalog"]["granted"]}
        for g in sorted(self.granted):
            self._snapshot(g)
        threading.Thread(target=self._loop, daemon=True).start()
        return self

    def _snapshot(self, group: str) -> None:
        path = CATALOG_PATH if group == CORE_GROUP else snapshot_path(group)
        since = f"?since={self.last[group]}" if group in self.last else ""
        r = http("GET", f"{self.base}/events/{self.event}{path}{since}", token=self.token)
        if r.status == 200:
            self.last[group] = r.json["sequence"]
            if group == CORE_GROUP:
                new = {g["group"] for g in r.json["granted"]} - self.granted
                self.granted |= new
                for g in sorted(new):
                    self._snapshot(g)

    def _loop(self) -> None:
        while not self.stop.wait(self.safety_net):
            for g in sorted(self.granted | {CORE_GROUP}):
                self._snapshot(g)

    def _on_delivery(self, label, rec):
        j = rec["json"] or {}
        seq, group = j.get("sequence"), j.get("group")
        if not rec["sig_ok"] or not isinstance(seq, int) or not isinstance(group, str):
            return None
        if group != CORE_GROUP and group not in self.granted:
            return 200  # unbekannte oder nicht genutzte Gruppe: ignorieren
        last = self.last.get(group, 0)
        if seq <= last:
            return 200
        if seq > last + 1:
            threading.Thread(target=self._snapshot, args=(group,), daemon=True).start()
        else:
            self.last[group] = seq
            if group == CORE_GROUP and j.get("type") == "catalog.updated":
                new = {g["group"] for g in (j.get("object") or {}).get("granted", [])} - self.granted
                self.granted |= new
                for g in sorted(new):
                    threading.Thread(target=self._snapshot, args=(g,), daemon=True).start()
        return 200

    def close(self) -> None:
        self.stop.set()
        if self.webhook:
            self.receiver.stop()
