"""A second program for the same rules. It was written from the text of spec/rules.md alone, by a separate helper that had not seen the contract. Its reports on the
text led to several corrections of the rules. After its last report three short places were changed here by the author of the contract: which numbers are right
(0000000 and ship numbers with a zero in front are not), field names with imo in any capitals, and a tag inside idType or idNumber.
tests/test_second.py compares the two."""
import html
import json
import re
import unicodedata
from datetime import date, datetime, timedelta

US_FILE = "https://sanctionslistservice.ofac.treas.gov/api/PublicationPreview/exports/SDN.XML"
UK_FILE = "https://sanctionslist.fcdo.gov.uk/docs/UK-Sanctions-List.xml"
US_INDEX = "https://sanctionslistservice.ofac.treas.gov/changes/history/%04d/%02d"
UK_INDEX = "https://www.gov.uk/api/content/government/publications/the-uk-sanctions-list"
UK_BASE = "/government/publications/the-uk-sanctions-list"

# least counts, read at every call so that a test can lower them
MIN_US, MIN_UK = 15000, 5000
MIN_US_SHIPS, MIN_US_FIRMS = 1200, 400  # entries that give such a number
MIN_UK_SHIPS, MIN_UK_FIRMS = 500, 8

FIRST_STAGE = 1
DAY = 86400
ROLES = {"SHIP": "ship", "OWNER": "company", "MANAGER": "company"}


# ---------------------------------------------------------------- small things
def _real_day(text):
    if not isinstance(text, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", text):
        return None
    try:
        return date(int(text[:4]), int(text[5:7]), int(text[8:]))
    except ValueError:
        return None


def _time(now):
    return datetime.strptime(now, "%Y-%m-%dT%H:%M:%SZ")


def right_number(kind, text):
    if not isinstance(text, str) or not re.fullmatch(r"[0-9]{7}", text) or text == "0000000":
        return False
    d = [int(c) for c in text]
    if kind == "ship":
        return d[0] != 0 and sum(a * b for a, b in zip(d, (7, 6, 5, 4, 3, 2))) % 10 == d[6]
    total = sum(a * b for a, b in zip(d, (8, 6, 4, 2, 9, 7)))
    return (11 - total % 11) % 10 == d[6]


# ---------------------------------------------------------------- the lists
class _Layout(Exception):
    pass


def _plain(text):
    return " ".join(unicodedata.normalize("NFKC", html.unescape(text)).upper().split()).replace("I.M.O", "IMO")


_ATTR = r"""(?:\s(?:[^<>"']|"[^"]*"|'[^']*')*)?"""
_ROW = re.compile(r"[0-9]+")
_MARK = re.compile(r"(?<![A-Z])(?:VESSEL|SHIP|COMPANY|OWNER|MANAGER|OPERATOR)*IMO")
_EMPTY = re.compile(r"<([A-Za-z_][\w:.\-]*)%s(?:(?<=/)>|/>|></\1>)" % _ATTR)
_FIELD = re.compile(r"<([A-Za-z_][\w:.\-]*)%s(?<!/)>((?:[^<]|<(?![A-Za-z_/]))*)</\1>" % _ATTR)
_UID = re.compile(r"<uid%s>(.*?)</uid>" % _ATTR, re.S)
_NOTE = re.compile(r"<!--.*?-->", re.S)
_SHAPE = re.compile(r"</?(?:a|b|br|div|em|font|i|li|p|span|strong|u|ul)%s/?>" % _ATTR, re.I)


def _read_entry(body):
    """Notes, then tags that only shape a text, then empty tags are a space."""
    return _EMPTY.sub(" ", _SHAPE.sub(" ", _NOTE.sub(" ", body)))


def _loose(body, tag):
    """Text of every <tag>...</tag>; a tag inside is a part of the text."""
    return re.findall(r"<%s%s(?<!/)>(.*?)</%s>" % (tag, _ATTR, tag), body, re.S)


def _named(tag):
    return "IMO" in tag.upper()


def numbers_of(text):
    """The numbers of a text, zeros at the front left out."""
    text = _plain(text)
    rows = list(_ROW.finditer(text))
    out = {m.group() for m in rows if len(m.group()) >= 6}
    for i, first in enumerate(rows):
        digits, last = first.group(), first
        for m in rows[i + 1:]:
            if len(digits) >= 7 or not re.fullmatch(r"[^A-Z]{1,3}", text[last.end():m.start()], re.S):
                break
            digits, last = digits + m.group(), m
            if len(digits) == 7:
                out.add(digits)
    return {n.lstrip("0") for n in out}


def is_marked(text):
    return bool(_MARK.search(_plain(text)))


def _fields(body):
    """[(name, text)] of every tag without another tag inside."""
    return _FIELD.findall(body)


def _kind(body, tag, kinds=None):
    """The text of the one <tag> of an entry, attributes allowed."""
    found = [t for name, t in _fields(body) if name == tag]
    if len(found) != 1 or len(re.findall(r"<%s(?=[\s/>])" % tag, body)) != 1:
        raise _Layout(tag)
    if not found[0] or (kinds and found[0] not in kinds):
        raise _Layout(tag)
    return found[0]


def _right(kind, number):
    """Only the check digit, zeros put at the front."""
    if len(number) > 7:
        return False
    d = [int(c) for c in number.zfill(7)]
    if not any(d) or kind == "ship" and not d[0]:
        return False
    if kind == "ship":
        return sum(a * b for a, b in zip(d, (7, 6, 5, 4, 3, 2))) % 10 == d[6]
    return (11 - sum(a * b for a, b in zip(d, (8, 6, 4, 2, 9, 7))) % 11) % 10 == d[6]


def _sort(numbers, imo_number):
    """Numbers of an Individual or Entity entry -> ship numbers, company numbers."""
    firms = {n for n in numbers if _right("company", n)}
    return {n for n in numbers if _right("ship", n) and (imo_number or n not in firms)}, firms


class _Numbers:
    """What the entries of one list give."""

    def __init__(self):
        self.ship, self.company = {}, {}
        self.vessels = self.with_ship = self.with_firm = 0

    def add(self, name, vessel, plain, imo_number=frozenset()):
        if vessel:
            ships, firms = {n for n in plain | imo_number if _right("ship", n)}, set()
            self.vessels += 1
            self.with_ship += bool(ships)
        else:
            a, b = _sort(plain, False), _sort(imo_number, True)
            ships, firms = a[0] | b[0], a[1] | b[1]
            self.with_firm += bool(firms)
        for where, found in ((self.ship, ships), (self.company, firms)):
            for n in found:
                where.setdefault(n, set()).add(name)

    def done(self, day, least_ships, least_firms):
        without = self.vessels - self.with_ship
        if self.with_ship < least_ships or self.with_firm < least_firms or without * 20 > self.vessels:
            raise _Layout("numbers")
        return day, {"ship": self.ship, "company": self.company}, without


def _entries(text, tag):
    """Every <tag>...</tag>; as many as are opened, also with attributes."""
    found = re.findall("<%s>(.*?)</%s>" % (tag, tag), text, re.S)
    if len(found) != len(re.findall(r"<%s(?=[\s/>])" % tag, text)):
        raise _Layout("entries")
    return found


def _all(body, tag):
    """Text of every <tag>...</tag>; every opened one must be closed."""
    a, b = "<%s>" % tag, "</%s>" % tag
    opened = body.count(a)
    if opened != body.count(b):
        raise _Layout(tag)
    if not opened:
        return []
    found = re.findall(re.escape(a) + "(.*?)" + re.escape(b), body, re.S)
    if len(found) != opened:
        raise _Layout(tag)
    return found


def _one(body, tag):
    found = _all(body, tag)
    if len(found) != 1:
        raise _Layout(tag)
    return found[0]


def _file_date(head, tag, day_first):
    m = re.fullmatch(r"([0-9]{2})/([0-9]{2})/([0-9]{4})", _one(head, tag))
    if not m:
        raise _Layout("date")
    a, b, y = map(int, m.groups())
    try:
        return date(y, b, a) if day_first else date(y, a, b)
    except ValueError:
        raise _Layout("date")


def _read_us(text):
    """-> date, {"ship": {number: names}, "company": ...}, count of vessels without number"""
    if not text.rstrip().endswith("</sdnList>"):
        raise _Layout("end")
    head = text[:5000]
    day, count = _file_date(head, "Publish_Date", False), _one(head, "Record_Count")
    entries = _entries(text, "sdnEntry")
    if not _ROW.fullmatch(count) or int(count) != len(entries) or len(entries) < MIN_US:
        raise _Layout("count")
    book = _Numbers()
    for e in map(_read_entry, entries):
        name = _UID.search(e)
        if not name or not _ROW.fullmatch(name.group(1)):
            raise _Layout("uid")
        kind = _kind(e, "sdnType", ("Individual", "Entity", "Vessel", "Aircraft"))
        if kind == "Aircraft":
            continue
        mine = set()
        for tag, t in _fields(e):
            if _named(tag) or is_marked(t):
                mine |= numbers_of(t)
        for i in _loose(e, "id"):
            for id_type in _loose(i, "idType") or [""]:
                for t in _loose(i, "idNumber"):
                    id_type, t = (re.sub(r"</?[A-Za-z_][^<>]*>", " ", y) for y in (id_type, t))
                    if is_marked(id_type + ":" + t):
                        mine |= numbers_of(id_type + ":" + t)
                    if kind == "Vessel" and _plain(id_type) == "VESSEL REGISTRATION IDENTIFICATION":
                        mine |= numbers_of(t)
        book.add(name.group(1), kind == "Vessel", mine)
    return book.done(day, MIN_US_SHIPS, MIN_US_FIRMS)


def _read_uk(text):
    if not text.rstrip().endswith("</Designations>"):
        raise _Layout("end")
    day = _file_date(text[:5000], "DateGenerated", True)
    entries = _entries(text, "Designation")
    if len(entries) < MIN_UK:
        raise _Layout("count")
    book = _Numbers()
    for e in map(_read_entry, entries):
        name = _kind(e, "UniqueID")
        kind = _kind(e, "IndividualEntityShip", ("Individual", "Entity", "Ship"))
        plain, imo_number = set(), set()
        for tag, t in _fields(e):
            if tag == "IMONumber":
                imo_number |= numbers_of(t)
            elif tag == "UKStatementofReasons" and kind == "Ship":
                continue
            elif _named(tag) or is_marked(t):
                plain |= numbers_of(t)
        book.add(name, kind == "Ship", plain, imo_number)
    return book.done(day, MIN_UK_SHIPS, MIN_UK_FIRMS)


def _get(load, url):
    try:
        status, text = load(url)
    except Exception:
        return None
    return text if status == 200 and isinstance(text, str) else None


def _json(load, url):
    text = _get(load, url)
    if text is None:
        return None
    try:
        return json.loads(text)
    except (ValueError, RecursionError):
        return None


def _stamp(value):
    """A text of the last publication: begins with a real day, at most 40 signs."""
    return value if isinstance(value, str) and len(value) <= 40 and _real_day(value[:10]) else None


def _index_us(load, today):
    y, m = today.year, today.month
    for _ in range(3):
        records = _json(load, US_INDEX % (y, m))
        if not isinstance(records, list):
            return None
        if records:
            texts = [_stamp(r.get("datePublished")) if isinstance(r, dict) else None for r in records]
            return None if None in texts else max(texts)
        y, m = (y, m - 1) if m > 1 else (y - 1, 12)
    return None


def _index_uk(load, today):
    page = _json(load, UK_INDEX)
    if not isinstance(page, dict) or page.get("base_path") != UK_BASE or page.get("withdrawn_notice"):
        return None
    return _stamp(page.get("public_updated_at"))


_LISTS = {"US": (US_FILE, _read_us, _index_us), "UK": (UK_FILE, _read_uk, _index_uk)}


def last_publication(load, name, now):
    """The text of the last publication, "" if it can not be read."""
    return _LISTS[name][2](load, _time(now).date()) or ""


def read_whole(load, name, now, before):
    today = _time(now).date()
    url, read, _ = _LISTS[name]
    published = last_publication(load, name, now)
    if not published:
        return {"why": "INDEX"}
    text = _get(load, url)
    if text is None:
        return {"why": "FETCH"}
    try:
        day, book, without = read(text)
    except _Layout:
        return {"why": "LAYOUT"}
    if day < _real_day(published[:10]) or (before and day < _real_day(before)):
        return {"why": "OLD"}
    if day > today + timedelta(days=1):
        return {"why": "FUTURE"}
    return {"date": day.isoformat(), "published": published, "without": without, **book}


def judge(wanted, lists, published, now):
    hits, dates, reasons, without = set(), {}, {}, {}
    for name in _LISTS:
        one = lists.get(name)
        if not one:
            reasons[name] = "MISSING"
        elif _time(now) - _time(one["read_at"]) >= timedelta(seconds=DAY):
            reasons[name] = "AGED"
        elif not published.get(name):
            reasons[name] = "INDEX"
        elif published[name] != one["published"]:
            reasons[name] = "CHANGED"
        else:
            dates[name], without[name] = one["date"], one["without"]
            for role, kind, number in wanted:
                for entry in one[kind].get(number.lstrip("0"), ()):
                    hits.add((role, number, name, entry))
    result = "HIT" if hits else "NOT_READ" if reasons else "CLEAR"
    return {"result": result, "hits": hits, "dates": dates, "reasons": reasons, "without": without}


# ---------------------------------------------------------------- the contract
class Refused(Exception):
    pass


def _need(ok, why):
    if not ok:
        raise Refused(why)


def _same(who):
    return who.lower() if isinstance(who, str) else who


class _Deal:
    pass


class Book:
    def __init__(self):
        self.deals, self.lists, self.checks = {}, {}, []
        self.credits, self.received, self.withdrawn = {}, 0, 0

    # -- helpers
    def _deal(self, number, *states):
        d = self.deals.get(number) if type(number) is int else None
        _need(d, "no such deal")
        _need(not states or d.state in states, "state")
        return d

    def _stage(self, d, stage, *states):
        _need(type(stage) is int and 0 <= stage - FIRST_STAGE < len(d.stages), "no such stage")
        s = d.stages[stage - FIRST_STAGE]
        _need(s["state"] in states, "stage state")
        return s

    @staticmethod
    def _today(now):
        try:
            return _time(now).date()
        except (TypeError, ValueError):
            raise Refused("now")

    @staticmethod
    def _wanted(d):
        return [[r, ROLES[r], d.numbers[r]] for r in ROLES]

    def _store(self, deal, now, got):
        self.checks.append((deal, now, got))

    def _read(self, load, d, now, extra=()):
        self._today(now)
        published = {name: last_publication(load, name, now) for name in _LISTS}
        return judge(self._wanted(d) + list(extra), self.lists, published, now)

    @staticmethod
    def _freeze(d, now, hits, dates):
        """Matches of the deal's own numbers: freeze, or add to a freeze."""
        if d.state != "FROZEN":
            d.state, d.frozen_since = "FROZEN", now
        d.first_clear = None
        for role, number, name, _ in hits:
            d.remembered[(ROLES[role], number, name)] = dates[name]

    def _credit(self, who, amount):
        who = _same(who)
        if amount:
            self.credits[who] = self.credits.get(who, 0) + amount

    def _return(self, d, stages):
        for s in stages:
            s["state"] = "RETURNED"
            self._credit(d.charterer, s["amount"])
        self._finish(d)

    @staticmethod
    def _finish(d):
        if all(s["state"] in ("PAID", "RETURNED") for s in d.stages):
            d.state, d.remembered, d.first_clear, d.proposal = "CLOSED", {}, None, None

    # -- the deal
    def offer(self, who, now, owner, referee, ship, owner_company, manager_company, stages, end_date):
        who, owner, referee = map(_same, (who, owner, referee))
        today = self._today(now)
        _need(all(isinstance(a, str) and a for a in (who, owner, referee)), "account")
        _need(len({who, owner, referee}) == 3, "three different accounts")
        _need(right_number("ship", ship), "SHIP")
        _need(right_number("company", owner_company), "OWNER")
        _need(right_number("company", manager_company), "MANAGER")
        _need(isinstance(stages, (list, tuple)) and 2 <= len(stages) <= 6, "2 to 6 stages")
        made = []
        for s in stages:
            _need(isinstance(s, (list, tuple)) and len(s) == 2, "stage")
            name, amount = s
            _need(isinstance(name, str) and re.fullmatch(r"[ -~]{1,60}", name) and name == name.strip(" "), "name")
            _need(type(amount) is int and 1 <= amount <= 10 ** 27, "amount")
            made.append({"name": name, "amount": amount, "state": "WAITING", "claimed": None})
        end = _real_day(end_date)
        _need(end and today < end <= today + timedelta(days=730), "end date")
        d = _Deal()
        d.charterer, d.owner, d.referee = who, owner, referee
        d.numbers = {"SHIP": ship, "OWNER": owner_company, "MANAGER": manager_company}
        d.stages, d.end, d.state = made, end, "OFFERED"
        d.accepted, d.last_clear, d.first_clear = set(), None, None
        d.remembered, d.proposal, d.frozen_since = {}, None, None
        self.deals[len(self.deals) + 1] = d
        return len(self.deals)

    def _accepted(self, d, side):
        _need(side not in d.accepted, "already accepted")
        d.accepted.add(side)
        if len(d.accepted) == 2:
            d.state = "ACCEPTED"

    def accept(self, who, now, deal, ship, owner_company, manager_company):
        d = self._deal(deal, "OFFERED")
        _need(_same(who) == d.owner, "only the owner")
        typed = {"SHIP": ship, "OWNER": owner_company, "MANAGER": manager_company}
        _need(typed == d.numbers, "other numbers")
        self._accepted(d, "owner")

    def accept_referee(self, who, now, deal):
        d = self._deal(deal, "OFFERED")
        _need(_same(who) == d.referee, "only the referee")
        self._accepted(d, "referee")

    def decline(self, who, now, deal):
        d = self._deal(deal, "OFFERED", "ACCEPTED")
        _need(_same(who) in (d.charterer, d.owner, d.referee), "not a party")
        d.state = "CANCELLED"

    def lock(self, who, now, deal, value):
        if type(value) is not int or value <= 0:
            return False
        self.received += value
        d = self.deals.get(deal) if type(deal) is int else None
        try:
            fits = (d is not None and d.state == "ACCEPTED" and _same(who) == d.charterer
                    and value == sum(s["amount"] for s in d.stages)
                    and _time(now).date() <= d.end and d.last_clear is not None
                    and _time(now) - _time(d.last_clear) <= timedelta(seconds=DAY)
                    and not any(n.lstrip("0") in one[ROLES[r]]
                                for r, n in d.numbers.items() for one in self.lists.values()))
        except (TypeError, ValueError):
            fits = False
        if fits:
            d.state = "ACTIVE"
        else:
            self._credit(who, value)
        return fits

    # -- reading
    def read_list(self, who, now, load, name):
        self._today(now)
        _need(isinstance(name, str) and name in _LISTS, "US or UK")
        got = read_whole(load, name, now, self.lists.get(name, {}).get("date", ""))
        _need("why" not in got, got.get("why"))
        self.lists[name] = dict(got, read_at=now)
        return True

    def check(self, who, now, load, deal):
        d = self._deal(deal, "ACCEPTED", "ACTIVE", "FROZEN")
        got = self._read(load, d, now)
        _need(got["result"] != "NOT_READ", ("NOT_READ", got["reasons"]))
        self._store(deal, now, got)
        if got["result"] == "HIT":
            if d.state == "ACCEPTED":
                d.state = "REFUSED"
            else:
                self._freeze(d, now, got["hits"], got["dates"])
        elif d.state == "ACCEPTED":
            d.last_clear = now
        elif d.state == "FROZEN" and self._counts(d, got["dates"]):
            if d.first_clear is None:
                d.first_clear = now
            elif _time(now) - _time(d.first_clear) >= timedelta(seconds=DAY):
                d.state, d.remembered, d.first_clear = "ACTIVE", {}, None
        return got["result"]

    @staticmethod
    def _counts(d, dates):
        now_has = {(ROLES[r], n) for r, n in d.numbers.items()}
        return all(dates[l] > day for (kind, n, l), day in d.remembered.items() if (kind, n) in now_has)

    def pay(self, who, now, load, deal, stage):
        d = self._deal(deal, "ACTIVE")
        s = self._stage(d, stage, "DONE")
        got = self._read(load, d, now)
        _need(got["result"] != "NOT_READ", ("NOT_READ", got["reasons"]))
        self._store(deal, now, got)
        if got["result"] == "HIT":
            self._freeze(d, now, got["hits"], got["dates"])
        else:
            s["state"] = "PAID"
            self._credit(d.owner, s["amount"])
            self._finish(d)
        return got["result"]

    # -- is a stage done
    def claim(self, who, now, deal, stage):
        d = self._deal(deal, "ACTIVE", "FROZEN")
        _need(_same(who) == d.owner, "only the owner")
        _need(self._today(now) <= d.end, "after the end date")
        s = self._stage(d, stage, "WAITING")
        _need(s is next(x for x in d.stages if x["state"] == "WAITING"), "not the first waiting stage")
        s["state"], s["claimed"] = "CLAIMED", now

    def answer(self, who, now, deal, stage, done):
        d = self._deal(deal, "ACTIVE", "FROZEN")
        _need(_same(who) == d.charterer, "only the charterer")
        _need(type(done) is bool, "yes or no")
        s = self._stage(d, stage, *(("CLAIMED", "DISPUTED") if done else ("CLAIMED",)))
        s["state"] = "DONE" if done else "DISPUTED"

    def decide(self, who, now, deal, stage, done):
        d = self._deal(deal, "ACTIVE", "FROZEN")
        _need(_same(who) == d.referee, "only the referee")
        _need(type(done) is bool, "yes or no")
        self._today(now)
        s = self._stage(d, stage, "CLAIMED", "DISPUTED")
        _need(s["state"] == "DISPUTED"
              or _time(now) - _time(s["claimed"]) >= timedelta(seconds=604800), "too early")
        s["state"] = "DONE" if done else "WAITING"

    # -- changes
    def _change_holds(self, d, now, what, value):
        today = self._today(now)
        if what == "END_DATE":
            day = _real_day(value)
            _need(today <= d.end, "the end date has passed")
            _need(day and d.end < day <= today + timedelta(days=730), "END_DATE")
            return
        _need(isinstance(what, str) and what in ROLES, "what")
        _need(right_number(ROLES[what], value) and value != d.numbers[what], "number")
        _need(not (what == "OWNER" and d.state == "FROZEN"), "OWNER while FROZEN")

    def propose(self, who, now, deal, what, value):
        d = self._deal(deal, "ACTIVE", "FROZEN")
        _need(_same(who) in (d.charterer, d.owner), "only the two sides")
        self._change_holds(d, now, what, value)
        d.proposal = (what, value, _same(who))

    def agree(self, who, now, load, deal, what, value):
        d = self._deal(deal, "ACTIVE", "FROZEN")
        _need(_same(who) in (d.charterer, d.owner), "only the two sides")
        _need(d.proposal, "no proposal")
        _need(_same(who) != d.proposal[2], "the other side agrees")
        _need((what, value) == d.proposal[:2], "not the same change")
        self._change_holds(d, now, what, value)
        if what == "END_DATE":
            d.end, d.proposal = _real_day(value), None
            return None
        got = self._read(load, d, now, [["NEW", ROLES[what], value]])
        new = {h for h in got["hits"] if h[0] == "NEW"}
        present = got["hits"] - new
        if not new and got["reasons"]:
            _need(present and d.state == "ACTIVE", ("NOT_READ", got["reasons"]))
        self._store(deal, now, got)
        d.proposal = None
        change = not new and (d.state == "FROZEN" or not present)
        if present:
            self._freeze(d, now, present, got["dates"])
        if change:
            d.numbers[what] = value
            d.first_clear = None
        return got["result"]

    # -- the end
    def give_back(self, who, now, deal):
        d = self._deal(deal, "ACTIVE", "FROZEN")
        _need(_same(who) == d.owner, "only the owner")
        self._return(d, [s for s in d.stages if s["state"] not in ("PAID", "RETURNED")])

    def close(self, who, now, deal):
        d = self._deal(deal, "ACTIVE", "FROZEN")
        _need(self._today(now) > d.end, "the end date has not passed")
        unpaid = [s for s in d.stages if s["state"] not in ("PAID", "RETURNED")]
        passed = datetime(d.end.year, d.end.month, d.end.day) + timedelta(days=1)
        since = _time(now) - passed
        if since >= timedelta(seconds=31536000):
            pass  # everything unpaid, whatever the state
        elif d.state == "FROZEN":
            _need(_time(now) - _time(d.frozen_since) >= timedelta(seconds=2592000), "30 days after the freeze")
        else:
            unpaid = [s for s in unpaid if s["state"] != "DONE"]
            if since < timedelta(seconds=2592000):
                _need(all(s["state"] == "WAITING" for s in unpaid), "a stage is claimed or disputed")
            _need(unpaid, "nothing to give back")
        self._return(d, unpaid)

    def withdraw(self, who, now):
        who = _same(who)
        _need(self.credits.get(who, 0) > 0, "no credit")
        amount = self.credits.pop(who)
        self.withdrawn += amount
        return amount

    # -- views
    def state(self, deal):
        d = self._deal(deal)
        return {"state": d.state, "stages": [s["state"] for s in d.stages], "numbers": dict(d.numbers),
                "end_date": d.end.isoformat(), "remembered": dict(d.remembered),
                "first_clear": d.first_clear, "proposal": d.proposal[:2] if d.proposal else None}

    def money(self):
        held = sum(s["amount"] for d in self.deals.values() if d.state in ("ACTIVE", "FROZEN")
                   for s in d.stages if s["state"] not in ("PAID", "RETURNED"))
        return {"received": self.received, "withdrawn": self.withdrawn,
                "credited": sum(self.credits.values()), "held": held, "credits": dict(self.credits)}
