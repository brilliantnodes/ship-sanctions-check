"""Shared helpers. The two lists are mocked: no network and no Studio. Entries have the exact layout of the real files of 18 and 30 December 2026;
the ships and companies in them are invented, and the lists are filled up with invented entries to a real length."""
import json
import re
import types
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
CONTRACT = str(ROOT / "contracts" / "ship_sanctions_check.py")
VRI, IDN = "Vessel Registration Identification", "Identification Number"


def engine():
    src = Path(CONTRACT).read_text()
    ns = {}
    exec(compile(src[src.index("# ==== engine: begin"):src.index("# ==== engine: end")], "engine", "exec"), ns)
    return types.SimpleNamespace(look_globals=ns, **ns)


G = engine()


def ship_no(six):
    return next(six + str(d) for d in range(10) if G.check_digit_ok(six + str(d), "ship"))


def firm_no(six):
    return next(six + str(d) for d in range(10) if G.check_digit_ok(six + str(d), "company"))


SHIP, SHIP2, OWNER, MANAGER, OWNER2, MANAGER2 = ship_no("907472"), ship_no("917618"), firm_no("204199"), firm_no("551234"), firm_no("600111"), firm_no("600222")
# right for both kinds
BOTH = next(n for n in (ship_no(str(k)) for k in range(907000, 908000)) if G.check_digit_ok(n, "company"))
WEI = 10 ** 18


def us_entry(uid, kind="Vessel", ids=(), name="INVENTED"):
    rows = "".join(f"      <id>\r\n        <uid>1</uid>\r\n        <idType>{t}</idType>\r\n        <idNumber>{n}</idNumber>\r\n      </id>\r\n" for t, n in ids)
    return (f"  <sdnEntry>\r\n    <uid>{uid}</uid>\r\n    <lastName>{name}</lastName>\r\n    <sdnType>{kind}</sdnType>\r\n    <programList>\r\n      <program>TEST</program>\r\n    </programList>\r\n" +
            (f"    <idList>\r\n{rows}    </idList>\r\n" if rows else "") + "  </sdnEntry>\r\n")


def filler(kind, k):
    """Invented numbers for the filling entries. They begin with 1, so they never meet the numbers of the tests."""
    return "IMO " + (ship_no if kind == "ship" else firm_no)(str(100000 + 7 * k))


def us_list(*entries, date="12/30/2026", count=None, fill=15000, ships=1200, firms=400):
    body = "".join(entries) + (US_NUMBERED if (ships, firms) == (1200, 400) else us_numbered(ships, firms))
    n = body.count("<sdnEntry>")
    body += "".join(us_entry(i, "Entity") for i in range(1, max(fill - n, 0) + 1))
    n = body.count("<sdnEntry>") if count is None else count
    return ('<?xml version="1.0" standalone="yes"?>\r\n<sdnList xmlns="https://sanctionslistservice.ofac.treas.gov/api/PublicationPreview/exports/XML">\r\n  <publshInformation>\r\n'
            f"    <Publish_Date>{date}</Publish_Date>\r\n    <Record_Count>{n}</Record_Count>\r\n  </publshInformation>\r\n" + body + "</sdnList>\r\n")


def uk_entry(uid, imos=(), kind="Ship", other=()):
    """other: [tag, text] pairs, as OtherInformation or BusinessRegistrationNumber."""
    rows = "".join(f"          <IMONumber>{n}</IMONumber>\n" for n in imos)
    ship = f"    <ShipDetails>\n      <Ship>\n        <IMONumbers>\n{rows}        </IMONumbers>\n      </Ship>\n    </ShipDetails>\n" if kind == "Ship" else ""
    return f"  <Designation>\n    <LastUpdated>01/02/2026</LastUpdated>\n    <DateDesignated>01/02/2026</DateDesignated>\n    <UniqueID>{uid}</UniqueID>\n    <IndividualEntityShip>{kind}</IndividualEntityShip>\n{ship}{"".join(f"    <{t}>{v}</{t}>" + chr(10) for t, v in other)}  </Designation>\n"


def us_numbered(ships, firms):
    return "".join(us_entry(500000 + k, ids=[(VRI, filler("ship", k))]) for k in range(ships)) + "".join(us_entry(600000 + k, "Entity", [(IDN, filler("company", k))]) for k in range(firms))


def uk_numbered(ships, firms):
    return "".join(uk_entry(f"SHP{k:04d}", [filler("ship", k)]) for k in range(ships)) + "".join(uk_entry(f"FRM{k:04d}", kind="Entity", other=[("OtherInformation", "IMO NUMBER: " + filler("company", k)[4:] + ".")]) for k in range(firms))


def uk_list(*entries, date="30/12/2026", fill=5000, ships=500, firms=8):
    body = "".join(entries) + (UK_NUMBERED if (ships, firms) == (500, 8) else uk_numbered(ships, firms))
    body += "".join(uk_entry(f"FIL{i:04d}", kind="Entity") for i in range(1, fill - body.count("<Designation>") + 1))
    return f'<?xml version="1.0" encoding="utf-8"?>\n<Designations xmlns:xsd="http://www.w3.org/2001/XMLSchema">\n  <DateGenerated>{date}</DateGenerated>\n{body}</Designations>'


def us_index(*days):
    return json.dumps([{"publicationID": 1100 + i, "datePublished": d + "T11:32:24.668933"} for i, d in enumerate(days)])


def uk_index(day="2026-12-30", **more):
    return json.dumps(dict({"base_path": "/government/publications/the-uk-sanctions-list", "public_updated_at": day + "T10:29:03+00:00", "withdrawn_notice": {}}, **more))


US_NUMBERED, UK_NUMBERED = us_numbered(1200, 400), uk_numbered(500, 8)
US0, UK0 = us_list(), uk_list()


def site(us=US0, uk=UK0, us_days=("2026-12-30",), uk_day="2026-12-30", months=None, uk_page=None):
    """{address: (status, text)} for the engine."""
    out = {G.US_LIST: (200, us) if us is not None else (0, ""), G.UK_LIST: (200, uk) if uk is not None else (0, ""), G.UK_INDEX: (200, uk_index(uk_day) if uk_page is None else uk_page)}
    by = {}
    for d in us_days:
        by.setdefault(d[:7].replace("-", "/"), []).append(d)
    for m in ("2026/10", "2026/11", "2026/12", "2027/01", "2027/02"):
        out[G.US_INDEX + m] = (200, us_index(*by.get(m, [])))
    out.update(months or {})
    return out


def look(s, ship=SHIP, owner=OWNER, manager=MANAGER, now="2026-12-31T10:00:00Z", newest=None):
    """Read both lists and look for the numbers, all at one moment."""
    load, lists, why = lambda u: s.get(u, (0, "")), {}, {}
    for name in G.LISTS:
        r = G.read_whole(load, name, now, (newest or {}).get(name, ""))
        if "why" in r:
            why[name] = r["why"]
        else:
            lists[name] = dict(r, read_at=now)
    out = G.judge([["SHIP", "ship", ship], ["OWNER", "company", owner], ["MANAGER", "company", manager]], lists, G.published_now(load, now), now)
    out["why"].update(why)
    return out


def addr(a):
    return ("0x" + bytes(a).hex() if not isinstance(a, str) else a).lower()


class Desk:
    def __init__(self, vm, c, charterer, owner, referee, stranger):
        self.read_first, self.why = True, {}                                                 # read both lists before every check, payment or change
        self.vm, self.c, self.charterer, self.owner, self.referee, self.stranger = vm, c, charterer, owner, referee, stranger

    def web(self, **k):
        self.vm.clear_mocks()
        for u, (status, text) in site(**k).items():
            self.vm.mock_web("^" + re.escape(u) + "$", {"status": status or 503, "body": text})

    def at(self, stamp):
        self.vm.warp(stamp)

    def read(self, *names):
        """read_list for these lists, and the reasons for which it was refused."""
        self.why = {}
        for name in names or ("US", "UK"):
            try:
                self.as_("stranger", "read_list", name)
            except Exception as e:
                self.why[name] = re.search(r"list: ([A-Z]+)", str(e))[1]
        return self.why

    def as_(self, who, fn, *args, value=0):
        if self.read_first and fn in ("check", "pay", "agree"):
            self.read()
        self.vm.sender, self.vm.value = getattr(self, who), value
        try:
            return getattr(self.c, fn)(*args)
        finally:
            self.vm.value = 0
            t = self.c.totals()
            assert t["adds_up"] is True

    def offer(self, stages=(("signing", 2 * WEI), ("loading", 3 * WEI), ("delivery", 5 * WEI)), end="2027-01-20", ship=SHIP, owner=OWNER, manager=MANAGER):
        return self.as_("charterer", "offer", addr(self.owner), addr(self.referee), ship, owner, manager, [list(s) for s in stages], end)["deal"]

    def accepted(self, **k):
        n = self.offer(**k)
        d = self.c.get_deal(n)["numbers"]
        self.as_("owner", "accept", n, d["SHIP"], d["OWNER"], d["MANAGER"])
        self.as_("referee", "accept_referee", n)
        return n

    def active(self, **k):
        n = self.accepted(**k)
        self.web()
        assert self.as_("stranger", "check", n)["result"] == "CLEAR"
        assert self.as_("charterer", "lock", n, value=int(self.c.get_deal(n)["total"]))["ok"] is True
        return n

    def done(self, n, stage):
        self.as_("owner", "claim", n, stage)
        self.as_("charterer", "answer", n, stage, True)

    def stages(self, n):
        return [s["state"] for s in self.c.get_deal(n)["stages"]]


@pytest.fixture
def desk(direct_vm, direct_deploy, direct_owner, direct_alice, direct_bob, direct_charlie):
    direct_vm.warp("2026-12-31T10:00:00.000000Z")
    direct_vm.sender = direct_owner
    return Desk(direct_vm, direct_deploy(CONTRACT), direct_owner, direct_alice, direct_bob, direct_charlie)


def refused(call, why=""):
    with pytest.raises(Exception) as e:
        call()
    assert why in str(e.value), str(e.value)
