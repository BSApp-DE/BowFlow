#!/usr/bin/env python3
"""Erzeugt die Beispiele der Objekte (core/examples/) aus zwei durchgehenden Szenarien.

Alle Beispieldateien außer den Beitritts-Beispielen und problem.json entstehen hier aus denselben Daten, damit
Snapshot, Einzelobjekte und Benachrichtigungen nie auseinanderlaufen. Die Daten sind erfunden.

Szenario 1 (Liga, shoot_off = false): Testliga Recurve, Wettkampftag 4, 8 Mannschaften, 7 Slots (Matches) mit je 4 Begegnungen.
  Slot 1 ist beendet, Slot 2 läuft (Satz 3 wird geschossen), die übrigen sind gesperrt.
Szenario 2 (KO, shoot_off = true): Testpokal Recurve, 4 Mannschaften. In Slot 1 endet eine Begegnung 5:5 nach Satzpunkten
  und braucht ein Stechen (status SHOOT_OFF), die andere ist entschieden. Daraus entstehen die Beispiele für
  Ergebnisse mit Stechen und das Stechen selbst.

Spielwerte wie in der Liga: 5 Sätze, je Satz 3 Schützen mit 2 Pfeilen, Pfeilwerte X, 10 … 1, M, Sieg im Satz = 2 Satzpunkte,
Gleichstand = 1, `points_to_win` = 6; ein Match endet, sobald eine Mannschaft 6 Satzpunkte hat.

Aufruf:  python tools/make_examples.py      (danach: python tools/validate.py)
"""
from __future__ import annotations

import itertools
import json
import random
from pathlib import Path

EXAMPLES = Path(__file__).resolve().parent.parent / "core" / "examples"
SETS, ATHLETES, ARROWS, POINTS_TO_WIN = 5, 3, 2, 6
ORDER = ["X", "10", "9", "8", "7", "6", "5", "4", "3", "2", "1", "M"]  # absteigend

TEAMS = {  # id: (Name, Schützen)
    "t_1": ("SV Adler Testheim 1", ["Jonas Berger", "Lea Kaiser", "Murat Yildiz", "Sofia Lenz", "Tobias Ebert"]),
    "t_2": ("BSC Blauer Pfeil 2", ["Anja Vogel", "Ben Hahn", "Carla Roth", "Dennis Pohl", "Elif Kaya"]),
    "t_3": ("Schützenverein Eichwald 3", ["Frank Seidel", "Greta Lang", "Hannes Brandt", "Ines Krause", "Jörg Winter"]),
    "t_4": ("SC Goldener Bogen 4", ["Katrin Beck", "Lukas Fischer", "Mia Schulte", "Nils Arnold", "Olga Petrova"]),
    "t_5": ("TSV Haselbach 5", ["Uwe Köhler", "Vera Mayer", "Walter Fuchs", "Xenia Scholz", "Yannick Müller"]),
    "t_6": ("ASV Münzenberg 6", ["Paul Dietrich", "Rita Graf", "Stefan Voss", "Tamara Ott", "Ulrich Sommer"]),
    "t_7": ("SV Schwarzwald-Bogner 7", ["Viktor Haas", "Wiebke Lorenz", "Xaver Moser", "Yvonne Thiel", "Zoran Marić"]),
    "t_8": ("Bogensportclub Weißtal 8", ["Jana Hoffmann", "Klaus Richter", "Lena Schröder", "Michael Zimmermann", "Nina Hartmann"]),
}
LOCATION = {"name": "Schützenhaus Musterstadt", "street": "Schützenweg 1", "postal_code": "12345", "city": "Musterstadt",
            "info": "Parkplatz hinter dem Gebäude"}
# Stand vor dem Wettkampftag: (Matchpunkte gewonnen, verloren, Satzpunkte gewonnen, verloren)
BEFORE = {"t_3": (22, 12, 87, 67), "t_7": (19, 17, 77, 75), "t_2": (18, 16, 69, 65), "t_8": (18, 16, 74, 80),
          "t_5": (17, 17, 76, 66), "t_4": (17, 19, 81, 83), "t_6": (16, 18, 65, 79), "t_1": (11, 23, 69, 83)}


def split(name: str) -> tuple[str, str]:
    first, last = name.split(" ", 1)
    return first, last


def athlete_id(tid: str, i: int) -> str:
    """Technischer Schlüssel des i-ten Schützen (ab 1) der Mannschaft."""
    return f"a_{tid[2:]}{i:02d}"


def roster(tid: str) -> dict:
    return {"team": {"id": tid, "name": TEAMS[tid][0]}, "members": [
        {"id": athlete_id(tid, i), "bib": str(i), "first_name": split(n)[0], "last_name": split(n)[1]}
        for i, n in enumerate(TEAMS[tid][1], start=1)]}


def round_robin(n: int) -> list[list[tuple[int, int]]]:
    teams = list(range(n))
    rounds = []
    for _ in range(n - 1):
        rounds.append([(teams[i], teams[n - 1 - i]) for i in range(n // 2)])
        teams = [teams[0]] + [teams[-1]] + teams[1:-1]
    return rounds


def opponent(sid: str) -> str:
    t = int(sid[4:])
    return f"ss_{sid[3]}{(t + 1 if t % 2 else t - 1):02d}"


def make_slots(plan: list[list[tuple[str, str]]], shoot_off: bool) -> list[dict]:
    """plan: je Slot die Begegnungen als (Team-ID, Team-ID); Scheibe 1 gegen 2, 3 gegen 4, ..."""
    out = []
    for m, pairs in enumerate(plan, start=1):
        sheets = []
        for b, pair in enumerate(pairs):
            for k, tid in enumerate(pair):
                target = 2 * b + k + 1
                sid = f"ss_{m}{target:02d}"
                sheets.append({"id": sid, "target_number": target, "format": "TEAM_SETS", "athletes": ATHLETES, "sections": SETS,
                               "arrows_per_athlete": ARROWS, "points_to_win": POINTS_TO_WIN, "shoot_off": shoot_off,
                               "opponent": opponent(sid), "team": {"id": tid, "name": TEAMS[tid][0]}})
        out.append({"number": m, "scoresheets": sheets})
    return out


def lineup(rng: random.Random, sid: str, tid: str) -> dict:
    members = TEAMS[tid][1]
    chosen = rng.sample(range(len(members)), ATHLETES)
    return {"scoresheet_id": sid, "athletes": [
        {"position": pos, "athlete_id": athlete_id(tid, n + 1), "bib": str(n + 1),
         "first_name": split(members[n])[0], "last_name": split(members[n])[1]}
        for pos, n in enumerate(chosen, start=1)]}


def value(arrow: str) -> int:
    return 10 if arrow.upper() == "X" else 0 if arrow.upper() == "M" else int(arrow)


def arrows_for_set(rng: random.Random, strength: float) -> list[list[str]]:
    def arrow() -> str:
        if rng.random() < 0.03:
            return "M"
        v = max(1, min(10, round(rng.gauss(strength, 1.6))))
        return "X" if v == 10 and rng.random() < 0.4 else str(v)
    return [[arrow() for _ in range(ARROWS)] for _ in range(ATHLETES)]


def descending(arrows: list[str]) -> list[str]:
    return sorted(arrows, key=ORDER.index)


def sheet_team(slots: list[dict]) -> dict[str, str]:
    return {s["id"]: s["team"]["id"] for m in slots for s in m["scoresheets"]}


def play_pair(rng, a: str, b: str, max_sets: int, teams: dict[str, str], lineups: dict, strength: dict,
              penalties: dict | None = None, penalties_out: dict | None = None) -> dict:
    """Spielt die Begegnung a gegen b Satz für Satz, bis eine Mannschaft 6 Satzpunkte hat oder max_sets erreicht sind."""
    official, total = {}, {a: 0, b: 0}
    penalties_out = penalties_out if penalties_out is not None else {}
    for n in range(1, max_sets + 1):
        ring = {}
        for sid in (a, b):
            pen = (penalties or {}).get((sid, n), 0)
            athletes = arrows_for_set(rng, strength[teams[sid]])
            official[(sid, n)] = {"scoresheet_id": sid, "section_number": n, "athletes": [
                {"athlete_id": lineups[sid]["athletes"][i]["athlete_id"], "arrows": descending(arr)} for i, arr in enumerate(athletes)]}
            if pen:
                penalties_out[(sid, n)] = {"scoresheet_id": sid, "section_number": n, "penalty_points": pen}
            ring[sid] = sum(value(x) for arr in athletes for x in arr) - pen
        if ring[a] != ring[b]:
            total[a if ring[a] > ring[b] else b] += 2
        else:
            total[a] += 1
            total[b] += 1
        if max(total.values()) >= POINTS_TO_WIN:
            break
    return official


PENALTIES: dict = {}  # (Schusszettel, Satz) -> Strafpunkt-Objekt, gefüllt von play_pair


def ring_sum(official: dict, sid: str, n: int) -> int:
    o = official[(sid, n)]
    pen = PENALTIES.get((sid, n), {}).get("penalty_points", 0)
    return sum(value(x) for s in o["athletes"] for x in s["arrows"]) - pen


def results(official: dict, sid: str, league: bool, shoot_off: dict[str, bool]) -> dict:
    """league: Liga (Gleichstand bleibt, Matchpunkte); sonst KO (Gleichstand wird gestochen, keine Matchpunkte)."""
    opp = opponent(sid)
    sets, total, opp_total = [], 0, 0
    for n in range(1, SETS + 1):
        if (sid, n) not in official or (opp, n) not in official:
            break
        mine, theirs = ring_sum(official, sid, n), ring_sum(official, opp, n)
        pts = 2 if mine > theirs else (1 if mine == theirs else 0)
        total += pts
        opp_total += 2 - pts
        sets.append({"section_number": n, "ring_sum": mine, "set_points": pts})
    over = max(total, opp_total) >= POINTS_TO_WIN or len(sets) == SETS
    tied = over and total == opp_total
    if not over:
        status, outcome = "OPEN", None
    elif tied and not league:
        if sid in shoot_off or opp in shoot_off:
            status = "DECIDED"
            outcome = "WIN" if shoot_off.get(sid, not shoot_off.get(opp)) else "LOSS"
        else:
            status, outcome = "SHOOT_OFF", None
    else:
        status = "DECIDED"
        outcome = "WIN" if total > opp_total else ("DRAW" if tied else "LOSS")
    out = {"scoresheet_id": sid, "sets": sets, "set_points_total": total, "status": status, "outcome": outcome}
    if league and status == "DECIDED":
        out["match_points"] = {"WIN": 2, "DRAW": 1, "LOSS": 0}[outcome]
    return out


def write(name: str, data) -> None:
    (EXAMPLES / name).write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")


INDEX = [  # Beispieldatei -> Schema (wird als core/examples/index.yaml geschrieben)
    ("join-request.json", "join.schema.json#/$defs/JoinRequest"),
    ("join-request-display.json", "join.schema.json#/$defs/JoinRequest"),
    ("join-response.json", "join.schema.json#/$defs/JoinResponse"),
    ("problem.json", "problem.schema.json"),
    ("snapshot.json", "snapshot.schema.json"),
    ("competition-plan.json", "competition-plan.schema.json"),
    ("event-state.json", "event-state.schema.json"),
    ("roster.json", "roster.schema.json"),
    ("lineup.json", "lineup.schema.json"),
    ("provisional-section.json", "provisional-section.schema.json"),
    ("official-section.json", "official-section.schema.json"),
    ("penalty.json", "penalty.schema.json"),
    ("shoot-off.json", "shoot-off.schema.json"),
    ("set-result.json", "set-result.schema.json"),
    ("set-result-shoot-off-pending.json", "set-result.schema.json"),
    ("set-result-shoot-off-decided.json", "set-result.schema.json"),
    ("ranking.json", "ranking.schema.json"),
    ("notification-event-state.json", "notification.schema.json"),
    ("notification-official-section.json", "notification.schema.json"),
    ("notification-set-result.json", "notification.schema.json"),
    ("notification-lineup-deleted.json", "notification.schema.json"),
    ("notification-shoot-off.json", "notification.schema.json"),
]
NEEDS = {"formats": ["TEAM_SETS"], "functions": ["release", "lineup", "live-arrows", "official-sections", "penalties"]}
GRANTED = ["release", "lineup", "official-sections", "penalties"]  # die Scoring App aus join-request.json


def write_index() -> None:
    lines = ["# Beispieldatei -> Schema, das sie erfüllen muss (geprüft von tools/validate.py, geschrieben von tools/make_examples.py)"]
    lines += [f'- {{file: {f}, schema: "{sch}"}}' for f, sch in INDEX]
    (EXAMPLES / "index.yaml").write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")


def notification(seq: int, sent: str, event: str, ntype: str, obj) -> dict:
    return {"sequence": seq, "sent_at": sent, "event_id": event, "type": ntype, "object": obj}


# --- Szenario 1: Liga ----------------------------------------------------------------------------
def build_league(seed: int) -> dict | None:
    rng = random.Random(seed)
    team_ids = list(TEAMS)
    slots = make_slots([[(team_ids[a], team_ids[c]) for a, c in pairs] for pairs in round_robin(8)], shoot_off=False)
    teams = sheet_team(slots)
    strength = {tid: 7.6 + 0.2 * (i % 4) for i, tid in enumerate(team_ids)}
    lineups = {sid: lineup(rng, sid, teams[sid]) for sid in teams if sid[3] in "12"}
    official: dict = {}
    PENALTIES.clear()
    for m, max_sets in ((1, SETS), (2, 2)):
        for b in range(1, 9, 2):
            official.update(play_pair(rng, f"ss_{m}{b:02d}", f"ss_{m}{b + 1:02d}", max_sets, teams, lineups, strength,
                                      {("ss_204", 2): 10}, PENALTIES))
    res = {sid: results(official, sid, True, {}) for sid in lineups}
    m1 = [r for sid, r in res.items() if sid[3] == "1"]
    lengths = [len(r["sets"]) for r in m1]
    tie_sets = sum(1 for r in res.values() for s in r["sets"] if s["set_points"] == 1)
    has_x = any("X" in a["arrows"] for o in official.values() for a in o["athletes"])
    has_m = any("M" in a["arrows"] for o in official.values() for a in o["athletes"])
    if not (any(r.get("match_points") == 1 for r in m1) and min(lengths) < 5 and tie_sets >= 3 and has_x and has_m):
        return None  # Szenario nicht abwechslungsreich genug, nächster Zufallswert

    provisional = {}
    for sid in lineups:
        t = int(sid[4:])
        if sid[3] != "2" or t > 4:
            continue
        flat = [a for sh in arrows_for_set(rng, strength[teams[sid]]) for a in sh]
        arrows, closed = (flat, True) if t <= 2 else (flat[:4] + [None, None], False)
        provisional[sid] = {"scoresheet_id": sid, "section_number": 3, "arrows": arrows, "closed": closed}

    now = {tid: list(v) for tid, v in BEFORE.items()}
    for sid, r in res.items():
        if r["status"] == "DECIDED":
            tid = teams[sid]
            now[tid][0] += r["match_points"]
            now[tid][1] += 2 - r["match_points"]
            now[tid][2] += r["set_points_total"]
            now[tid][3] += res[opponent(sid)]["set_points_total"]

    def order(d):
        return sorted(d.items(), key=lambda x: (-x[1][0], -(x[1][2] - x[1][3]), -x[1][2]))
    before_rank = {t: i for i, (t, _) in enumerate(order(BEFORE), 1)}
    table = {"id": "r_liga", "title": "Testliga Recurve",
             "columns": [{"key": "match_points", "label": "Matchpunkte"}, {"key": "set_points", "label": "Satzpunkte"},
                         {"key": "set_points_diff", "label": "Satzpunkte Differenz"}],
             "rows": [{"rank": rank, "rank_change": before_rank[tid] - rank,
                       "participant": {"kind": "TEAM", "name": TEAMS[tid][0], "team_id": tid},
                       "values": {"match_points": f"{w}:{lo}", "set_points": f"{sw}:{sl}", "set_points_diff": sw - sl}}
                      for rank, (tid, (w, lo, sw, sl)) in enumerate(order(now), 1)]}
    ranking = {"rankings": [table]}

    plan = {"event": {"id": "ev_42", "name": "Testliga Recurve, Wettkampftag 4", "date": "2026-11-29",
                      "series_name": "Testliga Recurve", "season_name": "Runde 2026", "location": LOCATION},
            "slots": slots}
    state = {"state": "RUNNING", "slot_states": [{"number": 1, "state": "COMPLETED"}, {"number": 2, "state": "ACTIVE"}] +
             [{"number": m, "state": "LOCKED"} for m in range(3, len(slots) + 1)]}
    snapshot = {"sequence": 119, "needs": NEEDS, "granted": GRANTED, "competition_plan": plan, "event_state": state,
                "rosters": [roster(t) for t in TEAMS], "lineups": list(lineups.values()),
                "provisional_sections": list(provisional.values()), "official_sections": [official[k] for k in sorted(official)],
                "penalties": [PENALTIES[k] for k in sorted(PENALTIES)], "shoot_offs": [], "set_results": list(res.values()),
                "ranking": ranking}
    return dict(snapshot=snapshot, plan=plan, state=state, lineup=lineups["ss_201"], provisional=provisional["ss_203"],
                official=official[("ss_204", 2)], penalty=PENALTIES[("ss_204", 2)], results=res["ss_101"], ranking=ranking)


# --- Szenario 2: KO-Runde mit Stechen ----------------------------------------------------------
def build_knockout(seed: int) -> dict | None:
    rng = random.Random(seed)
    ids = ["t_1", "t_2", "t_3", "t_4"]
    slots = make_slots([[("t_1", "t_2"), ("t_3", "t_4")], [("t_1", "t_3"), ("t_2", "t_4")]], shoot_off=True)
    teams = sheet_team(slots)
    strength = {tid: 8.0 for tid in ids}
    lineups = {sid: lineup(rng, sid, teams[sid]) for sid in teams if sid[3] == "1"}
    official = {}
    official.update(play_pair(rng, "ss_101", "ss_102", SETS, teams, lineups, strength))
    official.update(play_pair(rng, "ss_103", "ss_104", SETS, teams, lineups, strength))
    res = {sid: results(official, sid, False, {}) for sid in lineups}
    if not (res["ss_101"]["status"] == "SHOOT_OFF" and res["ss_103"]["status"] == "DECIDED"):
        return None
    winner = {"ss_102": True}  # Das Stechen gewinnt die Mannschaft an Scheibe 2
    final = {sid: results(official, sid, False, winner) for sid in ("ss_101", "ss_102")}
    return dict(pending=res["ss_101"], decided=final["ss_102"])


def main() -> None:
    league = next(r for r in (build_league(s) for s in itertools.count(1)) if r)
    ko = next(r for r in (build_knockout(s) for s in itertools.count(1)) if r)
    write("snapshot.json", league["snapshot"])
    write("competition-plan.json", league["plan"])
    write("event-state.json", league["state"])
    write("roster.json", roster("t_5"))
    write("lineup.json", league["lineup"])
    write("provisional-section.json", league["provisional"])
    write("official-section.json", league["official"])
    write("penalty.json", league["penalty"])  # 10 Strafpunkte zum offiziellen Abschnitt
    write("set-result.json", league["results"])
    write("set-result-shoot-off-pending.json", ko["pending"])
    write("set-result-shoot-off-decided.json", ko["decided"])
    write("ranking.json", league["ranking"])
    write("shoot-off.json", {"scoresheet_id": "ss_102", "won": True})
    write("notification-event-state.json",
          notification(112, "2026-11-29T10:02:51+01:00", "ev_42", "event_state.updated", league["state"]))
    write("notification-official-section.json",
          notification(117, "2026-11-29T10:14:07+01:00", "ev_42", "official_section.updated", league["official"]))
    write("notification-set-result.json",
          notification(118, "2026-11-29T10:14:08+01:00", "ev_42", "set_result.updated", league["results"]))
    write("notification-lineup-deleted.json",
          notification(119, "2026-11-29T10:15:30+01:00", "ev_42", "lineup.deleted", {"scoresheet_id": "ss_301"}))
    write("notification-shoot-off.json",
          notification(58, "2026-11-29T10:40:12+01:00", "ev_43", "shoot_off.updated", {"scoresheet_id": "ss_102", "won": True}))
    write_index()
    print(f"Beispiele geschrieben nach {EXAMPLES}")


if __name__ == "__main__":
    main()
