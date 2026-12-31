"""The attacker's program for the rules of version 2: sections 5 to 9 are the ones of model.py (attack 1), sections 3 and 4 are new here (stored lists).
It knows nothing of the contract's code. What a list contains is given to it by hand (hits) and, for the real lists, by the naive probe."""
import copy

import model
from model import DAY, KIND, Refuse, day, real_day, secs, stamp  # noqa: F401

REAL_PAGE = {"US": "2026-12-18T11:32:24.668933", "UK": "2026-12-30T10:29:03+00:00"}
REAL_DATE = {"US": "2026-12-18", "UK": "2026-12-30"}


class Model(model.Model):
    def __init__(self, listed=None):
        super().__init__(listed)
        self.kept = {}                                    # the stored lists: date, published, at, hits

    def page(self, name, now):
        """The text of the last publication, now, or ''."""
        p = self.lists[name].get("published")
        if p:
            t = p + ("T10:00:00" if name == "US" else "T10:00:00+00:00")
            return t if real_day(t[:10]) and len(t) <= 40 else ""
        if name == "UK":
            return REAL_PAGE["UK"]
        y, m = int(day(now)[:4]), int(day(now)[5:7])
        ly, lm = int(REAL_PAGE["US"][:4]), int(REAL_PAGE["US"][5:7])
        return REAL_PAGE["US"] if 0 <= (y - ly) * 12 + m - lm <= 2 else ""

    def read_list(self, who, now, name):
        if type(name) is not str or name not in ("US", "UK"):
            raise Refuse("US or UK")
        w = self.lists[name]
        d, last = w.get("date") or REAL_DATE[name], self.page(name, now)
        why = ("FETCH" if w.get("missing") else "LAYOUT" if w.get("half") or w.get("broken") else "INDEX" if not last else "OLD" if d < last[:10] or d < self.newest.get(name, "")
               else "FUTURE" if secs(d + "T00:00:00") > secs(day(now) + "T00:00:00") + DAY else "")
        if why:
            raise Refuse(f"NOT_READ {name}:{why}")
        self.newest[name] = d
        self.kept[name] = {"date": d, "published": last, "at": now, "hits": copy.deepcopy(w.get("hits", []))}
        return {"list": name, "date": d, "published": last, "read_at": stamp(now)}

    def read(self, wanted, now):
        why, dates, hits = {}, {}, []
        for name in ("US", "UK"):
            k, last = self.kept.get(name), self.page(name, now)
            bad = "MISSING" if not k else "AGED" if now - k["at"] >= DAY else "INDEX" if not last else "CHANGED" if last != k["published"] else ""
            if bad:
                why[name] = bad
                continue
            dates[name] = k["date"]
            for role, kind, n in wanted:
                hits += [(role, n, name, e) for g, x, e in k["hits"] if g == kind and x.lstrip("0") == n.lstrip("0")]
                hits += [(role, n, name, "*") for x in self.listed.get((name, kind), ()) if x.lstrip("0") == n.lstrip("0")]
        result = "HIT" if hits else "NOT_READ" if why else "CLEAR"
        if result == "NOT_READ":
            raise Refuse("NOT_READ " + " ".join(f"{k}:{v}" for k, v in sorted(why.items())))
        return {"result": result, "hits": sorted(hits), "dates": dates, "why": why}

    def stored(self, r):
        self.checks += 1

    def pay(self, who, now, n, k):
        """The rules do not say what becomes of an open proposal when the last payment closes the deal; the contract keeps it (found by the random run O2). It can not be agreed any more."""
        p = self.d(n)["proposal"]
        r = super().pay(who, now, n, k)
        self.d(n)["proposal"] = p
        return r
