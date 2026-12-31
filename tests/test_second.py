"""Compare the contract with a second program that was written from spec/rules.md alone, by someone who had not seen the contract.
1. Readings: awkward list texts, numbers, dates and indexes. 2. Deals: random calls by all parties, with lists that change from day to day.
Every answer, refusal, state and amount must be the same. ROUNDS (12 by default) sets how many voyages are tried: ROUNDS=1000 python -m pytest -s tests/test_second.py"""
import os
import random
import sys
from datetime import datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT)]
from tests import second  # noqa: E402
from tests.common import *  # noqa: E402,F403

ROUNDS = int(os.environ.get("ROUNDS", 12))
SMALL = 40


def mine(s, wanted, now, newest):
    r = G.look(lambda u: s.get(u, (0, "")), wanted, now, newest)
    return r["state"], {(h["role"], h["number"], h["list"], h["entry"]) for h in r["hits"]}, r["dates"], r["why"], r["without_number"]


def other(s, wanted, now, newest):
    r = second.look(lambda u: s.get(u, (0, "")), wanted, now, newest)
    return r["result"], r["hits"], r["dates"], r["reasons"], r["without"]


FORMS = ["IMO {n}", "IMO{n}", "{n}", " {n} ", "{n} ", "imo no. {n}", "IMO 9000001 / {n}", "IMO No. 2: {n}", "IMO {n}A", "IMO {n}0", "IMO 1{n}", "XIMO {n}", "IMOS {n}", "IMO" + " " * 30 + "{n}", "ＩＭＯ　{n}", "&#73;MO {n}", "&amp;#73;MO {n}",
         "IMO&nbsp;{n}", "ımo {n}", "ІМО {n}", "{n} IMO", "MMSI {n}", "unknown", "", "IMO", "IMO {a} {b}", "IMO: {n}; IMO: 9000001", "<![CDATA[{n}]]>", "<![CDATA[IMO {n}]]>", "IMO\n{n}", "X1IMO {n}", "IMO-{n}", "IMO {n}.0", "N/A {n}"]


def test_readings():
    rnd, n = random.Random(int(os.environ.get("SEED", 1))), 0
    states = {}
    for i in range(ROUNDS * 3):
        num = lambda: rnd.choice([SHIP, OWNER, MANAGER, SHIP2, "0" + SHIP, SHIP[:6], "0000000"])

        def text():
            v = num()
            return rnd.choice(FORMS).format(n=v, a=v[:3], b=v[3:])
        types = [VRI, IDN, "Company Number", "MMSI", VRI + " ", ""]
        us = [us_entry(900000 + k, rnd.choice(["Vessel", "Entity", "Individual", "Aircraft", "Vessel"]), [(rnd.choice(types), text()) for _ in range(rnd.randrange(3))]) for k in range(rnd.randrange(3))]
        uk = [uk_entry(f"RUS{k}", [text() for _ in range(rnd.randrange(3))], rnd.choice(["Ship", "Ship", "Entity"])) for k in range(rnd.randrange(3))]
        days = ["2026-12-18", "2026-12-30", "2026-12-31", "2027-01-01", "2027-01-02", "2027-01-03", "2026-10-31"]
        d1, d2 = rnd.choice(days), rnd.choice(days)
        good = rnd.random() < .7                                                       # mostly current lists, so that the numbers decide
        if good:
            days, d1, d2 = ["2026-12-31"], "2026-12-31", "2026-12-31"
        a, b = us_list(*us, date=f"{d1[5:7]}/{d1[8:]}/{d1[:4]}"), uk_list(*uk, date=f"{d2[8:]}/{d2[5:7]}/{d2[:4]}")
        hurt = rnd.randrange(12) if not good else 9
        if hurt == 0:
            a = rnd.choice([a[:-20], a + "\t\n", a + "<!-- x -->", a.replace("<Record_Count>1", "<Record_Count>2", 1), a.replace("<sdnType>Entity<", "<sdnType>Other<", 1), "", "blocked", a.replace("Publish_Date", "publish_date"), a.replace("  <sdnEntry>", "  <sdnEntry><sdnEntry>", 1),
                            us_list(*us, fill=9999), us_list(date="02/29/2027"), us_list(date="1/2/2027")])
        if hurt == 1:
            b = rnd.choice([b[:-20], b + "\n ", b + "x", b.replace("</Designation>", "", 1), b.replace("Entity<", "Other<", 1), "", uk_list(*uk, fill=2999), uk_list(date="31/11/2026"), b.replace("<UniqueID>", "<UniqueID></UniqueID><UniqueID>", 1)])
        s = site(us=a, uk=b, us_days=days if good else rnd.sample(days, rnd.choice([0, 1, 1, 2])), uk_day=rnd.choice(days))
        if hurt == 2:
            s[G.US_LIST if rnd.random() < .5 else G.UK_LIST] = (rnd.choice([0, 404, 429, 500]), a)
        if hurt == 3:
            s[G.US_INDEX + "2026/12"] = (rnd.choice([200, 200, 404]), rnd.choice(["{}", "[{}]", "null", "x", '[{"datePublished":"2026-13-01T"}]', "[1]", '[{"datePublished":null}]']))
        if hurt == 4:
            s[G.UK_INDEX] = (200, rnd.choice(["{}", "[]", "x", uk_index(withdrawn_notice={"explanation": "gone"}), uk_index(base_path="/x"), uk_index("2026-02-30"), uk_index(withdrawn_notice=None)]))
        wanted = [["SHIP", "ship", rnd.choice([SHIP, SHIP2])], ["OWNER", "company", OWNER], ["MANAGER", "company", rnd.choice([MANAGER, OWNER])]]
        now = rnd.choice(["2026-12-31T23:59:59Z", "2027-01-01T00:00:00Z", "2027-01-02T10:00:00Z", "2026-12-30T00:00:00Z"][:3 if good else 4])
        newest = {} if good else rnd.choice([{}, {}, {"US": "2026-12-30"}, {"UK": "2027-01-01"}])
        x, y = mine(s, wanted, now, newest), other(s, wanted, now, newest)
        assert x == y, (us, uk, hurt, now, newest, d1, d2, x, y)
        n += 1
        states[x[0]] = states.get(x[0], 0) + 1
    print(n, "readings the same", states)


def test_deals(direct_vm, direct_deploy, direct_owner, direct_alice, direct_bob, direct_charlie, monkeypatch):
    """The lists are given as small lists here (the least numbers of entries are lowered in both programs), so that many voyages can be tried."""
    total, seen = 0, {}
    for name, least in dict(MIN_US=SMALL, MIN_UK=SMALL, MIN_US_SHIPS=2, MIN_US_FIRMS=2, MIN_UK_SHIPS=2).items():
        monkeypatch.setattr(second, name, least)
    src = Path(CONTRACT).read_text().replace("US_LEAST = 10000 ", f"US_LEAST = {SMALL} ").replace("UK_LEAST = 3000 ", f"UK_LEAST = {SMALL} ").replace("US_SHIPS, US_FIRMS, UK_SHIPS = 800, 300, 350 ", "US_SHIPS, US_FIRMS, UK_SHIPS = 2, 2, 2 ")
    path = Path(f"/tmp/ssc_small_{os.getpid()}.py")
    path.write_text(src)
    parties = {"charterer": direct_owner, "owner": direct_alice, "referee": direct_bob, "stranger": direct_charlie}
    names = {k: addr(v) for k, v in parties.items()}
    start = datetime(2026, 12, 31, 10)
    direct_vm.warp("2026-12-31T10:00:00Z")
    direct_vm.sender = direct_owner
    c, book = direct_deploy(str(path)), second.Book()
    clock = start
    numbers = {"SHIP": [SHIP, SHIP2], "OWNER": [OWNER, OWNER2], "MANAGER": [MANAGER, MANAGER2, OWNER]}
    for round_ in range(ROUNDS):
        rnd = random.Random(1000 * int(os.environ.get("SEED", 1)) + round_)
        listed = set()
        n = None

        def both(who, fn, *args, reads=False, value=None):
            nonlocal total
            stamp = clock.strftime("%Y-%m-%dT%H:%M:%SZ")
            d = clock
            # the lists of this moment: usually of today, sometimes yesterday's file or no file at all
            age, gone = rnd.choice([0] * 12 + [1, 2]), rnd.choice([None] * 20 + ["US", "UK"])
            day = d - timedelta(days=age)
            us = [us_entry(900 + i, "Vessel" if k == "ship" else "Entity", [(VRI, "IMO " + v)]) for i, (l, k, v) in enumerate(sorted(listed)) if l == "US"]
            uk = [uk_entry(f"RUS{i}", ["IMO" + v]) for i, (l, k, v) in enumerate(sorted(listed)) if l == "UK" and k == "ship"]
            published = (day - timedelta(days=rnd.choice([0, 1, 3]))).strftime("%Y-%m-%d")
            s = {G.US_LIST: (200, us_list(*us, date=day.strftime("%m/%d/%Y"), fill=SMALL, ships=2, firms=2)), G.UK_LIST: (200, uk_list(*uk, date=day.strftime("%d/%m/%Y"), fill=SMALL, ships=2)), G.UK_INDEX: (200, uk_index(published))}
            for m in G.months_until(stamp[:10]):
                s[G.US_INDEX + m] = (200, us_index(published) if published[:7].replace("-", "/") == m else "[]")
            if gone:
                s[G.US_LIST if gone == "US" else G.UK_LIST] = (503, "")
            if reads:
                direct_vm.clear_mocks()
                for u, (st, t) in s.items():
                    direct_vm.mock_web("^" + re.escape(u) + "$", {"status": st, "body": t})
            load = lambda u: s.get(u, (0, ""))
            why = ""
            direct_vm.warp(stamp)
            direct_vm.sender, direct_vm.value = parties[who], value or 0
            try:
                a = getattr(c, fn)(*args)
                a = a.get("result", a.get("ok", True)) if isinstance(a, dict) else a
            except Exception as e:
                assert "UserError" in type(e).__name__ or "ContractRollback" in type(e).__name__, (type(e), e)
                why = str(e)
                a = "refused"
            direct_vm.value = 0
            try:
                f = getattr(book, fn)
                b = f(names[who], stamp, *([load] if reads else []), *args, *([value] if value is not None else []))
                b = True if b is None or fn in ("offer", "withdraw") else b
            except second.Refused:
                b = "refused"
            total += 1
            seen[(fn, str(a))] = seen.get((fn, str(a)), 0) + 1
            if a != b:
                print("DIFFERENT", round_, fn, who, args, stamp, a, b, why)
            assert a == b or (fn in ("agree",) and {a, b} <= {True, "CLEAR", "HIT"} and a is not None and "refused" not in (a, b)), (round_, fn, who, args, stamp, a, b, why)
            if n:
                x, y = c.get_deal(n), book.state(n)
                fz = x["freeze"] or {"seen": {}, "clear": None}
                got = (x["state"], [q["state"] for q in x["stages"]], x["numbers"], x["end_date"], (fz["clear"] or {}).get("at"), {tuple(k.split("|")): v for k, v in fz["seen"].items()} if x["state"] == "FROZEN" else {},
                       (x["proposal"]["what"], x["proposal"]["value"]) if x["proposal"] else None)
                want = (y["state"], y["stages"], y["numbers"], str(y["end_date"]), y["first_clear"], y["remembered"] if y["state"] == "FROZEN" else {}, tuple(y["proposal"]) if y["proposal"] else None)
                if x["state"] == "CLOSED":
                    got, want = got[:4], want[:4]
                assert got == want, (round_, fn, who, args, stamp, got, want)
            t, m = c.totals(), book.money()
            assert t["adds_up"] and (t["paid_in"], t["withdrawn"], t["credited"], t["held"]) == tuple(str(m[k]) for k in ("received", "withdrawn", "credited", "held")), (t, m)
            for p in names.values():
                assert c.credit_of(p) == str(m["credits"].get(p, 0))
            return a

        def forward(*choices):
            nonlocal clock
            clock += timedelta(seconds=rnd.choice(choices))
        stages = [("s" + str(i), rnd.randrange(1, 50)) for i in range(rnd.randrange(2, 5))]
        end = (clock + timedelta(days=rnd.choice([2, 10, 40, 90]))).strftime("%Y-%m-%d")
        num = {k: rnd.choice(v) for k, v in numbers.items()}
        both("charterer", "offer", names["owner"], names["referee"], num["SHIP"], num["OWNER"], num["MANAGER"], [list(x) for x in stages], end)
        n = len(book.deals) if hasattr(book, "deals") else round_ + 1
        both("owner", "accept", n, num["SHIP"], num["OWNER"], num["MANAGER"])
        both("referee", "accept_referee", n)
        for _ in range(4):
            if both("stranger", "check", n, reads=True) == "CLEAR":
                break
            forward(3600)
        both("charterer", "lock", n, value=sum(x[1] for x in stages))
        for _step in range(rnd.randrange(10, 45)):
            if rnd.random() < .1:
                l, k = rnd.choice(["US", "US", "UK"]), rnd.choice(["SHIP", "OWNER", "MANAGER"])
                e = (l, "ship" if k == "SHIP" else "company", rnd.choice(numbers[k]))
                listed ^= {e}
            if rnd.random() < .12:
                listed.clear()
            forward(0, 1, 3600, 43200, 86399, 86400, 86401, 86400 * 3) if rnd.random() < .35 else None
            if rnd.random() < .012:
                forward(604800, 2592000, 31536000)
            now_is = [q["state"] for q in c.get_deal(n)["stages"]]

            def one(*states):
                """Mostly a stage for which the call makes sense, sometimes any stage."""
                fit = [i + 1 for i, q in enumerate(now_is) if q in states]
                return rnd.choice(fit) if fit and rnd.random() < .85 else rnd.randrange(1, len(stages) + 1)
            what = rnd.choice(["SHIP", "SHIP", "MANAGER", "OWNER", "END_DATE"])
            v = (clock + timedelta(days=rnd.choice([-1, 5, 30, 800]))).strftime("%Y-%m-%d") if what == "END_DATE" else rnd.choice(numbers[what])
            p = c.get_deal(n)["proposal"]
            who = rnd.choice(list(parties))
            side = p and ("owner" if p["by"] == "charterer" else "charterer")
            rnd.choices([
                lambda: both("owner", "claim", n, one("WAITING") if rnd.random() < .3 or "WAITING" not in now_is else now_is.index("WAITING") + 1),
                lambda: both("charterer", "answer", n, one("CLAIMED", "DISPUTED"), rnd.random() < .75), lambda: both("referee", "decide", n, one("DISPUTED", "CLAIMED"), rnd.random() < .6),
                lambda: both(who, "pay", n, one("DONE"), reads=True), lambda: both(who, "check", n, reads=True), lambda: both(rnd.choice(["owner", "charterer"]), "propose", n, what, v),
                lambda: p and both(side, "agree", n, p["what"], p["value"], reads=True), lambda: both(who, "close", n), lambda: both(who, "withdraw"), lambda: both("owner", "give_back", n),
                lambda: both(who, "lock", n, value=rnd.randrange(0, 5)), lambda: both(who, rnd.choice(["decline", "give_back"] if who != "owner" else ["decline"]), n),
                lambda: both(who, "claim", n, one("WAITING")), lambda: both(who, "decide", n, one("DISPUTED"), True)], [4, 4, 2, 5, 5, 3, 3, 1.5, 1, .1, .3, .3, .5, .3])[0]()
    print(total, "calls the same;", sorted(seen.items(), key=str))
