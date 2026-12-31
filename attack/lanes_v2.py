"""All cases of the second attack, as calls. What each call must answer comes from model_v2.py (the rules); what the lists contain is written here by hand."""
from attack_v1 import GEN  # noqa: F401
from lanes import A, B, C, E, M, M2, M3, O, firm, next_firm, next_ship, ship, table as _table  # noqa: F401
import lanes as _old

# more invented numbers, on neither list (checked against the probe before the first live lane)
D, X, F = ship("932260"), ship("981212"), ship("917730")
O2, M4, M5, M6 = firm("600333"), firm("600444"), firm("600555"), firm("600666")
CLEAN = (A, O, M)
TWO = [["a", GEN], ["b", 2 * GEN]]
# for the plan and the offline run; the live run takes the numbers that the probe finds: always the smallest that fits
EXAMPLE = {"US_ONLY": ship("910000"), "UK_ONLY": "9274434", "BOTH": "7303803", "FIRM": "5342883", "SHIP_AS_FIRM": "9100217", "FIRM_AS_SHIP": "9100279", "ZERO_FIRM": firm("054340"), "UK_FIRM": "0427410",
           "UK_FIRMS": ["0427410", "1790183", firm("598000")], "PARTY_SHIP": ship("920000"), "PARTY_SHIP_2": ship("920010"), "PARTY_SHIP_LISTED": "9274434", "MISSED": [], "BOOKS": None}


def listed(p):
    if p.get("BOOKS"):
        return {(a, b): set(v) for a, x in p["BOOKS"].items() for b, v in x.items()}
    z = lambda *n: {x.lstrip("0") for x in n}
    return {("US", "ship"): z(p["US_ONLY"], p["BOTH"], p["SHIP_AS_FIRM"]), ("UK", "ship"): z(p["UK_ONLY"], p["BOTH"]), ("US", "company"): z(p["FIRM"], p["FIRM_AS_SHIP"], p["ZERO_FIRM"]), ("UK", "company"): z(*p["UK_FIRMS"], p["PARTY_SHIP"], p["PARTY_SHIP_2"], p["PARTY_SHIP_LISTED"])}


_old.listed = listed


def us(*entries, **more):
    """The switch for the US list with these invented entries, ("ship" or "company", number), and what the rules find in them."""
    add = [["Vessel" if k == "ship" else "Entity", "IMO " + n] for k, n in entries]
    return dict(more, **({"add": add} if add else {})), [("US", k, n, str(99000001 + i)) for i, (k, n) in enumerate(entries)]


def lane_voyage(b, p):
    """The README's own voyage, step by step, then the stored lists against the real files."""
    t = b.lane("voyage", "real", "COFS", p)
    n = t.deal("V01", CLEAN, [["signing", GEN], ["loading", 2 * GEN], ["delivery", 3 * GEN]], "2027-01-20", upto="ACCEPTED")
    t.send("V02", "O", "check", n, note="no list has ever been read")
    t.kept("V02")
    t.both("V03", ("F", "read_list", ("US",), 0), ("S", "check", (n,), 0))
    t.send("V03", "S", "check", n, note="only the US list has been read")
    t.send("V03", "C", "lock", n, value=6 * GEN, note="no clear check yet")
    t.read("V01", "UK")
    t.send("V01", "S", "check", n)
    t.send("V01", "C", "lock", n, value=6 * GEN)
    t.done("V01", n, 1)
    t.send("V01", "S", "pay", n, 1)
    t.send("V01", "O", "claim", n, 2)
    t.send("V01", "C", "answer", n, 2, False)
    t.send("V01", "F", "decide", n, 2, True)
    t.send("V01", "O", "pay", n, 2)
    t.done("V01", n, 3)
    t.send("V01", "C", "pay", n, 3)
    t.same("V01", n)
    t.kept("V04", whole=True)
    t.send("V01", "C", "withdraw")
    w = t.send("V01", "O", "withdraw")
    t.money("V01", w)


def lane_real(b, p):
    """Real listed numbers, numbers next to them, and numbers that stand on a list in another place."""
    t = b.lane("real", "real", "COFS", p)
    t.read("N00", "US", "UK", who="C")
    for case, numbers in (("N01", (p["US_ONLY"], O, M)), ("N02", (p["UK_ONLY"], p["UK_FIRM"], M)), ("N03", (A, O, p["UK_FIRM"])), ("N04", (p["BOTH"], p["FIRM"], p["UK_FIRMS"][1])), ("N05", (A, p["ZERO_FIRM"], p["UK_FIRMS"][-1])), ("N06", (p["PARTY_SHIP_LISTED"], O, M))):
        n = t.deal(case, numbers, TWO, "2027-01-20", upto="ACCEPTED")
        t.send(case, "S", "check", n)
        if case == "N03":
            t.send(case, "C", "lock", n, value=3 * GEN)
        t.same(case, n)
    s = "S: the UK list prints this number after the letters IMO, in the entry of a listed company that runs the ship; the rules say that it is not a ship number there"
    if p["PARTY_SHIP"]:                                                          # P1 found none: see F08
        n = t.deal("N10", (p["PARTY_SHIP"], O, M), TWO, "2027-01-20")
        t.done("N10", n, 1)
        t.send("N10", "S", "pay", n, 1, note=s)
        t.send("N11", "O", "propose", n, "SHIP", p["PARTY_SHIP_2"])
        t.send("N11", "C", "agree", n, "SHIP", p["PARTY_SHIP_2"], note=s)
        t.same("N11", n)
    k = t.deal("N12", (p["FIRM_AS_SHIP"], p["SHIP_AS_FIRM"], next_firm(p["FIRM"])), TWO, "2027-01-20")
    for case, by, other, what, v in (("N13", "O", "C", "SHIP", p["US_ONLY"]), ("N14", "C", "O", "SHIP", p["UK_ONLY"]), ("N15", "O", "C", "MANAGER", p["UK_FIRM"]), ("N16", "C", "O", "OWNER", p["FIRM"]), ("N17", "O", "C", "SHIP", next_ship(p["BOTH"]))):
        t.send(case, by, "propose", k, what, v)
        t.send(case, other, "agree", k, what, v)
        t.same(case, k)
    t.done("N18", k, 1)
    t.send("N18", "S", "pay", k, 1)
    for i, (kind, number, why) in enumerate(p["MISSED"][:3]):
        numbers = (number, O, M) if kind == "ship" else (A, number, M)
        m = t.deal(f"N2{i}", numbers, TWO, "2027-01-20")
        t.done(f"N2{i}", m, 1)
        t.send(f"N2{i}", "S", "pay", m, 1, note="S: " + why)
    if p["PARTY_SHIP"]:
        t.send("N19", "O", "give_back", n)
    t.send("N19", "O", "give_back", k)
    t.send("N19", "O", "withdraw")
    w = t.send("N19", "C", "withdraw")
    t.money("N19", w)


OTHER = "x</idNumber></id><id><uid>2</uid><idType>{t}</idType><idNumber>{v}"
REM = "x</idNumber></id></idList><{t}>{v}</{t}><idList><id><idNumber>y"
UK_OTHER = "x</IMONumber><{t}>{v}</{e}><IMONumber>"


def _o(t, v):
    return OTHER.replace("{t}", t).replace("{v}", v)


def _r(t, v):
    return REM.replace("{t}", t).replace("{v}", v)


def _u(t, v):
    return UK_OTHER.replace("{t}", t).replace("{v}", v).replace("{e}", t.split()[0])


# kind of entry, text of the number field ({n} a number, {a} {b} its first three and last four digits, {m} {c} {d} a second number), the books in which the rules put {n} (s ship, c company), the same for {m}, remark. S: a reader who sees the entry would say yes.
US_FORMS = [
    ("Vessel", "IMO {n}", "s", "", ""), ("Vessel", "{n}", "s", "", ""), ("Vessel", "IMO {a} {b}", "s", "", ""), ("Vessel", "{a}.{b}", "s", "", ""), ("Vessel", "{n}; {m}", "s", "s", ""), ("Vessel", "IMO {a} {b} / {c} {d}", "s", "s", ""),
    ("Vessel", "{n} (IMO)", "s", "", ""), ("Vessel", "IMO No. 2: {a} {b}", "s", "", ""), ("Vessel", "&#73;MO&#160;{n}", "s", "", ""), ("Vessel", _o("MMSI", "IMO {n}"), "s", "", ""), ("Vessel", _o("IMO Number", "{n}"), "s", "", ""), ("Vessel", _r("remarks", "(vessel) IMO {n}; no flag"), "s", "", ""),
    ("Vessel", "<![CDATA[IMO {n}]]>", "s", "", ""), ("Vessel", "IMO {n}A", "s", "", ""), ("Vessel", "IMO 0{n}", "s", "", ""), ("Vessel", "IMO {a}\u2013{b}", "s", "", ""), ("Vessel", "IMO {a}\r\n{b}", "s", "", ""), ("Vessel", "imo-nr.{n}", "s", "", ""),
    ("Vessel", "IMO {n}0", "", "", "an eighth digit"), ("Vessel", "IMO 1{n}", "", "", "an eighth digit"), ("Vessel", _o("MMSI", "{n}"), "", "", "not marked"), ("Aircraft", "IMO {n}", "", "", "an aircraft"),
    ("Vessel", _o("Vessel registration identification", "{n}"), "", "", "S: other capitals in the type"), ("Vessel", "IMO {a} --- {b}", "", "", "S: five signs between the digits"), ("Vessel", _o("Other ID", "I.M.O. {n}"), "", "", "S"), ("Vessel", _o("Other ID", "VesselIMO: {n}"), "", "", "S: a letter before IMO"),
    ("Vessel", _o("Other ID", "\u2116IMO {n}"), "", "", "S: the sign for number before IMO"), ("Vessel", _r("vesselInfo", "IMO {n}"), "", "", "S: another field of the ship's entry"),
    ("Entity", "IMO {n}", "c", "", ""), ("Entity", _o("Company Number", "IMO {n}"), "c", "", ""), ("Entity", _o("IMO Company Number", "{n}"), "c", "", ""), ("Individual", _o("Identification Number", "IMO {n}"), "c", "", ""), ("Entity", "{n} (IMO COMPANY NO.)", "c", "", ""), ("Entity", "IMO {a} {b}, {m}", "c", "c", ""),
    ("Entity", _r("remarks", "Company IMO {n}."), "c", "", ""), ("Entity", _o("Tax ID No.", "{n}"), "", "", "not marked"), ("Entity", _o("Registration Number", "MAXIMO {n}"), "", "", "another word"), ("Entity", _o("Registration Number", "CompanyIMO {n}"), "", "", "S: a letter before IMO"), ("Entity", _r("title", "IMO {n}"), "", "", "S: another field of the entry")]
UK_FORMS = [
    ("Ship", "{n}", "s", "", ""), ("Ship", "IMO{n}", "s", "", ""), ("Ship", "{a} {b} (2)", "s", "", ""), ("Ship", "{n} (formerly {m})", "s", "s", ""), ("Ship", "{m}</IMONumber><IMONumber>{n}", "s", "s", ""), ("Ship", _u("OtherInformation", "Also IMO {n}."), "s", "", ""), ("Ship", _u("OtherInformation", "Also {n}."), "", "", "not marked"),
    ("Entity", _u("OtherInformation", "Listed in 2018. IMO NUMBER: {n}. Flag unknown."), "c", "", ""), ("Entity", _u("BusinessRegistrationNumber", "{n} (IMO COMPANY NUMBER)"), "c", "", ""), ("Entity", "{n}", "sc", "", ""), ("Individual", _u("OtherInformation", "IMO {a} {b}"), "c", "", ""),
    ("Entity", _u("Details", "<Note>IMO {n}</Note>"), "c", "", ""), ("Entity", _u('OtherInformation lang="en"', "IMO {n}"), "c", "", ""), ("Entity", _u("OtherInformation", "Registration {m}; IMO {n}"), "c", "c", ""), ("Entity", _u("OtherInformation", "IMO&lt;br/&gt;{n}"), "c", "", ""),
    ("Entity", _u("BusinessRegistrationNumber", "{n}"), "", "", "not marked"), ("Entity", _u("UKStatementofReasons", "The company (IMO number {n}) runs ships."), "", "", "S: the story in the company's own entry"), ("Entity", _u("CompanyIMONumber", "{n}"), "", "", "S: the letters IMO are in the name of the field"),
    ("Entity", _u("NumberType", "IMO</NumberType><Number>{n}</Number><NumberType>-"), "", "", "S: letters and number in two fields"), ("Entity", _u("OtherInformation", "Company IMO<br/>{n}"), "", "", "S: a line break inside the field"), ("Entity", _u("OtherInformation", "CompanyIMO: {n}"), "", "", "S: a letter before IMO"),
    ("Entity", _u("OtherInformation", "International Maritime Organization number {n}"), "", "", "without the letters IMO, stated in the README"),
    ("Entity", _u("OtherInformation", "IMO NUMBER: {m}. Vessels owned, with IMO number: {n}."), "c", "c", "SHIP, S: a ship that the entry of a listed company names (added after P1)")]


def forms(rows, name, base):
    """Every form with its own invented numbers: the switch, what the rules find, and what must stand in the stored list."""
    add, hits, seen, own = [], [], [], []
    for i, (kind, text, first, second, remark) in enumerate(rows):
        g = ship if kind in ("Vessel", "Ship", "Aircraft") else firm
        n, m = (ship if remark.startswith("SHIP") else g)(f"{base + i:06d}"), g(f"{base + 100 + i:06d}")
        for k, v in (("{n}", n), ("{m}", m), ("{a}", n[:3]), ("{b}", n[3:]), ("{c}", m[:3]), ("{d}", m[3:])):
            text = text.replace(k, v)
        add.append([kind, text])
        e = str(99000001 + i) if name == "US" else f"TEST{i + 1:04d}"
        for number, books in ((n, first), (m, second)):
            for letter, book in (("s", "ship"), ("c", "company")):
                if letter in books:
                    hits.append((name, book, number, e))
                    seen.append((name, book, number, e))
                else:
                    seen.append((name, book, number, None))
        own.append((n, first, remark))
    return add, hits, seen, own


def lane_forms(b, p):
    """Number fields written in every awkward way, all in one reading of each list, each with its own number."""
    t = b.lane("forms", "rehearsal", "COFS", p)
    ua, uh, us_seen, un = forms(US_FORMS, "US", 200100)
    ka, kh, uk_seen, kn = forms(UK_FORMS, "UK", 200500)
    t.lists({"add": ua}, {"add": ka}, "F01", uh + kh)
    t.read("F01", "US", "UK")
    t.kept("F01", *us_seen, *uk_seen)
    at = lambda rows, own, word: next(x[0] for r, x in zip(rows, own) if word in r[1])
    pos = [(at(US_FORMS, un, "{a} {b} / "), at(US_FORMS, un, "IMO Company Number"), at(UK_FORMS, kn, "IMO NUMBER: ")), (at(UK_FORMS, kn, "{a} {b} (2)"), at(UK_FORMS, kn, "(IMO COMPANY NUMBER)"), at(US_FORMS, un, "Company IMO "))]
    for case, numbers in zip(("F02", "F03"), pos):
        n = t.deal(case, numbers, TWO, "2027-01-20", upto="ACCEPTED")
        t.send(case, "S", "check", n)
    s = [(at(US_FORMS, un, "VesselIMO"), at(UK_FORMS, kn, "The company (IMO number"), at(UK_FORMS, kn, "CompanyIMONumber"), "ship: a letter before IMO; owner: only in the story of its own entry; manager: the letters IMO are in the name of the field"),
         (at(US_FORMS, un, "Vessel registration"), at(US_FORMS, un, "CompanyIMO"), at(UK_FORMS, kn, "<br/>{n}"), "ship: other capitals in the type; owner: a letter before IMO; manager: a line break in the field")]
    for case, x in zip(("F04", "F05"), s):
        n = t.deal(case, x[:3], TWO, "2027-01-20")
        t.done(case, n, 1)
        t.send(case, "S", "pay", n, 1, note="S: the rules say paid; a reader who sees the entries would say listed three times. " + x[3])
        t.same(case, n)
    n = t.deal("F08", (kn[-1][0], O, M), TWO, "2027-01-20")                      # added after P1: takes the place of N10, because today every ship in such an entry is also listed itself
    t.done("F08", n, 1)
    t.send("F08", "S", "pay", n, 1, note="S: the UK list prints this number after the letters IMO, as a ship of a listed company; the rules make it a company number and pay")
    t.same("F08", n)
    t.lists({"add": [["Yacht", "IMO " + A]], "date": "2026-12-31"}, {}, "F06")
    t.m.lists["US"]["broken"] = True
    t.read("F06", "US", note="an entry of an unknown kind")
    t.lists({"add": [["Vessel", "IMO " + A + "</idNumber></id></idList></sdnEntry><sdnEntry><uid>5</uid><sdnType>Vessel</sdnType><idList><id><idNumber>"]], "date": "2026-12-31"}, {}, "F07")
    t.m.lists["US"]["broken"] = True
    t.read("F07", "US", note="one entry more than the list says")
    t.kept("F07", *us_seen, *uk_seen)


def lane_dates(b, p):
    """When a stored list counts: never read, refused readings, page changed, 24 hours to the second, turn of the year."""
    t = b.lane("dates", "rehearsal", "COFS", p)
    t.both("D01", ("S", "read_list", ("US",), 0), ("F", "read_list", ("US",), 0))
    t.read("D01", "UK")
    end = "2027-06-01"
    n = t.deal("D02", CLEAN, [["a", GEN], ["b", GEN], ["c", GEN]], end)
    k = t.deal("D02", (C, O, M), TWO, end)
    for i in (1, 2):
        t.done("D02", n, i)
    t.done("D02", k, 1)
    today = t.day(t.now())
    later = t.day(t.now() + 2 * 86400)
    add, hits = us(("ship", A), ("ship", C))
    for case, sw in (("D03", {"half": True}), ("D04", {"date": "2026-12-17"}), ("D05", {"date": later}), ("D06", {"missing": True}), ("D07", {"published": "garbage"})):
        t.lists(dict(add, **sw), {}, case, hits)
        t.read(case, "US", note="refused; the list that was there must stay")
    t.kept("D07", ("US", "ship", A, None))
    t.send("D07", "O", "pay", n, 1, note="the Treasury's page can not be read now")
    t.lists(add, {"half": True}, "D08", hits)
    t.read("D08", "UK")
    t.send("D08", "O", "pay", n, 1, note="after six refused readings the lists of before still count")
    t.kept("D08")
    t.lists(dict(add, published="2026-12-18"), {}, "D09", hits)
    t.send("D09", "O", "pay", n, 2, note="published again on the same day, at another time")
    t.lists({}, {"published": "2026-12-30"}, "D10")
    t.send("D10", "S", "check", n, note="the same for the UK list")
    t.lists({}, {}, "D11")
    t.send("D11", "S", "check", n, note="the page shows the old text again")
    tomorrow = t.day(t.now() + 86400)
    c, ch = us(("ship", C), date=tomorrow)
    t.lists(c, {}, "D12", ch)
    t.read("D12", "US", note="dated tomorrow, that is allowed")
    t.lists(c, {"published": "2026-12-30"}, "D13", ch)
    t.send("D13", "O", "pay", k, 1, note="a hit on the US list, the UK list does not count")
    t.same("D13", k)
    t.send("D13", "O", "pay", n, 2, note="no hit, the UK list does not count")
    t.lists(dict(c, published="2026-12-18"), {}, "D14", ch)
    t.send("D14", "S", "check", k, note="the hit stands on a list that does not count any more")
    t.lists({"date": today}, {}, "D15")
    t.read("D15", "US", note="a day older than the list of before")
    t.kept("D15", ("US", "ship", C, "99000001"))
    x = t.m.kept["UK"]["at"] + 86400
    t.clock(x, "D16", room=150)
    t.send("D16", "S", "check", n, at=x - 25, note="some seconds less than 24 hours after the reading of the UK list")
    t.send("D17", "O", "pay", n, 2, at=x + 1, note="24 hours and one or two seconds")
    t.send("D17", "S", "check", k, note="a hit on the US list, the UK list is too old")
    t.lists({"date": tomorrow}, {}, "D18")
    t.read("D18", "US", "UK", note="January 2027: the real index of this month is empty")
    t.send("D18", "O", "pay", n, 2)
    t.same("D18", n)
    t.done("D19", n, 3)
    x = t.at("2027-03-01T00:00:00")
    t.clock(x, "D19", room=900)
    t.lists({"date": tomorrow}, {}, "D19")
    t.read("D19", "US", "UK", note="the last minutes of February: two empty months")
    t.send("D19", "S", "check", n)
    t.send("D20", "O", "pay", n, 3, at=x + 1, note="the first second of March: three empty months, the page gives no answer")
    t.lists({"date": "2027-03-01", "published": "2027-03-01"}, {}, "D21")
    t.send("D21", "O", "pay", n, 3, note="published since the reading")
    t.read("D21", "US")
    t.both("D22", ("O", "pay", (n, 3), 0), ("S", "read_list", ("US",), 0))
    t.same("D22", n)
    t.send("D22", "O", "give_back", k)
    t.send("D22", "O", "withdraw")
    w = t.send("D22", "C", "withdraw")
    t.money("D22", w)


def lane_freeze(b, p):
    """Freeze, reopening, replacements: four deals on the same stored lists."""
    t = b.lane("freeze", "rehearsal", "COFS", p)
    end = "2027-03-01"
    t.read("Z00", "US", "UK")
    n, m, k, q = (t.deal("Z00", x, TWO, end) for x in ((A, O, M), (B, O2, O2), (C, O, M3), (D, O, M5)))
    for i in (n, k, q):
        t.done("Z00", i, 1)
    t.send("Z01", "O", "propose", m, "OWNER", M2)
    l1, h1 = us(("ship", A), ("company", O2), ("ship", D), date="2026-12-19")
    t.lists(l1, {}, "Z01", h1)
    t.read("Z01", "US")
    t.both("Z01", ("O", "pay", (n, 1), 0), ("S", "check", (n,), 0))
    t.same("Z01", n)
    t.send("Z01", "S", "check", m, note="owner and manager are the same listed company")
    t.send("Z02", "O", "pay", q, 1)
    t.send("Z02", "O", "withdraw")
    t.send("Z03", "C", "agree", m, "OWNER", M2, note="proposed before the freeze")
    t.send("Z03", "C", "propose", m, "OWNER", M2)
    t.send("Z04", "O", "propose", k, "SHIP", A)
    t.send("Z04", "C", "agree", k, "SHIP", A, note="a listed ship as replacement, the deal is active")
    t.same("Z04", k)
    t.send("Z05", "O", "propose", q, "SHIP", X)
    t.send("Z05", "C", "agree", q, "SHIP", X, note="the old ship is still listed")
    t.same("Z05", q)
    l2, h2 = us(("ship", C), date="2026-12-19")
    t.lists(l2, {}, "Z06", h2)
    t.read("Z06", "US")
    t.send("Z06", "O", "check", n, note="the number is gone from a list of the same date")
    t.send("Z06", "O", "check", m)
    t.send("Z07", "C", "propose", q, "SHIP", D)
    t.send("Z07", "O", "agree", q, "SHIP", D, note="back to the ship of the freeze")
    t.send("Z07", "O", "check", q)
    t.same("Z07", q)
    t.send("Z08", "O", "propose", k, "MANAGER", M4)
    t.send("Z08", "C", "agree", k, "MANAGER", M4, note="nobody has checked; the present ship is listed now")
    t.same("Z08", k)
    l3, h3 = us(("ship", C), date="2026-12-20")
    t.lists(l3, {}, "Z09", h3)
    t.read("Z09", "US")
    t.send("Z09", "O", "check", n)
    t.send("Z09", "O", "pay", n, 1)
    t.send("Z09", "O", "check", q)
    t.send("Z10", "O", "propose", m, "MANAGER", M2)
    t.send("Z10", "C", "agree", m, "MANAGER", M2, note="the owner still has the number of the freeze")
    t.send("Z10", "O", "check", m)
    t.same("Z10", m)
    t.send("Z11", "O", "propose", k, "SHIP", E)
    for w, what, v in (("O", "SHIP", E), ("F", "SHIP", E), ("S", "SHIP", E), ("C", "SHIP", " " + E), ("C", "MANAGER", E), ("C", "SHIP", B)):
        t.send("Z11", w, "agree", k, what, v)
    t.send("Z11", "C", "agree", k, "SHIP", E)
    t.send("Z11", "O", "check", k)
    t.send("Z12", "O", "propose", k, "SHIP", C)
    t.send("Z12", "C", "agree", k, "SHIP", C, note="a listed ship in a freeze; the noted clear check must stay")
    t.send("Z12", "O", "propose", k, "END_DATE", "2027-04-01")
    t.send("Z12", "C", "agree", k, "END_DATE", "2027-04-01")
    t.same("Z12", k)
    l4, h4 = us(("ship", C), ("company", M), date="2026-12-21")
    t.lists(l4, {}, "Z13", h4)
    t.read("Z13", "US", who="F")
    t.send("Z13", "S", "check", n, note="another number of the deal is listed between the two clear checks")
    l5, h5 = us(("ship", C), date="2026-12-22")
    t.lists(l5, {}, "Z14", h5)
    t.read("Z14", "US")
    t.send("Z14", "O", "check", n)
    t.same("Z14", n)
    x = (t.first(n) or t.now()) + 86400
    t.clock(x, "Z15", room=900)
    t.send("Z15", "O", "check", n, note="the second clear check needs new readings")
    t.read("Z15", "US", "UK")
    t.send("Z15", "O", "check", n, at=x - 25, note="some seconds less than 24 hours after the first")
    t.same("Z15", n)
    t.send("Z16", "O", "check", n, at=x + 1, note="24 hours and one or two seconds")
    t.send("Z16", "S", "pay", n, 1)
    t.same("Z16", n)
    for i in (m, k, q):
        t.send("Z17", "O", "check", i)
    t.send("Z17", "S", "pay", k, 1, note="the replaced ship is still listed; stated in the README")
    t.send("Z18", "O", "propose", k, "SHIP", C)
    t.send("Z18", "C", "agree", k, "SHIP", C, note="back to the listed ship after the freeze")
    t.same("Z18", k)
    l6, h6 = us(("ship", E), date="2026-12-23")
    t.lists(l6, {}, "Z19", h6)
    t.read("Z19", "US")
    t.lists(l6, {"published": "2026-12-31"}, "Z19", h6)
    t.send("Z19", "O", "propose", q, "SHIP", F)
    t.send("Z19", "C", "agree", q, "SHIP", F, note="the UK list does not count and nothing is listed")
    t.same("Z19", q)
    t.send("Z20", "O", "propose", k, "SHIP", F)
    t.send("Z20", "C", "agree", k, "SHIP", F, note="the UK list does not count and the present ship is listed")
    t.same("Z20", k)
    t.lists(l6, {}, "Z21", h6)
    t.send("Z21", "C", "agree", q, "SHIP", F, note="the proposal of Z19 again, both lists count")
    t.both("Z21", ("S", "pay", (q, 1), 0), ("O", "give_back", (q,), 0))
    t.same("Z21", q)
    for i in (n, m, k):
        t.send("Z22", "O", "give_back", i)
    t.send("Z22", "O", "withdraw")
    w = t.send("Z22", "C", "withdraw")
    t.money("Z22", w)


def lane_time(b, p):
    """Lock after exactly 24 hours, the end date, 7, 30 and 365 days."""
    t = b.lane("time", "rehearsal", "COFS", p)
    t.read("T00", "US", "UK")
    four = [["a", GEN], ["b", 2 * GEN], ["c", 3 * GEN], ["d", 4 * GEN]]
    n = t.deal("T01", CLEAN, four, "2027-01-10")
    m = t.deal("T04", (C, O, M), [["a", GEN], ["b", 2 * GEN], ["c", 3 * GEN]], "2027-01-10")
    day = t.now() // 86400 * 86400
    p1, p2 = t.deal("L01", CLEAN, TWO, "2027-01-20", upto="CLEAR"), t.deal("L02", CLEAN, TWO, "2027-01-20", upto="CLEAR")
    p3, p4 = t.deal("L03", CLEAN, TWO, t.day(day + 86400), upto="ACCEPTED"), t.deal("L04", CLEAN, TWO, "2027-01-20", upto="ACCEPTED")
    t.done("T04", m, 1)
    t.done("T01", n, 1)
    t.done("T01", n, 2)
    t.send("T01", "O", "claim", n, 3)
    x, y = t.m.deals[p1 - 1]["clear_at"] + 86400, t.m.deals[p2 - 1]["clear_at"] + 86400
    t.clock(t.m.kept["US"]["at"] + 86400, "L03", room=400)
    t.send("L03", "S", "check", p3)
    t.send("L04", "S", "check", p4)
    t.send("L01", "C", "lock", p1, value=3 * GEN, at=x - 25, note="some seconds less than 24 hours after the clear check")
    t.send("L02", "C", "lock", p2, value=3 * GEN, at=y + 30, note="30 seconds more than 24 hours")
    t.clock(day + 2 * 86400, "L03")
    t.send("L03", "C", "lock", p3, value=3 * GEN, at=day + 2 * 86400 + 1, note="the first seconds after the end date, a clear check of 4 hours ago")
    t.send("L04", "C", "lock", p4, value=3 * GEN, note="the lists are too old now, the clear check is not")
    t.same("L04", p4)
    t.send("L04", "S", "check", p4)
    week = t.m.deals[n - 1]["stages"][2]["at"] + 604800
    t.clock(week, "T02")
    t.send("T02", "F", "decide", n, 3, True, at=week - 25, note="some seconds less than 7 days")
    t.send("T03", "F", "decide", n, 3, False, at=week + 1, note="7 days")
    c, ch = us(("ship", C), date="2027-01-07", published="2027-01-07")
    t.lists(c, {}, "T04", ch)
    t.read("T04", "US")
    t.send("T04", "S", "check", m, note="the UK list is too old, the US list has the ship")
    end = t.at("2027-01-11T00:00:00")
    t.clock(end, "T05", room=200)
    t.send("T05", "S", "close", n)
    t.send("T07", "O", "claim", n, 3, at=end - 20, note="the last seconds of the end date")
    t.send("T08", "O", "claim", m, 2, at=end + 1, note="the first seconds of the next day")
    t.send("T09", "S", "close", n)
    t.send("T10", "C", "close", m)
    t.send("T11", "C", "propose", n, "END_DATE", "2027-02-01")
    f = t.m.deals[m - 1]["frozen"] + 30 * 86400
    t.clock(f, "T15")
    t.send("T15", "C", "close", m, at=f - 25, note="some seconds less than 30 days after the freeze")
    t.send("T16", "S", "close", m, at=f + 1)
    t.same("T16", m)
    t.clock(end + 30 * 86400, "T17")
    t.send("T17", "C", "close", n, at=end + 30 * 86400 - 25)
    t.send("T18", "S", "close", n, at=end + 30 * 86400 + 1)
    t.send("T19", "C", "close", n)
    t.same("T19", n)
    d = {"date": "2027-02-09", "published": "2027-02-09"}
    t.lists(d, d, "T20")
    t.read("T20", "US", "UK")
    t.send("T20", "O", "pay", n, 1, note="after the end date a done stage can still be paid")
    t.clock(end + 360 * 86400, "T21")
    a, ah = us(("ship", A), date="2028-01-05", published="2028-01-05")
    t.lists(a, {}, "T21", ah)
    t.read("T21", "US")
    t.send("T21", "S", "pay", n, 2, note="listed 360 days after the end date")
    t.clock(end + 365 * 86400, "T22")
    t.send("T22", "C", "close", n, at=end + 365 * 86400 - 25)
    t.send("T23", "S", "close", n, at=end + 365 * 86400 + 1)
    t.same("T23", n)
    for i in (p1, p4):
        t.send("T24", "S", "close", i)
    t.send("T24", "O", "withdraw")
    w = t.send("T24", "C", "withdraw")
    t.money("T24", w)


def lane_money(b, p):
    """Wrong sums, strangers, two deals, two calls at once, stray money, every role, wrong types."""
    t = b.lane("money", "real", "COFS", p)
    for x in ("us", "EU", "", None, True, 1, ["US"], "US ", {"US": 1}):
        t.send("M01", "S", "read_list", x)
    n = t.deal("M02", CLEAN, TWO, "2027-01-20", upto="ACCEPTED")
    m = t.deal("M02", (B, O, M), TWO, "2027-01-20", upto="ACCEPTED")
    for w in "CFS":
        t.send("M03", w, "accept", n, *CLEAN)
    for w, fn, args in (("O", "claim", (n, 1)), ("O", "propose", (n, "SHIP", B)), ("O", "give_back", (n,)), ("C", "close", (n,)), ("O", "pay", (n, 1)), ("S", "decline", (n,))):
        t.send("M03", w, fn, *args, note="before the money is locked")
    t.read("M04", "US", "UK", who="F")
    for i in (n, m):
        t.send("M04", "S", "check", i)
    t.send("M05", "S", "lock", n, value=3 * GEN)
    t.send("M05", "O", "lock", n, value=3 * GEN)
    for v in (3 * GEN - 1, 3 * GEN + 1, 0):
        t.send("M05", "C", "lock", n, value=v)
    for x in (99, 0, True, "1", None, 10 ** 40):
        t.send("M06", "S", "lock", x, value=7)
    t.send("M07", "C", "lock", n, value=3 * GEN)
    t.send("M07", "C", "lock", n, value=3 * GEN, note="a second time")
    t.send("M07", "C", "lock", m, value=3 * GEN)
    t.same("M07", n)
    for w in "CFS":
        t.send("M08", w, "claim", n, 1)
        t.send("M08", w, "give_back", n)
    for x in (True, "1", None, 0, 3, 10 ** 40):
        t.send("M08", "O", "claim", n, x)
    t.send("M08", "O", "claim", n, 2)
    t.send("M09", "O", "claim", n, 1)
    for w in "OFS":
        t.send("M09", w, "answer", n, 1, True)
    for w in "COSF":
        t.send("M09", w, "decide", n, 1, True)
    for x in (1, "true", None):
        t.send("M09", "C", "answer", n, 1, x)
    t.send("M09", "O", "pay", n, 1)
    t.send("M09", "C", "answer", n, 1, True)
    t.send("M10", "O", "pay", m, 1, note="the stage of the other deal is done, not this one")
    t.both("M11", ("O", "pay", (n, 1), 0), ("S", "pay", (n, 1), 0))
    t.same("M11", n)
    t.same("M11", m)
    for what, v in ((True, B), (["SHIP"], B), ("ship", B), ("REFEREE", B), ("SHIP", int(B)), ("SHIP", B[:6] + str((int(B[6]) + 1) % 10)), ("SHIP", A), ("MANAGER", B), ("END_DATE", "2027-01-20"), ("END_DATE", "2029-01-20"), ("END_DATE", "2027-02-30")):
        t.send("M12", "O", "propose", n, what, v)
    for w in "FS":
        t.send("M12", w, "propose", n, "SHIP", B)
    t.send("M13", "F", "withdraw")
    t.send("M13", "C", "withdraw")
    t.send("M13", "C", "withdraw", note="a second time")
    t.send("M14", "O", "give_back", m)
    t.both("M14", ("O", "withdraw", (), 0), ("C", "withdraw", (), 0))
    w = t.send("M14", "S", "withdraw")
    t.same("M14", m)
    t.money("M14", w)
    for case, fn, args in (("M15", "read_list", ["EU"]), ("M16", "check", [n]), ("M17", "lock", [])):
        r = t.send(case, "S", fn, *args, value=GEN, raw=True, note="money sent along with a call that takes none or fails; 'money received = withdrawn + credited + held' must stay true")
        t.money(case, r)
    t.same("M17", n)


def lane_extra(b, p):
    """Added during the run: a hit while the other list was never read, the lock after the list was read again, a second publication on one day, a change with both ships listed, the number 0000001 of attack 1."""
    t = b.lane("extra", "rehearsal", "COFS", p)
    a, ah = us(("ship", A), date="2026-12-19")
    t.lists(a, {}, "E01", ah)
    t.read("E01", "US")
    n = t.deal("E01", CLEAN, TWO, "2027-01-20", upto="ACCEPTED")
    t.send("E01", "S", "check", n, note="listed on the US list, the UK list was never read")
    t.same("E01", n)
    t.lists({"date": "2026-12-20"}, {}, "E02")
    t.read("E02", "US", "UK")
    n = t.deal("E02", CLEAN, TWO, "2027-01-20", upto="CLEAR")
    m = t.deal("E03", CLEAN, TWO, "2027-01-20", upto="CLEAR")
    k = t.deal("E04", (B, O, M), TWO, "2027-01-20")
    t.done("E04", k, 1)
    z = t.deal("E05", (C, "0000001", M), TWO, "2027-01-20", upto="ACCEPTED")
    t.send("E05", "S", "check", z, note="attack 1, R22: a web address made this number a hit")
    for number in ("7640378", "9207391"):
        t.send("E06", "C", "offer", t.a["O"], t.a["F"], A, number, M, TWO, "2027-01-20", note="printed with the letters IMO in a company's entry (UK DPR0181, US 51029), but not a right company number: it can not be typed")
    l, h = us(("ship", A), ("ship", X), date="2026-12-21")
    t.lists(l, {}, "E02", h)
    t.read("E02", "US")
    t.send("E02", "C", "lock", n, value=3 * GEN, note="the list that the contract has now shows the ship; the clear check was made before")
    t.send("E03", "C", "lock", m, value=3 * GEN)
    t.done("E02", n, 1)
    t.send("E02", "O", "pay", n, 1)
    t.same("E02", n)
    t.send("E03", "O", "propose", m, "SHIP", X)
    t.send("E03", "C", "agree", m, "SHIP", X, note="the present ship and the new one are both listed")
    t.same("E03", m)
    l = {"date": "2026-12-21", "published": "2026-12-21T15:30:00 "}
    t.lists(l, {}, "E04")
    t.read("E04", "US", note="a second publication on 21 December: the page shows it, the server still gives the first file of that day")
    t.send("E04", "S", "pay", k, 1, note="S: suppose that the second publication lists ship B: the page and the day fit, so the older file counts as the latest for up to 24 hours")
    t.same("E04", k)


def lane_extra2(b, p):
    """Added: L03 and D20 again. Both calls reached Studio one second too early (23:59:59), so the other side of the limit had not been tried live."""
    t = b.lane("extra2", "rehearsal", "COFS", p)
    t.read("L05", "US", "UK")
    day = t.now() // 86400 * 86400
    n = t.deal("L05", CLEAN, TWO, t.day(day + 86400), upto="CLEAR")
    t.clock(t.m.deals[n - 1]["clear_at"] + 80000, "L05", room=0)
    t.send("L05", "S", "check", n, note="clear once more, a few hours before the end date passes")
    t.clock(day + 2 * 86400, "L05", room=0)
    t.send("L05", "C", "lock", n, value=3 * GEN, at=day + 2 * 86400 + 8, note="the first seconds after the end date, a clear check of a few hours ago")
    t.same("L05", n)
    w = t.send("L05", "C", "withdraw")
    m = t.deal("D25", CLEAN, TWO, "2027-06-01", upto="ACCEPTED")
    x = t.at("2027-03-01T00:00:00")
    t.clock(x, "D25", room=300)
    t.read("D25", "US", note="the last minutes of February")
    t.send("D25", "S", "check", m, at=x + 8, note="the first seconds of March: the page of the US list gives no answer, the UK list is too old")
    t.read("D25", "US", note="nor can the list be read now")
    t.kept("D25")
    t.money("L05", w)


LANES = {"voyage": lane_voyage, "real": lane_real, "money": lane_money, "forms": lane_forms, "dates": lane_dates, "freeze": lane_freeze, "time": lane_time, "extra": lane_extra, "extra2": lane_extra2}


def table(plan):
    _old.LANES = LANES
    return _table(plan)
