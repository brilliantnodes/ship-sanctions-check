"""BARE_FIRM: right company numbers that stand in BusinessRegistrationNumber of UK entries without the letters IMO (from /root/net/scan4.json); the first that is on no list.
Takes the numbers for the cases from P1 by the rule of the plan (the largest that fits), and checks that no invented number stands on a real list. The books are those of my own reader."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "attack")]
import lanes_v3 as L  # noqa: E402

d = {c["args"][0]: c["result"] for c in json.loads((ROOT / "runs" / "attack-v3-probe.json").read_text())["calls"] if c["call"] == "look_at" and isinstance(c["result"], dict)}
books = {a: {k: sorted(d[a][k]) for k in ("ship", "company")} for a in ("US", "UK")}
z = lambda n: n.zfill(7)
us, uk, uf, kf = (sorted((z(n) for n in books[a][k]), reverse=True) for a, k in (("US", "ship"), ("UK", "ship"), ("US", "company"), ("UK", "company")))
one = lambda ns: next(iter(ns), "")
ships, firms = set(us) | set(uk), set(uf) | set(kf)
dpr = sorted(z(n) for n, e in d["UK"]["ship"].items() if "DPR0181" in e)
p = {"US_ONLY": one(n for n in us if n not in uk), "UK_ONLY": one(n for n in uk if n not in us), "BOTH": one(n for n in us if n in uk), "FIRM": one(n for n in uf if n not in kf), "ZERO_FIRM": one(n for n in uf if n not in kf and n[:2] == "00"),
     "SHIP_AS_FIRM": one(n for n in sorted(ships, reverse=True) if L.okf(n) and n not in firms), "FIRM_AS_SHIP": one(n for n in sorted(firms, reverse=True) if L.oks(n) and n not in ships), "UK_FIRMS": sorted(kf), "STORY_SHIP": "9333591", "DPR_ALL": dpr, "DPR_SHIPS": dpr[-8:],
     "EIGHT": "6348960", "BARE_FIRM": one(n for n in ("5344160", "4218020", "1020125", "1521418") if n not in firms), "WITHOUT": {a: d[a]["without"] for a in ("US", "UK")}, "BOOKS": books}
print(json.dumps({k: v for k, v in p.items() if k != "BOOKS"}, indent=1))
print("ships in DPR0181:", len(dpr), "of them listed themselves:", sum(1 for n in dpr if n in us or any(e != "DPR0181" for e in d["UK"]["ship"][n.lstrip("0")])))
used = [("ship", n) for n in (L.A, L.B, L.C, L.D, L.E, L.F, L.X, L.next_ship(p["BOTH"]), L.next_ship(p["US_ONLY"]))] + [("company", n) for n in (L.O, L.M, L.O2, L.M2, L.M3, L.M4, L.M5, L.M6, L.ZF, L.next_firm(p["FIRM"]), p["EIGHT"], p["BARE_FIRM"])]
for rows, name, base in ((L.US_FORMS, "US", 210100), (L.UK_FORMS, "UK", 230500)):
    used += [(k, n) for _l, k, n, _e in L.forms(rows, name, base)[2]]
bad = [x for x in used if x[1].lstrip("0") in set(books["US"][x[0]]) | set(books["UK"][x[0]])]
print("invented numbers that stand on a list:", bad)
(ROOT / "runs" / "attack-v3-picks.json").write_text(json.dumps(p))
assert not bad and L.okf(p["EIGHT"]) and L.okf(p["BARE_FIRM"])
