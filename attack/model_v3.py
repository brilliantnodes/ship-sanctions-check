"""Attack 3: my program for sections 3 to 9 of spec/rules.md as they are now. Sections 5 to 9 come from model.py (attack 1), the stored lists from model_v2.py (attack 2). New here:
lock looks at the lists as the contract has them, the page is read before the file (INDEX comes before FETCH), and an open proposal ends with the last payment."""
import copy

import model
import model_v2
from model import DAY, KIND, Refuse, day, end_of, real_day, secs, stamp  # noqa: F401
from model_v2 import REAL_DATE, REAL_PAGE  # noqa: F401


_number_ok = model.number_ok


def number_ok(kind, n):                                    # noqa: F811
    """Section 1 now also says: no ship number begins with 0."""
    return _number_ok(kind, n) and not (kind == "ship" and n[0] == "0")


model.number_ok = number_ok


class Model(model_v2.Model):
    def read_list(self, who, now, name):
        if type(name) is not str or name not in ("US", "UK"):
            raise Refuse("US or UK")
        w = self.lists[name]
        d, last = w.get("date") or REAL_DATE[name], self.page(name, now)
        why = ("INDEX" if not last else "FETCH" if w.get("missing") else "LAYOUT" if w.get("half") or w.get("broken") else "OLD" if d < last[:10] or d < self.newest.get(name, "")
               else "FUTURE" if secs(d + "T00:00:00") > secs(day(now) + "T00:00:00") + DAY else "")
        if why:
            raise Refuse(f"NOT_READ {name}:{why}")
        self.newest[name] = d
        self.kept[name] = {"date": d, "published": last, "at": now, "hits": copy.deepcopy(w.get("hits", []))}
        return {"list": name, "date": d, "published": last, "read_at": stamp(now)}

    def on_a_stored_list(self, d):
        """Whether the list still counts or not (section 5, lock)."""
        for name, k in self.kept.items():
            for _role, kind, n in self.wanted(d):
                if any(g == kind and x.lstrip("0") == n.lstrip("0") for g, x, _e in k["hits"]) or any(x.lstrip("0") == n.lstrip("0") for x in self.listed.get((name, kind), ())):
                    return True
        return False

    def lock(self, who, now, n, value=0):
        d = self.deals[n - 1] if type(n) is int and 1 <= n <= len(self.deals) else None
        if d and d["state"] == "ACCEPTED" and self.on_a_stored_list(d):
            self.paid_in += value
            self.give(who, value)
            return {"ok": False, "credited_back": str(value)}
        return super().lock(who, now, n, value=value)

    def pay(self, who, now, n, k):
        return model.Model.pay(self, who, now, n, k)
