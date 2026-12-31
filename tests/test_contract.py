"""The deal: who can do what, when money moves, freezes, changes and the end."""
from .common import *  # noqa

HIT_SHIP = lambda date="12/30/2026", n=SHIP: us_list(us_entry(900001, ids=[(VRI, "IMO " + n)]), date=date)
HIT_OWNER = us_list(us_entry(900002, "Entity", [(IDN, "IMO " + OWNER)]))
HIT_MANAGER = us_list(us_entry(900003, "Entity", [(IDN, "IMO " + MANAGER)]))
UK_SHIP = uk_list(uk_entry("RUS9001", ["IMO" + SHIP]))
JAN = dict(us=us_list(date="01/04/2027"), us_days=("2027-01-04",), uk=uk_list(date="04/01/2027"), uk_day="2027-01-04")


def test_a_whole_voyage(desk):
    n = desk.active()
    d = desk.c.get_deal(n)
    assert (d["state"], d["total"], d["numbers"], desk.c.totals()["held"]) == ("ACTIVE", str(10 * WEI), {"SHIP": SHIP, "OWNER": OWNER, "MANAGER": MANAGER}, str(10 * WEI))
    for i, left in ((1, 8), (2, 5), (3, 0)):
        desk.done(n, i)
        r = desk.as_("stranger", "pay", n, i)
        assert (r["result"], r["stage_state"], desk.c.totals()["held"]) == ("CLEAR", "PAID", str(left * WEI)) and desk.vm.run_validator() is True
        refused(lambda: desk.as_("stranger", "pay", n, i), "PAID" if left else "CLOSED")
    assert desk.c.get_deal(n)["state"] == "CLOSED" and desk.c.credit_of(addr(desk.owner)) == str(10 * WEI)
    assert desk.as_("owner", "withdraw") == {"amount": str(10 * WEI)} and desk.c.credit_of(addr(desk.owner)) == "0"
    refused(lambda: desk.as_("owner", "withdraw"), "nothing is credited")
    refused(lambda: desk.as_("stranger", "check", n), "CLOSED")


def test_validators_need_every_field(desk):
    desk.web(us=HIT_SHIP())
    desk.as_("stranger", "read_list", "US")
    for other in (dict(), dict(us=HIT_SHIP("12/31/2026")), dict(us=HIT_SHIP().replace("900001", "900009")), dict(us=None), dict(us=us_list(us_entry(900001, ids=[(VRI, "IMO " + SHIP)]), us_entry(900002))), dict(us=HIT_SHIP(), us_days=("2026-12-29",))):
        desk.web(**other)
        assert desk.vm.run_validator() is False, other.keys()
    desk.web(us=HIT_SHIP())
    assert desk.vm.run_validator() is True
    n = desk.active()
    desk.read_first = False
    desk.as_("stranger", "check", n)
    assert desk.vm.run_validator() is True
    for other in (dict(us_days=("2026-12-29",)), dict(uk_day="2026-12-29"), dict(uk_page="x"), dict(months={G.US_INDEX + "2026/12": (429, "")})):
        desk.web(**other)
        assert desk.vm.run_validator() is False, other.keys()


def test_offer_refuses_bad_input(desk):
    o, r = addr(desk.owner), addr(desk.referee)
    ok = [o, r, SHIP, OWNER, MANAGER, [["a", 1], ["b", 2]], "2027-01-20"]

    def bad(i, v, why=""):
        a = list(ok)
        a[i] = v
        refused(lambda: desk.as_("charterer", "offer", *a), why)
    for v in (r, addr(desk.charterer), "0x" + "0" * 40, "x", None):
        bad(0, v)
    for v in ("9074728", 9074729, "IMO" + SHIP, OWNER, "", None, SHIP + " "):
        bad(2, v, "IMO ship number")
    for i in (3, 4):
        for v in ("2041998", SHIP, None, 2041999):
            bad(i, v, "IMO company number")
    for v in ([], [["a", 1]], [["a", 1]] * 7, [["a", 1], ["b", 0]], [["a", 1], ["b", -1]], [["a", 1], ["b", True]], [["a", 1], ["b", "2"]], [["a", 1], ["b", 1.5]], [["a", 1], ["", 1]], [["a", 1], [" b", 1]], [["a", 1], ["b\n", 1]],
              [["a", 1], ["é", 1]], [["a", 1], ["b"]], [["a", 1], ["b" * 61, 1]], [["a", 1], ["b", 10 ** 27 + 1]], "ab", None, {"a": 1, "b": 2}):
        bad(5, v)
    for v in ("2026-12-31", "2026-12-30", "2027-02-29", "31/12/2027", "2027-1-20", "2029-01-01", None, 20270120):
        bad(6, v, "end date")
    assert desk.as_("charterer", "offer", *ok)["total"] == "3"


def test_both_must_accept_and_the_owner_types_the_numbers_again(desk):
    n = desk.offer()
    for a in ((SHIP2, OWNER, MANAGER), (SHIP, OWNER2, MANAGER), (SHIP, MANAGER, OWNER), (SHIP, OWNER, None), (int(SHIP), OWNER, MANAGER)):
        refused(lambda: desk.as_("owner", "accept", n, *a), "not the three numbers")
    for who in ("charterer", "referee", "stranger"):
        refused(lambda: desk.as_(who, "accept", n, SHIP, OWNER, MANAGER), "only the owner")
        if who != "referee":
            refused(lambda: desk.as_(who, "accept_referee", n), "only the referee")
    desk.as_("owner", "accept", n, SHIP, OWNER, MANAGER)
    refused(lambda: desk.as_("owner", "accept", n, SHIP, OWNER, MANAGER), "already")
    refused(lambda: desk.as_("stranger", "check", n), "OFFERED")
    assert desk.as_("referee", "accept_referee", n)["state"] == "ACCEPTED"
    refused(lambda: desk.as_("stranger", "decline", n), "only the")
    assert desk.as_("referee", "decline", n)["state"] == "CANCELLED"
    refused(lambda: desk.as_("owner", "decline", n), "CANCELLED")


def test_a_hit_before_the_lock_ends_the_deal(desk):
    for k in (dict(us=HIT_SHIP()), dict(us=HIT_OWNER), dict(us=HIT_MANAGER), dict(uk=UK_SHIP), dict(us=None, uk=UK_SHIP)):
        n = desk.accepted()
        desk.web(**k)
        r = desk.as_("stranger", "check", n)
        assert (r["state"], r["result"]) == ("REFUSED", "HIT")
        assert desk.as_("charterer", "lock", n, value=10 * WEI)["ok"] is False
    assert desk.c.credit_of(addr(desk.charterer)) == str(50 * WEI) and desk.c.totals()["held"] == "0"


def test_money_that_does_not_fit_is_credited_back(desk):
    n, back = desk.accepted(), 0

    def no(who, deal, value, why):
        r = desk.as_(who, "lock", deal, value=value)
        assert r["ok"] is False and why in r["why"] and r["credited_back"] == str(value), r
    no("charterer", n, 10 * WEI, "ask for a check first")
    desk.web()
    desk.as_("stranger", "check", n)
    no("stranger", n, 10 * WEI, "only the charterer")
    no("charterer", n, 10 * WEI - 1, "send exactly")
    no("charterer", n, 0, "send exactly")
    for x in (99, 0, -1, True, "1", None):
        no("charterer", x, 5, "no deal")
    desk.at("2027-01-01T10:00:01Z")
    no("charterer", n, 10 * WEI, "older than 24 hours")
    desk.at("2027-01-01T10:00:00Z")
    assert desk.as_("charterer", "lock", n, value=10 * WEI)["ok"]
    no("charterer", n, 10 * WEI, "ACTIVE")
    late = desk.accepted(end="2027-01-02")
    desk.at("2027-01-02T23:59:59Z")
    desk.web()
    desk.as_("stranger", "check", late)
    desk.at("2027-01-03T00:00:00Z")
    no("charterer", late, 10 * WEI, "end date")


def test_nothing_is_stored_when_the_lists_give_no_answer(desk):
    n = desk.active()
    desk.done(n, 1)
    before = desk.c.get_deal(n), desk.c.totals()
    for day, (k, why) in enumerate(((dict(us=None), "FETCH"), (dict(uk=None), "FETCH"), (dict(uk="blocked"), "LAYOUT"), (dict(us=US0[:-99]), "LAYOUT"), (dict(us=HIT_SHIP("12/18/2026")), "OLD"), (dict(uk_day="2026-12-31"), "OLD"), (dict(uk_page="x"), "INDEX")), 1):
        desk.at(f"2027-01-0{day}T10:00:00Z")
        desk.web(**k)
        for fn in (lambda: desk.as_("stranger", "pay", n, 1), lambda: desk.as_("stranger", "check", n)):
            refused(fn, "AGED")
            assert why in desk.why.values(), (k.keys(), desk.why)                                  # every day the readings of the day before are too old
    assert (desk.c.get_deal(n), desk.c.totals()) == before
    desk.at("2027-01-08T10:00:00Z")
    desk.web(us=us_list(date="12/31/2026"), us_days=("2026-12-31",))
    desk.as_("stranger", "check", n)
    desk.web()
    refused(lambda: desk.as_("stranger", "pay", n, 1), "CHANGED")
    assert desk.why == {"US": "OLD"}                                                       # both the file and the index are now older than what the contract has


def test_a_stored_list_counts_for_less_than_24_hours_and_only_until_the_next_publication(desk):
    n = desk.accepted()
    refused(lambda: desk.as_("stranger", "check", n), "MISSING")
    desk.web()
    desk.read_first = False
    assert desk.read() == {} and desk.as_("stranger", "check", n)["result"] == "CLEAR"
    desk.at("2027-01-01T09:59:59Z")
    assert desk.as_("stranger", "check", n)["result"] == "CLEAR"
    desk.at("2027-01-01T10:00:00Z")
    refused(lambda: desk.as_("stranger", "check", n), "UK list: AGED")
    desk.read("UK")
    refused(lambda: desk.as_("stranger", "check", n), "US list: AGED")
    desk.read("US")
    desk.web(uk_day="2027-01-01")
    refused(lambda: desk.as_("stranger", "check", n), "UK list: CHANGED")
    desk.web(us_days=("2026-12-30", "2027-01-01"))
    refused(lambda: desk.as_("stranger", "check", n), "US list: CHANGED")
    desk.web(uk_page="blocked")
    refused(lambda: desk.as_("stranger", "check", n), "UK list: INDEX")
    desk.web(us=HIT_SHIP(), uk_page="blocked")
    desk.read("US")
    assert desk.as_("stranger", "check", n)["state"] == "REFUSED"                          # one list that counts is enough for a hit
    for x in ("us", "EU", None, 1, ["US"]):
        refused(lambda: desk.as_("stranger", "read_list", x), "US or UK")


def test_the_refusal_of_a_reading_keeps_the_list_that_was_there(desk):
    desk.web(us=HIT_SHIP())
    desk.read()
    before = desk.c.get_list("US")
    assert before["ship"][SHIP] == ["900001"] and before["date"] == "2026-12-30"
    for k in (dict(us=None), dict(us="x"), dict(us=us_list(date="12/29/2026")), dict(us=us_list(date="01/02/2027"))):
        desk.web(**k)
        assert "US" in desk.read()
    assert desk.c.get_list("US") == before
    refused(lambda: desk.c.get_list("EU"), "names are US and UK")


def test_a_hit_at_payment_pays_nothing_and_freezes(desk):
    n = desk.active()
    desk.done(n, 1)
    desk.web(uk=UK_SHIP)
    r = desk.as_("owner", "pay", n, 1)
    assert (r["state"], r["result"], r["stage_state"]) == ("FROZEN", "HIT", "DONE") and desk.c.credit_of(addr(desk.owner)) == "0"
    desk.web()
    refused(lambda: desk.as_("owner", "pay", n, 1), "FROZEN")
    desk.done(n, 2)                                                                        # work can still be claimed and answered; only money stands still
    assert desk.stages(n) == ["DONE", "DONE", "WAITING"]


def test_a_freeze_ends_after_two_clear_checks_on_newer_lists(desk):
    n = desk.active()
    desk.web(us=HIT_SHIP())
    desk.as_("stranger", "check", n)
    desk.at("2027-01-02T10:00:00Z")
    desk.web()                                                                             # the same date, but the number is gone: that does not count
    assert desk.as_("stranger", "check", n)["counts_towards_reopening"] is False
    desk.web(uk=uk_list(date="31/12/2026"))                                                # the other list is newer: that does not count either
    assert desk.as_("stranger", "check", n)["counts_towards_reopening"] is False
    desk.at("2027-01-04T10:00:00Z")
    desk.web(**JAN)
    assert desk.as_("stranger", "check", n)["counts_towards_reopening"] is True
    desk.at("2027-01-05T09:59:59Z")
    assert desk.as_("stranger", "check", n)["state"] == "FROZEN"
    desk.at("2027-01-05T10:00:00Z")
    assert desk.as_("stranger", "check", n)["state"] == "ACTIVE"
    desk.done(n, 1)
    assert desk.as_("owner", "pay", n, 1)["stage_state"] == "PAID" and desk.c.get_deal(n)["past_freezes"] == 1


def test_a_new_hit_starts_the_waiting_again(desk):
    n = desk.active()
    desk.web(us=HIT_SHIP())
    desk.as_("stranger", "check", n)
    desk.at("2027-01-04T10:00:00Z")
    desk.web(**JAN)
    desk.as_("stranger", "check", n)
    desk.at("2027-01-05T09:00:00Z")
    desk.web(**dict(JAN, uk=uk_list(uk_entry("RUS9001", [SHIP]), date="04/01/2027")))
    assert desk.as_("stranger", "check", n)["result"] == "HIT"
    desk.at("2027-01-05T10:00:00Z")
    desk.web(**JAN)
    r = desk.as_("stranger", "check", n)
    assert (r["state"], r["counts_towards_reopening"]) == ("FROZEN", False)                # the UK list must now be newer than 4 January


def test_stage_order_answers_and_the_referee(desk):
    n = desk.active()
    refused(lambda: desk.as_("owner", "claim", n, 2), "first stage")
    for who in ("charterer", "referee", "stranger"):
        refused(lambda: desk.as_(who, "claim", n, 1), "only the owner")
    refused(lambda: desk.as_("charterer", "answer", n, 1, True), "WAITING")
    refused(lambda: desk.as_("stranger", "pay", n, 1), "WAITING")
    desk.as_("owner", "claim", n, 1)
    refused(lambda: desk.as_("owner", "answer", n, 1, True), "only the charterer")
    refused(lambda: desk.as_("referee", "decide", n, 1, True), "7 days")
    refused(lambda: desk.as_("charterer", "answer", n, 1, 1), "true or false")
    desk.as_("charterer", "answer", n, 1, False)
    refused(lambda: desk.as_("charterer", "answer", n, 1, False), "DISPUTED")
    refused(lambda: desk.as_("stranger", "pay", n, 1), "DISPUTED")
    refused(lambda: desk.as_("charterer", "decide", n, 1, True), "only the referee")
    assert desk.as_("referee", "decide", n, 1, False)["stage_state"] == "WAITING"
    desk.as_("owner", "claim", n, 1)
    desk.as_("charterer", "answer", n, 1, False)
    assert desk.as_("charterer", "answer", n, 1, True)["stage_state"] == "DONE"
    refused(lambda: desk.as_("charterer", "answer", n, 1, False), "DONE")
    desk.as_("owner", "claim", n, 2)
    desk.at("2027-01-07T09:59:59Z")
    refused(lambda: desk.as_("referee", "decide", n, 2, True), "7 days")
    desk.at("2027-01-07T10:00:00Z")
    assert desk.as_("referee", "decide", n, 2, True)["stage_state"] == "DONE"
    for x in (0, 4, True, "1", -1, None):
        refused(lambda: desk.as_("owner", "claim", n, x), "no stage")


def test_the_end_date_counts_to_the_last_second_of_the_day(desk):
    n = desk.active(end="2027-01-04")
    desk.done(n, 1)
    desk.at("2027-01-04T23:59:59Z")
    refused(lambda: desk.as_("charterer", "close", n), "2027-01-04")
    desk.as_("owner", "claim", n, 2)
    desk.at("2027-01-05T00:00:00Z")
    refused(lambda: desk.as_("owner", "claim", n, 3), "end date")
    refused(lambda: desk.as_("charterer", "close", n), "decided first")
    desk.as_("charterer", "answer", n, 2, False)
    refused(lambda: desk.as_("charterer", "close", n), "decided first")
    desk.as_("referee", "decide", n, 2, False)
    r = desk.as_("stranger", "close", n)
    assert (r["state"], r["returned"], desk.stages(n)) == ("ACTIVE", str(8 * WEI), ["DONE", "RETURNED", "RETURNED"])
    refused(lambda: desk.as_("stranger", "close", n), "nothing can go back")
    desk.web(**JAN)
    assert desk.as_("stranger", "pay", n, 1)["state"] == "CLOSED"
    assert (desk.c.credit_of(addr(desk.owner)), desk.c.credit_of(addr(desk.charterer))) == (str(2 * WEI), str(8 * WEI))


def test_a_claim_nobody_decides_goes_back_after_30_days(desk):
    n = desk.active(end="2027-01-04")
    desk.as_("owner", "claim", n, 1)
    desk.at("2027-02-03T23:59:59Z")
    refused(lambda: desk.as_("charterer", "close", n), "decided first")
    desk.at("2027-02-04T00:00:00Z")
    assert desk.as_("charterer", "close", n)["returned"] == str(10 * WEI)


def test_still_frozen_at_the_end_gives_everything_back(desk):
    n = desk.active(end="2027-01-04")
    desk.done(n, 1)
    desk.as_("owner", "pay", n, 1)
    desk.done(n, 2)
    desk.web(us=HIT_OWNER)
    desk.as_("stranger", "pay", n, 2)
    refused(lambda: desk.as_("charterer", "close", n), "after that day")
    desk.at("2027-01-30T09:59:59Z")
    refused(lambda: desk.as_("charterer", "close", n), "30 days")
    desk.at("2027-01-30T10:00:00Z")
    r = desk.as_("charterer", "close", n)
    assert (r["state"], r["returned"], desk.stages(n)) == ("CLOSED", str(8 * WEI), ["PAID", "RETURNED", "RETURNED"])
    for fn, a in (("pay", (2,)), ("check", ()), ("claim", (3,)), ("give_back", ()), ("close", ()), ("propose", ("SHIP", SHIP2))):
        refused(lambda: desk.as_("owner", fn, n, *a), "CLOSED")


def test_the_owner_can_give_the_rest_back(desk):
    n = desk.active()
    refused(lambda: desk.as_("charterer", "give_back", n), "only the owner")
    desk.done(n, 1)
    desk.as_("owner", "pay", n, 1)
    assert desk.as_("owner", "give_back", n)["returned"] == str(8 * WEI) and desk.c.get_deal(n)["state"] == "CLOSED"


def test_another_ship_needs_both_sides_and_a_clear_reading(desk):
    n = desk.active()
    desk.as_("owner", "propose", n, "SHIP", SHIP2)
    refused(lambda: desk.as_("owner", "agree", n, "SHIP", SHIP2), "other side")
    refused(lambda: desk.as_("referee", "agree", n, "SHIP", SHIP2), "only the")
    refused(lambda: desk.as_("charterer", "agree", n, "SHIP", SHIP), "exactly this change")
    desk.web(months={G.US_INDEX + "2026/12": (429, "")})
    refused(lambda: desk.as_("charterer", "agree", n, "SHIP", SHIP2), "NOT_READ: US list: INDEX")
    desk.web(us=HIT_SHIP(n=SHIP2))
    r = desk.as_("charterer", "agree", n, "SHIP", SHIP2)
    assert (r["changed"], r["state"], desk.c.get_deal(n)["numbers"]["SHIP"]) == (False, "ACTIVE", SHIP)
    refused(lambda: desk.as_("charterer", "agree", n, "SHIP", SHIP2), "other side")
    desk.web()
    desk.as_("charterer", "propose", n, "SHIP", SHIP2)
    assert desk.as_("owner", "agree", n, "SHIP", SHIP2)["changed"] is True and desk.c.get_deal(n)["numbers"]["SHIP"] == SHIP2
    for what, v, why in (("SHIP", SHIP2, "has now"), ("SHIP", OWNER, "IMO ship"), ("OWNER", SHIP, "IMO company"), ("REFEREE", "x", "what is"), (None, "x", "what is"), ("END_DATE", "2027-01-20", "later"), ("END_DATE", "2027-01-19", "later"), ("END_DATE", "2030-01-19", "end date")):
        refused(lambda: desk.as_("owner", "propose", n, what, v), why)


def test_a_change_can_not_hide_a_listed_number(desk):
    """The ship is on the list, nobody has checked yet, and both sides quickly agree on another one: the deal freezes and the change is not made."""
    n = desk.active()
    desk.as_("owner", "propose", n, "OWNER", OWNER2)
    desk.web(us=HIT_OWNER)
    r = desk.as_("charterer", "agree", n, "OWNER", OWNER2)
    assert (r["state"], r["changed"], desk.c.get_deal(n)["numbers"]["OWNER"]) == ("FROZEN", False, OWNER)
    refused(lambda: desk.as_("owner", "propose", n, "OWNER", OWNER2), "during a freeze")


def test_an_open_proposal_for_the_owner_dies_with_the_freeze(desk):
    n = desk.active()
    desk.as_("owner", "propose", n, "OWNER", OWNER2)
    desk.web(us=HIT_OWNER)
    desk.as_("stranger", "check", n)
    refused(lambda: desk.as_("charterer", "agree", n, "OWNER", OWNER2), "during a freeze")


def test_another_ship_in_a_freeze(desk):
    n = desk.active()
    desk.web(us=HIT_SHIP())
    desk.as_("stranger", "check", n)
    desk.as_("owner", "propose", n, "SHIP", SHIP2)
    desk.web(us=HIT_SHIP(), uk_page="blocked")
    refused(lambda: desk.as_("charterer", "agree", n, "SHIP", SHIP2), "NOT_READ: UK list: INDEX")
    desk.web(us=HIT_SHIP())
    r = desk.as_("charterer", "agree", n, "SHIP", SHIP2)
    assert (r["changed"], r["state"], desk.c.get_deal(n)["freeze"]["seen"]) == (True, "FROZEN", {f"ship|{SHIP}|US": "2026-12-30"})
    assert desk.as_("stranger", "check", n)["counts_towards_reopening"] is True            # the old ship is still listed, the new one is not
    desk.at("2027-01-01T10:00:00Z")
    assert desk.as_("stranger", "check", n)["state"] == "ACTIVE"


def test_another_ship_does_not_wash_a_listed_owner(desk):
    n = desk.active()
    both = us_list(us_entry(1, ids=[(VRI, "IMO " + SHIP)]), us_entry(2, "Entity", [(IDN, "IMO " + OWNER)]))
    desk.web(us=both)
    desk.as_("stranger", "check", n)
    desk.as_("charterer", "propose", n, "SHIP", SHIP2)
    r = desk.as_("owner", "agree", n, "SHIP", SHIP2)
    assert (r["changed"], r["state"], sorted(desk.c.get_deal(n)["freeze"]["seen"])) == (True, "FROZEN", [f"company|{OWNER}|US", f"ship|{SHIP}|US"])
    desk.web()
    assert desk.as_("stranger", "check", n)["counts_towards_reopening"] is False


def test_a_listed_new_ship_in_a_freeze_keeps_the_old_one(desk):
    n = desk.active()
    desk.web(us=HIT_SHIP())
    desk.as_("stranger", "check", n)
    desk.as_("owner", "propose", n, "SHIP", SHIP2)
    desk.web(us=us_list(us_entry(1, ids=[(VRI, "IMO " + SHIP)]), us_entry(2, ids=[(VRI, "IMO " + SHIP2)]), date="12/31/2026"))
    r = desk.as_("charterer", "agree", n, "SHIP", SHIP2)
    assert (r["changed"], desk.c.get_deal(n)["numbers"]["SHIP"], desk.c.get_deal(n)["freeze"]["seen"]) == (False, SHIP, {f"ship|{SHIP}|US": "2026-12-31"})


def test_a_later_end_date(desk):
    n = desk.active(end="2027-01-04")
    desk.as_("owner", "propose", n, "END_DATE", "2027-02-04")
    assert desk.as_("charterer", "agree", n, "END_DATE", "2027-02-04")["changed"] and desk.c.get_deal(n)["end_date"] == "2027-02-04"
    desk.at("2027-02-05T00:00:00Z")
    refused(lambda: desk.as_("owner", "propose", n, "END_DATE", "2027-03-04"), "has passed")


def test_views_refuse_unknown_numbers(desk):
    for x in (0, 1, -1, True, "1", None):
        refused(lambda: desk.c.get_deal(x), "no deal")
        refused(lambda: desk.c.get_check(x), "no check")
    assert set(desk.c.get_rules()["why_not"]) == {"FETCH", "LAYOUT", "INDEX", "OLD", "FUTURE", "MISSING", "AGED", "CHANGED"}


def test_a_ship_that_comes_back_in_a_freeze_is_still_remembered(desk):
    """The listed ship is replaced and then put back. A list of the same date without it does not count for it."""
    n = desk.active()
    desk.web(us=HIT_SHIP())
    desk.as_("stranger", "check", n)
    desk.web()
    for ship in (SHIP2, SHIP):
        desk.as_("owner", "propose", n, "SHIP", ship)
        assert desk.as_("charterer", "agree", n, "SHIP", ship)["changed"] is True
    assert desk.as_("stranger", "check", n)["counts_towards_reopening"] is False


def test_money_never_stays_for_good(desk):
    """A stage is done, but the lists can not be read any more: one year after the end date the money goes back."""
    n = desk.active(end="2027-01-04")
    desk.done(n, 1)
    desk.at("2028-01-04T23:59:59Z")
    desk.as_("stranger", "close", n)
    refused(lambda: desk.as_("stranger", "close", n), "nothing can go back")
    desk.at("2028-01-05T00:00:00Z")
    assert desk.as_("stranger", "close", n) == {"deal": n, "state": "CLOSED", "returned": str(2 * WEI)}


def test_money_is_not_locked_on_a_number_that_the_contract_knows_to_be_listed(desk):
    """The second live attack: listed after the clear check, the list was read again, and the money was still taken."""
    n = desk.accepted()
    desk.web()
    assert desk.as_("stranger", "check", n)["result"] == "CLEAR"
    desk.web(uk=uk_list(uk_entry("RUS1", [SHIP])))
    desk.read("UK")
    r = desk.as_("charterer", "lock", n, value=10 * WEI)
    assert r["ok"] is False and "list" in r["why"] and desk.c.credit_of(addr(desk.charterer)) == str(10 * WEI) and desk.c.get_deal(n)["state"] == "ACCEPTED"
    desk.web()
    assert desk.as_("stranger", "check", n)["result"] == "CLEAR" and desk.as_("charterer", "lock", n, value=10 * WEI)["ok"] is True


def test_the_last_payment_ends_an_open_proposal(desk):
    n = desk.active(stages=(("one", 1), ("two", 2)))
    desk.as_("owner", "propose", n, "END_DATE", "2027-02-20")
    for i in (1, 2):
        desk.done(n, i)
        desk.as_("stranger", "pay", n, i)
    d = desk.c.get_deal(n)
    assert (d["state"], d["proposal"]) == ("CLOSED", None)
