"""O3: random voyages. The contract in direct mode against model_v3.py: every answer, every stored deal, the money and the stored lists.
SEEDS=0-39 /root/vt/bin/python -m pytest -q -n 8 -p no:cacheprovider attack/fuzz_voyages_v3.py"""
import os
import random
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "attack"), str(ROOT / "tools")]
import tests.conftest  # noqa: E402,F401
from tests.common import uk_index, uk_list, us_index, us_list  # noqa: E402
import attack_v3  # noqa: E402
import lanes_v3 as L  # noqa: E402
from model_v3 import stamp  # noqa: E402

lo, hi = map(int, os.environ.get("SEEDS", "0-39").split("-"))
SHIPS, FIRMS = [L.A, L.B, L.C], [L.O, L.M, L.O2, L.M2]
US_FILE, UK_FILE = us_list(date="12/18/2026"), uk_list(date="30/12/2026")


@pytest.mark.parametrize("seed", range(lo, hi + 1))
def test_voyages(seed, direct_vm, direct_deploy, tmp_path):
    r = random.Random(seed)
    base = "https://sanctionslistservice.ofac.treas.gov/"
    site = {base + "api/PublicationPreview/exports/SDN.XML": US_FILE, "https://sanctionslist.fcdo.gov.uk/docs/UK-Sanctions-List.xml": UK_FILE, "https://www.gov.uk/api/content/government/publications/the-uk-sanctions-list": uk_index("2026-12-30")}
    site.update({base + "changes/history/" + f"{2026 + (10 + i) // 12}/{(10 + i) % 12 + 1:02d}": "[]" for i in range(0, 40)})
    site[base + "changes/history/2026/12"] = us_index("2026-12-02", "2026-12-18")
    for u, t in site.items():
        direct_vm.mock_web("^" + re.escape(u) + "$", {"status": 200, "body": t})
    b = attack_v3.Direct(direct_vm, direct_deploy, tmp_path)
    t = b.lane("fuzz", "rehearsal", "COFS", {"BOOKS": {"US": {"ship": [], "company": []}, "UK": {"ship": [], "company": []}}})
    entries = {"US": [], "UK": []}

    def switch(calm=False):
        sw, hits = {"US": {}, "UK": {}}, []
        for name in ("US", "UK"):
            if r.random() < 0.5:
                entries[name] = [r.choice([("ship", r.choice(SHIPS)), ("company", r.choice(FIRMS))]) for _ in range(r.choice([0, 0, 0, 1, 1, 2]))]
            es = [] if calm else entries[name]
            w = {}
            if name == "US":
                w["add"] = [["Vessel" if k == "ship" else "Entity", "IMO " + n] for k, n in es]
                hits += [("US", k, n, str(99000001 + i)) for i, (k, n) in enumerate(es)]
            else:
                w["add"] = [["Ship" if k == "ship" else "Entity", n] for k, n in es]
                hits += [("UK", k, n, f"TEST{i + 1:04d}") for i, (k, n) in enumerate(es)] + [("UK", "ship", n, f"TEST{i + 1:04d}") for i, (k, n) in enumerate(es) if k == "company"]
            today = t.day(t.now())
            if calm or r.random() < 0.8:
                w["date"] = w["published"] = max(today, t.m.newest.get(name, ""))
                if w["date"] != today:
                    w["date"] = w["published"] = t.m.newest[name]
            else:
                w["date"] = t.day(t.now() + 86400 * r.choice([-3, -1, 0, 1, 2]))
                w["published"] = r.choice([t.day(t.now() - 86400), today, "garbage", w["date"]])
                w["missing"], w["half"] = r.random() < 0.2, r.random() < 0.2
            sw[name] = w
        t.lists(sw["US"], sw["UK"], "", hits)

    def bad(x):
        return x if r.random() < 0.94 else r.choice([None, 0, "x", True, 99, "SHIP"])

    for k in range(3):
        nums = (r.choice(SHIPS), r.choice(FIRMS), r.choice(FIRMS))
        t.send("", "C", "offer", t.a["O"], t.a["F"], *nums, [["s", r.randint(1, 9)] for _ in range(r.randint(2, 3))], t.day(t.now() + 86400 * r.choice([1, 3, 10, 40])))
        t.send("", "O", "accept", k + 1, *nums)
        t.send("", "F", "accept_referee", k + 1)
    for step in range(260):
        n = r.randint(1, len(t.m.deals))
        d = t.m.deals[n - 1]
        ks = list(range(1, len(d["stages"]) + 1))
        stage = lambda s: next((i for i in ks if d["stages"][i - 1]["state"] == s), r.choice(ks))
        x = r.random()
        if x < 0.05:
            switch(calm=r.random() < 0.6)
        elif x < 0.17:
            if r.random() < 0.6:
                switch(calm=True)
            for name in r.choice([["US", "UK"], ["US", "UK"], ["UK"], ["US"]]):
                t.send("", r.choice("COFS"), "read_list", bad(name))
        elif x < 0.24:
            s = r.choice([60, 3600, 40000, 86400, 86399, 86401, 604800, 2592000 if r.random() < 0.4 else 5, 31536000 if r.random() < 0.05 else 7])
            t.send("", "S", "test_clock", s)
            t.shift += s
        elif x < 0.40:
            t.send("", r.choice("COS"), "check", bad(n))
        elif x < 0.50:
            total = sum(s["amount"] for s in d["stages"])
            t.send("", r.choice("CCCCO"), "lock", bad(n), value=r.choice([total, total, total, total, total + 1, 0]))
        elif x < 0.58:
            t.send("", r.choice("OOOC"), "claim", n, bad(stage("WAITING")))
        elif x < 0.67:
            t.send("", r.choice("CCCO"), "answer", n, stage(r.choice(["CLAIMED", "CLAIMED", "DISPUTED"])), bad(r.random() < 0.8))
        elif x < 0.71:
            t.send("", r.choice("FFFC"), "decide", n, stage(r.choice(["DISPUTED", "CLAIMED"])), r.random() < 0.6)
        elif x < 0.80:
            t.send("", r.choice("COFS"), "pay", n, stage("DONE"))
        elif x < 0.87:
            what = r.choice(["SHIP", "OWNER", "MANAGER", "END_DATE"])
            t.send("", r.choice("CO"), "propose", n, what, t.day(t.now() + 86400 * r.randint(1, 60)) if what == "END_DATE" else r.choice(SHIPS if what == "SHIP" else FIRMS))
        elif x < 0.95:
            p = d["proposal"]
            if p:
                t.send("", {"owner": "C", "charterer": "O"}[p[2]] if r.random() < 0.9 else r.choice("COFS"), "agree", n, *p[:2])
        elif x < 0.965:
            t.send("", r.choice("CS"), "close", n)
        elif x < 0.97:
            t.send("", "O", "give_back", n)
        elif x < 0.975:
            t.send("", r.choice("COF"), "decline", n)
        elif x < 0.99:
            t.send("", r.choice("COS"), "withdraw")
        elif len(t.m.deals) < 7:
            nums = (r.choice(SHIPS), r.choice(FIRMS), r.choice(FIRMS))
            t.send("", "C", "offer", t.a["O"], t.a["F"], *nums, [["s", 5], ["t", 6]], t.day(t.now() + 86400 * r.choice([1, 20])))
            t.send("", "O", "accept", len(t.m.deals), *nums)
            t.send("", "F", "accept_referee", len(t.m.deals))
        t.same("", n if n <= len(t.m.deals) else 1)
    t.kept("")
    kinds = {}
    for row in b.done:
        if isinstance(row.get("result"), dict) and row["call"] in ("check", "pay", "agree", "lock", "close", "read_list"):
            key = row["call"] + ":" + str(row["result"].get("result", row["result"].get("ok", "")))
            kinds[key] = kinds.get(key, 0) + 1
    with open(f"/tmp/a3/fuzz-{seed}.txt", "w") as f:
        f.write(f"{len(b.done)} {kinds}\n" + "\n".join(map(str, b.wrong)))
    assert not b.wrong, b.wrong[:3]
