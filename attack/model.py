"""The attacker's own small program for spec/rules.md sections 3 to 9: what a call must do, given what the lists show. It says for every call of the attack the answer
that the rules demand. It knows nothing of the contract's code; the contents of the lists are given to it by hand, case by case."""
import copy
from datetime import date, datetime, timedelta

DAY = 86400
KIND = {"SHIP": "ship", "OWNER": "company", "MANAGER": "company"}


class Refuse(Exception):
    pass


def secs(stamp):
    return int((datetime.strptime(stamp[:19], "%Y-%m-%dT%H:%M:%S") - datetime(1970, 1, 1)).total_seconds())


def stamp(s):
    return (datetime(1970, 1, 1) + timedelta(seconds=int(s))).strftime("%Y-%m-%dT%H:%M:%SZ")


def day(s):
    return stamp(s)[:10]


def number_ok(kind, n):
    if type(n) is not str or len(n) != 7 or any(c not in "0123456789" for c in n) or n == "0000000":
        return False
    d = [int(c) for c in n]
    if kind == "ship":
        return sum(a * b for a, b in zip(d, (7, 6, 5, 4, 3, 2))) % 10 == d[6]
    return (11 - sum(a * b for a, b in zip(d, (8, 6, 4, 2, 9, 7))) % 11) % 10 == d[6]


def end_of(day_text):
    """first second after the end date"""
    return secs(day_text + "T00:00:00") + DAY


def real_day(t):
    try:
        return type(t) is str and len(t) == 10 and date.fromisoformat(t).isoformat() == t
    except ValueError:
        return False


class Model:
    def __init__(self, listed=None, us_day="2026-12-18", uk_day="2026-12-30"):
        self.deals, self.newest, self.credit, self.paid_in, self.out, self.checks = [], {}, {}, 0, 0, 0
        self.listed = listed or {}               # really listed: {("US", "ship"): {numbers}, ...}
        self.real = {"US": us_day, "UK": uk_day}
        self.lists = {"US": {}, "UK": {}}        # date, published, missing, half, hits=[(kind, number, entry)]

    def copy(self):
        return copy.deepcopy(self)

    # ---- one reading
    def read(self, wanted, now):
        why, dates, hits = {}, {}, []
        for name in ("US", "UK"):
            w = self.lists[name]
            d = w.get("date") or self.real[name]
            last = w.get("published")
            if not last and name == "UK":
                last = self.real["UK"]
            if not last:                         # the real index: the newest record of December 2026, two empty months at the most
                y, m = int(day(now)[:4]), int(day(now)[5:7])
                ago = (y - 2026) * 12 + m - 12
                last = self.real["US"] if 0 <= ago <= 2 else ""
            if w.get("missing"):
                why[name] = "FETCH"
            elif w.get("half"):
                why[name] = "LAYOUT"
            elif not last:
                why[name] = "INDEX"
            elif d < last or d < self.newest.get(name, ""):
                why[name] = "OLD"
            elif secs(d + "T00:00:00") > secs(day(now) + "T00:00:00") + DAY:
                why[name] = "FUTURE"
            else:
                dates[name] = d
                for role, kind, n in wanted:
                    hits += [(role, n, name, e) for k, x, e in w.get("hits", []) if k == kind and x.lstrip("0") == n.lstrip("0")]
                    hits += [(role, n, name, "*") for x in self.listed.get((name, kind), ()) if x.lstrip("0") == n.lstrip("0")]
        result = "HIT" if hits else "NOT_READ" if why else "CLEAR"
        if result == "NOT_READ":
            raise Refuse("NOT_READ " + " ".join(f"{k}:{v}" for k, v in sorted(why.items())))
        return {"result": result, "hits": sorted(hits), "dates": dates, "why": why}

    def stored(self, r):
        self.checks += 1
        self.newest.update(r["dates"])

    # ---- small things
    def d(self, n, *states):
        if type(n) is not int or not 1 <= n <= len(self.deals):
            raise Refuse("deal")
        d = self.deals[n - 1]
        if states and d["state"] not in states:
            raise Refuse(d["state"])
        return d

    def by(self, d, who, *roles):
        if who not in [d[r] for r in roles]:
            raise Refuse("only")

    def st(self, d, k):
        if type(k) is not int or not 1 <= k <= len(d["stages"]):
            raise Refuse("stage")
        return d["stages"][k - 1]

    def give(self, who, amount):
        self.credit[who] = self.credit.get(who, 0) + amount

    def held(self):
        return sum(s["amount"] for d in self.deals if d["state"] in ("ACTIVE", "FROZEN") for s in d["stages"] if s["state"] not in ("PAID", "RETURNED"))

    def wanted(self, d):
        return [(r, KIND[r], d["numbers"][r]) for r in ("SHIP", "OWNER", "MANAGER")]

    def shut(self, d):
        if all(s["state"] in ("PAID", "RETURNED") for s in d["stages"]):
            d["state"], d["proposal"] = "CLOSED", None

    def back(self, d, stages):
        for s in stages:
            s["state"] = "RETURNED"
            self.give(d["charterer"], s["amount"])
        self.shut(d)
        return {"state": d["state"], "returned": str(sum(s["amount"] for s in stages))}

    def freeze(self, d, r, hits, now):
        if d["state"] != "FROZEN":
            d["state"], d["frozen"], d["seen"] = "FROZEN", now, {}
        for role, n, name, _e in hits:
            d["seen"][f"{KIND[role]}|{n}|{name}"] = r["dates"][name]
        d["clear"] = None

    def said(self, d, r, **more):
        return dict({"state": d["state"], "result": r["result"], "hits": r["hits"], "dates": r["dates"]}, **more)

    # ---- the calls
    def test_clock(self, who, now, s):
        return {}

    def test_lists(self, who, now, us, uk):
        return {}

    def offer(self, who, now, owner, referee, ship, own, man, stages, end):
        a = [who, owner, referee]
        if any(type(x) is not str or len(x.strip()) != 42 for x in a) or len({x.strip().lower() for x in a}) < 3 or "0x" + "0" * 40 in a:
            raise Refuse("account")
        if not number_ok("ship", ship) or not number_ok("company", own) or not number_ok("company", man):
            raise Refuse("number")
        if type(stages) is not list or not 2 <= len(stages) <= 6:
            raise Refuse("stages")
        for s in stages:
            if type(s) is not list or len(s) != 2 or type(s[1]) is not int or not 1 <= s[1] <= 10 ** 27 or type(s[0]) is not str or not 1 <= len(s[0]) <= 60 or s[0] != s[0].strip(" ") or any(not " " <= c <= "~" for c in s[0]):
                raise Refuse("stage")
        if not real_day(end) or not day(now) < end <= day(now + 730 * DAY):
            raise Refuse("end date")
        d = {"charterer": who, "owner": owner.strip().lower(), "referee": referee.strip().lower(), "numbers": {"SHIP": ship, "OWNER": own, "MANAGER": man}, "stages": [{"amount": s[1], "state": "WAITING", "at": 0} for s in stages], "end": end, "state": "OFFERED",
             "yes": set(), "clear_at": None, "proposal": None, "seen": {}, "clear": None, "frozen": 0}
        self.deals.append(d)
        return {"deal": len(self.deals), "state": "OFFERED", "total": str(sum(s[1] for s in stages))}

    def _yes(self, d, side):
        if side in d["yes"]:
            raise Refuse("already")
        d["yes"].add(side)
        if len(d["yes"]) == 2:
            d["state"] = "ACCEPTED"
        return {"state": d["state"]}

    def accept(self, who, now, n, ship, own, man):
        d = self.d(n)
        self.by(d, who, "owner")
        self.d(n, "OFFERED")
        if "owner" in d["yes"]:
            raise Refuse("already")
        if {"SHIP": ship, "OWNER": own, "MANAGER": man} != d["numbers"]:
            raise Refuse("numbers")
        return self._yes(d, "owner")

    def accept_referee(self, who, now, n):
        d = self.d(n)
        self.by(d, who, "referee")
        self.d(n, "OFFERED")
        return self._yes(d, "referee")

    def decline(self, who, now, n):
        d = self.d(n)
        self.by(d, who, "charterer", "owner", "referee")
        self.d(n, "OFFERED", "ACCEPTED")
        d["state"] = "CANCELLED"
        return {"state": "CANCELLED"}

    def lock(self, who, now, n, value=0):
        self.paid_in += value
        try:
            d = self.d(n, "ACCEPTED")
            if who != d["charterer"] or value != sum(s["amount"] for s in d["stages"]) or now >= end_of(d["end"]) or d["clear_at"] is None or now - d["clear_at"] > DAY:
                raise Refuse("no")
        except Refuse:
            self.give(who, value)
            return {"ok": False, "credited_back": str(value)}
        d["state"] = "ACTIVE"
        return {"ok": True, "state": "ACTIVE", "held": str(value)}

    def check(self, who, now, n):
        d = self.d(n, "ACCEPTED", "ACTIVE", "FROZEN")
        r = self.read(self.wanted(d), now)
        self.stored(r)
        if d["state"] == "ACCEPTED":
            if r["result"] == "HIT":
                d["state"] = "REFUSED"
            else:
                d["clear_at"] = now
        elif r["result"] == "HIT":
            self.freeze(d, r, r["hits"], now)
        elif d["state"] == "FROZEN":
            has = [f"{KIND[k]}|{v}" for k, v in d["numbers"].items()]
            counts = all(r["dates"][k.split("|")[2]] > v for k, v in d["seen"].items() if k.rsplit("|", 1)[0] in has)
            if counts and d["clear"] is None:
                d["clear"] = now
            elif counts and now - d["clear"] >= DAY:
                d["state"], d["seen"], d["clear"] = "ACTIVE", {}, None
            return self.said(d, r, counts_towards_reopening=counts)
        return self.said(d, r)

    def pay(self, who, now, n, k):
        d = self.d(n, "ACTIVE")
        s = self.st(d, k)
        if s["state"] != "DONE":
            raise Refuse(s["state"])
        r = self.read(self.wanted(d), now)
        self.stored(r)
        if r["result"] == "HIT":
            self.freeze(d, r, r["hits"], now)
        else:
            s["state"] = "PAID"
            self.give(d["owner"], s["amount"])
            self.shut(d)
        return self.said(d, r, stage_state=s["state"])

    def claim(self, who, now, n, k):
        d = self.d(n)
        self.by(d, who, "owner")
        self.d(n, "ACTIVE", "FROZEN")
        s = self.st(d, k)
        if [i for i, x in enumerate(d["stages"], 1) if x["state"] == "WAITING"][:1] != [k]:
            raise Refuse("first")
        if now >= end_of(d["end"]):
            raise Refuse("passed")
        s["state"], s["at"] = "CLAIMED", now
        return {"stage_state": "CLAIMED"}

    def answer(self, who, now, n, k, done):
        d = self.d(n)
        self.by(d, who, "charterer")
        self.d(n, "ACTIVE", "FROZEN")
        s = self.st(d, k)
        if type(done) is not bool:
            raise Refuse("true or false")
        if s["state"] not in (("CLAIMED", "DISPUTED") if done else ("CLAIMED",)):
            raise Refuse(s["state"])
        s["state"] = "DONE" if done else "DISPUTED"
        return {"stage_state": s["state"]}

    def decide(self, who, now, n, k, done):
        d = self.d(n)
        self.by(d, who, "referee")
        self.d(n, "ACTIVE", "FROZEN")
        s = self.st(d, k)
        if type(done) is not bool:
            raise Refuse("true or false")
        if not (s["state"] == "DISPUTED" or s["state"] == "CLAIMED" and now - s["at"] >= 604800):
            raise Refuse(s["state"])
        s["state"] = "DONE" if done else "WAITING"
        return {"stage_state": s["state"]}

    def fits(self, d, now, what, value):
        if type(what) is not str or what not in ("SHIP", "OWNER", "MANAGER", "END_DATE"):
            raise Refuse("what")
        if what == "END_DATE":
            if now >= end_of(d["end"]) or not real_day(value) or not d["end"] < value <= day(now + 730 * DAY):
                raise Refuse("end date")
        elif what == "OWNER" and d["state"] == "FROZEN":
            raise Refuse("freeze")
        elif not number_ok(KIND[what], value) or value == d["numbers"][what]:
            raise Refuse("number")

    def propose(self, who, now, n, what, value):
        d = self.d(n)
        self.by(d, who, "charterer", "owner")
        self.d(n, "ACTIVE", "FROZEN")
        self.fits(d, now, what, value)
        d["proposal"] = (what, value, "owner" if who == d["owner"] else "charterer")
        return {"proposal.what": what, "proposal.value": value}

    def agree(self, who, now, n, what, value):
        d = self.d(n)
        self.by(d, who, "charterer", "owner")
        self.d(n, "ACTIVE", "FROZEN")
        p = d["proposal"]
        if not p or p[2] == ("owner" if who == d["owner"] else "charterer") or type(what) is not str or type(value) is not str or (what, value) != p[:2]:
            raise Refuse("other side")
        self.fits(d, now, what, value)
        if what == "END_DATE":
            d["end"], d["proposal"] = value, None
            return {"changed": True, "state": d["state"]}
        r = self.read(self.wanted(d) + [("NEW", KIND[what], value)], now)
        new, own = [h for h in r["hits"] if h[0] == "NEW"], [h for h in r["hits"] if h[0] != "NEW"]
        frozen = d["state"] == "FROZEN"
        if not new and r["why"] and not (own and not frozen):
            raise Refuse("NOT_READ")
        self.stored(r)
        changed = not new and (frozen or not own)
        if changed:
            d["numbers"][what] = value
            d["clear"] = None if frozen else d["clear"]
        if own:
            self.freeze(d, r, own, now)
        d["proposal"] = None
        return self.said(d, r, changed=changed)

    def give_back(self, who, now, n):
        d = self.d(n)
        self.by(d, who, "owner")
        self.d(n, "ACTIVE", "FROZEN")
        return self.back(d, [s for s in d["stages"] if s["state"] not in ("PAID", "RETURNED")])

    def close(self, who, now, n):
        d = self.d(n, "ACTIVE", "FROZEN")
        late, left = now - end_of(d["end"]), [s for s in d["stages"] if s["state"] not in ("PAID", "RETURNED")]
        if late < 0:
            raise Refuse("after that day")
        if late < 365 * DAY:
            if d["state"] == "FROZEN":
                if now - d["frozen"] < 30 * DAY:
                    raise Refuse("30 days")
            else:
                if late < 30 * DAY and any(s["state"] in ("CLAIMED", "DISPUTED") for s in left):
                    raise Refuse("decided first")
                left = [s for s in left if s["state"] != "DONE"]
                if not left:
                    raise Refuse("nothing")
        return self.back(d, left)

    def withdraw(self, who, now):
        a = self.credit.get(who, 0)
        if not a:
            raise Refuse("nothing")
        self.credit[who] = 0
        self.out += a
        return {"amount": str(a)}

    # ---- the whole state of a deal, in the form in which the contract shows it
    def shows(self, n):
        d = self.deals[n - 1]
        return {"state": d["state"], "stages": [s["state"] for s in d["stages"]], "numbers": d["numbers"], "end_date": d["end"], "proposal": d["proposal"][:2] if d["proposal"] else None,
                "seen": d["seen"] if d["state"] == "FROZEN" else {}, "first_clear": bool(d["clear"]) if d["state"] == "FROZEN" else False}

    def totals(self):
        c = sum(self.credit.values())
        return {"paid_in": str(self.paid_in), "withdrawn": str(self.out), "credited": str(c), "held": str(self.held())}
