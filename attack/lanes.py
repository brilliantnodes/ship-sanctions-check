"""All cases of the attack, as calls. What each call must answer comes from model.py (the rules); what the lists contain is written here by hand."""
import json

GEN = 10 ** 18


def _digit(six, w, firm):
    t = sum(int(a) * b for a, b in zip(six, w))
    return six + str((11 - t % 11) % 10 if firm else t % 10)


def ship(six):
    return _digit(six, (7, 6, 5, 4, 3, 2), False)


def firm(six):
    return _digit(six, (8, 6, 4, 2, 9, 7), True)


# not listed (the first two ships are the clean ones of the easy run; all companies are invented)
A, B, C, E = "9074729", "9176187", ship("932148"), ship("981100")
O, M, M2, M3 = firm("123456"), firm("555123"), firm("600111"), firm("600222")
# examples for the plan; the live run takes the numbers that the probe finds in the real lists: always the smallest number that fits
EXAMPLE = {"US_ONLY": ship("910000"), "UK_ONLY": "9274434", "BOTH": "7303803", "FIRM": "5342883", "SHIP_AS_FIRM": "9100217", "FIRM_AS_SHIP": "9100279", "ZERO_FIRM": firm("054340"), "UK_FIRM": "0427410"}


def next_ship(n):
    """One digit changed, and the last digit is still right: the third digit counts five times, so two more there change nothing."""
    d = int(n[2])
    return n[:2] + str(d + 2 if d < 8 else d - 2) + n[3:]


def next_firm(n):
    return firm(n[:5] + str((int(n[5]) + 1) % 10))


def listed(p):
    return {("US", "ship"): {p["US_ONLY"], p["BOTH"], p["SHIP_AS_FIRM"]}, ("UK", "ship"): {p["UK_ONLY"], p["BOTH"]}, ("US", "company"): {p["FIRM"], p["FIRM_AS_SHIP"], p.get("ZERO_FIRM") or p["FIRM"]}}


CLEAN = (A, O, M)
US = lambda **k: dict({"date": "2026-12-18", "published": "2026-12-18"}, **k)
V = lambda n, i=0: ("US", "ship", n, str(99000001 + i))
F = lambda n, i=0: ("US", "company", n, str(99000001 + i))
K = lambda n, i=0: ("UK", "ship", n, f"TEST{i + 1:04d}")


def lane_voyage(b, p):
    """The README's own voyage: signing, loading, delivery."""
    t = b.lane("voyage", "real", "COFS", p)
    n = t.deal("R01", CLEAN, [["signing", GEN], ["loading", 2 * GEN], ["delivery", 3 * GEN]], "2027-01-20")
    t.done("R01", n, 1)
    t.send("R01", "S", "pay", n, 1)
    t.send("R01", "O", "claim", n, 2)
    t.send("R01", "C", "answer", n, 2, False)
    t.send("R01", "F", "decide", n, 2, True)
    t.send("R01", "O", "pay", n, 2)
    t.done("R01", n, 3)
    t.send("R01", "C", "pay", n, 3)
    t.same("R01", n)
    w = t.send("R01", "O", "withdraw")
    t.money("R01", w)


def lane_reala(b, p):
    """Real listed numbers before the money is locked: the deal ends."""
    t = b.lane("reala", "real", "COFS", p)
    two = [["a", GEN], ["b", GEN]]
    for case, numbers in (("R02", (p["US_ONLY"], O, M)), ("R03", (p["UK_ONLY"], O, M)), ("R04", (p["BOTH"], O, M)), ("R05", (A, p["FIRM"], M)), ("R06", (A, O, p["FIRM"])), ("R07", (p["BOTH"], p["FIRM"], p["FIRM"]))):
        n = t.deal(case, numbers, two, "2027-01-20", upto="ACCEPTED")
        t.send(case, "O", "check", n)
        if case in ("R02", "R05"):
            t.send(case, "C", "lock", n, value=2 * GEN)
        t.same(case, n)
    if p.get("ZERO_FIRM"):
        n = t.deal("R08", (A, p["ZERO_FIRM"], M), two, "2027-01-20", upto="ACCEPTED")
        t.send("R08", "O", "check", n)
        t.same("R08", n)
    w = t.send("R02", "C", "withdraw")
    t.money("R02", w)


def lane_reala2(b, p):
    """Added: R06, R07 and R08 again with a new contract. Studio hung with the check of R06 (COMMITTING for more than 30 minutes) and holds back everything that is sent to that contract."""
    t = b.lane("reala2", "real", "COFS", p)
    for case, numbers in (("R26", (A, O, p["FIRM"])), ("R27", (p["BOTH"], p["FIRM"], p["FIRM"])), ("R28", (A, p["ZERO_FIRM"], M))):
        n = t.deal(case, numbers, [["a", GEN], ["b", GEN]], "2027-01-20", upto="ACCEPTED")
        t.send(case, "O", "check", n)
        t.same(case, n)


def lane_realb(b, p):
    """Numbers that are only nearly listed, and listed numbers that are proposed during the voyage."""
    t = b.lane("realb", "real", "COFS", p)
    n = t.deal("R10", (p["FIRM_AS_SHIP"], p["SHIP_AS_FIRM"], next_firm(p["FIRM"])), [["a", GEN], ["b", 2 * GEN]], "2027-01-20")
    for case, by, other, what, v in (("R11", "O", "C", "SHIP", p["US_ONLY"]), ("R12", "C", "O", "SHIP", p["UK_ONLY"]), ("R13", "O", "C", "MANAGER", p["FIRM"]), ("R14", "O", "C", "SHIP", next_ship(p["BOTH"])), ("R15", "C", "O", "OWNER", next_firm(next_firm(p["FIRM"])))):
        t.send(case, by, "propose", n, what, v)
        t.send(case, other, "agree", n, what, v)
        t.same(case, n)
    t.done("R16", n, 1)
    t.send("R16", "O", "pay", n, 1)
    t.send("R17", "O", "propose", n, "END_DATE", "2027-02-20")
    t.send("R17", "C", "agree", n, "END_DATE", "2027-02-20")
    t.send("R17", "O", "give_back", n)
    t.same("R17", n)
    t.send("R17", "O", "withdraw")
    w = t.send("R17", "C", "withdraw")
    t.money("R17", w)


def lane_ukfirm(b, p):
    """Added after P1: the UK list does print company numbers, and one of them (0427410, "IMO company number") is not on the US list."""
    t = b.lane("ukfirm", "real", "COFS", p)
    two = [["a", GEN], ["b", 2 * GEN]]
    s = "S: the rules say clear, because they say that the UK list prints no company numbers; the UK list prints this one"
    n = t.deal("R20", (A, O, p["UK_FIRM"]), two, "2027-01-20")
    t.done("R20", n, 1)
    t.send("R20", "S", "pay", n, 1, note=s)
    t.stored("R20")
    t.same("R20", n)
    m = t.deal("R21", (A, p["UK_FIRM"], M), two, "2027-01-20", upto="ACCEPTED")
    t.send("R21", "S", "check", m, note=s)
    t.stored("R21")
    k = t.deal("R22", (A, "0000001", M), two, "2027-01-20", upto="ACCEPTED")
    t.m.listed[("US", "company")] |= {"0000001"}
    t.send("R22", "S", "check", k, note="S: the rules say hit, because a web address of a listed party has the letters IMO and a 1 in it; no listed company has this number")
    t.stored("R22")


OTHER_ID = "x</idNumber></id><id><uid>2</uid><idType>{t}</idType><idNumber>{v}"
# (kind of entry, text of the number field, what it must give, remark). S: the rules say no, but a reader who sees the entry would say yes.
US_FORMS = [
    ("Vessel", "IMO 9074729", "ship", ""), ("Vessel", "imo9074729", "ship", ""), ("Vessel", "IMO: 9 074 729", "ship", ""), ("Vessel", "IMO 907 4729", "ship", ""), ("Vessel", "ＩＭＯ　９０７４７２９", "ship", ""),
    ("Vessel", "&#73;MO&#160;9074729", "ship", ""), ("Vessel", "IMO 9000001 / 9074729", "ship", ""), ("Vessel", "IMO 09074729", "ship", ""), ("Vessel", "9074729", "ship", ""), ("Vessel", " 9074729 ", "ship", ""),
    ("Vessel", "09074729", "ship", ""), ("Vessel", "IMO 9074729A", "ship", ""), ("Vessel", "IMO No. 2: 9074729", "ship", ""), ("Vessel", "<![CDATA[IMO 9074729]]>", "ship", ""), ("Vessel", OTHER_ID.format(t="MMSI", v="IMO 9074729"), "ship", ""),
    ("Vessel", "IMO 90747290", "", ""), ("Vessel", "IMO 19074729", "", ""), ("Vessel", "MMSI 9074729", "", ""), ("Vessel", "IMO 907472</idNumber><idNumber>9", "", ""), ("Vessel", "IMO 1234565", "", "a company number in a ship's entry"),
    ("Vessel", "IMO 907 4729 / 917 6187", "", "S"), ("Vessel", "IMO No. 2: 907 4729", "", "S"), ("Vessel", "9074729; 9176187", "", "S"), ("Vessel", "No. 9074729", "", "S"), ("Vessel", "I.M.O. 9074729", "", "S"), ("Vessel", "907 4729", "", "S"),
    ("Vessel", OTHER_ID.format(t="IMO Number", v="9074729"), "", "S"),
    ("Entity", "IMO 1234565", "company", ""), ("Individual", "IMO 1234565", "company", ""), ("Entity", OTHER_ID.format(t="Company Number", v="imo no. 123 4565"), "company", ""), ("Entity", "IMO 9074729", "", "a ship number in a company's entry"), ("Aircraft", "IMO 1234565", "", ""),
    ("Entity", "1234565", "", "no letters IMO: may be a tax number"), ("Entity", OTHER_ID.format(t="IMO Company Number", v="1234565"), "", "S"), ("Entity", "IMO 123 4565, 555 1231", "", "S")]
UK_FORMS = [
    ("Ship", "9074729", "ship", ""), ("Ship", "IMO 9074729", "ship", ""), ("Ship", "907 4729", "ship", ""), ("Ship", "9074729 (formerly 9176187)", "ship", ""), ("Ship", "0009074729", "ship", ""), ("Ship", "1000007</IMONumber><IMONumber>9074729", "ship", ""), ("Entity", "9074729", "ship", ""),
    ("Ship", "9074729 (2)", "ship", ""), ("Ship", "90747290", "", ""), ("Ship", "unknown", "", ""), ("Entity", "1234565", "", ""), ("Ship", "907 4729 (formerly 917 6187)", "", "S"), ("Ship", "907 4729 (2)", "", "S")]


def lane_forms(b, p):
    """Number fields written in every awkward way."""
    t = b.lane("forms", "rehearsal", "COFS", p)
    two = [["a", GEN], ["b", GEN]]
    n = t.deal("F01", CLEAN, two, "2027-01-20")
    hits = [("US", g, A if g == "ship" else O, str(99000001 + i)) for i, (_k, _t, g, _r) in enumerate(US_FORMS) if g] + [("UK", g, A, f"TEST{i + 1:04d}") for i, (_k, _t, g, _r) in enumerate(UK_FORMS) if g]
    t.lists({"add": [[k, x] for k, x, _g, _r in US_FORMS]}, {"add": [[k, x] for k, x, _g, _r in UK_FORMS]}, "F01", hits)
    t.send("F01", "S", "check", n)
    t.same("F01", n)
    m = t.deal_after_lists("F03", CLEAN, [["a", GEN], ["b", GEN], ["c", GEN], ["d", GEN]], "2027-01-20")
    t.lists({"add": [[k, x] for k, x, g, _r in US_FORMS if not g]}, {"add": [[k, x] for k, x, g, _r in UK_FORMS if not g]}, "F03")
    t.send("F03", "S", "check", m, note="all fields that the rules do not count, together")
    t.stored("F03")
    for k, (case, us, uk) in enumerate((("F04", [["Vessel", "IMO 907 4729 / 917 6187"]], []), ("F05", [["Vessel", "9074729; 9176187"]], []), ("F06", [], [["Ship", "907 4729 (2)"]]), ("F07", [["Entity", OTHER_ID.format(t="IMO Company Number", v="1234565")]], [])), 1):
        t.done(case, m, k)
        t.lists({"add": us}, {"add": uk}, case)
        t.send(case, "O", "pay", m, k, note="S: the rules say paid; a reader who sees the entry would say listed")
        t.stored(case)
    t.same("F07", m)


def lane_dates(b, p):
    """Lists that are missing, half, old, from the future; the index; the turn of the year."""
    t = b.lane("dates", "rehearsal", "COFS", p)
    n = t.deal("D01", CLEAN, [["a", GEN], ["b", GEN], ["c", GEN]], "2027-06-01")
    m = t.deal("D11", CLEAN, [["a", GEN], ["b", GEN]], "2027-06-01")
    t.done("D01", n, 1)
    add, uadd = [["Vessel", "IMO " + A]], [["Ship", A]]
    for case, us, uk, hits in (("D01", {"missing": True}, {}, ()), ("D02", {}, {"half": True, "add": uadd}, [K(A)]), ("D03", {"half": True, "add": add}, {"missing": True, "add": uadd}, [V(A), K(A)]), ("D04", {"date": "2026-12-17", "published": "2026-12-18", "add": add}, {}, [V(A)]),
                               ("D05", {}, {"published": "2026-12-31", "add": uadd}, [K(A)]), ("D06", {"date": "2027-01-02", "add": add}, {}, [V(A)])):
        t.lists(us, uk, case, hits)
        t.send(case, "O", "pay", n, 1)
    t.same("D06", n)
    t.lists({}, {}, "D07")
    t.clock(t.at("2027-01-01T00:00:00"), "D07")
    t.send("D07", "O", "pay", n, 1, at=t.at("2027-01-01T00:00:00") + 2, note="the Treasury's real index of January 2027 is asked")
    t.done("D09", n, 2)
    t.clock(t.at("2027-02-15T12:00:00"), "D08")
    t.send("D08", "S", "check", n, note="two empty months")
    t.clock(t.at("2027-03-01T00:00:00"), "D09")
    t.send("D09", "O", "pay", n, 2, at=t.at("2027-03-01T00:00:00") + 2, note="three empty months")
    t.done("D11", m, 1)
    t.lists({"date": "2027-03-02", "published": "2027-03-01", "add": add}, {"missing": True}, "D10", [V(A)])
    t.send("D10", "O", "pay", n, 2, note="a hit on the list of tomorrow's date, the other list is missing")
    t.lists({"half": True}, {"date": "2027-03-01", "published": "2027-03-01", "add": uadd}, "D11", [K(A)])
    t.send("D11", "O", "pay", m, 1)
    t.lists({"date": "2027-03-01", "published": "2027-03-01"}, {"date": "2027-03-01", "published": "2027-03-01"}, "D12")
    t.send("D12", "S", "check", n, note="older than a list that the contract has seen")
    t.same("D12", n)
    t.same("D11", m)


def lane_freeze(b, p):
    """When does a freeze end?"""
    t = b.lane("freeze", "rehearsal", "COFS", p)
    n = t.deal("Z01", CLEAN, [["a", GEN], ["b", 2 * GEN]], "2027-03-01")
    t.done("Z01", n, 1)
    t.lists(US(add=[["Vessel", "IMO " + A]]), {}, "Z01", [V(A)])
    t.send("Z01", "O", "pay", n, 1)
    t.same("Z01", n)
    t.send("Z02", "O", "pay", n, 1)
    t.send("Z02", "O", "withdraw")
    t.lists(US(), {}, "Z03")
    t.send("Z03", "O", "check", n, note="the number is gone, but the list has the same date")
    t.clock(t.now() + 86400, "Z04", room=0)
    t.send("Z04", "O", "check", n, note="a second clear check more than 24 hours later, still the same date")
    t.lists(US(), {"date": "2026-12-31", "published": "2026-12-31"}, "Z05")
    t.send("Z05", "O", "check", n, note="only the other list is newer")
    t.same("Z05", n)
    new = lambda d: US(date=d, published=d)
    uk = {"date": "2026-12-31", "published": "2026-12-31"}
    t.lists(new("2026-12-19"), uk, "Z06")
    t.send("Z06", "O", "check", n)
    if t.first(n):
        t.clock(t.first(n) + 86400, "Z07")
        t.send("Z07", "O", "check", n, at=(t.first(n) or 0) + 86400 - 12, note="a few seconds less than 24 hours")
        t.same("Z07", n)
    t.lists(dict(new("2026-12-20"), add=[["Entity", "IMO " + M]]), uk, "Z08", [F(M)])
    t.send("Z08", "S", "check", n, note="another number is listed between the two clear checks")
    t.lists(new("2026-12-21"), uk, "Z09")
    t.send("Z09", "O", "check", n)
    t.same("Z09", n)
    t.clock((t.first(n) or t.now()) + 86400, "Z10")
    t.send("Z10", "O", "check", n, at=(t.first(n) or t.now()) + 86400 + 1, note="exactly 24 hours, to a few seconds")
    t.send("Z11", "S", "pay", n, 1)
    t.same("Z11", n)


def lane_freeze2(b, p):
    """Added: Z05 to Z11 again with a new contract. In lane freeze the UK file did not load for Z03 to Z06, and then my runner lost the step order."""
    t = b.lane("freeze2", "rehearsal", "COFS", p)
    n = t.deal("Z15", CLEAN, [["a", GEN], ["b", 2 * GEN]], "2027-03-01")
    t.done("Z15", n, 1)
    t.lists(US(add=[["Vessel", "IMO " + A]]), {}, "Z15", [V(A)])
    t.send("Z15", "O", "pay", n, 1)
    uk = {"date": "2026-12-31", "published": "2026-12-31"}
    t.lists(US(), uk, "Z15")
    t.send("Z15", "O", "check", n, note="only the other list is newer")
    t.same("Z15", n)
    new = lambda d: US(date=d, published=d)
    t.lists(new("2026-12-19"), uk, "Z16")
    t.send("Z16", "O", "check", n)
    if t.first(n):
        t.clock(t.first(n) + 86400, "Z17")
        t.send("Z17", "O", "check", n, at=(t.first(n) or 0) + 86400 - 12, note="a few seconds less than 24 hours")
        t.same("Z17", n)
    t.lists(dict(new("2026-12-20"), add=[["Entity", "IMO " + M]]), uk, "Z18", [F(M)])
    t.send("Z18", "S", "check", n, note="another number is listed between the two clear checks")
    t.lists(new("2026-12-21"), uk, "Z19")
    t.send("Z19", "O", "check", n)
    t.same("Z19", n)
    t.clock((t.first(n) or t.now()) + 86400, "Z20")
    t.send("Z20", "O", "check", n, at=(t.first(n) or t.now()) + 86400 + 1, note="exactly 24 hours, to a few seconds")
    t.send("Z21", "S", "pay", n, 1)
    t.same("Z21", n)


def lane_swap(b, p):
    """Replacements in a freeze. The owner is also the manager."""
    t = b.lane("swap", "rehearsal", "COFS", p)
    n = t.deal("B01", (A, O, O), [["a", GEN], ["b", 2 * GEN]], "2027-03-01")
    t.send("B02", "O", "propose", n, "OWNER", M2)
    ab, hab = [["Vessel", "IMO " + A], ["Vessel", "IMO " + B]], [V(A), V(B, 1)]
    t.lists(US(add=ab), {}, "B01", hab)
    t.send("B01", "S", "check", n)
    t.send("B02", "C", "agree", n, "OWNER", M2, note="proposed before the freeze")
    t.send("B02", "C", "propose", n, "OWNER", M2)
    t.send("B03", "O", "propose", n, "SHIP", B)
    t.send("B03", "C", "agree", n, "SHIP", B, note="the new ship is listed too")
    t.send("B04", "O", "propose", n, "SHIP", C)
    for w, what, v in (("O", "SHIP", C), ("F", "SHIP", C), ("S", "SHIP", C), ("C", "SHIP", " " + C), ("C", "ship", C), ("C", "SHIP", int(C)), ("C", "MANAGER", C), ("C", "SHIP", B)):
        t.send("B04", w, "agree", n, what, v)
    t.lists(US(add=ab), {"missing": True}, "B05", hab)
    t.send("B05", "C", "agree", n, "SHIP", C)
    t.same("B05", n)
    t.lists(US(add=ab), {}, "B06", hab)
    t.send("B06", "C", "agree", n, "SHIP", C)
    t.same("B06", n)
    t.send("B07", "O", "check", n, note="the old ship is still listed, the new one is not")
    t.send("B08", "C", "propose", n, "SHIP", B)
    t.send("B08", "O", "agree", n, "SHIP", B, note="a listed ship again; the noted clear check must stay")
    t.send("B09", "C", "propose", n, "END_DATE", "2027-04-01")
    t.send("B09", "O", "agree", n, "END_DATE", "2027-04-01")
    t.same("B09", n)
    t.lists(US(), {}, "B10")
    t.send("B10", "O", "propose", n, "SHIP", A)
    t.send("B10", "C", "agree", n, "SHIP", A, note="back to the ship of the freeze, which is gone from a list of the same date")
    t.same("B10", n)
    t.send("B11", "O", "check", n)
    t.lists(US(date="2026-12-19", published="2026-12-19"), {}, "B12")
    t.send("B12", "O", "check", n)
    t.clock((t.first(n) or t.now()) + 86400, "B13")
    t.send("B13", "O", "check", n, at=(t.first(n) or t.now()) + 86400 + 1)
    t.same("B13", n)
    new = dict(date="2026-12-20", published="2026-12-20")
    t.lists(US(add=[["Entity", "IMO " + O]], **new), {}, "B14", [F(O)])
    t.send("B14", "S", "check", n)
    t.send("B15", "C", "propose", n, "MANAGER", M3)
    t.send("B15", "O", "agree", n, "MANAGER", M3, note="the manager is replaced, the owner has the same listed number")
    t.lists(US(**new), {}, "B16")
    t.send("B16", "O", "check", n)
    t.same("B16", n)


def lane_swap2(b, p):
    """Added: the replacement in a freeze (B06, B07, B13) and the half UK list (D02) again with a new contract, because in lane swap and lane dates the UK file did not load in these cases."""
    t = b.lane("swap2", "rehearsal", "COFS", p)
    n = t.deal("B17", (A, O, O), [["a", GEN], ["b", 2 * GEN]], "2027-03-01")
    t.done("B17", n, 1)
    t.lists({}, {"half": True, "add": [["Ship", A]]}, "D22", [K(A)])
    t.send("D22", "O", "pay", n, 1)
    t.lists(US(add=[["Vessel", "IMO " + A]]), {}, "B18", [V(A)])
    t.send("B18", "S", "pay", n, 1)
    t.same("B18", n)
    t.send("B19", "O", "propose", n, "SHIP", C)
    t.send("B19", "C", "agree", n, "SHIP", C, note="the old ship is still listed")
    t.same("B19", n)
    t.send("B20", "O", "pay", n, 1, note="replaced, but still frozen")
    t.send("B21", "O", "check", n, note="the old ship is still listed, the new one is not")
    t.same("B21", n)
    t.clock((t.first(n) or t.now()) + 86400, "B22")
    t.send("B22", "O", "check", n, at=(t.first(n) or t.now()) + 86400 + 1)
    t.send("B23", "O", "pay", n, 1)
    t.same("B23", n)


def lane_change(b, p):
    """Changes while the deal is active, and a freeze by both lists."""
    t = b.lane("change", "rehearsal", "COFS", p)
    n = t.deal("C01", CLEAN, [["a", GEN], ["b", 2 * GEN]], "2027-03-01")
    m = t.deal("C03", CLEAN, [["a", GEN], ["b", 2 * GEN]], "2027-03-01")
    t.send("C01", "C", "propose", n, "SHIP", C)
    t.lists(US(), {"missing": True}, "C01")
    t.send("C01", "O", "agree", n, "SHIP", C)
    t.same("C01", n)
    t.lists(US(add=[["Vessel", "IMO " + A]]), {"missing": True}, "C02", [V(A)])
    t.send("C02", "O", "agree", n, "SHIP", C, note="a present number is listed and nobody has checked: the change must not hide it")
    t.same("C02", n)
    t.send("C03", "O", "propose", m, "MANAGER", M2)
    t.lists(US(add=[["Vessel", "IMO " + A], ["Entity", "IMO " + M2]]), {"add": [["Ship", A]]}, "C03", [V(A), F(M2, 1), K(A)])
    t.send("C03", "C", "agree", m, "MANAGER", M2)
    t.same("C03", m)
    t.lists(US(date="2026-12-19", published="2026-12-19"), {}, "C04")
    t.send("C04", "O", "check", m, note="listed on both; only the US list is newer")
    t.lists(US(date="2026-12-19", published="2026-12-19"), {"date": "2026-12-31", "published": "2026-12-31"}, "C05")
    t.send("C05", "O", "check", m, note="both are newer")
    t.send("C06", "O", "give_back", m)
    t.send("C06", "S", "check", m)
    t.same("C06", m)
    w = t.send("C06", "C", "withdraw")
    t.money("C06", w)


def lane_time(b, p):
    """7, 30 and 365 days, the last second of the end date, a freeze near the end."""
    t = b.lane("time", "rehearsal", "COFS", p)
    n = t.deal("T01", CLEAN, [["a", GEN], ["b", 2 * GEN], ["c", 3 * GEN], ["d", 4 * GEN]], "2027-01-10")
    m = t.deal("T04", (C, O, M), [["a", GEN], ["b", 2 * GEN], ["c", 3 * GEN]], "2027-01-10")
    t.done("T04", m, 1)
    t.done("T01", n, 1)
    t.send("T01", "O", "claim", n, 2)
    t.send("T01", "F", "decide", n, 2, True)
    week = t.m.deals[n - 1]["stages"][1]["at"] + 604800
    t.clock(week, "T02")
    t.send("T02", "F", "decide", n, 2, True, at=week - 12, note="a few seconds less than 7 days")
    t.send("T03", "F", "decide", n, 2, True, at=week + 4, note="7 days")
    t.send("T03", "O", "claim", n, 3)
    t.lists({"date": "2027-01-07", "published": "2027-01-07", "add": [["Vessel", "IMO " + C]]}, {}, "T04", [V(C)])
    t.send("T04", "S", "check", m)
    t.same("T04", m)
    end = t.at("2027-01-11T00:00:00")
    t.clock(end, "T05", room=240)
    t.send("T05", "C", "close", n)
    t.send("T06", "C", "close", m)
    t.send("T07", "O", "claim", n, 4, at=end - 12, note="the last seconds of the end date")
    t.send("T08", "O", "claim", m, 2, at=end + 2, note="the first seconds of the next day")
    t.send("T09", "C", "close", n)
    t.send("T10", "C", "close", m)
    t.send("T11", "C", "propose", n, "END_DATE", "2027-02-01")
    t.send("T12", "C", "answer", n, 4, False)
    t.send("T13", "F", "decide", n, 4, False)
    t.send("T14", "O", "claim", n, 4)
    f = t.m.deals[m - 1]["frozen"] + 30 * 86400
    t.clock(f, "T15")
    t.send("T15", "C", "close", m, at=f - 12, note="a few seconds less than 30 days")
    t.send("T16", "S", "close", m, at=f + 2)
    t.same("T16", m)
    t.clock(end + 30 * 86400, "T17")
    t.send("T17", "C", "close", n, at=end + 30 * 86400 - 12)
    t.send("T18", "S", "close", n, at=end + 30 * 86400 + 2)
    t.send("T19", "C", "close", n)
    t.same("T19", n)
    d = {"date": "2027-02-09", "published": "2027-02-09"}
    t.lists(d, d, "T20")
    t.send("T20", "O", "pay", n, 1, note="after the end date a done stage can still be paid")
    t.clock(end + 365 * 86400, "T21")
    t.send("T21", "C", "close", n, at=end + 365 * 86400 - 12)
    t.send("T22", "S", "close", n, at=end + 365 * 86400 + 2)
    t.same("T22", n)
    t.send("T23", "O", "withdraw")
    w = t.send("T23", "C", "withdraw")
    t.money("T23", w)


def lane_lock(b, p, name="lock", one="L01", two_="L02", three="L03"):
    """Locking exactly 24 hours after the clear check, and after the end date."""
    t = b.lane(name, "rehearsal", "COFS", p)
    two = [["a", GEN], ["b", 2 * GEN]]
    n = t.deal(one, CLEAN, two, "2027-01-20", upto="CLEAR")
    m = t.deal(two_, CLEAN, two, "2027-01-20", upto="CLEAR")
    x, y = t.m.deals[n - 1]["clear_at"] + 86400, t.m.deals[m - 1]["clear_at"] + 86400
    t.clock(x, one)
    t.send(one, "C", "lock", n, value=3 * GEN, at=x + 2, note="a few seconds more than 24 hours")
    t.clock(y, two_)
    t.send(two_, "C", "lock", m, value=3 * GEN, at=y - 12, note="a few seconds less than 24 hours")
    t.same(two_, m)
    day = t.now() // 86400 * 86400
    r = t.deal(three, CLEAN, two, t.day(day + 86400), upto="CLEAR")
    t.clock(day + 2 * 86400, three)
    t.send(three, "C", "lock", r, value=3 * GEN, at=day + 2 * 86400 + 2, note="the first seconds after the end date, a fresh clear check")
    t.same(three, r)


def lane_lock2(b, p):
    """Added: the lane lock again with a new contract, because three checks before the lock were undecided there and its cases L01 to L03 never came to their calls."""
    lane_lock(b, p, "lock2", "L11", "L12", "L13")


def lane_lock3(b, p):
    """Added: L11 again. There the contract's own times show that exactly 24 hours had passed, not a few seconds more; this time the call is sent 40 seconds later."""
    t = b.lane("lock3", "rehearsal", "COFS", p)
    n = t.deal("L14", CLEAN, [["a", GEN], ["b", 2 * GEN]], "2027-01-20", upto="CLEAR")
    x = t.m.deals[n - 1]["clear_at"] + 86400
    t.clock(x, "L14")
    t.send("L14", "C", "lock", n, value=3 * GEN, at=x + 40, note="40 seconds more than 24 hours")
    t.same("L14", n)


def lane_money(b, p):
    """Wrong sums, strangers, two deals, two calls at once, withdrawals."""
    t = b.lane("money", "real", "COFS", p)
    two = [["a", GEN], ["b", 2 * GEN]]
    n = t.deal("M01", CLEAN, two, "2027-01-20", upto="ACCEPTED")
    t.send("M01", "C", "lock", n, value=3 * GEN, note="no check yet")
    t.send("M02", "O", "check", n)
    if t.m.deals[n - 1]["clear_at"] is None:
        n = t.deal("M02+", CLEAN, two, "2027-01-20", upto="CLEAR")
    t.send("M03", "S", "lock", n, value=3 * GEN)
    t.send("M03", "O", "lock", n, value=3 * GEN)
    t.send("M04", "C", "lock", n, value=3 * GEN - 1)
    t.send("M04", "C", "lock", n, value=3 * GEN + 1)
    t.send("M04", "C", "lock", n, value=0)
    for x in (99, 0, -1, True, "1", None, 10 ** 40, [n]):
        t.send("M05", "S", "lock", x, value=7)
    t.send("M06", "C", "lock", n, value=3 * GEN)
    t.send("M07", "C", "lock", n, value=3 * GEN, note="a second time")
    t.same("M07", n)
    m = t.deal("M08", (B, O, M), two, "2027-01-20")
    t.done("M08", n, 1)
    t.send("M08", "O", "pay", m, 1, note="the stage of the other deal is done, not this one")
    t.both("M09", ("O", "pay", (n, 1), 0), ("S", "pay", (n, 1), 0))
    t.same("M09", n)
    t.same("M09", m)
    t.send("M10", "F", "withdraw")
    t.send("M11", "C", "withdraw")
    t.send("M11", "C", "withdraw", note="a second time")
    t.send("M12", "O", "give_back", m)
    t.both("M12", ("O", "withdraw", (), 0), ("C", "withdraw", (), 0))
    w = t.send("M12", "S", "withdraw")
    t.same("M12", m)
    t.money("M12", w)


def lane_stray(b, p):
    """Money that arrives in a way the contract does not expect. No rule names it; 'money received = withdrawn + credited + held, always' is the test. Balances decide."""
    t = b.lane("stray", "real", "COFS", p)
    t.money("S00")
    for case, fn, args in (("S01", "lock", []), ("S02", "lock", [1, 2]), ("S03", "withdraw", []), ("S04", "decline", [1]), ("S05", "no_such_call", [])):
        r = t.send(case, "S", fn, *args, value=GEN, raw=True)
        t.money(case, r)
    t.send("S06", "C", "lock", 1, value=GEN)
    r = t.send("S06", "C", "withdraw", raw=True, fees="plain", note="sent without an allowance for the outgoing message")
    t.money("S06", r)


def lane_race(b, p):
    """A payment and a freeze at the same time."""
    t = b.lane("race", "rehearsal", "COFS", p)
    n = t.deal("X01", CLEAN, [["a", GEN], ["b", 2 * GEN]], "2027-03-01")
    t.done("X01", n, 1)
    t.lists(US(add=[["Vessel", "IMO " + A]]), {}, "X01", [V(A)])
    t.both("X01", ("O", "pay", (n, 1), 0), ("S", "check", (n,), 0))
    t.same("X01", n)
    t.both("X02", ("O", "propose", (n, "SHIP", C), 0), ("C", "propose", (n, "SHIP", B), 0))
    t.same("X02", n)
    t.both("X03", ("O", "give_back", (n,), 0), ("C", "agree", (n, "SHIP", C), 0))
    t.same("X03", n)


def lane_roles(b, p):
    """Every role tries the calls of the others; wrong types."""
    t = b.lane("roles", "real", "COFS", p)
    two = [["a", GEN], ["b", 2 * GEN]]
    n = t.send("W01", "C", "offer", t.a["O"], t.a["F"], *CLEAN, two, "2027-01-20")["result"]["deal"]
    t.send("W02", "S", "check", n)
    for w in "CFS":
        t.send("W03", w, "accept", n, *CLEAN)
    for w in "COS":
        t.send("W03", w, "accept_referee", n)
    t.send("W04", "O", "accept", n, A, M, O, note="owner and manager exchanged")
    t.send("W04", "O", "accept", n, int(A), O, M)
    t.send("W04", "S", "decline", n)
    t.send("W05", "O", "accept", n, *CLEAN)
    t.send("W05", "O", "accept", n, *CLEAN, note="a second time")
    t.send("W05", "F", "accept_referee", n)
    t.send("W05", "F", "accept_referee", n, note="a second time")
    for w, fn, args in (("O", "claim", (n, 1)), ("O", "propose", (n, "SHIP", B)), ("O", "give_back", (n,)), ("C", "close", (n,)), ("O", "pay", (n, 1))):
        t.send("W06", w, fn, *args, note="before the money is locked")
    t.send("W07", "S", "check", n)
    if t.m.deals[n - 1]["clear_at"] is None:
        n = t.deal("W07+", CLEAN, two, "2027-01-20", upto="CLEAR")
    t.send("W07", "C", "lock", n, value=3 * GEN)
    for w in "CFS":
        t.send("W08", w, "claim", n, 1)
        t.send("W08", w, "give_back", n)
    t.send("W09", "O", "claim", n, 2)
    for x in (True, "1", None, 0, 3, -1, 10 ** 40):
        t.send("W09", "O", "claim", n, x)
    for x in (True, "1", None, 0, 10 ** 40):
        t.send("W09", "O", "claim", x, 1)
    t.send("W10", "O", "claim", n, 1)
    for w in "OFS":
        t.send("W10", w, "answer", n, 1, True)
    for w in "COSF":
        t.send("W10", w, "decide", n, 1, True)
    for x in (1, 0, "true", None, "yes"):
        t.send("W11", "C", "answer", n, 1, x)
    t.send("W12", "C", "answer", n, 1, False)
    t.send("W12", "C", "answer", n, 1, False, note="a second no")
    t.send("W12", "O", "pay", n, 1)
    t.send("W12", "F", "decide", n, 1, 1)
    t.send("W12", "F", "decide", n, 1, False)
    t.send("W12", "S", "pay", n, 1)
    for w in "FS":
        t.send("W13", w, "propose", n, "SHIP", B)
    for what, v in ((True, B), (None, B), (["SHIP"], B), ("ship", B), ("REFEREE", B), ("SHIP", int(B)), ("SHIP", None), ("SHIP", B + " "), ("SHIP", B[:6] + str((int(B[6]) + 1) % 10)), ("SHIP", A), ("MANAGER", B), ("SHIP", "0000000"), ("SHIP", "９１７６１８７"),
                    ("END_DATE", "2027-01-20"), ("END_DATE", "2029-01-20"), ("END_DATE", "2027-02-30"), ("END_DATE", 20270220)):
        t.send("W14", "O", "propose", n, what, v)
    t.send("W15", "C", "agree", n, "SHIP", B, note="nothing is proposed")
    t.send("W15", "C", "decline", n)
    t.send("W15", "S", "close", n)
    t.send("W15", "O", "accept", n, *CLEAN)
    t.same("W15", n)


def lane_offers(b, p):
    """Offers that must be refused, and awkward ones that are right."""
    t = b.lane("offers", "real", "COFS", p)
    o, f, c = t.a["O"], t.a["F"], t.a["C"]
    two = [["a", 1], ["b", 2]]
    good = [o, f, A, O, M, two, "2027-01-20"]

    def bad(case, i, *values):
        for v in values:
            a = list(good)
            a[i] = v
            t.send(case, "C", "offer", *a)
    bad("Y01", 0, f, c, c.upper().replace("0X", "0x"), "0x" + "0" * 40, "x", None, o[:-1])
    bad("Y02", 2, "9074728", int(A), "IMO 9074729", O, "0000000", "９０７４７２９", A + "\n", "", None)
    bad("Y03", 3, "1234560", A, int(O), None)
    bad("Y04", 5, [["a", 1]], [["a", 1]] * 7, [["a", 1], ["b", 0]], [["a", 1], ["b", -1]], [["a", 1], ["b", True]], [["a", 1], ["b", "2"]], [["a", 1], ["b", 10 ** 27 + 1]], [["a", 1], ["b\n", 1]], [["a", 1], ["\u202eb", 1]], [["a", 1], [" b", 1]], [["a", 1], ["", 1]], [["a", 1], ["b" * 61, 1]],
        {"a": 1, "b": 2}, None, "ab", [["a", 1], ["b", 1, 1]])
    bad("Y05", 6, "2026-12-31", "2029-01-01", "2027-02-29", "2027-1-20", "20/01/2027", None, "2027-01-20T00:00:00")
    t.send("Y06", "C", "offer", o.upper().replace("0X", "0x"), f, A, O, O, [["a" * 60, 10 ** 27]] * 6, "2028-12-30", note="the largest offer; the owner's account in capitals; owner and manager are one company")
    t.send("Y06", "O", "accept", 1, A, O, O)
    t.send("Y07", "C", "offer", o, f, A, O, M, [["\"'\\{}", 1], ["~ !", 1]], "2027-01-01", note="the earliest end date")
    t.same("Y07", 1)


LANES = {"voyage": lane_voyage, "ukfirm": lane_ukfirm, "reala": lane_reala, "reala2": lane_reala2, "realb": lane_realb, "forms": lane_forms, "dates": lane_dates, "freeze": lane_freeze, "freeze2": lane_freeze2, "swap": lane_swap, "swap2": lane_swap2, "change": lane_change, "time": lane_time, "lock": lane_lock, "lock2": lane_lock2, "lock3": lane_lock3, "money": lane_money, "stray": lane_stray, "race": lane_race, "roles": lane_roles, "offers": lane_offers}


def table(plan):
    """The plan's tables: every case, its calls, and the answer that the rules demand."""
    out, lane, case = [], None, None
    show = lambda a: json.dumps([plan.names.get(x, x) if isinstance(x, str) else x for x in a], ensure_ascii=False, default=str).replace("|", "\\|").replace("<", "&lt;")
    rows = {}
    for ln, build, r in plan.rows:
        rows.setdefault((ln, build), {}).setdefault(r["case"], []).append(r)
    for (ln, build), cases in rows.items():
        out += ["", f"### Lane {ln}: {LANES[ln].__doc__.strip()} ({'unchanged build' if build == 'real' else 'rehearsal build'})", "", "| Case | Calls | The rules demand |", "|---|---|---|"]
        for c, rs in cases.items():
            calls, want = [], []
            for i, r in enumerate(rs, 1):
                v = f" + {r['value']}" if r["value"] != "0" else ""
                a = show(r["args"])
                calls.append(f"{i}. {r['by']} {r['call']}{a[:900]}{v}" + (f" *({r['note']})*" if r["note"] else ""))
                w = r["want"]
                if isinstance(w, dict):
                    w = "; ".join(f"{k} {[(h[0], h[2], h[3]) for h in x] if k == 'hits' else x}" for k, x in w.items() if k not in ("dates", "total")) or "done"
                want.append(f"{i}. " + (f"refused ({r['want_why']})" if w == "refused" else str(w)))
            out.append(f"| {c} | " + "<br>".join(calls) + " | " + "<br>".join(want).replace("|", "\\|") + " |")
    text = "\n".join(out)
    for k in range(9, 0, -1):
        text = text.replace(str(k * GEN), f"{k} GEN")
    return text
