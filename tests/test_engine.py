"""The reading of the two lists: numbers, dates, completeness and freshness."""
import pytest

from .common import *  # noqa


def test_check_digits():
    for n, kind in (("9074729", "ship"), ("9176187", "ship"), ("9562233", "ship"), ("7406784", "ship"), ("2041999", "company"), ("5342883", "company"), ("1790183", "company"), ("5878575", "company"), ("1991835", "company")):
        assert G.check_digit_ok(n, kind), n                                        # real numbers, from the lists or from the published examples
    for bad in (9074729, None, "", "907472", "90747290", " 9074729", "9074729\n", "９０７４７２９", "IMO9074729", True, ["9074729"], "-074729", "9074728"):
        assert not G.check_digit_ok(bad, "ship"), bad


WRITTEN = ["IMO {n}", "IMO  {n}", "IMO{n}", " IMO {n} ", "imo {n}", "IMO: {n}", "IMO No. {n}", "IMO&#160;{n}", "ＩＭＯ {n}", "I&#77;O {n}", "IMO-{n}", "IMO 9000001 / {n}", "IMO No. 2: {n}", "{n} (IMO)", "IMOnumber {n}", "IMO {n}A"]


@pytest.mark.parametrize("form", WRITTEN)
def test_every_way_of_writing_a_number(form):
    v = form.format(n=SHIP)
    r = look(site(us=us_list(us_entry("900001", ids=[(VRI, v)]))))
    assert (r["state"], r["hits"]) == ("HIT", [{"role": "SHIP", "number": SHIP, "list": "US", "entry": "900001"}]), v
    r = look(site(uk=uk_list(uk_entry("RUS9001", [v]))))
    assert [(h["role"], h["list"], h["entry"]) for h in r["hits"]] == [("SHIP", "UK", "RUS9001")], v
    r = look(site(us=us_list(us_entry("900001", "Entity", [("Company Number", form.format(n=OWNER))]))))
    assert [(h["role"], h["list"]) for h in r["hits"]] == [("OWNER", "US")], v


def test_only_the_same_number_of_the_same_kind():
    other = [SHIP + "0", "1" + SHIP, SHIP[:6], SHIP2]
    r = look(site(us=us_list(*(us_entry(900000 + i, ids=[(VRI, "IMO " + n), ("MMSI", SHIP)]) for i, n in enumerate(other)), us_entry(900100, "Entity", [("Tax ID No.", OWNER), ("Registration Number", "X IM0 " + OWNER)]),
                             us_entry(900101, "Entity", [(IDN, "IMO " + BOTH)]), us_entry(900102, "Vessel", [(VRI, "IMO " + OWNER)]), us_entry(900103, "Aircraft", [(IDN, "IMO " + OWNER)]),
                             us_entry(900104, "Individual", [("Tax ID", "OMI" + OWNER)]))), ship=SHIP)
    assert r["state"] == "CLEAR"
    assert look(site(us=us_list(us_entry(900101, "Entity", [(IDN, "IMO " + BOTH)]))), ship=BOTH)["state"] == "CLEAR"                      # right for both kinds, in the entry of a company: a company number
    assert look(site(us=us_list(us_entry(900104, "Individual", [(IDN, "IMO " + MANAGER)]))))["hits"][0]["role"] == "MANAGER"
    assert look(site(uk=uk_list(uk_entry("RUS1", [SHIP]))))["state"] == "HIT" and look(site(us=us_list(us_entry(1, ids=[(VRI, SHIP)]))))["state"] == "HIT"       # printed without the word IMO


def test_a_lost_leading_zero_still_fits():
    zero = firm_no("054340")
    assert zero[0] == "0" and look(site(us=us_list(us_entry(5, "Entity", [(IDN, "IMO " + zero[1:])]))), owner=zero)["hits"][0]["role"] == "OWNER"


def test_one_company_as_owner_and_manager_and_two_entries():
    r = look(site(us=us_list(us_entry(77, "Entity", [(IDN, "IMO " + OWNER)]), us_entry(66, "Entity", [("Company Number", "IMO " + OWNER)]))), manager=OWNER)
    assert [(h["role"], h["entry"]) for h in r["hits"]] == [("OWNER", "66"), ("OWNER", "77"), ("MANAGER", "66"), ("MANAGER", "77")]


def test_ships_without_a_number_are_counted():
    r = look(site(us=us_list(us_entry(1), us_entry(2, ids=[("MMSI", "123456789")]), us_entry(3, ids=[(VRI, "IMO " + SHIP2)])), uk=uk_list(uk_entry("A1"), uk_entry("A2", ["unknown"]), uk_entry("A3", ["IMO" + SHIP2]))))
    assert (r["state"], r["without_number"], r["dates"]) == ("CLEAR", {"US": 2, "UK": 2}, {"US": "2026-12-30", "UK": "2026-12-30"})


def test_each_list_has_its_own_order_of_day_and_month():
    s = site(us=us_list(date="01/02/2027"), uk=uk_list(date="02/01/2027"), us_days=("2027-01-02",), uk_day="2027-01-02")
    assert look(s, now="2027-01-02T10:00:00Z")["dates"] == {"US": "2027-01-02", "UK": "2027-01-02"}
    assert look(site(us=us_list(date="30/12/2026")))["why"] == {"US": "LAYOUT"} and look(site(uk=uk_list(date="12/30/2026")))["why"] == {"UK": "LAYOUT"}
    for bad in ("02/30/2026", "13/01/2026", "2026-12-30", "", "12/30/26", "00/10/2026"):
        assert look(site(us=us_list(date=bad)))["why"] == {"US": "LAYOUT"}, bad


def test_a_list_that_is_not_whole_is_never_clear():
    hit = us_list(us_entry(900001, ids=[(VRI, "IMO " + SHIP)]))
    for us in (US0[:-300], US0.replace("</sdnList>", ""), us_list(count=9999), us_list(count=10001), us_list(fill=9999), "", "<html>confirm you are human</html>", hit[:len(hit) // 2], US0.replace("<sdnType>Entity<", "<sdnType>Yacht<", 1),
               US0.replace("<Publish_Date>", "<Published>"), US0.replace("<sdnEntry>", "<sdnEntry id='1'>", 1), US0.replace("    <uid>5</uid>\r\n", "", 1)):
        r = look(site(us=us))
        assert (r["state"], r["why"]) == ("NOT_READ", {"US": "LAYOUT"})
    for uk in (UK0[:-300], uk_list(fill=2999), "", UK0.replace("<Designation>", "<Designation x='1'>", 1), UK0.replace("<UniqueID>FIL0009</UniqueID>", ""), UK0.replace(">Entity<", ">Submarine<", 1), UK0.replace("</Designations>", "")):
        assert look(site(uk=uk))["why"] == {"UK": "LAYOUT"}
    assert look(site(us=None))["why"] == {"US": "FETCH"} and look(site(uk=None))["why"] == {"UK": "FETCH"} and look(site(us=None, uk=None))["state"] == "NOT_READ"


def test_one_hit_is_enough_when_the_other_list_is_missing():
    r = look(site(us=None, uk=uk_list(uk_entry("RUS9", ["IMO" + SHIP]))))
    assert (r["state"], r["why"], r["dates"]) == ("HIT", {"US": "FETCH"}, {"UK": "2026-12-30"})


def test_an_old_list_decides_nothing_not_even_a_hit():
    old = us_list(us_entry(900001, ids=[(VRI, "IMO " + SHIP)]), date="12/18/2026")
    assert look(site(us=old))["why"] == {"US": "OLD"} and look(site(us=old))["state"] == "NOT_READ"
    assert look(site(us=old, us_days=("2026-12-18", "2026-12-02")))["state"] == "HIT"                                    # unchanged for 13 days, and still the last one
    assert look(site(uk_day="2026-12-31"))["why"] == {"UK": "OLD"}
    assert look(site(), newest={"US": "2026-12-31"})["why"] == {"US": "OLD"} and look(site(), newest={"US": "2026-12-30", "UK": "2026-12-30"})["state"] == "CLEAR"
    assert look(site(), now="2026-12-29T10:00:00Z")["state"] == "CLEAR" and look(site(), now="2026-12-28T23:59:59Z")["why"] == {"US": "FUTURE", "UK": "FUTURE"}


def test_the_index_over_the_turn_of_the_year():
    assert look(site(), now="2027-01-01T00:00:05Z")["state"] == "CLEAR"                                                  # the index of January is still empty
    assert look(site(us=us_list(date="11/05/2026"), us_days=("2026-11-05",)), now="2027-01-01T00:00:05Z")["state"] == "CLEAR"
    assert look(site(us=us_list(date="10/05/2026"), us_days=("2026-10-05",)), now="2027-01-01T00:00:05Z")["why"] == {"US": "INDEX"}
    assert G.months_until("2027-01-31") == ["2027/01", "2026/12", "2026/11"]
    for bad in ((404, "[]"), (200, "{}"), (200, "blocked"), (200, '[{"publicationID": 1}]'), (200, '["x"]'), (0, "")):
        assert look(site(months={G.US_INDEX + "2026/12": bad}))["why"] == {"US": "INDEX"}, bad
    for bad in ("[]", "x", uk_index("2026-13-01"), uk_index(base_path="/x"), uk_index(withdrawn_notice={"explanation": "gone"})):
        assert look(site(uk_page=bad))["why"] == {"UK": "INDEX"}, bad


def test_dates():
    for ok in ("2028-02-29", "2026-12-31", "2000-02-29"):
        assert G.day_of(ok) > 0
    for bad in ("2026-02-29", "2100-02-29", "2026-02-30", "2026-04-31", "2026-13-01", "2026-00-10", "2026-1-1", "2026-12-32", "", None, 20261231, "2026-12-31 ", "２０２６-12-31"):
        assert G.day_of(bad) == -1, bad
    import datetime as D
    for i in range(0, 40000, 7):
        assert G.day_of((D.date(1970, 1, 1) + D.timedelta(i)).isoformat()) == i


def test_digits_in_groups():
    v = f"IMO {SHIP[:3]} {SHIP[3:]}"
    assert look(site(uk=uk_list(uk_entry("R1", [v]))))["state"] == "HIT" and look(site(us=us_list(us_entry(1, ids=[(VRI, v)]))))["state"] == "HIT"


def test_a_list_whose_number_field_has_a_new_name_is_never_clear():
    """All entries are there, but no number can be read: that is not a clear list."""
    assert look(site(us=US0.replace("<idNumber>IMO ", "<number>").replace("idNumber>", "number>")))["why"] == {"US": "LAYOUT"} and look(site(uk=uk_list(firms=7)))["why"] == {"UK": "LAYOUT"}
    some = lambda k: uk_list(*(uk_entry(f"NON{i}") for i in range(k)))
    assert look(site(uk=some(26)))["why"] == {} and look(site(uk=some(27)))["why"] == {"UK": "LAYOUT"}                          # more than 1 ship in 20 without a number (500 have one)
    assert look(site(us=us_list(firms=399)))["why"] == {"US": "LAYOUT"} and look(site(us=us_list(ships=1199)))["why"] == {"US": "LAYOUT"} and look(site(uk=uk_list(ships=499)))["why"] == {"UK": "LAYOUT"}


def test_company_numbers_of_the_uk_list():
    """The first live attack: a manager whose number stands only in the UK list was paid. These are the forms in which that list prints such numbers."""
    for tag, v in (("BusinessRegistrationNumber", "{n} (IMO COMPANY NUMBER)"), ("OtherInformation", "Listed in 2018. IMO NUMBER: {n}. Flag unknown."), ("OtherInformation", "(IMO) NUMBER: {n}."), ("IMONumber", "{n}")):
        r = look(site(uk=uk_list(uk_entry("RUS3703", kind="Entity", other=[(tag, v.format(n=MANAGER))]))))
        assert [(h["role"], h["list"], h["entry"]) for h in r["hits"]] == [("MANAGER", "UK", "RUS3703")], v
    for kind, tag, v in (("Entity", "PhoneNumber", MANAGER), ("Ship", "OtherInformation", "IMO " + MANAGER), ("Entity", "OtherInformation", "MAXIMO " + MANAGER)):
        assert look(site(uk=uk_list(uk_entry("RUS3703", [SHIP2] if kind == "Ship" else [], kind, [(tag, v)]))))["state"] == "CLEAR", (kind, tag)


@pytest.mark.parametrize("form", ["IMO {a} {b} / 9176187", "9176187; {n}", "{a} {b} (2)", "IMO {a}  {b}", "IMO {a}\u2013{b}", "2 {a}.{b}"])
def test_forms_of_the_first_live_attack(form):
    v = form.format(n=SHIP, a=SHIP[:3], b=SHIP[3:])
    assert look(site(us=us_list(us_entry(1, ids=[(VRI, v)]))))["state"] == "HIT" and look(site(uk=uk_list(uk_entry("R1", [v]))))["state"] == "HIT"


def test_the_type_of_a_number_can_say_imo_and_a_web_address_is_no_number():
    assert look(site(us=us_list(us_entry(1, "Entity", [("IMO Company Number", OWNER)]))))["state"] == "HIT"
    assert look(site(us=us_list(us_entry(1, "Entity", [("Website", "www.imo-lines1.example")]), us_entry(2, "Individual", [("Tax ID", "AIMO" + OWNER)]))))["state"] == "CLEAR"


@pytest.mark.parametrize("tag, v", [("UKStatementofReasons", "It runs ships. VesselIMO: {n}."), ("CompanyIMONumber", "{n}"), ("imoNumber", "{n}"), ("OtherInformation", "Company&#10;IMO<br/>\n   {n}"), ("OtherInformation", "SHIPOWNERIMO {n}"),
                                    ("OtherInformation", "I.M.O. {n}"), ("OtherInformation", "IMO <b>{n}</b>"), ("OtherInformation", "{a}<!-- x -->{b} IMO"), ("OtherInformation", "IMO {a}&nbsp;{b}")])
def test_forms_of_the_second_live_attack(tag, v):
    f = lambda n: v.format(n=n, a=n[:3], b=n[3:])
    for number, role in ((OWNER, "OWNER"), (SHIP, "SHIP")):                                                # a ship that the entry of a listed company names counts too
        assert [h["role"] for h in look(site(uk=uk_list(uk_entry("RUS3703", kind="Entity", other=[(tag, f(number))]))))["hits"]] == [role]
        us = us_entry("7", "Entity").replace("    <programList>", f"    <{tag}>{f(number)}</{tag}>\r\n    <programList>", 1)
        assert [h["role"] for h in look(site(us=us_list(us)))["hits"]] == [role]
    assert [h["role"] for h in look(site(us=us_list(us_entry(1, ids=[("Vessel  registration\nIDENTIFICATION", SHIP)]))))["hits"]] == ["SHIP"]


def test_a_story_about_a_listed_ship_can_name_other_ships():
    assert look(site(uk=uk_list(uk_entry("RUS1", [SHIP2], other=[("UKStatementofReasons", "It met the ship IMO " + SHIP)]))))["state"] == "CLEAR"


def test_what_is_listed_with_a_wrong_check_digit():
    bad = SHIP[:6] + str((int(SHIP[6]) + 1) % 10)
    assert look(site(uk=uk_list(uk_entry("RUS1", [bad]))))["without_number"]["UK"] == 1 and not G.check_digit_ok("0" + SHIP[:6], "ship")


def test_the_page_is_read_before_the_file():
    """A publication between the two is then noticed at the next check."""
    seen, s = [], site()
    G.read_whole(lambda u: seen.append(u) or s[u], "UK", "2026-12-31T10:00:00Z", "")
    assert seen == [G.UK_INDEX, G.UK_LIST]
