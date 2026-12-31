"""The third attack. Copied from attack_v3.py; new: model_v3, calls of several accounts around one second (burst), the number of stored checks is compared too. The same list of cases (lanes_v3.py) can be run in three ways:
  python3 attack/attack_v3.py plan          only the attacker's model of the rules: prints the calls and the answers that the rules demand
  /root/vt/bin/python -m pytest -q -s attack/offline_v3.py    the unchanged contract code offline, with invented lists of real length (a rehearsal of the attack)
  python3 attack/attack_v3.py live <lane> ...       Studio, with the real lists: the only results that count
Every answer is compared with the model at the moment it comes. A call that is UNDETERMINED is not sent again; the model then goes on as if the call had not been made."""
import json
import os
import sys
import threading
import time
from pathlib import Path

os.environ.setdefault("LIVE_KEY_DIR", "/root/keys")
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "attack"), str(ROOT / "tools")]
from model_v3 import Model, Refuse, secs, stamp  # noqa: E402

GEN = 10 ** 18
READS = ("read_list",)
ALL_SEM, OUT_LOCK = threading.Semaphore(int(os.environ.get("WIDE", 9))), threading.Lock()
SUMMARY = []
RANK = {n: i for i, n in enumerate(sys.argv[2:])}                              # the lanes in the order of the command line


class Slots:
    """Readings of the UK list begin at least GAP seconds apart over all lanes, never two at a time, and not for HOLD seconds after a failed one: the UK server answers 405 after many downloads.
    At most two readings of the US list at any moment. The most important lane goes first."""
    GAP, HOLD = int(os.environ.get("GAP", 185)), int(os.environ.get("HOLD", 300))

    def __init__(self):
        self.free, self.line, self.c, self.next, self.seq = {"US": 2, "UK": 1}, {"US": [], "UK": []}, threading.Condition(), 0.0, 0
        try:
            self.next = float(Path("/tmp/a3/uk_next").read_text())           # also after a restart
        except Exception:
            pass

    def take(self, name, rank=0):
        with self.c:
            self.seq += 1
            me = (rank, self.seq)
            self.line[name].append(me)
            while not (min(self.line[name]) == me and self.free[name] >= 1 and (name == "US" or time.time() >= self.next)):
                self.c.wait(5)
            self.line[name].remove(me)
            self.free[name] -= 1
            if name == "UK":
                self.until(time.time() + self.GAP)
            self.c.notify_all()

    def until(self, t):
        self.next = max(self.next, t)
        Path("/tmp/a3/uk_next").write_text(str(self.next))

    def give(self, name):
        with self.c:
            self.free[name] += 1
            self.c.notify_all()

    def failed(self, name):
        if name == "UK":
            with self.c:
                self.until(time.time() + self.HOLD)


READ_SLOTS = Slots()


class Dead(Exception):
    """The lane can not go on."""


def pick(o, path):
    for k in path.split("."):
        o = o[int(k)] if isinstance(o, list) else o.get(k) if isinstance(o, dict) else None
    return o


def same_hits(want, got):
    a, b = sorted((h["role"], h["number"], h["list"], h["entry"]) for h in got), sorted(want)
    if any(e == "*" for *_x, e in b):                                     # real entries: their names are not known beforehand
        return {x[:3] for x in a} == {x[:3] for x in b}
    return a == b


class Lane:
    """One contract, some accounts, one model."""
    def __init__(self, backend, name, build, roles, listed=None, picks=None):
        self.b, self.name, self.build, self.log, self.shift, self.replay, self.asked = backend, name, build, [], 0, [], set()
        self.m = Model(listed)
        self.picks = picks or {}
        old = backend.earlier(name)
        if old:                                                            # the attack was interrupted: the recorded steps are read again, not sent again
            self.a, self.addr, self.deploy_tx, self.replay = old["accounts"], old["address"], old["deploy_tx"], old["steps"]
        else:
            self.a = backend.accounts(name, roles)
            self.addr, self.deploy_tx = backend.deploy(name, build, roles[0])
        self.lock = threading.Lock()
        self.save()

    def save(self):
        if not self.replay:                                                # never write a half-read record over the whole one
            self.b.save(self)

    def now(self):
        return self.b.clock() + self.shift

    def lists(self, us=None, uk=None, case="", hits=()):
        """us, uk: the switch as it is sent. hits: (list, kind, number, entry) that the rules find in it, worked out by hand."""
        us, uk = us or {}, uk or {}
        self.send(case, "S", "test_lists", us, uk, quiet=True)
        self.m.lists = {"US": dict(us, hits=[h[1:] for h in hits if h[0] == "US"]), "UK": dict(uk, hits=[h[1:] for h in hits if h[0] == "UK"])}

    def clock(self, to, case="", room=40):
        """Move the clock so that the contract's time is about `room` seconds before `to` when the switch is through."""
        s = to - self.now() - room - self.b.slack
        if self.replay:
            s = self.replay[0]["args"][0] if self.replay[0]["call"] == "test_clock" else 0
        if s > 0:
            self.send(case, "S", "test_clock", int(s), quiet=True)
            self.shift += int(s)

    def send(self, case, who, fn, *args, value=0, quiet=False, note="", raw=False, fees=None, at=None):
        """at: the contract's time at which the call shall be sent. raw: the call can not be judged by the model (money sent to a wrong place); it is only recorded."""
        for repeat in range(int(os.environ.get("SENDS", 3))):
            if self.replay:
                row = self.replay.pop(0)
                if (row["case"], row["by"], row["call"], row["args"]) != (case, who, fn, json.loads(json.dumps(list(args)))):
                    raise RuntimeError(f"the record does not fit: {row['case']} {row['call']} {row['args']} / {case} {fn} {args}")
                now = secs(row["contract_time"])
            else:
                row = self.b.call(self, who, fn, list(args), value, fees, at - self.shift if at and not repeat else None)
                now = int(row.pop("sent") + self.shift)                        # the time at which Studio made the transaction is the contract's time
            before = self.m.copy()
            exp, why = None, ""
            if not raw:
                try:
                    exp = getattr(self.m, fn)(self.a[who], now, *args, **({"value": value} if fn == "lock" else {}))
                except Refuse as e:
                    exp, why = "refused", str(e)
            got = row["result"]
            if isinstance(exp, dict) and isinstance(got, dict) and got.get("result") == "HIT" and set(got.get("dates", {})) < set(exp.get("dates", {})):
                # one real list could not be loaded, the other one has the number: section 4 still says HIT, with one date only
                self.m = before.copy()
                for name in set(exp["dates"]) - set(got["dates"]):
                    self.m.lists[name] = dict(self.m.lists[name], missing=True)
                    note += f" ({name} list not loaded, by itself)"
                exp = getattr(self.m, fn)(self.a[who], now, *args)
                self.m.lists = before.lists
            after, self.m = self.m, before
            row.update(case=case, by=who, call=fn, args=list(args), value=str(value), want=exp, want_why=why, note=note, contract_time=stamp(now), repeat=repeat)
            got, status = row["result"], row["status"]
            text = got if isinstance(got, str) else json.dumps(got, sort_keys=True, default=str)
            wants = "FETCH" in why or "INDEX" in why
            outside = status not in ("ACCEPTED", "FINALIZED", "UNDETERMINED") or "enVM crashed" in text or (isinstance(got, str) and (": FETCH" in text or ": INDEX" in text) and not wants)
            if status == "UNDETERMINED":
                row["verdict"] = "UNDECIDED"
            elif outside:
                row["verdict"] = "OUTSIDE"
            elif raw:
                row["verdict"] = "RECORDED"
                self.m = after
            else:
                bad = self.compare(exp, why, got)
                row["verdict"], row["difference"] = ("WRONG" if bad else "OK"), bad
                if not isinstance(got, str) or exp == "refused":
                    self.m = after if exp != "refused" else before
            self.log.append(row)
            if self.replay:
                if row["verdict"] != "OUTSIDE" or self.replay and (self.replay[0]["call"], self.replay[0]["args"]) != (fn, json.loads(json.dumps(list(args)))):
                    return row                                             # the record shows that the lane went on without a repeat
                continue
            self.save()
            self.b.tell(self, row)
            if row["verdict"] != "OUTSIDE":
                return row
            if fn == "read_list":
                READ_SLOTS.failed(args[0])
            self.b.sleep(45)
        return row

    def compare(self, exp, why, got):
        if exp == "refused":
            if not isinstance(got, str):
                return "the rules refuse this (" + why + "), the contract did it"
            if why.startswith("NOT_READ"):
                miss = [w for w in why.split()[1:] if w.replace(":", " list: ") not in got]
                return f"other reasons than {why}" if miss else ""
            return "" if "NOT_READ" not in got else "NOT_READ instead of " + why
        if isinstance(got, str):
            return "refused, but the rules allow it: " + got[:200]
        for k, v in exp.items():
            if k == "hits":
                if not same_hits(v, got.get("hits", [])):
                    return f"hits: want {v}, got {[(h['role'], h['list'], h['entry']) for h in got.get('hits', [])]}"
            elif pick(got, k) != v:
                return f"{k}: want {v}, got {pick(got, k)}"
        return ""

    def same(self, case, n):
        """The whole stored deal and the money, against the model."""
        if self.again():
            return
        d, t = self.b.view(self, "get_deal", [n]), self.b.view(self, "totals", [])
        if d is None:
            return
        f = d["freeze"] or {"seen": {}, "clear": None}
        fz = d["state"] == "FROZEN"
        got = {"state": d["state"], "stages": [s["state"] for s in d["stages"]], "numbers": d["numbers"], "end_date": d["end_date"], "proposal": (d["proposal"]["what"], d["proposal"]["value"]) if d["proposal"] else None,
               "seen": f["seen"] if fz else {}, "first_clear": bool(f["clear"]) if fz else False}
        want, money = self.m.shows(n), self.m.totals()
        bad = [f"{k}: want {want[k]}, got {got[k]}" for k in want if got[k] != want[k]] + [f"{k}: want {v}, got {t[k]}" for k, v in money.items() if t[k] != v] + ([] if t["adds_up"] else ["does not add up"]) + ([] if t["checks"] == self.m.checks else [f"checks: want {self.m.checks}, got {t['checks']}"])
        row = {"case": case, "call": "VIEW get_deal, totals", "args": [n], "verdict": "WRONG" if bad else "OK", "difference": "; ".join(bad), "result": {"deal": d, "totals": t}, "at": stamp(self.b.wall()), "tx": None, "status": "VIEW"}
        self.log.append(row)
        self.save()
        self.b.tell(self, row)

    def again(self):
        """A recorded look at the stored state (after an interruption)."""
        if self.replay and self.replay[0]["status"] == "VIEW":
            self.log.append(self.replay.pop(0))
            self.save()
            return True

    def at(self, text):
        return secs(text)

    def day(self, s):
        return stamp(s)[:10]

    def first(self, n):
        return self.m.deals[n - 1]["clear"]

    def stored(self, case):
        """The newest stored check, for the count of ships without a number."""
        if self.again():
            return
        t = self.b.view(self, "totals", [])
        if t:
            c = self.b.view(self, "get_check", [t["checks"]])
            self.log.append({"case": case, "call": "VIEW get_check", "args": [t["checks"]], "verdict": "RECORDED", "result": c, "status": "VIEW", "tx": None})
            self.save()

    def record(self, case, row):
        """The stored check against the answer of the call, and the number of ships without a number against P1."""
        if self.again():
            return
        c = self.b.view(self, "get_check", [self.m.checks])
        if c is None or not isinstance(row["result"], dict):
            return
        d, bad = self.m.deals[row["args"][0] - 1], []
        want = {"state": row["result"]["result"], "hits": row["result"]["hits"], "dates": row["result"]["dates"], "deal": row["args"][0], "by": self.a[row["by"]], "purpose": "CHECK", "numbers": d["numbers"], "id": row["result"]["check"], "at": row["contract_time"]}
        if self.picks.get("WITHOUT"):
            want["without_number"] = self.picks["WITHOUT"]
        bad = [f"{k}: want {v}, got {c.get(k)}" for k, v in want.items() if c.get(k) != v]
        self.log.append({"case": case, "call": "VIEW get_check", "args": [self.m.checks], "verdict": "WRONG" if bad else "OK", "difference": "; ".join(bad), "result": c, "status": "VIEW", "tx": None})
        self.save()
        self.b.tell(self, self.log[-1])

    def read(self, case, *names, who="S", note=""):
        """read_list for these lists. An undecided reading is not sent again; a new one is asked for under a new mark (added)."""
        for name in names:
            for k in range(3):
                r = self.send(case + "+" * k, who, "read_list", name, note=note)
                if r["verdict"] != "UNDECIDED":
                    break

    def kept(self, case, *numbers, whole=False):
        """get_list against the model: date, publication, time of reading. numbers: (list, kind, number, entry), entry None: must not be there. whole: every number against the naive search of the probe."""
        if self.again():
            return
        bad, show = [], {}
        for name in ("US", "UK"):
            k, got = self.m.kept.get(name), None
            try:
                got = self.b.view(self, "get_list", [name])
            except Exception as e:
                if k:
                    bad.append(f"{name}: no list, {str(e)[:80]}")
            if not k:
                if got:
                    bad.append(f"{name}: a list that was never read")
                continue
            if not got:
                continue
            want = (k["date"], k["published"], stamp(k["at"]))
            have = (got["date"], got["published"], got["read_at"])
            if want != have:
                bad.append(f"{name}: want {want}, got {have}")
            for ln, kind, n, e in numbers:
                if ln == name and (e in got[kind].get(n.lstrip("0"), [])) != (e is not None) and not (e is None and n.lstrip("0") not in got[kind]):
                    bad.append(f"{name} {kind} {n}: want {e}, got {got[kind].get(n.lstrip('0'))}")
            show[name] = {"date": have[0], "published": have[1], "read_at": have[2], "ship": len(got["ship"]), "company": len(got["company"]), "without_number": got["without_number"]}
            if whole and self.picks.get("BOOKS"):
                for kind in ("ship", "company"):
                    a, b = set(self.m.listed[(name, kind)]), set(got[kind])
                    show[name][kind + "_same_as_naive"] = a == b
                    if a != b:
                        bad.append(f"{name} {kind}: only naive {sorted(a - b)[:20]}, only contract {sorted(b - a)[:20]}")
        row = {"case": case, "call": "VIEW get_list", "args": [], "verdict": "WRONG" if bad else "OK", "difference": "; ".join(bad)[:1500], "result": show, "at": stamp(self.b.wall()), "tx": None, "status": "VIEW"}
        self.log.append(row)
        self.save()
        self.b.tell(self, row)

    def money(self, case, row=None):
        """After the last transaction is final: the contract's balance must be what it owes (credited + held)."""
        if not self.again():
            self.b.money(self, case, row)

    def deal_after_lists(self, case, *a, **k):
        self.lists({}, {}, case)
        return self.deal(case, *a, **k)

    # ---- what most cases begin with
    def deal(self, case, numbers, stages, end, upto="ACTIVE", who=("C", "O", "F")):
        """offer, accept, accept_referee, check, lock. If the check is undecided the whole beginning is done again with a new deal, at most three times (added case)."""
        c, o, f = who
        for k in range(3):
            tag = case + ("" if not k else "+" * k)
            r = self.send(tag, c, "offer", self.a[o], self.a[f], *numbers, [list(s) for s in stages], end)
            if isinstance(r["result"], str) or r["verdict"] in ("UNDECIDED", "OUTSIDE"):
                continue
            n = r["result"]["deal"]
            self.send(tag, o, "accept", n, *numbers)
            self.send(tag, f, "accept_referee", n)
            if upto == "ACCEPTED":
                if self.m.deals[n - 1]["state"] == "ACCEPTED":
                    return n
                continue
            self.send(tag, "S", "check", n)
            if self.m.deals[n - 1]["clear_at"] is None:
                continue
            if upto == "CLEAR":
                return n
            self.send(tag, c, "lock", n, value=sum(s[1] for s in stages))
            if self.m.deals[n - 1]["state"] == "ACTIVE":
                return n
        raise Dead("no active deal")

    def done(self, case, n, k, who=("C", "O")):
        self.send(case, who[1], "claim", n, k)
        return self.send(case, who[0], "answer", n, k, True)

    def burst(self, case, *calls, note=""):
        """Several calls of different accounts around one moment. calls: (who, call, arguments, value, contract time at which it shall be made). Each is judged for the second in which Studio made it.
        The calls must not depend on each other, so their order does not matter (offers: the numbers of the deals follow the time)."""
        if self.replay:
            rows, self.replay = self.replay[:len(calls)], self.replay[len(calls):]
            for r in rows:
                r["now"] = secs(r["contract_time"])
        else:
            rows = self.b.together(self, [(self.a[w], w, fn, list(args), v) for w, fn, args, v, _t in calls], [t - self.shift for *_x, t in calls])
            for r in rows:
                r["now"] = int(r["sent"] + self.shift)
        for i in sorted(range(len(calls)), key=lambda i: (rows[i]["now"], i)):
            (w, fn, args, v, _t), row = calls[i], rows[i]
            now, before = row.pop("now"), self.m.copy()
            exp, why = None, ""
            try:
                exp = getattr(self.m, fn)(self.a[w], now, *args, **({"value": v} if fn == "lock" else {}))
            except Refuse as e:
                exp, why, self.m = "refused", str(e), before.copy()
            got, status = row["result"], row["status"]
            text = got if isinstance(got, str) else json.dumps(got, sort_keys=True, default=str)
            verdict, bad = "", ""
            if status == "UNDETERMINED":
                verdict = "UNDECIDED"
            elif status not in ("ACCEPTED", "FINALIZED") or "enVM crashed" in text or isinstance(got, str) and (": FETCH" in text or ": INDEX" in text) and not ("FETCH" in why or "INDEX" in why):
                verdict = "OUTSIDE"
            else:
                bad = self.compare(exp, why, got)
                verdict = "WRONG" if bad else "OK"
            if verdict in ("UNDECIDED", "OUTSIDE"):
                self.m = before
            row.pop("sent", None)
            row.update(case=case, by=w, call=fn, args=list(args), value=str(v), want=exp, want_why=why, note=(note + "; " if note else "") + "several calls around one moment", contract_time=stamp(now), repeat=0, verdict=verdict, difference=bad)
            self.log.append(row)
            self.b.tell(self, row)
        self.save()
        return rows

    def both(self, case, *calls):
        """Two calls of two accounts at the same time. The model tries both orders; one of them must fit."""
        now, m = self.now(), self.m.copy()
        if self.replay:
            rows, self.replay = self.replay[:2], self.replay[2:]
            now = secs(rows[0]["contract_time"])
            for r in rows:
                r["now"] = secs(r["contract_time"])
        else:
            rows = self.b.together(self, [(self.a[w], w, fn, list(args), v) for w, fn, args, v in calls])
            for r in rows:
                r["now"] = int(r["sent"] + self.shift)
        fits = None
        for order in ([0, 1], [1, 0]):
            t, ok = m.copy(), True
            for i in order:
                w, fn, args, v = calls[i]
                if rows[i]["status"] not in ("ACCEPTED", "FINALIZED"):
                    continue
                b = t.copy()
                try:
                    exp, why = getattr(t, fn)(self.a[w], rows[i]["now"], *args, **({"value": v} if fn == "lock" else {})), ""
                except Refuse as e:
                    exp, why, t = "refused", str(e), b
                got = rows[i]["result"]
                rows[i]["want"] = exp
                bad = self.compare(exp, why, got)
                rows[i]["difference"] = bad
                ok = ok and not bad
            if ok:
                fits = t
                break
        for i, row in enumerate(rows):
            w, fn, args, v = calls[i]
            row.pop("sent", None)
            row.update(case=case, by=w, call=fn, args=list(args), value=str(v), note="two at the same time", contract_time=stamp(row.pop("now", now)), repeat=0,
                       verdict="UNDECIDED" if row["status"] == "UNDETERMINED" else "OUTSIDE" if row["status"] not in ("ACCEPTED", "FINALIZED") else "OK" if fits else "WRONG")
            self.log.append(row)
            self.b.tell(self, row)
        self.m = fits or m
        self.save()
        return rows


# ---------------------------------------------------------------- the three backends


def _even(self, case):
    import lanes_v3
    lanes_v3.even(self, case)


Lane.even = _even


class Plan:
    """Only the model."""
    slack = lag = 0

    def __init__(self):
        self.t, self.n, self.rows = secs("2026-12-31T20:00:00"), 0, []

    def accounts(self, lane, roles):
        out = {}
        for r in roles:
            self.n += 1
            out[r] = "0x" + f"{self.n:040x}"
        self.names = getattr(self, "names", {})
        self.names.update({v: k for k, v in out.items()})
        return out

    def deploy(self, *a):
        return None, None

    def save(self, lane):
        pass

    def earlier(self, name):
        return None

    def note(self, s):
        pass

    def clock(self):
        return self.t

    wall = clock

    def sleep(self, s):
        self.t += max(0, int(s))

    def view(self, *a):
        return None

    def money(self, *a):
        pass

    def lane(self, name, build, roles, picks):
        import lanes_v3 as lanes
        return Lane(self, name, build, roles, lanes.listed(picks), picks)

    def step(self, at):
        self.t = max(self.t + 5, int(at or 0))

    def call(self, lane, who, fn, args, value, fees, at=None):
        self.step(at)
        return {"status": "ACCEPTED", "result": None, "tx": None, "votes": {}, "sent": self.t}

    def together(self, lane, calls, at=None):
        self.t += 5
        return []

    def tell(self, lane, row):
        self.rows.append((lane.name, lane.build, dict(row)))


def plan_send(self, case, who, fn, *args, value=0, quiet=False, note="", raw=False, fees=None, at=None):
    exp, why = "recorded", ""
    self.b.step(at - self.shift if at else None)
    if not raw:
        b = self.m.copy()
        try:
            exp = getattr(self.m, fn)(self.a[who], self.now(), *args, **({"value": value} if fn == "lock" else {}))
        except Refuse as e:
            exp, why, self.m = "refused", str(e), b
    row = {"case": case, "by": who, "call": fn, "args": list(args), "value": str(value), "want": exp, "want_why": why, "note": note, "verdict": "OK", "quiet": quiet, "contract_time": stamp(self.now()),
           "result": exp if isinstance(exp, dict) else "refused", "status": "ACCEPTED"}
    self.b.tell(self, row)
    return row


def plan_kept(self, case, *numbers, whole=False):
    self.b.tell(self, {"case": case, "by": "-", "call": "get_list, both", "args": [], "value": "0", "want": {"date, publication, time": "of the last reading that was not refused", **({"every number": "as in the naive search"} if whole else {}), **({"numbers looked at": len(numbers)} if numbers else {})},
                       "want_why": "", "note": "", "verdict": "OK", "quiet": False, "contract_time": stamp(self.now())})


def plan_burst(self, case, *calls, note=""):
    for w, fn, args, v, at in calls:
        b = self.m.copy()
        now = int(at)
        try:
            exp, why = getattr(self.m, fn)(self.a[w], now, *args, **({"value": v} if fn == "lock" else {})), ""
        except Refuse as e:
            exp, why, self.m = "refused", str(e), b
        self.b.tell(self, {"case": case, "by": w, "call": fn, "args": list(args), "value": str(v), "want": exp, "want_why": why, "note": (note + "; " if note else "") + f"aimed at {stamp(now)}; judged for the second in which Studio makes it", "verdict": "OK", "quiet": False, "contract_time": stamp(now)})
    self.b.t = max(self.b.t, max(int(c[4]) for c in calls) - self.shift)
    return []


def plan_both(self, case, *calls):
    m = self.m.copy()
    for w, fn, args, v in calls:
        b = self.m.copy()
        try:
            exp, why = getattr(self.m, fn)(self.a[w], self.now(), *args, **({"value": v} if fn == "lock" else {})), ""
        except Refuse as e:
            exp, why, self.m = "refused", str(e), b
        self.b.tell(self, {"case": case, "by": w, "call": fn, "args": list(args), "value": str(v), "want": exp, "want_why": why, "note": "at the same time as the other call of this case; either order", "verdict": "OK", "quiet": False, "contract_time": stamp(self.now())})
    return []


class Direct(Plan):
    """The unchanged code, offline, in genlayer-test's direct mode, one contract per lane."""
    def __init__(self, vm, deploy, tmp):
        super().__init__()
        self.vm, self.make, self.tmp, self.wrong, self.done = vm, deploy, tmp, [], []

    def deploy(self, name, build, who):
        import rehearsal
        self.vm.warp(stamp(self.t))
        src = rehearsal.build() if build == "rehearsal" else (ROOT / "contracts" / "ship_sanctions_check.py").read_text()
        p = Path(self.tmp) / f"{name}.py"
        p.write_text(src)
        self.vm.sender = bytes.fromhex(self.last_first[2:])
        return self.make(str(p)), None

    def accounts(self, lane, roles):
        out = super().accounts(lane, roles)
        self.last_first = out[roles[0]]
        return out

    def call(self, lane, who, fn, args, value, fees, at=None):
        self.step(at)
        self.vm.warp(stamp(self.t))
        self.vm.sender, self.vm.value = bytes.fromhex(lane.a[who][2:]), value
        before = self.vm._storage.snapshot()
        try:
            r = getattr(lane.addr, fn)(*args)
        except Exception as e:                                             # GenVM drops everything that a failed call has written; the direct mode does not do it by itself
            for k, (_slot, mem) in self.vm._storage._parts.items():
                mem[:] = before.get(k, b"")
            r = f"{type(e).__name__}: {e}"
        finally:
            self.vm.value = 0
        return {"status": "ACCEPTED", "result": json.loads(json.dumps(r)) if not isinstance(r, str) else r, "tx": None, "votes": {}, "sent": self.t}

    def together(self, lane, calls, at=None):
        out = [None] * len(calls)
        for i in sorted(range(len(calls)), key=lambda i: (at or [0] * len(calls))[i]):
            _a, w, fn, args, v = calls[i]
            if at:
                self.t = max(self.t, int(at[i])) - 5                      # exactly this second
            out[i] = self.call(lane, w, fn, args, v, None)
        return out

    def view(self, lane, fn, args):
        return getattr(lane.addr, fn)(*args)

    def tell(self, lane, row):
        self.done.append(row)
        if row["verdict"] not in ("OK", "RECORDED"):
            self.wrong.append((lane.name, row["case"], row["call"], str(row["args"])[:150], row["verdict"], row.get("difference"), str(row["result"])[:300]))


class Live:
    slack, lag = 60, 2

    def __init__(self, tag):
        import studio
        self.s, self.tag = studio, tag
        self.gate, self.last = threading.Lock(), 0.0
        self.fee, self.nonces, self.gas, self.count, self.fixed = {}, {}, None, {}, {}
        self.wrap()

    def wrap(self):
        """At most 30 reads a minute for all lanes together, and patience when Studio's gateway answers with an error page."""
        import faulthandler
        import signal

        import requests
        from genlayer_py.provider.provider import GenLayerProvider
        faulthandler.register(signal.SIGUSR1)
        post = requests.post
        requests.post = lambda *a, **k: post(*a, **dict({"timeout": 45}, **k))       # a connection that hangs must not hold a place for ever
        inner, me = GenLayerProvider.make_request, self

        def make(p, method, params):
            if method == "eth_estimateGas" and me.gas:                       # asked once; the price of gas is 0 on Studio
                return {"jsonrpc": "2.0", "id": 1, "result": me.gas}
            if method == "eth_getTransactionCount" and str(params[0]).lower() in me.nonces:
                return {"jsonrpc": "2.0", "id": 1, "result": hex(me.nonces[str(params[0]).lower()])}    # counted here: only this program sends from these accounts
            if method == "sim_getConsensusContract" and str(params) in me.fixed:     # never changes
                return me.fixed[str(params)]
            me.count[method] = me.count.get(method, 0) + 1
            if method not in ("eth_sendRawTransaction", "sim_fundAccount"):
                for i in range(8):
                    with me.gate:
                        w = me.last + 2.1 - time.time()
                        if w > 0:
                            time.sleep(w)
                        me.last = time.time()
                    try:
                        r = inner(p, method, params)
                        if method == "sim_getConsensusContract":
                            me.fixed[str(params)] = r
                        if method == "eth_estimateGas":
                            me.gas = hex(int(r["result"], 16) * 2)
                        return r
                    except Exception:
                        if i == 7:
                            raise
                        time.sleep(6 * (i + 1))
            return inner(p, method, params)
        GenLayerProvider.make_request = make

    def accounts(self, lane, roles):
        got = self.s.make_accounts(f"ssc-attack-{self.tag}-{lane}", [f"{lane}:{r}" for r in roles], fund=300)
        return {r: got[f"{lane}:{r}"].lower() for r in roles}

    def lane(self, name, build, roles, picks):
        import lanes_v3 as lanes
        return Lane(self, name, build, roles, lanes.listed(picks), picks)

    def money(self, lane, case, row):
        """Waits until the last transaction is final, then compares balances."""
        if row and row.get("tx"):
            try:
                self.s.wait_final(row["tx"], 1500)
            except Exception as e:
                print("not final:", str(e)[:80], flush=True)
        t = self.view(lane, "totals", [])
        have = self.s.balance(lane.addr)
        want = int(t["credited"]) + int(t["held"])
        bal = {r: str(self.s.balance(a)) for r, a in lane.a.items()}
        r = {"case": case, "call": "BALANCE", "args": [], "status": "VIEW", "tx": None, "verdict": "OK" if have == want else "WRONG", "difference": "" if have == want else f"the contract holds {have} and owes {want}", "result": {"contract": str(have), "owes": str(want), "totals": t, "accounts": bal}, "at": stamp(time.time())}
        lane.log.append(r)
        self.save(lane)
        self.tell(lane, r)

    def fees(self, lane, who, fn):
        c, a = self.s.ACCTS[f"{lane.name}:{who}"]
        if fn == "withdraw":
            return self.s._backoff(lambda: self.s._fees(c, a, None, fn), "fee estimate", False)
        if "x" not in self.fee:
            self.fee["x"] = self.s._backoff(lambda: self.s._fees(c, a), "fee estimate", False)
        return self.fee["x"]

    def deploy(self, name, build, who):
        import rehearsal
        c, a = self.s.ACCTS[f"{name}:{who}"]
        code = build if len(build) > 99 else rehearsal.build() if build == "rehearsal" else (ROOT / "contracts" / "ship_sanctions_check.py").read_text()

        class X:
            pass
        X.name = name
        for i in range(3):
            tx = self.s._backoff(lambda: c.deploy_contract(code=code, args=[], fees=self.fees(X, who, ""), consensus_max_rotations=0), "deploy")
            r = self.s.wait(c, tx)
            if r.get("status") in ("ACCEPTED", "FINALIZED") or r.get("status_name") in ("ACCEPTED", "FINALIZED"):
                break
        addr = (r.get("data") or {}).get("contract_address") or r.get("to_address") or r.get("recipient")
        self.s.log(f"{name}: deployed {addr} {self.s.result(r)['status']} {self.s.result(r)['execution']}")
        return addr, tx

    def clock(self):
        return time.time()

    wall = clock

    def sleep(self, s):
        if s > 0:
            time.sleep(s)

    def note(self, s):
        pass

    def earlier(self, name):
        f = ROOT / "runs" / f"attack-{self.tag}-{name}.json"
        if not os.environ.get("RESUME") or not f.exists():
            return None
        d = json.loads(f.read_text())
        for r in d["accounts"]:
            self.s.load_account(f"ssc-attack-{self.tag}-{name}", f"{name}:{r}")
        return d

    def sent_before(self, lane, who, a, fn, args):
        """After an interruption: a transaction of this account that is on Studio but not in the record is taken as the answer of the next call, it is not sent again."""
        if not os.environ.get("RESUME") or who in lane.asked:
            return None
        lane.asked.add(who)
        c, _a = self.s.ACCTS[f"{lane.name}:{who}"]
        r = c.provider.make_request(method="sim_getTransactionsForAddress", params=[a.address])["result"]
        known = {x.get("tx") for x in lane.log}
        r = sorted((t for t in r if str(t.get("from_address")).lower() == a.address.lower() and str(t.get("to_address")).lower() == lane.addr.lower() and t["hash"] not in known and t.get("type") == 2), key=lambda t: t["created_at"])
        if not r:
            return None
        from audit import call_of, norm
        was = call_of(r[0])
        if (was["method"], json.dumps(was["args"], sort_keys=True)) != (fn, json.dumps(norm(args), sort_keys=True)):
            raise Dead(f"{r[0]['hash']} on Studio is {was['method']}, not {fn}")      # never take another call's transaction for this one
        return r[0]["hash"], secs(r[0]["created_at"])

    def save(self, lane):
        with OUT_LOCK:
            (ROOT / "runs" / f"attack-{self.tag}-{lane.name}.json").write_text(json.dumps({"lane": lane.name, "build": lane.build if len(lane.build) < 99 else "probe", "address": lane.addr, "deploy_tx": lane.deploy_tx, "accounts": lane.a, "steps": lane.log}, indent=1, default=str))

    def poll(self, c, tx, fn, slot, seconds=900):
        t0 = time.time()
        time.sleep(25 if fn in READS else 9)
        while time.time() - t0 < seconds:
            try:
                t = self.s._tx(c, tx)
                if (t.get("status_name") or t.get("status")) in self.s.DONE:
                    return t
            except Exception:
                pass
            if slot[0] and time.time() - t0 > 240:                         # Studio hangs with this one: no list is read any more, the place is given back
                READ_SLOTS.give(slot[0])
                slot[0] = None
            time.sleep(9 if time.time() - t0 < 240 else 18)
        raise RuntimeError("no receipt for " + tx)

    def lost(self, c, a, nonce):
        """The gateway gave an error page instead of a hash: did Studio take the transaction all the same? Then it must not be sent again."""
        time.sleep(20)
        if c.get_current_nonce(address=a.address) <= nonce:
            return None
        r = c.provider.make_request(method="sim_getTransactionsForAddress", params=[a.address])["result"]
        r = [t for t in r if str(t.get("from_address")).lower() == a.address.lower()]
        return max(r, key=lambda t: t.get("nonce") or 0).get("hash")

    def reads(self, lane, who, fn, args):
        """The name of the list that this call loads, or None."""
        if fn != "read_list" or len(args) != 1 or args[0] not in ("US", "UK") or lane.m.lists[args[0]].get("missing"):
            return None
        return args[0]

    def call(self, lane, who, fn, args, value, fees, at=None, held=None):
        if at:
            self.sleep(at - time.time() - 45)
        reads = self.reads(lane, who, fn, args) if held is None else held or None
        if reads and held is None:
            READ_SLOTS.take(reads, RANK.get(lane.name, 99))
        slot = [reads]
        ALL_SEM.acquire()
        if at:
            self.sleep(at - time.time() - 2)
        t0, tx = time.time(), None
        try:
            c, a = self.s.ACCTS[f"{lane.name}:{who}"]
            f = self.fees(lane, who, "" if fees == "plain" else fn)
            nonce, sent = c.get_current_nonce(address=a.address), time.time()
            tx, was = self.sent_before(lane, who, a, fn, args) or (None, 0)
            sent = was or sent
            try:
                tx = tx or self.s._backoff(lambda: c.write_contract(address=lane.addr, function_name=fn, args=args, value=value, fees=f, consensus_max_rotations=0), fn)
                self.nonces[a.address.lower()] = nonce + (0 if was else 1)
            except Exception:
                self.nonces.pop(a.address.lower(), None)
                tx = self.lost(c, a, nonce)
                if not tx:
                    raise
            r = self.poll(c, tx, fn, slot)
            sent = secs(str(r["created_at"])) if r.get("created_at") else sent
            res = self.s.result(r)
            cd = r.get("consensus_data") or {}
            res["others"] = [{"vote": v.get("vote"), "execution": v.get("execution_result"), "stderr": str((v.get("genvm_result") or {}).get("stderr"))[:160]} for v in cd.get("validators") or []]
            if not isinstance(res["result"], (dict, str)):
                res["result"] = str(res["result"])
            if res["execution"] != "SUCCESS" and not isinstance(res["result"], str):
                res["result"] = json.dumps(res["result"], default=str)
        except Dead:
            raise
        except Exception as e:
            res, sent = {"status": "SEND_ERROR", "execution": None, "result": str(e)[:300], "votes": {}}, t0
        finally:
            ALL_SEM.release()
            if slot[0]:
                READ_SLOTS.give(slot[0])
        return dict(res, tx=tx, at=stamp(sent), sent=sent, seconds=round(time.time() - t0))

    def together(self, lane, calls, at=None):
        out = [None] * len(calls)

        k = [self.reads(lane, w, fn, args) for _a, w, fn, args, _v in calls]
        for name in k:                                                                              # all places are taken before the first call goes out
            if name:
                READ_SLOTS.take(name, RANK.get(lane.name, 99))

        def one(i):
            _a, w, fn, args, v = calls[i]
            out[i] = self.call(lane, w, fn, args, v, None, at[i] if at else None, held=k[i] or "")
        th = [threading.Thread(target=one, args=(i,)) for i in range(len(calls))]
        [t.start() for t in th]
        [t.join() for t in th]
        return out

    def view(self, lane, fn, args):
        c, _a = self.s.ACCTS[f"{lane.name}:{next(iter(lane.a))}"]
        for i in range(6):
            try:
                return c.read_contract(address=lane.addr, function_name=fn, args=args)
            except Exception as e:
                if i == 5:
                    raise Dead(f"view {fn}: {str(e)[:100]}")
                time.sleep(10)

    def tell(self, lane, row):
        votes = "".join({"agree": "a", "disagree": "D", "idle": "i", "timeout": "t"}.get(v, "?") for v in sorted((row.get("votes") or {}).values()))
        SUMMARY.append((lane.name, row["case"], row["verdict"]))
        print(f"{stamp(time.time())[11:19]} {row['verdict']:9} {lane.name} {row['case']} {row.get('by', '')} {row['call']} {str(row['args'])[:90]} -> {str(row['result'])[:200] if row['call'][:4] != 'VIEW' else ''} {row.get('difference') or ''} {votes} {row.get('seconds', '')} s {row.get('tx') or ''}", flush=True)


def run_lane(backend, name, picks):
    import lanes_v3 as lanes
    try:
        lanes.LANES[name](backend, picks)
        print(f"lane {name} finished", flush=True)
    except Dead as e:
        print(f"lane {name} STOPPED: {e}", flush=True)
    except Exception:
        import traceback
        print(f"lane {name} BROKE\n{traceback.format_exc()}", flush=True)


if __name__ == "__main__":
    import lanes_v3 as lanes
    how, names = sys.argv[1], sys.argv[2:]
    pf = ROOT / "runs" / "attack-v3-picks.json"
    picks = json.loads(pf.read_text()) if pf.exists() and how == "live" else dict(lanes.EXAMPLE)
    if how == "plan":
        Lane.send, Lane.both, Lane.kept, Lane.burst = plan_send, plan_both, plan_kept, plan_burst
        p = Plan()
        for n in names or lanes.LANES:
            p.t = secs("2026-12-31T20:00:00")
            lanes.LANES[n](p, dict(lanes.EXAMPLE))
        print(lanes.table(p))
    elif how == "live":
        be = Live(os.environ.get("TAG", "v3"))
        def tick():
            while True:
                time.sleep(100)
                print("requests so far", be.count, flush=True)
        threading.Thread(target=tick, daemon=True).start()

        def begin(n):
            run_lane(be, n, picks)
        th = [threading.Thread(target=begin, args=(n,)) for n in names]
        for t in th:
            t.start()
            time.sleep(3)
        [t.join() for t in th]
        print("ALL LANES ENDED", {v: sum(1 for *_x, w in SUMMARY if w == v) for v in ("OK", "WRONG", "UNDECIDED", "OUTSIDE", "RECORDED")}, flush=True)
