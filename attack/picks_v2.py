"""Takes the numbers for the cases from the probe, by the rule of the plan (the smallest that fits), and checks that no invented number stands on a real list."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "attack")]
import lanes_v2 as L  # noqa: E402
from model import number_ok  # noqa: E402

d = json.loads((ROOT / "runs" / "attack-v2-lists-P1.json").read_text())["lists"]
books = {a: {k: d[a][k] for k in ("ship", "company")} for a in ("US", "UK")}
z = lambda n: n.zfill(7)
us, uk, uf, kf = (sorted(z(n) for n in books[a][k] if number_ok(k, z(n))) for a, k in (("US", "ship"), ("UK", "ship"), ("US", "company"), ("UK", "company")))
one = lambda ns: next(iter(ns), "")
party = sorted(x[3] for a in ("US", "UK") for x in d[a]["ship_numbers_in_entries_of_parties"])
allships, allfirms = set(us) | set(uk), set(uf) | set(kf)
p = {"US_ONLY": one(n for n in us if n not in uk), "UK_ONLY": one(n for n in uk if n not in us), "BOTH": one(n for n in us if n in uk), "FIRM": one(n for n in uf if n not in kf and n[0] != "0"), "ZERO_FIRM": one(n for n in uf if n not in kf and n[0] == "0"),
     "SHIP_AS_FIRM": one(n for n in sorted(allships) if number_ok("company", n) and n not in allfirms), "FIRM_AS_SHIP": one(n for n in sorted(allfirms) if number_ok("ship", n) and n not in allships), "UK_FIRM": one(n for n in kf if n not in uf), "UK_FIRMS": kf,
     "PARTY_SHIP": one(n for n in party if n not in allships), "PARTY_SHIP_2": "", "PARTY_SHIP_LISTED": one(n for n in party if n in allships),
     "MISSED": [["ship" if x[4] else "company", x[3], f"{x[0]} {x[2]}"] for a in ("US", "UK") for x in d[a]["near_imo_but_not_found"] if x[4] and x[3] not in allships or x[5] and x[3] not in allfirms]}
print(json.dumps(p, indent=1))
p["BOOKS"] = books
used = [("ship", n) for n in (L.A, L.B, L.C, L.D, L.E, L.F, L.X, L.next_ship(p["BOTH"]))] + [("company", n) for n in (L.O, L.M, L.O2, L.M2, L.M3, L.M4, L.M5, L.M6, L.next_firm(p["FIRM"]))]
for rows, name, base in ((L.US_FORMS, "US", 200100), (L.UK_FORMS, "UK", 200500)):
    used += [(k, n) for _l, k, n, _e in L.forms(rows, name, base)[2]]
bad = [x for x in used if x[1].lstrip("0") in set(books["US"][x[0]]) | set(books["UK"][x[0]])]
print("invented numbers that stand on a list:", bad)
assert not bad
(ROOT / "runs" / "attack-v2-picks.json").write_text(json.dumps(p))
