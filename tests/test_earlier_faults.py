"""Every kind of fault for which an earlier contract of ours was sent back, tried on this one."""
from .common import *  # noqa

A = site(us=us_list(us_entry(900001, ids=[(VRI, "IMO " + SHIP)])))


def test_two_calendars_around_midnight(desk):
    """Settlement Calendar: one rule used the local day and another the universal day. Here the last second of the end date belongs to it, for every call."""
    n = desk.active(end="2027-01-01")
    desk.at("2027-01-01T23:59:59Z")
    desk.as_("owner", "claim", n, 1)
    refused(lambda: desk.as_("stranger", "close", n), "after that day")
    desk.at("2027-01-02T00:00:00Z")
    refused(lambda: desk.as_("owner", "claim", n, 2), "passed")
    desk.as_("charterer", "answer", n, 1, True)
    assert desk.as_("stranger", "close", n)["returned"] == str(8 * WEI)
    for now, ok in (("2026-12-28T23:59:59Z", "FUTURE"), ("2026-12-29T00:00:00Z", "CLEAR")):                                    # the date of a list may be one day ahead of universal time
        r = look(site(us_days=("2026-12-30",)), now=now)
        assert (r["why"].get("US") or r["state"]) == ok


def test_month_and_day_are_never_exchanged():
    """The two lists print dates the other way round. 1 February is not 2 January."""
    r = look(site(us=us_list(date="02/01/2027"), uk=uk_list(date="01/02/2027"), us_days=("2027-02-01",), uk_day="2027-02-01"), now="2027-02-01T10:00:00Z")
    assert r["dates"] == {"US": "2027-02-01", "UK": "2027-02-01"}
    r = look(site(us=us_list(date="01/02/2027"), uk=uk_list(date="01/02/2027"), us_days=("2027-02-01",), uk_day="2027-02-01"), now="2027-02-01T10:00:00Z")
    assert r["why"] == {"US": "OLD"}


def test_part_of_an_answer_is_not_accepted(desk):
    """Attribution Desk, MeterReader: validators accepted an answer that was only nearly the same. Here one other letter anywhere is a no."""
    n = desk.active()
    desk.web(us=us_list(us_entry(900001, ids=[(VRI, "IMO " + SHIP)])))
    desk.as_("stranger", "check", n)
    desk.web(us=us_list(us_entry(900002, ids=[(VRI, "IMO " + SHIP)])))
    assert desk.vm.run_validator() is False


def test_signs_dots_and_longer_numbers():
    """FigureLock, Gen for Med: a number was cut out of a longer one, or lost what stood before it."""
    for v in ("IMO 1" + SHIP, "IMO " + SHIP + "1", "IMO " + SHIP[:6], "IMO " + SHIP[1:]):
        assert look(site(us=us_list(us_entry(1, ids=[(VRI, v)]))))["state"] == "CLEAR", v
    for v in ("IMO -" + SHIP, "IMO ." + SHIP, "IMO #" + SHIP + "."):
        assert look(site(us=us_list(us_entry(1, ids=[(VRI, v)]))))["state"] == "HIT", v


def test_no_answer_is_not_a_no():
    """A blocked page, half a file or an empty one never counts as 'not listed'."""
    for k in (dict(us=None), dict(uk=None), dict(us=US0[:len(US0) // 2]), dict(uk=UK0[:len(UK0) // 2]), dict(us=""), dict(uk="<html>Access denied</html>"), dict(us=us_list(count=9999)), dict(uk=uk_list(fill=100))):
        assert look(site(**k))["state"] == "NOT_READ", k.keys()


def test_asking_again_does_not_change_a_no(desk):
    """Prior Authorization: a refused input was sent again until it passed. A refused deal stays refused, and a hit is a hit every time."""
    n = desk.accepted()
    desk.web(us=us_list(us_entry(900001, ids=[(VRI, "IMO " + SHIP)])))
    assert desk.as_("stranger", "check", n)["state"] == "REFUSED"
    desk.web()
    refused(lambda: desk.as_("stranger", "check", n), "REFUSED")
    assert all(look(A)["state"] == "HIT" for _ in range(3))


def test_a_second_withdrawal_changes_nothing(desk):
    """Attribution Desk: the second withdrawal of one thing changed the record."""
    n = desk.active()
    desk.as_("owner", "give_back", n)
    before = desk.c.get_deal(n)
    refused(lambda: desk.as_("owner", "give_back", n), "CLOSED")
    desk.as_("charterer", "withdraw")
    refused(lambda: desk.as_("charterer", "withdraw"), "nothing is credited")
    assert desk.c.get_deal(n) == before and desk.c.totals()["withdrawn"] == str(10 * WEI)
