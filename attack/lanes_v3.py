"""All cases of the third attack, as calls. What each call must answer comes from model_v3.py (the rules); what the lists contain is written here by hand, or found by my own reader of the real files (P1)."""
from attack_v1 import GEN  # noqa: F401
from lanes import A, B, C, E, M, M2, M3, O, firm, next_firm, next_ship, ship, table as _table  # noqa: F401
import lanes as _old

# invented numbers, on neither list (checked against P1 before the first live lane)
D, X, F = ship("932260"), ship("981212"), ship("917730")
O2, M4, M5, M6 = firm("600333"), firm("600444"), firm("600555"), firm("600666")
ZF = firm("031006")                                                              # a company number with a zero in front
CLEAN = (A, O, M)
TWO = [["a", GEN], ["b", 2 * GEN]]
LATER = "2027-01-20"


def okf(n):
    return firm(n[:6]) == n


def oks(n):
    return ship(n[:6]) == n and n[0] != "0"


def both_kinds(start, skip=0):
    """A number that is right as a ship number and as a company number."""
    return [n for n in (ship(str(k)) for k in range(start, start + 400)) if okf(n)][skip]


def ship_only(start):
    return next(n for n in (ship(str(k)) for k in range(start, start + 50)) if not okf(n))


def firm_only(start):
    return next(n for n in (firm(str(k)) for k in range(start, start + 50)) if not oks(n))


# for the plan and the offline run; the live run takes the numbers that P1 finds: always the largest that fits
UK16 = ["0427410", "1790183", "5145892", "5342883", "5571322", "5676084", "5787684", "5878561", "5905801", "5936312", "5954061", "5963351", "5982254", "5985863", "5987860", "5988369"]
EXAMPLE = {"US_ONLY": ship("991000"), "UK_ONLY": "9274434", "BOTH": "7303803", "FIRM": firm("641000"), "ZERO_FIRM": "0012961", "SHIP_AS_FIRM": both_kinds(985000), "FIRM_AS_SHIP": both_kinds(960000), "UK_FIRMS": UK16, "STORY_SHIP": "9333591",
           "DPR_SHIPS": ["8606173", "8909575", "8916293", "9041552", "8330815", "7640378", "7937317", "8018900"], "EIGHT": "6348960", "BARE_FIRM": "5344160", "BOOKS": None}


def listed(p):
    if p.get("BOOKS"):
        return {(a, b): set(v) for a, x in p["BOOKS"].items() for b, v in x.items()}
    z = lambda *n: {x.lstrip("0") for x in n}
    return {("US", "ship"): z(p["US_ONLY"], p["BOTH"], p["SHIP_AS_FIRM"], *p["DPR_SHIPS"]), ("UK", "ship"): z(p["UK_ONLY"], p["BOTH"], p["STORY_SHIP"], *p["DPR_SHIPS"]), ("US", "company"): z(p["FIRM"], p["FIRM_AS_SHIP"], p["ZERO_FIRM"]), ("UK", "company"): z(*p["UK_FIRMS"])}


_old.listed = listed


def us(*entries, **more):
    """The switch for the US list with these invented entries, ("ship" or "company", number), and what the rules find in them."""
    add = [["Vessel" if k == "ship" else "Entity", "IMO " + n] for k, n in entries]
    return dict(more, **({"add": add} if add else {})), [("US", k, n, str(99000001 + i)) for i, (k, n) in enumerate(entries)]


def uk(*entries, **more):
    """The same for the UK list. A company's number stands in OtherInformation."""
    add = [["Ship", n] if k == "ship" else ["Entity", _u("OtherInformation", f"IMO NUMBER: {n}.")] for k, n in entries]
    return dict(more, **({"add": add} if add else {})), [("UK", k, n, f"TEST{i + 1:04d}") for i, (k, n) in enumerate(entries)]


OTHER = "x</idNumber></id><id><uid>2</uid><idType>{t}</idType><idNumber>{v}"
REM = "x</idNumber></id></idList><{t}>{v}</{e}><idList><id><idNumber>y"
UK_OTHER = "x</IMONumber><{t}>{v}</{e}><IMONumber>"


def _o(t, v):
    return OTHER.replace("{t}", t).replace("{v}", v)


def _r(t, v):
    return REM.replace("{t}", t).replace("{v}", v).replace("{e}", t.split()[0])


def _u(t, v):
    return UK_OTHER.replace("{t}", t).replace("{v}", v).replace("{e}", t.split()[0])


# kind of entry, text of the number field, books in which the rules put {n} (s ship, c company), the same for {m}, remark.
# {n} a number, {a}{b} its first three and last four digits, {1}..{7} its digits, {w} in wide digits, {r} in Arabic digits, {z} without its zeros, {m} {c} {d} a second number.
# first word of the remark: SHIP / FIRM / BOTH / ZERO / ZERO2: what kind of number {n} is, if not the one of the entry. S: a reader who sees the entry would say yes, the rules say no (section 2 or 10 names the limit).
FULL = "\uff10\uff11\uff12\uff13\uff14\uff15\uff16\uff17\uff18\uff19"
ARAB = "\u0660\u0661\u0662\u0663\u0664\u0665\u0666\u0667\u0668\u0669"
US_FORMS = [
    ("Vessel", "IMO {n}", "s", "", ""), ("Vessel", "{a} {b}", "s", "", ""), ("Vessel", "{1}.{2}{3}{4}.{5}{6}{7}", "s", "", ""), ("Vessel", "{1} {2} {3} {4} {5} {6} {7}", "s", "", ""), ("Vessel", "2 {a} {b}", "s", "", "a longer chain"),
    ("Vessel", "{a} - {b}", "s", "", "three signs"), ("Vessel", "{a} -- {b}", "", "", "S: four signs"), ("Vessel", "{a}_{b}", "s", "", ""), ("Vessel", "{a}x{b}", "", "", "S: a letter between"), ("Vessel", "{a}\u00e9{b}", "s", "", "not a letter A-Z"),
    ("Vessel", "{w}", "s", "", "wide digits"), ("Vessel", "IMO {r}", "", "", "S: Arabic digits"), ("Vessel", "{a}&#8239;{b}", "s", "", ""), ("Vessel", "{a}&amp;nbsp;{b}", "", "", "S: resolved once only"), ("Vessel", "00{n}", "s", "", "zeros in front"),
    ("Vessel", "{n}0", "", "", "eight digits"), ("Vessel", "{1}{2}{3}{4}{5}{6}", "", "", "S: the last digit is missing"), ("Vessel", _o("MMSI", "I.M.O. {n}"), "s", "", ""), ("Vessel", _o("Other", "I. M. O. {n}"), "", "", "S"), ("Vessel", _o("Other", "VesselIMO: {n}"), "s", "", ""),
    ("Vessel", _o("Other", "shipownerIMO {n}"), "s", "", "two words"), ("Vessel", _o("Other", "FlagshipIMO {n}"), "", "", "S: a letter before SHIP"), ("Vessel", _o("Other", "LR/IMO {n}"), "s", "", ""), ("Vessel", _o("Other", "LRIMO {n}"), "", "", "S"),
    ("Vessel", _o("Other", "IMOs {n}, {m}"), "s", "s", ""), ("Vessel", _o("VesselIMO", "{n}"), "s", "", "the word stands in the type"), ("Vessel", _o("vessel  registration IDENTIFICATION ", "{n}"), "s", "", ""), ("Vessel", _o("Vessel Registration Identification No.", "{n}"), "", "", "S: another type"),
    ("Vessel", _o("<b>Vessel</b> Registration Identification", "{n}"), "s", "", ""), ("Vessel", _o("IMO Number", "<num>{n}</num>"), "s", "", "a tag inside the number"), ("Vessel", _o("Vessel Registration Identification", "{n}</idNumber><idNumber>{m}"), "s", "s", "two numbers in one id"),
    ("Vessel", _r("remarks", "(vessel) IMO<br/>{n}"), "s", "", ""), ("Vessel", _r("remarks", "IMO <!-- {m} --> {n}"), "s", "", "the second stands in a note"), ("Vessel", _r("imoNo", "{n}"), "s", "", "name of the field"), ("Vessel", _r("remarks", "IMO <u>{a}</u>{b}"), "s", "", ""),
    ("Vessel", _r('remarks x="1"', "IMO {a}<x/>{b}"), "s", "", ""), ("Vessel", _r("remarks", "IMO <y>{n}</y>"), "", "", "S: letters and number in two fields"), ("Vessel", _r("remarks", "IMO {n}<y>z</y>"), "", "", "S: another tag inside the field"), ("Vessel", "x</idNumber></id><id><idNumber>IMO {n}", "s", "", "no type"),
    ("Vessel", _r("remarks", "Managed by IMO {n}"), "", "", "FIRM: a company number in a ship's entry (section 10)"), ("Aircraft", "IMO {n}", "", "", "SHIP: an aircraft"),
    ("Entity", "IMO {n}", "c", "", ""), ("Entity", "IMO {z}", "c", "", "ZERO: six digits, the zero is lost"), ("Entity", "IMO {z}", "", "", "ZERO2: S: five digits, two zeros are lost"), ("Entity", "IMO {n}", "s", "", "SHIP: a ship in a company's entry"), ("Entity", "IMO {n}", "c", "", "BOTH: S: taken for a company only (section 10)"),
    ("Entity", _o("CompanyIMO", "{n}"), "c", "", ""), ("Entity", _o("Registration Number", "managerIMO {a} {b}; {m}"), "c", "c", ""), ("Entity", _o("Registration Number", "OperatorsIMO {n}"), "", "", "S"), ("Entity", "{n}", "", "", "S: the type for ships, in a company's entry, without IMO"), ("Individual", _o("Tax ID No.", "{n} (IMO)"), "c", "", ""),
    ("Entity", _r("remarks", "Attacked the ship (IMO {n})."), "s", "", "SHIP: named only as a victim; the README states it"), ("Entity", _r("title", "Tel. {m}, company IMO {n}"), "c", "c", "all right numbers of the text")]
UK_FORMS = [
    ("Ship", "{n}", "s", "", ""), ("Ship", "{a} {b}", "s", "", ""), ("Ship", 'x</IMONumber><IMONumber type="a">{n}', "s", "", "an attribute"), ("Ship", "<b>{n}</b> / {m}", "s", "s", ""), ("Ship", _u("OtherInformation", "Formerly IMO {n}."), "s", "", ""), ("Ship", _u("UKStatementofReasons", "Met the ship IMO {n}."), "", "", "the story of a ship (section 2)"),
    ("Ship", _u("CurrentOwnerOperator", "x (IMO {n})"), "", "", "FIRM: a company number in a ship's entry (section 10)"),
    ("Entity", _u("UKStatementofReasons", "The company (IMO number {n}) runs ships."), "c", "", ""), ("Entity", _u("UKStatementofReasons", "It attacked the ship x (IMO {n})."), "s", "", "SHIP: named only as a victim"), ("Entity", _u("CompanyIMONumber", "{n}"), "c", "", ""), ("Entity", _u("companyimonumber", "{a}-{b}"), "c", "", ""),
    ("Entity", "{n}", "sc", "", "BOTH"), ("Entity", "{n}", "c", "", ""), ("Entity", "{n}", "s", "", "SHIP"), ("Entity", _u("OtherInformation", "IMO {n}"), "c", "", "BOTH: S: taken for a company only (section 10)"), ("Entity", _u('OtherInformation lang="en"', "IMO {n}"), "c", "", ""), ("Entity", _u("OtherInformation", "Company IMO<br/>{n}"), "c", "", ""),
    ("Entity", _u("OtherInformation", "IMO&lt;br/&gt;{n}"), "c", "", ""), ("Entity", _u("OtherInformation", "IMO: {a}&#x2011;{b}"), "c", "", ""), ("Entity", _u("Details", "<Type>IMO</Type><Number>{n}</Number>"), "", "", "S: two fields (section 10)"), ("Entity", _u("OtherInformation", "IMO NUMBER: {m}. Formerly {n}."), "c", "c", ""),
    ("Entity", _u("BusinessRegistrationNumber", "{n}"), "", "", "without the letters IMO"), ("Entity", _u("OtherInformation", "\u0406\u041c\u041e {n}"), "", "", "S: Cyrillic letters (section 10)"), ("Entity", _u("OtherInformation", "\uff29\uff2d\uff2f {n}"), "c", "", "wide letters"), ("Entity", _u("OtherInformation", "I&#8203;MO {n}"), "", "", "S: an unseen sign inside IMO"),
    ("Individual", _u("OtherInformation", "imo-no.{n}"), "c", "", ""), ("Individual", _u("Position", "Director of x, OWNERIMO {n}"), "c", "", ""), ("Entity", _u("OtherInformation", "IMO {a} {5}{6}{4}{7}"), "", "", "digits exchanged")]


def forms(rows, name, base):
    """Every form with its own invented numbers: the switch, what the rules find, and what must stand in the stored list."""
    add, hits, seen, own = [], [], [], []
    for i, (kind, text, first, second, remark) in enumerate(rows):
        word = remark.split(":")[0].split(" ")[0]
        of_ship = kind in ("Vessel", "Ship")
        k = base + 7 * i
        n = {"SHIP": lambda: ship_only(k), "FIRM": lambda: firm_only(k), "BOTH": lambda: both_kinds(k * 1 + 40000), "ZERO": lambda: firm("0" + str(k)[1:]), "ZERO2": lambda: firm("00" + str(k)[2:])}.get(word, lambda: ship_only(k) if of_ship else firm_only(k))()
        m = ship_only(k + 3000) if of_ship else firm_only(k + 3000)
        for a, v in [("{n}", n), ("{m}", m), ("{a}", n[:3]), ("{b}", n[3:]), ("{c}", m[:3]), ("{d}", m[3:]), ("{z}", n.lstrip("0")), ("{w}", "".join(FULL[int(c)] for c in n)), ("{r}", "".join(ARAB[int(c)] for c in n))] + [("{%d}" % (j + 1), n[j]) for j in range(7)]:
            text = text.replace(a, v)
        add.append([kind, text])
        e = str(99000001 + i) if name == "US" else f"TEST{i + 1:04d}"
        for number, books in ((n, first), (m, second)):
            for letter, book in (("s", "ship"), ("c", "company")):
                seen.append((name, book, number, e if letter in books else None))
                if letter in books:
                    hits.append((name, book, number, e))
        own.append((n, first, remark))
    return add, hits, seen, own


def at(rows, own, word):
    return next(x[0] for r, x in zip(rows, own) if word in r[1] or word in r[4])


def lane_voyage(b, p):
    """The README's own voyage, step by step, with an open proposal at the last payment; then the stored lists against my own reading of the real files."""
    t = b.lane("voyage", "real", "COFS", p)
    n = t.deal("V01", CLEAN, [["signing", GEN], ["loading", 2 * GEN], ["delivery", 3 * GEN]], LATER, upto="ACCEPTED")
    t.send("V02", "O", "check", n, note="no list has ever been read")
    t.kept("V02")
    t.both("V03", ("F", "read_list", ("US",), 0), ("S", "check", (n,), 0))
    t.send("V03", "S", "check", n, note="only the US list has been read")
    t.read("V01", "UK")
    t.record("V01", t.send("V01", "S", "check", n))
    t.send("V01", "C", "lock", n, value=6 * GEN)
    t.done("V01", n, 1)
    t.send("V01", "S", "pay", n, 1)
    t.send("V01", "O", "claim", n, 2)
    t.send("V01", "C", "answer", n, 2, False)
    t.send("V01", "F", "decide", n, 2, True)
    t.send("V01", "O", "pay", n, 2)
    t.done("V01", n, 3)
    t.send("V04", "O", "propose", n, "END_DATE", "2027-02-01")
    t.send("V01", "C", "pay", n, 3, note="V04: with an open proposal")
    t.same("V04", n)
    t.send("V04", "C", "agree", n, "END_DATE", "2027-02-01", note="the deal is closed")
    t.kept("V05", whole=True)
    w = t.send("V01", "O", "withdraw")
    t.money("V01", w)


def lane_real(b, p):
    """All 16 companies of the UK list as owner and manager, ships of entry DPR0181, other real listed numbers, numbers next to them, and the limits that the README states."""
    t = b.lane("real", "real", "COFS", p)
    t.read("N00", "US", "UK", who="C")
    f = list(p["UK_FIRMS"]) + [p["UK_FIRMS"][0]] * (len(p["UK_FIRMS"]) % 2)
    for i in range(0, len(f), 2):
        case, s = f"N{i // 2 + 1:02d}", p["DPR_SHIPS"][i // 2] if i // 2 < len(p["DPR_SHIPS"]) else A
        n = t.deal(case, (s, f[i], f[i + 1]), TWO, LATER, upto="ACCEPTED")
        r = t.send(case, "S", "check", n, note="the ship stands in the entry of a listed company (DPR0181), the companies in their own entries of the UK list")
        if i in (0, 14):
            t.record(case, r)
    t.kept("N08", *[("UK", "ship", s, "DPR0181") for s in p.get("DPR_ALL", [])])
    for case, x in (("N10", (p["US_ONLY"], O, M)), ("N11", (p["UK_ONLY"], O, M)), ("N12", (p["BOTH"], p["FIRM"], p["ZERO_FIRM"])), ("N13", (p["STORY_SHIP"], O, M))):
        n = t.deal(case, x, TWO, LATER, upto="ACCEPTED")
        t.send(case, "S", "check", n)
        if case == "N11":
            t.send(case, "C", "lock", n, value=3 * GEN)
            t.same(case, n)
    k = t.deal("N14", (p["FIRM_AS_SHIP"], p["SHIP_AS_FIRM"], next_firm(p["FIRM"])), TWO, LATER)
    t.done("N14", k, 1)
    t.send("N14", "S", "pay", k, 1, note="the digits of a listed company as a ship, of a listed ship as a company, and one digit beside a listed company")
    q = t.deal("N15", (next_ship(p["BOTH"]), p["EIGHT"], p["BARE_FIRM"]), TWO, LATER)
    t.done("N15", q, 1)
    t.send("N15", "S", "pay", q, 1, note="owner: seven digits of a number that US entry 52330 prints with eight; manager: a number that a UK entry prints without the letters IMO. The README states both limits")
    for case, by, other, what, v in (("N16", "O", "C", "SHIP", p["DPR_SHIPS"][0]), ("N17", "C", "O", "MANAGER", p["UK_FIRMS"][1]), ("N18", "O", "C", "OWNER", p["ZERO_FIRM"]), ("N19", "C", "O", "SHIP", next_ship(p["US_ONLY"]))):
        t.send(case, by, "propose", k, what, v)
        t.send(case, other, "agree", k, what, v)
    t.same("N19", k)
    for i in (k, q):
        t.send("N20", "O", "give_back", i)
    t.send("N20", "O", "withdraw")
    w = t.send("N20", "C", "withdraw")
    t.money("N20", w)


def lane_year(b, p):
    """The real turn of the year on the unchanged contract: the Treasury's index of 2027/01 is new and empty (or not there)."""
    t = b.lane("year", "real", "COFSGHIJ", p)
    t.read("Y00", "US", "UK", who="C")
    n = t.deal("Y01", CLEAN, [["a", GEN], ["b", GEN], ["c", GEN], ["d", GEN]], LATER)
    for i in (1, 2, 3, 4):
        t.done("Y01", n, i)
    k = t.deal("Y02", (B, O, M), TWO, LATER, upto="CLEAR")
    h = t.deal("Y03", (p["US_ONLY"], O, M), TWO, LATER, upto="ACCEPTED")
    x = t.at("2027-01-01T00:00:00")
    offer = lambda end: (t.a["O"], t.a["F"], B, O, M, [["a", 1], ["b", 2]], end)
    t.burst("Y04", ("S", "pay", (n, 1), 0, x - 4), ("G", "offer", offer("2027-01-01"), 0, x - 6), ("I", "offer", offer("2028-12-31"), 0, x - 5), ("H", "offer", offer("2027-01-01"), 0, x + 4), ("J", "offer", offer("2028-12-31"), 0, x + 9), ("O", "pay", (n, 2), 0, x + 3),
            note="the last seconds of 2026 and the first of 2027")
    t.same("Y04", n)
    t.send("Y05", "F", "read_list", "US", note="the first reading of the new year")
    t.send("Y06", "S", "check", h, note="a ship on the US list, in the new year")
    t.send("Y07", "C", "lock", k, value=3 * GEN, note="a clear check of last year, less than 24 hours old")
    t.send("Y08", "O", "pay", n, 3, note="on the list that was read in the new year")
    t.read("Y09", "UK")
    t.kept("Y09", ("US", "ship", A, None))
    t.done("Y10", k, 1)
    t.send("Y10", "S", "pay", k, 1)
    t.send("Y11", "O", "pay", n, 4, note="half an hour or so into the new year")
    t.same("Y11", n)
    t.send("Y12", "O", "give_back", k)
    t.send("Y12", "C", "withdraw")
    w = t.send("Y12", "O", "withdraw")
    t.money("Y12", w)


def lane_forms(b, p):
    """Every form of a number in section 2 and its neighbours just outside it, all in one reading of each list, each with its own number; then lists that break a line of the table."""
    t = b.lane("forms", "rehearsal", "COFS", p)
    ua, uh, us_seen, un = forms(US_FORMS, "US", 210100)
    ka, kh, uk_seen, kn = forms(UK_FORMS, "UK", 230500)
    t.lists({"add": ua}, {"add": ka}, "F01", uh + kh)
    t.read("F01", "US", "UK")
    t.kept("F01", *us_seen, *uk_seen)
    u, k = (lambda w: at(US_FORMS, un, w)), (lambda w: at(UK_FORMS, kn, w))
    for case, x, note in (("F02", (u("VesselIMO: "), k("(IMO number"), k("CompanyIMONumber")), "attack 2, F04: all three were paid"), ("F03", (u("vessel  registration"), u("CompanyIMO"), k("IMO<br/>")), "attack 2, F05: all three were paid"),
                          ("F04", (k("BOTH"), u("ZERO:"), k("companyimonumber")), "a number right for both kinds in IMONumber of a company"), ("F05", (u("SHIP: a ship"), u("managerIMO"), k("wide letters")), "attack 2, F08: a ship in the entry of a listed company"),
                          ("F06", (u("Attacked"), O, M), "a ship named only as a victim: it is stopped, the README states it"), ("F07", (k("It attacked"), O, k("OWNERIMO")), "the same on the UK list")):
        n = t.deal(case, x, TWO, LATER, upto="ACCEPTED")
        t.send(case, "S", "check", n, note=note)
    for case, x, note in (("F08", (u("four signs"), u("OperatorsIMO"), k("Cyrillic")), "S, but section 2 or 10 names it: just outside the forms"), ("F09", (u("BOTH:"), u("ZERO2"), k("two fields")), "S, but section 2 or 10 names it: ship right for both kinds in a US company's entry; five digits; two fields")):
        n = t.deal(case, x, TWO, LATER)
        t.done(case, n, 1)
        t.send(case, "S", "pay", n, 1, note=note)
        t.same(case, n)
    keep = [("US", "ship", un[0][0], "99000001"), ("UK", "ship", kn[0][0], "TEST0001")]
    # broken lists: the ones that are there must stay
    for case, entry, note in (("F12", [["Vessel", "IMO " + A + '</idNumber></id></idList><sdnType>Vessel</sdnType><idList><id><idNumber>']], "an entry with two kinds"),
                              ("F13", [["Vessel", "none"]] * 69, "69 more ships without a number: 82 of 1,625, more than 1 in 20")):
        t.lists({"add": entry, "date": "2026-12-31"}, {}, case)
        t.m.lists["US"]["broken"] = True
        t.read(case, "US", note=note)
    t.kept("F13", *us_seen, *uk_seen)
    t.lists({"add": [["Vessel", "none"]] * 68 + [["Vessel", "IMO " + D]], "date": "2026-12-31"}, {"add": [["Ship", "none"]] * 36}, "F14", [("US", "ship", D, "99000069")])
    t.read("F14", "US", note="68 more ships without a number: 81 of 1,625 are not more than 1 in 20")
    t.m.lists["UK"]["broken"] = True
    t.read("F15", "UK", note="36 more UK ships without a number: 37 of 730")
    t.kept("F15", ("US", "ship", D, "99000069"), ("US", "ship", un[0][0], None), keep[1])
    n = t.deal("F16", (u("(vessel) IMO<br/>"), O, M), TWO, LATER, upto="ACCEPTED")
    t.send("F16", "S", "check", n, note="this ship stood on the list of F01 that is no longer the stored one")
    t.send("F17", "O", "give_back", n - 1)
    t.send("F17", "O", "give_back", n - 2)
    w = t.send("F17", "C", "withdraw")
    t.money("F17", w)


def lane_dates(b, p):
    """When a stored list counts: never read, refused readings, page changed, 24 hours to the second, turn of the year, strangers who read while a deal is frozen."""
    t = b.lane("dates", "rehearsal", "COFSGHIJ", p)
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
    for case, sw, note in (("D04", {"date": "2026-12-17"}, "older than the index"), ("D05", {"date": later}, "from the day after tomorrow"), ("D06", {"missing": True}, "does not come"), ("D07", {"published": "garbage", "missing": True, "half": True}, "the page is read first: INDEX, not FETCH"),
                           ("D08", {"published": today, "date": "2026-12-18"}, "the index is newer than the file")):
        t.lists(dict(add, **sw), {}, case, hits)
        t.read(case, "US", note=note + "; refused, and the list that was there must stay")
    t.kept("D08", ("US", "ship", A, None))
    t.lists(dict(add, published="garbage"), {}, "D09", hits)
    t.send("D09", "O", "pay", n, 1, note="the Treasury's page can not be read now")
    t.lists(add, {"half": True}, "D10", hits)
    t.read("D10", "UK")
    t.send("D10", "O", "pay", n, 1, note="after six refused readings the lists of before still count. The README says: 'Nothing is paid then until a list can be read again'")
    t.lists(dict(add, published="2026-12-18"), {}, "D11", hits)
    t.send("D11", "O", "pay", n, 2, note="published again on the same day, at another time")
    t.lists({}, {"published": "2026-12-30"}, "D12")
    t.send("D12", "S", "check", n, note="the same for the UK list")
    tomorrow = t.day(t.now() + 86400)
    c, ch = us(("ship", C), date=tomorrow)
    t.lists(c, {}, "D13", ch)
    t.read("D13", "US", note="dated tomorrow, that is allowed")
    t.lists(c, {"published": "2026-12-30"}, "D14", ch)
    t.send("D14", "O", "pay", k, 1, note="a hit on the US list, the UK list does not count")
    t.send("D14", "O", "pay", n, 2, note="no hit, the UK list does not count")
    t.lists({"date": today}, {}, "D15")
    t.read("D15", "US", who="J", note="a stranger asks while a deal is frozen; the file is a day older than the list of before")
    t.kept("D15", ("US", "ship", C, "99000001"))
    t.send("D15", "S", "check", k, note="still a hit")
    t.same("D15", k)
    x = t.m.kept["UK"]["at"] + 86400
    t.clock(x, "D16", room=200)
    t.burst("D16", *[(w, "check", (n,), 0, x + i) for w, i in zip("SCFGHI", (-3, -1, 0, 1, 2, 5))], note="24 hours after the reading of the UK list, to the second")
    t.send("D17", "S", "check", k, note="a hit on the US list, the UK list is too old")
    t.same("D17", n)
    t.lists({"date": tomorrow}, {}, "D18")
    t.read("D18", "US", "UK", note="January 2027: the real index of this month is empty")
    t.send("D18", "O", "pay", n, 2)
    t.done("D19", n, 3)
    x = t.at("2027-03-01T00:00:00")
    t.clock(x, "D19", room=900)
    t.lists({"date": tomorrow}, {}, "D19")
    t.read("D19", "US", "UK", note="the last minutes of February: two empty months")
    t.burst("D20", *[(w, "check", (n,), 0, x + i) for w, i in zip("SCFGH", (-3, -1, 0, 1, 4))], note="midnight before March: from then on three empty months, the page gives no answer")
    t.lists({"date": "2027-03-01", "published": "2027-03-01"}, {}, "D21")
    t.send("D21", "O", "pay", n, 3, note="published since the reading")
    t.read("D21", "US")
    t.both("D22", ("O", "pay", (n, 3), 0), ("S", "read_list", ("US",), 0))
    t.same("D22", n)
    t.send("D22", "O", "give_back", k)
    t.send("D22", "O", "withdraw")
    w = t.send("D22", "C", "withdraw")
    t.money("D22", w)


def lane_lock(b, p):
    """The lock looks at the lists that are stored: a new reading that lists a number, one that lists nothing, a list that does not count any more, a reading at the same moment."""
    t = b.lane("lock", "rehearsal", "COFSG", p)
    t.read("K00", "US", "UK")
    d1, d2, d3, d4, d5 = (t.deal("K00", x, TWO, LATER, upto="CLEAR") for x in ((A, O, M), (B, O, ZF), (C, O2, M), (D, O, M3), (X, O, M5)))
    l, h = us(("ship", A), ("company", ZF), date="2026-12-19")
    l["add"][1][1] = "IMO " + ZF.lstrip("0")
    t.lists(l, {}, "K01", h)
    t.read("K01", "US")
    t.send("K01", "C", "lock", d1, value=3 * GEN, note="the ship is on the new list; the clear check was made before")
    t.send("K02", "C", "lock", d2, value=3 * GEN, note="the manager is on the new list, printed without its zero")
    t.send("K03", "C", "lock", d3, value=3 * GEN, note="a list was read again and has none of the numbers")
    t.same("K03", d3)
    t.send("K04", "C", "lock", d1, value=1, note="a wrong sum and a listed ship")
    t.lists(dict(l, published="2026-12-31"), {}, "K05", h)
    t.send("K05", "C", "lock", d1, value=3 * GEN, note="published again: the stored list does not count, but it has the ship")
    t.send("K05", "S", "check", d1, note="no list that counts has the ship: not read, nothing is stored")
    t.same("K05", d1)
    t.send("K06", "C", "lock", d4, value=3 * GEN, note="published again and not read yet: the lock goes through, section 10 states it")
    t.lists({"date": "2026-12-20"}, {}, "K07")
    t.read("K07", "US")
    t.send("K07", "C", "lock", d1, value=3 * GEN, note="a newer list without the ship was read; the clear check of before is still younger than 24 hours")
    t.same("K07", d1)
    t.send("K08", "C", "lock", d2, value=3 * GEN)
    t.send("K08", "C", "lock", d2, value=3 * GEN, note="a second time")
    v, vh = uk(("company", M5), date="2026-12-31")
    t.lists({"date": "2026-12-20"}, v, "K09", vh)
    t.both("K09", ("C", "lock", (d5,), 3 * GEN), ("S", "read_list", ("UK",), 0))
    t.same("K09", d5)
    e1, e2 = t.deal("K10", (X, O, M6), TWO, LATER, upto="CLEAR"), t.deal("K10", (X, O, M4), TWO, LATER, upto="CLEAR")
    e3 = t.deal("K10", (X, O, M5), TWO, LATER, upto="ACCEPTED")
    t.send("K10", "S", "check", e3, note="the manager is on the UK list now")
    t.send("K10", "C", "lock", e3, value=3 * GEN, note="the deal is refused for good")
    y = t.m.deals[e1 - 1]["clear_at"] + 86400
    t.clock(y, "K11", room=200)
    t.send("K11", "C", "lock", e1, value=3 * GEN, at=y - 3, note="about 24 hours after the clear check; the lists are too old, but have none of the numbers")
    t.send("K12", "C", "lock", e2, value=3 * GEN, at=t.m.deals[e2 - 1]["clear_at"] + 86400 + 6, note="some seconds more than 24 hours after the clear check")
    for i in (d1, d2, d3, d4, d5, e1):
        t.send("K13", "O", "give_back", i)
    t.send("K13", "C", "withdraw")
    w = t.send("K13", "S", "withdraw")
    t.money("K13", w)


def lane_freeze(b, p):
    """Freeze, reopening, replacements: five deals on the same stored lists."""
    t = b.lane("freeze", "rehearsal", "COFSG", p)
    end = "2027-03-01"
    t.read("Z00", "US", "UK")
    n, m, k, q, s = (t.deal("Z00", x, TWO, end) for x in ((A, O, M), (B, O2, O2), (C, O, M3), (D, O, M5), (F, O, M6)))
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
    t.send("Z03", "C", "agree", m, "OWNER", M2, note="proposed before the freeze")
    t.send("Z03", "C", "propose", m, "OWNER", M2)
    t.send("Z04", "O", "propose", k, "SHIP", A)
    t.send("Z04", "C", "agree", k, "SHIP", A, note="a listed ship as replacement, the deal is active")
    t.same("Z04", k)
    t.lists(l1, {"published": "2026-12-31"}, "Z05", h1)
    t.send("Z05", "O", "propose", q, "SHIP", X)
    t.send("Z05", "C", "agree", q, "SHIP", X, note="frozen, the old ship is a hit, the new one is on no list that counts, the UK list does not count: refused, and nothing at all may be stored")
    t.same("Z05", q)
    t.lists(l1, {}, "Z06", h1)
    t.send("Z06", "C", "agree", q, "SHIP", X, note="the same proposal, both lists count; the old ship is still listed")
    t.same("Z06", q)
    l2, h2 = us(("ship", C), date="2026-12-19")
    t.lists(l2, {}, "Z07", h2)
    t.read("Z07", "US", who="G", note="a stranger asks while deals are frozen")
    t.send("Z07", "O", "check", n, note="the number is gone from a list of the same date")
    t.send("Z07", "O", "check", m)
    t.send("Z08", "C", "propose", q, "SHIP", D)
    t.send("Z08", "O", "agree", q, "SHIP", D, note="back to the ship of the freeze")
    t.send("Z08", "O", "check", q)
    t.same("Z08", q)
    t.send("Z09", "O", "propose", k, "MANAGER", M4)
    t.send("Z09", "C", "agree", k, "MANAGER", M4, note="nobody has checked; the present ship is listed now")
    t.same("Z09", k)
    v3, vh3 = uk(("company", O), date="2026-12-31")
    l3, h3 = us(("ship", C), date="2026-12-20")
    t.lists(l3, v3, "Z10", h3 + vh3)
    t.read("Z10", "US")
    t.send("Z10", "O", "check", n, note="the first clear check; the UK list with the owner is not read yet")
    t.send("Z10", "O", "pay", n, 1)
    t.send("Z10", "O", "check", q)
    t.read("Z11", "UK")
    t.send("Z11", "S", "check", n, note="the owner is on the new UK list: the clear check is forgotten")
    t.same("Z11", n)
    t.send("Z11", "S", "check", s, note="a deal that nobody has touched")
    t.send("Z12", "C", "propose", s, "OWNER", O2)
    t.lists(l3, {"date": "2026-12-31"}, "Z13", h3)
    t.read("Z13", "UK", note="the owner is gone again, but the list has the same date")
    t.send("Z13", "S", "check", n, note="does not count: the UK list that showed the owner has the same date")
    t.send("Z13", "S", "check", q)
    t.same("Z13", n)
    t.send("Z14", "O", "propose", m, "MANAGER", M2)
    t.send("Z14", "C", "agree", m, "MANAGER", M2, note="the owner still has the number of the freeze")
    t.send("Z14", "O", "check", m)
    t.same("Z14", m)
    t.send("Z15", "O", "propose", k, "SHIP", E)
    for w, what, v in (("O", "SHIP", E), ("F", "SHIP", E), ("S", "SHIP", E), ("C", "SHIP", " " + E), ("C", "MANAGER", E), ("C", "SHIP", B), ("C", ["SHIP"], E)):
        t.send("Z15", w, "agree", k, what, v)
    t.send("Z15", "C", "agree", k, "SHIP", E)
    t.send("Z15", "O", "check", k)
    t.send("Z16", "O", "propose", k, "SHIP", C)
    t.send("Z16", "C", "agree", k, "SHIP", C, note="a listed ship in a freeze; the noted clear check must stay")
    t.send("Z16", "O", "propose", k, "END_DATE", "2027-04-01")
    t.send("Z16", "C", "agree", k, "END_DATE", "2027-04-01")
    t.same("Z16", k)
    x = (t.first(m) or t.now()) + 86400
    t.clock(x, "Z17", room=900)
    t.send("Z17", "O", "check", m, note="the second clear check needs new readings")
    today = t.day(t.now())
    t.lists(dict(l3, date=today), {"date": today}, "Z17", h3)
    t.read("Z17", "US", "UK")
    t.burst("Z18", *[(w, "check", (m,), 0, x + i) for w, i in zip("SOFG", (-4, -1, 0, 3))], note="24 hours after the first clear check, to the second")
    t.same("Z18", m)
    for i in (n, k, q, s):
        t.send("Z19", "O", "check", i, note="the lists have a later date now")
    t.same("Z19", n)
    x = (t.first(n) or t.now()) + 86400
    t.clock(x + 60, "Z20", room=600)
    today = t.day(t.now())
    t.lists(dict(l3, date=today), {"date": today}, "Z20", h3)
    t.read("Z20", "US", "UK")
    t.send("Z20", "O", "check", n, at=x + 70)
    t.send("Z20", "S", "pay", n, 1)
    t.same("Z20", n)
    t.send("Z20", "S", "pay", k, 1, note="the replaced ship is still listed; stated in the README")
    t.send("Z21", "O", "propose", k, "SHIP", C)
    t.send("Z21", "C", "agree", k, "SHIP", C, note="back to the listed ship after the freeze")
    t.same("Z21", k)
    t.both("Z22", ("S", "pay", (q, 1), 0), ("O", "give_back", (q,), 0))
    t.same("Z22", q)
    for i in (n, m, k, s):
        t.send("Z23", "O", "give_back", i)
    t.send("Z23", "O", "withdraw")
    w = t.send("Z23", "C", "withdraw")
    t.money("Z23", w)


def lane_time(b, p):
    """The end date, 7, 30 and 365 days, a freeze near the end date."""
    t = b.lane("time", "rehearsal", "COFSG", p)
    t.read("T00", "US", "UK")
    four = [["a", GEN], ["b", 2 * GEN], ["c", 3 * GEN], ["d", 4 * GEN]]
    end_day = t.day(t.now() + 9 * 86400)
    n = t.deal("T01", CLEAN, four, end_day)
    m = t.deal("T04", (C, O, M), [["a", GEN], ["b", 2 * GEN], ["c", 3 * GEN]], end_day)
    e = t.deal("L03", CLEAN, TWO, t.day(t.now() + 86400), upto="ACCEPTED")
    t.done("T04", m, 1)
    t.done("T01", n, 1)
    t.done("T01", n, 2)
    t.send("T01", "O", "claim", n, 3)
    x = t.at(t.m.deals[e - 1]["end"] + "T00:00:00") + 86400
    t.clock(min(x, t.m.kept["US"]["at"] + 86400), "L03", room=400)
    t.send("L03", "S", "check", e)
    t.clock(x, "L03", room=120)
    t.send("L03", "C", "lock", e, value=3 * GEN, at=x + 3, note="the first seconds after the end date, a clear check of less than a day ago")
    t.same("L03", e)
    week = t.m.deals[n - 1]["stages"][2]["at"] + 604800
    t.clock(week, "T02", room=120)
    t.send("T02", "F", "decide", n, 3, True, at=week - 20, note="some seconds less than 7 days")
    t.send("T03", "F", "decide", n, 3, False, at=week + 3, note="7 days")
    d = t.day(t.now())
    c, ch = us(("ship", C), date=d, published=d)
    t.lists(c, {}, "T04", ch)
    t.read("T04", "US")
    t.send("T04", "S", "check", m, note="the UK list is too old, the US list has the ship; a few days before the end date")
    end = t.at(end_day + "T00:00:00") + 86400
    t.clock(end, "T05", room=200)
    t.send("T05", "S", "close", n)
    t.burst("T07", ("O", "claim", (n, 3), 0, end - 3), ("S", "close", (n,), 0, end + 3), note="the last seconds of the end date and the first of the next day")
    t.send("T08", "O", "claim", m, 2, note="after the end date")
    t.send("T09", "S", "close", n)
    t.send("T10", "C", "close", m)
    t.send("T11", "C", "propose", n, "END_DATE", t.day(end + 20 * 86400))
    f = t.m.deals[m - 1]["frozen"] + 30 * 86400
    t.clock(f, "T15", room=120)
    t.send("T15", "C", "close", m, at=f - 20, note="some seconds less than 30 days after the freeze")
    t.send("T16", "S", "close", m, at=f + 3)
    t.same("T16", m)
    t.clock(end + 30 * 86400, "T17", room=120)
    t.send("T17", "C", "close", n, at=end + 30 * 86400 - 20)
    t.send("T18", "S", "close", n, at=end + 30 * 86400 + 3)
    t.same("T18", n)
    d = t.day(t.now())
    d = {"date": d, "published": d}
    t.lists(d, d, "T20")
    t.read("T20", "US", "UK")
    t.send("T20", "O", "pay", n, 1, note="after the end date a done stage can still be paid")
    t.clock(end + 365 * 86400, "T22", room=120)
    t.send("T21", "S", "pay", n, 2, note="lists of eleven months ago")
    t.send("T22", "C", "close", n, at=end + 365 * 86400 - 15)
    t.send("T23", "S", "close", n, at=end + 365 * 86400 + 3)
    t.same("T23", n)
    t.send("T24", "O", "withdraw")
    w = t.send("T24", "C", "withdraw")
    t.money("T24", w)


def lane_money(b, p):
    """Wrong sums, strangers, two deals, two calls at once, stray money, every role, wrong types, the calls of a deal in another state."""
    t = b.lane("money", "real", "COFS", p)
    for x in ("us", "UK ", None, ["US"]):
        t.send("M01", "S", "read_list", x)
    n = t.deal("M02", CLEAN, TWO, LATER, upto="ACCEPTED")
    m = t.deal("M02", (B, O, O), TWO, LATER, upto="ACCEPTED")
    for w in "CFS":
        t.send("M03", w, "accept", n, *CLEAN)
    for w, fn, args in (("O", "claim", (n, 1)), ("O", "propose", (n, "SHIP", B)), ("O", "give_back", (n,)), ("C", "close", (n,)), ("O", "pay", (n, 1)), ("S", "decline", (n,)), ("O", "accept", (n, *CLEAN)), ("F", "accept_referee", (n,))):
        t.send("M03", w, fn, *args, note="accepted, before the money is locked")
    t.read("M04", "US", "UK", who="F")
    for i in (n, m):
        t.send("M04", "S", "check", i)
    for w, v in (("S", 3 * GEN), ("O", 3 * GEN), ("C", 3 * GEN - 1), ("C", 3 * GEN + 1), ("C", 0)):
        t.send("M05", w, "lock", n, value=v)
    for x in (99, 0, True, "1", 10 ** 40, -1):
        t.send("M06", "S", "lock", x, value=7)
    t.send("M07", "C", "lock", n, value=3 * GEN)
    t.send("M07", "C", "lock", n, value=3 * GEN, note="a second time")
    t.send("M07", "C", "lock", m, value=3 * GEN)
    t.same("M07", n)
    for w, fn, args in (("C", "decline", (n,)), ("O", "accept", (n, *CLEAN)), ("F", "accept_referee", (n,)), ("C", "claim", (n, 1)), ("F", "claim", (n, 1)), ("C", "give_back", (n,)), ("F", "give_back", (n,)), ("S", "give_back", (n,)), ("S", "close", (n,))):
        t.send("M08", w, fn, *args, note="active")
    for x in (True, "1", 0, 3):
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
    t.send("M09", "C", "answer", n, 1, False, note="a No after the Yes")
    t.send("M10", "O", "pay", m, 1, note="the stage of the other deal is done, not this one")
    t.both("M11", ("O", "pay", (n, 1), 0), ("S", "pay", (n, 1), 0))
    t.same("M11", n)
    t.same("M11", m)
    for what, v in ((True, B), ("ship", B), ("REFEREE", B), ("SHIP", int(B)), ("SHIP", B[:6] + str((int(B[6]) + 1) % 10)), ("SHIP", A), ("MANAGER", B), ("SHIP", "0" + ship("012345")[1:]), ("END_DATE", LATER), ("END_DATE", "2029-01-20"), ("END_DATE", "2027-02-30")):
        t.send("M12", "O", "propose", n, what, v)
    for w in "FS":
        t.send("M12", w, "propose", n, "SHIP", B)
    t.send("M13", "F", "withdraw")
    t.send("M13", "C", "withdraw")
    t.send("M13", "C", "withdraw", note="a second time")
    t.send("M14", "O", "give_back", m)
    t.both("M14", ("O", "withdraw", (), 0), ("C", "withdraw", (), 0))
    for w, fn, args in (("O", "claim", (m, 1)), ("O", "pay", (m, 1)), ("S", "check", (m,)), ("O", "give_back", (m,)), ("S", "close", (m,)), ("O", "propose", (m, "SHIP", A)), ("C", "decline", (m,))):
        t.send("M15", w, fn, *args, note="closed")
    t.send("M15", "C", "lock", m, value=3 * GEN, note="closed")
    q = t.deal("M16", CLEAN, TWO, LATER, upto="ACCEPTED")
    t.send("M16", "F", "decline", q)
    t.send("M16", "S", "check", q, note="cancelled")
    t.send("M16", "C", "lock", q, value=3 * GEN, note="cancelled")
    t.send("M16", "C", "withdraw")
    w = t.send("M16", "S", "withdraw")
    t.same("M16", m)
    t.money("M16", w)
    for case, fn, args in (("M17", "read_list", ["EU"]), ("M18", "check", [n]), ("M19", "lock", [])):
        r = t.send(case, "S", fn, *args, value=GEN, raw=True, note="money sent along with a call that takes none or fails; 'money received = withdrawn + credited + held' must stay true")
        t.money(case, r)
    t.m.checks = int((t.b.view(t, "totals", []) or {"checks": 0})["checks"])            # M18 is only recorded: whether it stored a check is written in its row
    t.even("M20")


def even(t, case):
    """Studio's engine can damage a long text of a multiple of 32 characters (a remark in the contract). Two offers whose stored text has such a length, made by the choice of the stage names."""
    import json
    names = ["s" * 60] * 5
    offer = lambda last: (t.a["O"], t.a["F"], A, O, M, [[x, 10 ** 27] for x in names] + [[last, 10 ** 27]], LATER)
    r = t.send(case, "C", "offer", *offer("t"), note="six long names, the largest amounts")
    if t.again() or not isinstance(r["result"], dict):
        return
    d = t.b.view(t, "get_deal", [r["result"]["deal"]])
    size = len(json.dumps(d, sort_keys=True)) if d else 1
    for goal, what in ((0, "the offer"), (12, "after the owner has accepted")):               # the owner's stamp adds 20 signs
        k = (goal - size) % 32 + 1
        r = t.send(case, "C", "offer", *offer("t" * k), note=f"the text of the deal has a multiple of 32 signs: {what}")
        n = r["result"]["deal"] if isinstance(r["result"], dict) else 0
        if goal:
            t.send(case, "O", "accept", n, A, O, M)
        t.same(case, n)
        d = t.b.view(t, "get_deal", [n])
        if d:
            text = json.dumps(d, sort_keys=True)
            good = [s["name"] for s in d["stages"]] == names + ["t" * k] and len(text) % 32 == 0
            t.log.append({"case": case, "call": "VIEW length", "args": [n], "verdict": "OK" if good else "WRONG", "difference": "" if good else f"length {len(text)}, names {[len(s['name']) for s in d['stages']]}", "result": len(text), "status": "VIEW", "tx": None})
            t.save()
            t.b.tell(t, t.log[-1])


def lane_extra(b, p):
    """Added during the run: a hit while the other list was never read, all of section 6 during a freeze, a payment and a change at the same moment, proposals that replace each other, the last second in which the end date can be moved."""
    t = b.lane("extra", "rehearsal", "COFSG", p)
    a, ah = us(("ship", E), date="2026-12-19")
    t.lists(a, {}, "X00", ah)
    t.read("X00", "US")
    z = t.deal("X00", (E, O, M), TWO, LATER, upto="ACCEPTED")
    t.send("X00", "S", "check", z, note="listed on the US list, the UK list was never read")
    t.read("X01", "UK")
    d = t.day(t.now() + 2 * 86400)
    n = t.deal("X01", CLEAN, [["a", GEN], ["b", 2 * GEN], ["c", 3 * GEN]], d)
    k = t.deal("X04", (B, O, M2), [["a", GEN], ["b", 2 * GEN], ["c", 3 * GEN]], LATER)
    t.done("X04", k, 1)
    today = t.day(t.now())
    v, vh = uk(("ship", A), date=today)
    t.lists(dict(a, date=today), v, "X01", ah + vh)
    t.read("X01", "UK")
    t.send("X01", "S", "check", n)
    for w, fn, args in (("O", "claim", (n, 1)), ("C", "answer", (n, 1, False)), ("F", "decide", (n, 1, False)), ("O", "claim", (n, 1)), ("C", "answer", (n, 1, False)), ("C", "answer", (n, 1, True)), ("O", "claim", (n, 2)), ("F", "decide", (n, 2, True)), ("O", "pay", (n, 1))):
        t.send("X02", w, fn, *args, note="during a freeze")
    t.same("X02", n)
    t.send("X04", "O", "propose", k, "SHIP", C)
    t.both("X04", ("S", "pay", (k, 1), 0), ("C", "agree", (k, "SHIP", C), 0))
    t.same("X04", k)
    t.send("X05", "O", "propose", k, "MANAGER", M3)
    t.send("X05", "C", "propose", k, "SHIP", D)
    t.send("X05", "C", "agree", k, "MANAGER", M3, note="this proposal was replaced by the other side's")
    t.send("X05", "C", "agree", k, "SHIP", D, note="its own proposal")
    t.send("X05", "O", "agree", k, "SHIP", D)
    t.same("X05", k)
    t.send("X06", "O", "propose", k, "MANAGER", O, note="owner and manager become one company")
    t.send("X06", "C", "agree", k, "MANAGER", O)
    t.done("X06", k, 2)
    t.send("X06", "S", "pay", k, 2)
    t.same("X06", k)
    m = t.deal("X07", (C, O, M), TWO, d)
    t.send("X07", "O", "propose", n, "END_DATE", "2027-02-01")
    t.send("X07", "O", "propose", m, "END_DATE", "2027-02-01")
    x = t.at(d + "T00:00:00") + 86400
    t.clock(x, "X07", room=200)
    t.burst("X07", ("C", "agree", (n, "END_DATE", "2027-02-01"), 0, x - 4), ("G", "close", (m,), 0, x + 3), ("S", "close", (n,), 0, x + 6), note="the end date is moved in the last seconds of the old one; the other deal ends")
    t.same("X07", n)
    t.same("X07", m)
    t.send("X08", "C", "agree", m, "END_DATE", "2027-02-01", note="the end date has passed, or the deal is closed")
    t.send("X09", "O", "give_back", n)
    t.send("X09", "O", "give_back", k)
    t.send("X09", "O", "withdraw")
    w = t.send("X09", "C", "withdraw")
    t.money("X09", w)


def lane_twice(b, p):
    """Added during the run: attack 2's E04 again. The US publishes twice on one day and the server still gives the first file when the page already shows the second. Section 10 and the README state what follows."""
    t = b.lane("twice", "rehearsal", "COFS", p)
    t.read("E01", "US", "UK")
    n = t.deal("E01", (E, O, M), [["a", GEN], ["b", GEN], ["c", GEN]], LATER)
    for i in (1, 2, 3):
        t.done("E01", n, i)
    second = "2026-12-18"  # the switch makes 2026-12-18T10:00:00 of it, another text than the real one
    t.lists({"published": second}, {}, "E02")
    t.send("E02", "O", "pay", n, 1, note="the page shows a second publication of the same day")
    t.read("E03", "US", note="the server still gives the first file; it has the date of that day")
    t.send("E03", "O", "pay", n, 1, note="S, but section 10 and the README state it: the second publication lists the ship, and the contract has the first file")
    a, ah = us(("ship", E), published=second)
    t.lists(a, {}, "E04", ah)
    t.send("E04", "S", "pay", n, 2, note="the server has the second file now, nobody has asked for it")
    t.read("E05", "US", note="the same date as the list before: not OLD")
    t.send("E05", "O", "pay", n, 3, note="now the ship is found")
    t.same("E05", n)
    t.send("E06", "O", "give_back", n)
    t.send("E06", "O", "withdraw")
    w = t.send("E06", "C", "withdraw")
    t.money("E06", w)


LANES = {"voyage": lane_voyage, "real": lane_real, "year": lane_year, "money": lane_money, "forms": lane_forms, "dates": lane_dates, "lock": lane_lock, "freeze": lane_freeze, "time": lane_time, "extra": lane_extra, "twice": lane_twice}


def table(plan):
    _old.LANES = LANES
    return _table(plan)
