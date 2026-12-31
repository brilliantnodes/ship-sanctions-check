# { "Depends": "py-genlayer:1jb45aa8ynh2a9c9xn3b7qqh8sm5q93hwfp7jqmwsfhh8jpz09h6" }

"""Ship Sanctions Check: hold the money of a voyage, and pay each stage only when the ship, its owner and its manager are on neither of two official sanctions lists.

Brilliant Nodes, December 2026. Research only: not legal advice and not a full sanctions check. Test GEN only.

A charterer locks the price of a voyage in 2 to 6 stages. Once a day somebody asks the contract to read the two lists: every validator that votes loads the whole
sanctions list of the US Treasury or of the United Kingdom itself, and the official ship and company numbers on it are stored. Before every payment
each of them asks both governments whether these are still their latest lists, and code looks for three numbers in them: the ship's IMO number and
the IMO company numbers of the owner and the manager. Checking and paying are one step. One number on one list freezes everything that is not paid
yet. No model is asked and no name is compared. The exact rules are in spec/rules.md, the short ones in get_rules().
"""

from genlayer import *

# ==== engine: begin (pure Python, no GenLayer imports; the tests execute this block directly) ====
import html
import json
import re
import unicodedata

US_HOST = "https://sanctionslistservice.ofac.treas.gov/"
US_LIST = US_HOST + "api/PublicationPreview/exports/SDN.XML"
US_INDEX = US_HOST + "changes/history/"
UK_LIST = "https://sanctionslist.fcdo.gov.uk/docs/UK-Sanctions-List.xml"
UK_INDEX = "https://www.gov.uk/api/content/government/publications/the-uk-sanctions-list"
US_LEAST, UK_LEAST = 15000, 5000            # a list with fewer entries is not taken for the whole list (19,635 and 6,478 in December 2026)
US_SHIPS, US_FIRMS, UK_SHIPS, UK_FIRMS = 1200, 400, 500, 8    # so many entries of ships and of companies must have a number at least (1,543, about 590, 693 and 16 in December 2026)
DAY = 86400                 # a list that was read this long ago must be read again before it can decide anything
WAIT = 86400                # seconds between the two clear checks that end a freeze
FRESH = 86400               # how old the clear check may be when the money is locked
SILENCE = 604800            # after this many seconds without an answer of the charterer the referee can decide
GRACE = 2592000             # a frozen deal can be closed at the earliest this many seconds after the freeze began
LAST = 31536000             # this many seconds after the end date everything that is not paid goes back
AFTER_END = 2592000         # a claim that nobody has decided this many seconds after the end date counts as not done
MAX_DAYS = 730              # the end date is at most this many days away
MIN_STAGES, MAX_STAGES = 2, 6
MAX_AMOUNT = 10 ** 27
MAX_NAME = 60
SHIP_WEIGHTS = (7, 6, 5, 4, 3, 2)
COMPANY_WEIGHTS = (8, 6, 4, 2, 9, 7)
KINDS = {"SHIP": "ship", "OWNER": "company", "MANAGER": "company"}
SHIP_ID = "VESSEL REGISTRATION IDENTIFICATION"
REASONS = "UKStatementofReasons"      # a story; in the entry of a ship it can name other ships
US_TYPES = ("Individual", "Entity", "Vessel", "Aircraft")
UK_TYPES = ("Individual", "Entity", "Ship")
WHY_NOT = {
    "FETCH": "the file could not be loaded just now",
    "LAYOUT": "the file does not have the form that this contract knows, or it is not complete",
    "INDEX": "the government's own page that says when the list was last published could not be read",
    "OLD": "the file is older than the last publication, or older than the list that this contract has",
    "FUTURE": "the file has a date that is not yet",
    "MISSING": "nobody has asked the contract to read this list yet",
    "AGED": "the contract read this list 24 hours ago or earlier",
    "CHANGED": "the government has published again since the contract read this list"}


# ---- official numbers


def check_digit_ok(number, kind: str) -> bool:
    """Seven plain digits whose last one is the check digit of an IMO ship number, or of an IMO company number. No ship number begins with 0."""
    if not isinstance(number, str) or not re.fullmatch(r"[0-9]{7}", number) or number == "0000000" or kind == "ship" and number[0] == "0":
        return False
    total = sum(int(d) * w for d, w in zip(number, SHIP_WEIGHTS if kind == "ship" else COMPANY_WEIGHTS))
    return int(number[6]) == (total % 10 if kind == "ship" else (11 - total % 11) % 10)


def plain(text: str) -> str:
    """Signs resolved, capitals, and every row of white space as one space."""
    return " ".join(unicodedata.normalize("NFKC", html.unescape(text)).upper().split())


def bare(digits: str) -> str:
    return digits.lstrip("0")


def numbers_in(text: str) -> list:
    """The numbers of a text in its plain form: every row of 6 or more digits, and neighbouring rows with 1 to 3 signs between them, none of them a
    letter A-Z, that have 7 digits together (907 4729). Without leading zeros."""
    rows = [(m.start(), m.end(), m[0]) for m in re.finditer(r"[0-9]+", text)]
    out = [d for _a, _b, d in rows if len(d) >= 6]
    for i in range(len(rows)):
        joined, end = rows[i][2], rows[i][1]
        for a, b, d in rows[i + 1:i + 7]:
            if a - end > 3 or re.search(r"[A-Z]", text[end:a]) or len(joined + d) > 7:
                break
            joined, end = joined + d, b
            if len(joined) == 7:
                out.append(joined)
    return [bare(d) for d in out if bare(d)]


def says_imo(text: str) -> bool:
    """The letters IMO (or I.M.O) in a text in its plain form, with no letter directly before them except these words (VesselIMO)."""
    return re.search(r"(?<![A-Z])(?:VESSEL|SHIP|COMPANY|OWNER|MANAGER|OPERATOR)*(?:IMO|I\.M\.O)", text) is not None


def marked(text: str) -> list:
    """The numbers of a field, if the field says that it is about IMO numbers."""
    if "MO" not in text.upper() and "M.O" not in text.upper() and "&" not in text and text.isascii():
        return []
    t = plain(text)
    return numbers_in(t) if says_imo(t) else []


def field_numbers(tag: str, text: str) -> list:
    """The numbers of a field whose name has the letters imo, or whose text says so."""
    return numbers_in(plain(text)) if "imo" in tag.lower() else marked(text)


def inside(tag: str, text: str) -> list:
    return re.findall(rf"<{tag}(?:\s[^>]*)?(?<!/)>(.*?)</{tag}>", text, re.S)


def right(numbers: list, kind: str) -> list:
    """Those with the right check digit. A number whose zeros at the front are lost is still right."""
    return [n for n in numbers if check_digit_ok(n.zfill(7), kind)]


def of_entry(numbers: list, is_ship: bool) -> tuple:
    """(ship numbers, company numbers) of one entry. The entry of a ship gives ship numbers only. In the entry of a company or a person a number that is right as a
    company number is one, and a number that is right only as a ship number is a ship that the entry names."""
    firms = [] if is_ship else right(numbers, "company")
    return [n for n in right(numbers, "ship") if n not in firms], firms


def whole_lines(entry: str) -> str:
    """An entry in which every note (<!-- -->), every tag that only shapes a text (<b>) and every empty tag (<x/> or <x></x>) is a space, so that none of them cuts a text in two."""
    if "<!--" in entry:
        entry = re.sub(r"<!--.*?-->", " ", entry, flags=re.S)
    entry = re.sub(r"</?(?:a|b|br|div|em|font|i|li|p|span|strong|u|ul)(?:\s[^<>]*)?/?>", " ", entry, flags=re.I)
    return re.sub(r"<([A-Za-z_][\w:.-]*)(?:\s[^<>]*)?(?:/>|(?<!/)></\1>)", " ", entry)


def no_tags(text: str) -> str:
    return re.sub(r"</?[A-Za-z_][^<>]*>", " ", text)


def fields(text: str) -> list:
    """[tag, text] of everything in an entry that has no other tag inside."""
    return re.findall(r"<([A-Za-z_][\w:.-]*)(?:\s[^>]*)?(?<!/)>((?:[^<]|<(?![A-Za-z_/]))*)</\1>", text)


# ---- time


def day_number(y: int, m: int, d: int) -> int:
    """Days since 1970-01-01."""
    y2 = y - (1 if m <= 2 else 0)
    era = y2 // 400
    yoe = y2 - era * 400
    doy = (153 * (m + (-3 if m > 2 else 9)) + 2) // 5 + d - 1
    return era * 146097 + yoe * 365 + yoe // 4 - yoe // 100 + doy - 719468


def day_of(date) -> int:
    """The day number of a real date printed as YYYY-MM-DD, or -1."""
    m = re.fullmatch(r"([0-9]{4})-([0-9]{2})-([0-9]{2})", date) if isinstance(date, str) else None
    if not m:
        return -1
    y, mo, d = int(m[1]), int(m[2]), int(m[3])
    if not (1970 <= y <= 9998 and 1 <= mo <= 12 and d >= 1):
        return -1
    n = day_number(y, mo, d)
    return n if n < (day_number(y, mo + 1, 1) if mo < 12 else day_number(y + 1, 1, 1)) else -1


def clean_stamp(raw) -> str:
    """The transaction time as YYYY-MM-DDTHH:MM:SSZ. It is always UTC on GenLayer."""
    m = re.match(r"([0-9]{4}-[0-9]{2}-[0-9]{2})[T ]([0-9]{2}:[0-9]{2}:[0-9]{2})", str(raw).strip())
    if not m:
        raise ValueError("time")
    return m[1] + "T" + m[2] + "Z"


def seconds_of(stamp: str) -> int:
    return day_of(stamp[:10]) * 86400 + int(stamp[11:13]) * 3600 + int(stamp[14:16]) * 60 + int(stamp[17:19])


def months_until(today: str) -> list:
    """The month of this day and the two months before it, as YYYY/MM."""
    y, m, out = int(today[:4]), int(today[5:7]), []
    for _ in range(3):
        out.append(f"{y:04d}/{m:02d}")
        y, m = (y, m - 1) if m > 1 else (y - 1, 12)
    return out


# ---- the two lists. Each reader gives (date, {"ship": {number: [entries]}, "company": {...}}, ships without a number), or None


def only(pattern: str, text: str) -> str:
    found = re.findall(pattern, text)
    return found[0] if len(found) == 1 else ""


def put(book: dict, kind: str, numbers: list, entry: str) -> None:
    for n in numbers:
        if n and entry not in book[kind].setdefault(n, []):
            book[kind][n].append(entry)


def read_us(text: str):
    """SDN.XML. Its date is printed month first."""
    day = re.fullmatch(r"([0-9]{2})/([0-9]{2})/([0-9]{4})", only(r"<Publish_Date>([^<]*)</Publish_Date>", text[:5000]))
    count = only(r"<Record_Count>([0-9]{1,7})</Record_Count>", text[:5000])
    if not day or not count or not text.rstrip().endswith("</sdnList>"):
        return None
    date, blocks = f"{day[3]}-{day[1]}-{day[2]}", re.findall(r"<sdnEntry>(.*?)</sdnEntry>", text, re.S)
    if day_of(date) < 0 or not len(blocks) == int(count) == text.count("<sdnEntry") >= US_LEAST:
        return None
    book, without, ships, firms = {"ship": {}, "company": {}}, 0, 0, 0
    for b in map(whole_lines, blocks):
        uid, kind = re.search(r"<uid>([^<]*)</uid>", b), only(r"<sdnType>([^<]*)</sdnType>", b)
        if not uid or not re.fullmatch(r"[0-9]+", uid[1]) or kind not in US_TYPES:
            return None
        if kind == "Aircraft":
            continue
        numbers = [n for x in inside("id", b) for t in map(no_tags, inside("idType", x) or [""]) for v in map(no_tags, inside("idNumber", x))
                   for n in (numbers_in(plain(v)) if kind == "Vessel" and plain(t) == SHIP_ID else marked(t + ":" + v))]
        numbers += [n for tag, v in fields(b) for n in field_numbers(tag, v)]
        found = of_entry(numbers, kind == "Vessel")
        put(book, "ship", found[0], uid[1])
        put(book, "company", found[1], uid[1])
        firms += bool(found[1])
        if kind == "Vessel":
            ships, without = ships + 1, without + (not found[0])
    return (date, book, without) if without * 20 <= ships and ships - without >= US_SHIPS and firms >= US_FIRMS else None


def read_uk(text: str):
    """UK-Sanctions-List.xml. Its date is printed day first. It has a field for ship numbers; company numbers stand in other fields, after or before the letters IMO."""
    day = re.fullmatch(r"([0-9]{2})/([0-9]{2})/([0-9]{4})", only(r"<DateGenerated>([^<]*)</DateGenerated>", text[:5000]))
    if not day or not text.rstrip().endswith("</Designations>"):
        return None
    date, blocks = f"{day[3]}-{day[2]}-{day[1]}", re.findall(r"<Designation>(.*?)</Designation>", text, re.S)
    if day_of(date) < 0 or not len(blocks) == len(re.findall(r"<Designation[\s>]", text)) >= UK_LEAST:
        return None
    book, without, ships, firms = {"ship": {}, "company": {}}, 0, 0, 0
    for b in map(whole_lines, blocks):
        uid, kind = only(r"<UniqueID>([^<]*)</UniqueID>", b), only(r"<IndividualEntityShip>([^<]*)</IndividualEntityShip>", b)
        if not uid or kind not in UK_TYPES:
            return None
        found = of_entry([n for tag, v in fields(b) if kind != "Ship" or tag != REASONS for n in field_numbers(tag, v)], kind == "Ship")
        own = right([n for tag, v in fields(b) if tag == "IMONumber" for n in numbers_in(plain(v))], "ship")                         # the field for ship numbers, in any entry
        put(book, "ship", found[0] + own, plain(uid))
        put(book, "company", found[1], plain(uid))
        firms += bool(found[1])
        if kind == "Ship":
            ships, without = ships + 1, without + (not found[0] + own)
    return (date, book, without) if without * 20 <= ships and ships - without >= UK_SHIPS and firms >= UK_FIRMS else None


def last_us(load, today: str) -> str:
    """The time of the newest publication in the Treasury's own index, as it is printed there, or ''."""
    for month in months_until(today):
        status, text = load(US_INDEX + month)
        try:
            rows = json.loads(text) if status == 200 else None
        except ValueError:
            rows = None
        if not isinstance(rows, list):
            return ""
        stamps = [str(r.get("datePublished", "")) if isinstance(r, dict) else "" for r in rows]
        if any(day_of(t[:10]) < 0 or len(t) > 40 for t in stamps):
            return ""
        if stamps:
            return max(stamps)
    return ""


def last_uk(load, today: str) -> str:
    """The time at which GOV.UK last published the list, as it is printed there, or ''."""
    status, text = load(UK_INDEX)
    try:
        page = json.loads(text) if status == 200 else None
    except ValueError:
        page = None
    if not isinstance(page, dict) or page.get("base_path") != "/government/publications/the-uk-sanctions-list" or page.get("withdrawn_notice"):
        return ""
    stamp = str(page.get("public_updated_at", ""))
    return stamp if day_of(stamp[:10]) >= 0 and len(stamp) <= 40 else ""


LISTS = {"US": (US_LIST, read_us, last_us), "UK": (UK_LIST, read_uk, last_uk)}


def read_whole(load, name: str, now: str, before: str) -> dict:
    """Load one whole list. before: the date of the list that the contract has. The result is {"why": reason} or the list: its date, the time of the last
    publication, how many ships had no number, and the entries of every ship and company number."""
    address, reader, last = LISTS[name]
    published = last(load, now[:10])                                                       # first, so that a publication during the reading is noticed at the next check
    status, text = load(address) if published else (0, "")
    got = reader(text) if status == 200 else None
    if not got:
        return {"why": "INDEX" if not published else "FETCH" if status != 200 else "LAYOUT"}
    if got[0] < published[:10] or got[0] < before:
        return {"why": "OLD"}
    if day_of(got[0]) > day_of(now[:10]) + 1:
        return {"why": "FUTURE"}
    return {"date": got[0], "published": published, "without_number": got[2], "ship": got[1]["ship"], "company": got[1]["company"]}


def published_now(load, now: str) -> dict:
    """What each government's own page says about its last publication, now."""
    return {name: LISTS[name][2](load, now[:10]) for name in ("US", "UK")}


def judge(wanted: list, lists: dict, published: dict, now: str) -> dict:
    """Look for the wanted numbers, [role, kind, number], in the lists that the contract has read, if they are still the latest ones.
    HIT: a number is on a list that counts, whatever the other list does. CLEAR: both lists count and have none of the numbers. Else NOT_READ."""
    out = {"state": "", "hits": [], "why": {}, "dates": {}, "without_number": {}}
    for name in ("US", "UK"):
        b = lists.get(name)
        why = ("MISSING" if not b else "AGED" if seconds_of(now) - seconds_of(b["read_at"]) >= DAY else "INDEX" if not published[name] else "CHANGED" if published[name] != b["published"] else "")
        if why:
            out["why"][name] = why
            continue
        out["dates"][name], out["without_number"][name] = b["date"], b["without_number"]
        out["hits"] += [{"role": role, "number": number, "list": name, "entry": e} for role, kind, number in wanted for e in sorted(b[kind].get(bare(number), []))]
    out["state"] = "HIT" if out["hits"] else "NOT_READ" if out["why"] else "CLEAR"
    return out


# ==== engine: end ====


# ------------------------------------------------------------------ what every node does itself


def load(url: str) -> tuple:
    """(status, text) of one plain request; (0, '') when it fails."""
    try:
        r = gl.nondet.web.get(url)
        return int(r.status), (r.body or b"").decode("utf-8")
    except Exception:
        return 0, ""


def agreed(read) -> dict:
    """The leader's result, stored only if a majority of validators, each with its own copies of the lists, get exactly the same."""

    def leader_fn() -> str:
        return json.dumps(read(), sort_keys=True)

    def validator_fn(leader_result) -> bool:
        return isinstance(leader_result, gl.vm.Return) and leader_result.calldata == leader_fn()

    return json.loads(gl.vm.run_nondet_unsafe(leader_fn, validator_fn))


def refuse(why: str):
    raise gl.vm.UserError(why)


@gl.evm.contract_interface
class _Wallet:
    class View:
        pass

    class Write:
        pass


# ------------------------------------------------------------------ the contract


class ShipSanctionsCheck(gl.Contract):
    deals: DynArray[str]
    checks: DynArray[str]
    credits: TreeMap[str, u256]
    lists: TreeMap[str, str]
    dates: TreeMap[str, str]
    paid_in: u256
    withdrawn: u256
    credited: u256
    held: u256

    def __init__(self):
        self.paid_in = u256(0)
        self.withdrawn = u256(0)
        self.credited = u256(0)
        self.held = u256(0)

    # ---- plumbing

    def _me(self) -> str:
        return gl.message.sender_address.as_hex.lower()

    def _now(self) -> str:
        return clean_stamp(gl.message_raw["datetime"])

    def _seconds(self) -> int:
        return seconds_of(self._now())

    def _address(self, a) -> str:
        r = str(a).strip().lower()
        if len(r) != 42 or not r.startswith("0x") or any(c not in "0123456789abcdef" for c in r[2:]) or r == "0x" + "0" * 40:
            refuse("that is not a 0x address")
        return r

    def _known(self, n) -> bool:
        return type(n) is int and 1 <= n <= len(self.deals)

    def _deal(self, n) -> dict:
        return json.loads(self.deals[n - 1]) if self._known(n) else refuse("there is no deal with this number")

    def _save(self, d: dict) -> None:
        self.deals[d["id"] - 1] = json.dumps(d, sort_keys=True)

    def _by(self, d: dict, *roles) -> str:
        me = self._me()
        return next((r for r in roles if d[r] == me), "") or refuse("only the " + " or the ".join(roles) + " of this deal can do this")

    def _in(self, d: dict, *states) -> None:
        if d["state"] not in states:
            refuse(f"this deal is {d['state']}; this can only be done while it is " + " or ".join(states))

    def _stage(self, d: dict, n) -> dict:
        return d["stages"][n - 1] if type(n) is int and 1 <= n <= len(d["stages"]) else refuse("this deal has no stage with this number")

    def _number(self, value, kind: str) -> str:
        if not check_digit_ok(value, kind):
            refuse(f"this is not an IMO {kind} number: seven digits, as text, and the last one must be the right check digit")
        return value

    def _end(self, date) -> int:
        """The first second after the end date, in universal time."""
        return (day_of(date) + 1) * 86400

    def _end_date(self, date) -> str:
        today = day_of(self._now()[:10])
        if not today < day_of(date) <= today + MAX_DAYS:
            refuse(f"the end date is a real date as YYYY-MM-DD, after today and at most {MAX_DAYS} days away (universal time)")
        return date

    def _credit(self, to: str, amount: int) -> None:
        self.credits[to] = u256(int(self.credits.get(to) or 0) + amount)
        self.credited = u256(int(self.credited) + amount)

    def _unlock(self, d: dict, stage: dict, state: str, to: str) -> None:
        """The money of one stage leaves the deal, once."""
        if stage["state"] in ("PAID", "RETURNED"):
            refuse("the money of this stage has already left the deal")
        stage["state"], stage["ended_at"] = state, self._now()
        self.held = u256(int(self.held) - int(stage["amount"]))
        self._credit(to, int(stage["amount"]))

    def _unpaid(self, d: dict) -> list:
        return [s for s in d["stages"] if s["state"] not in ("PAID", "RETURNED")]

    # ---- reading the lists

    def _wanted(self, d: dict) -> list:
        return [[role, kind, d["numbers"][role]] for role, kind in KINDS.items()]

    def _not_read(self, why: dict) -> None:
        refuse("NOT_READ: " + "; ".join(f"{k} list: {w}, {WHY_NOT[w]}" for k, w in sorted(why.items())) + ". Nothing was stored. " +
               ("Ask for read_list first." if set(why.values()) & {"MISSING", "AGED", "CHANGED"} else "Ask again."))

    @gl.public.write
    def read_list(self, name: str) -> dict:
        """Load one whole list, US or UK, and keep the ship and company numbers on it. Anyone can ask; it serves every deal for less than 24 hours."""
        if not isinstance(name, str) or name not in LISTS:
            refuse("name is US or UK")
        now, before = self._now(), self.dates.get(name) or ""
        r = agreed(lambda: read_whole(load, name, now, before))
        if "why" in r:
            self._not_read({name: r["why"]})
        r["read_at"] = now
        text = json.dumps(r, sort_keys=True, separators=(",", ":"))
        self.lists[name] = text + " " * (len(text) % 32 == 0)                              # Studio's engine can damage a long text of a multiple of 32 characters
        self.dates[name] = r["date"]
        return {"list": name, "date": r["date"], "published": r["published"], "read_at": now, "ship_numbers": len(r["ship"]), "company_numbers": len(r["company"]), "ships_without_number": r["without_number"]}

    def _look(self, d: dict, purpose: str, wanted: list) -> dict:
        """Ask both governments if the lists are still the latest, then look for the numbers. When there is no answer, nothing is stored."""
        now = self._now()
        published = agreed(lambda: published_now(load, now))
        r = judge(wanted, {k: json.loads(self.lists[k]) for k in LISTS if k in self.lists}, published, now)
        if r["state"] == "NOT_READ":
            self._not_read(r["why"])
        r.update(id=len(self.checks) + 1, deal=d["id"], purpose=purpose, at=now, by=self._me(), numbers={w[0]: w[2] for w in wanted})
        self.checks.append(json.dumps(r, sort_keys=True))
        d["last_check"] = r["id"]
        return r

    def _known_hit(self, d: dict) -> bool:
        """Is a number on a stored list, whether this list still counts or not?"""
        for k in LISTS:
            b = json.loads(self.lists[k]) if k in self.lists else {"ship": {}, "company": {}}
            if any(bare(number) in b[kind] for _role, kind, number in self._wanted(d)):
                return True
        return False

    def _freeze(self, d: dict, r: dict, hits: list) -> None:
        """Freeze the deal, or note new hits in a freeze. seen: for each kind of number, number and list, the date of the newest list that had it."""
        f = d["freeze"] or {"check": r["id"], "at": r["at"], "seen": {}, "clear": None}
        for h in hits:
            f["seen"]["|".join((KINDS[h["role"]], h["number"], h["list"]))] = r["dates"][h["list"]]
        f["clear"] = None
        d["freeze"], d["state"] = f, "FROZEN"

    def _answer(self, d: dict, r: dict, **more) -> dict:
        return dict({"deal": d["id"], "state": d["state"], "check": r["id"], "result": r["state"], "hits": r["hits"], "dates": r["dates"]}, **more)

    # ---- the deal

    @gl.public.write
    def offer(self, owner: str, referee: str, ship: str, owner_company: str, manager_company: str, stages: list, end_date: str) -> dict:
        """The charterer (the caller) writes the deal. stages: 2 to 6 pairs [name, amount in the smallest unit]."""
        me, own, ref = self._me(), self._address(owner), self._address(referee)
        if len({me, own, ref}) < 3:
            refuse("the charterer, the owner and the referee must be three different accounts")
        numbers = {"SHIP": self._number(ship, "ship"), "OWNER": self._number(owner_company, "company"), "MANAGER": self._number(manager_company, "company")}
        if not isinstance(stages, (list, tuple)) or not MIN_STAGES <= len(stages) <= MAX_STAGES:
            refuse(f"a deal has {MIN_STAGES} to {MAX_STAGES} stages")
        out = []
        for s in stages:
            if not isinstance(s, (list, tuple)) or len(s) != 2 or type(s[1]) is not int or not 1 <= s[1] <= MAX_AMOUNT:
                refuse("each stage is a name and a whole amount above 0")
            if not isinstance(s[0], str) or not 1 <= len(s[0]) <= MAX_NAME or s[0] != s[0].strip() or any(not " " <= c <= "~" for c in s[0]):
                refuse(f"a stage name is 1 to {MAX_NAME} plain keyboard characters (ASCII), with no space at either end")
            out.append({"name": s[0], "amount": str(s[1]), "state": "WAITING", "claimed_at": "", "decided_by": "", "ended_at": ""})
        d = {"id": len(self.deals) + 1, "state": "OFFERED", "charterer": me, "owner": own, "referee": ref, "numbers": numbers, "stages": out, "total": str(sum(int(s["amount"]) for s in out)),
             "end_date": self._end_date(end_date), "offered_at": self._now(), "owner_accepted": "", "referee_accepted": "", "clear_at": "", "locked_at": "", "freeze": None,
             "past_freezes": 0, "proposal": None, "last_check": 0, "closed_how": ""}
        self.deals.append(json.dumps(d, sort_keys=True))
        return {"deal": d["id"], "state": "OFFERED", "total": d["total"]}

    @gl.public.write
    def accept(self, deal: int, ship: str, owner_company: str, manager_company: str) -> dict:
        """The owner types the three numbers again. They must be the ones of the offer."""
        d = self._deal(deal)
        self._by(d, "owner")
        self._in(d, "OFFERED")
        if d["owner_accepted"]:
            refuse("the owner has accepted already")
        if {"SHIP": ship, "OWNER": owner_company, "MANAGER": manager_company} != d["numbers"]:
            refuse("these are not the three numbers of the offer")
        d["owner_accepted"] = self._now()
        return self._accepted(d)

    @gl.public.write
    def accept_referee(self, deal: int) -> dict:
        d = self._deal(deal)
        self._by(d, "referee")
        self._in(d, "OFFERED")
        if d["referee_accepted"]:
            refuse("the referee has accepted already")
        d["referee_accepted"] = self._now()
        return self._accepted(d)

    def _accepted(self, d: dict) -> dict:
        if d["owner_accepted"] and d["referee_accepted"]:
            d["state"] = "ACCEPTED"
        self._save(d)
        return {"deal": d["id"], "state": d["state"]}

    @gl.public.write
    def decline(self, deal: int) -> dict:
        """Any of the three can end the deal before the money is locked."""
        d = self._deal(deal)
        who = self._by(d, "charterer", "owner", "referee")
        self._in(d, "OFFERED", "ACCEPTED")
        d["state"], d["closed_how"] = "CANCELLED", "declined by the " + who
        self._save(d)
        return {"deal": deal, "state": "CANCELLED"}

    @gl.public.write.payable
    def lock(self, deal: int) -> dict:
        """The charterer pays in exactly the total, at most 24 hours after a clear check. A payment that does not fit is credited back; it never raises."""
        value, me = int(gl.message.value or 0), self._me()
        self.paid_in = u256(int(self.paid_in) + value)
        d = self._deal(deal) if self._known(deal) else None
        why = ("there is no deal with this number" if not d else "only the charterer of this deal can lock the money" if me != d["charterer"]
               else f"this deal is {d['state']}; money is locked while it is ACCEPTED" if d["state"] != "ACCEPTED"
               else "the end date has passed" if self._seconds() >= self._end(d["end_date"])
               else "ask for a check first: the last clear one must not be older than 24 hours" if not d["clear_at"] or self._seconds() - seconds_of(d["clear_at"]) > FRESH
               else f"send exactly {d['total']}" if value != int(d["total"])
               else "one of the three numbers is on a list that the contract has read; ask for a check" if self._known_hit(d) else "")
        if why:
            self._credit(me, value)
            return {"ok": False, "deal": deal, "credited_back": str(value), "why": why}
        d["state"], d["locked_at"] = "ACTIVE", self._now()
        self.held = u256(int(self.held) + value)
        self._save(d)
        return {"ok": True, "deal": deal, "state": "ACTIVE", "held": str(value)}

    # ---- checks and payments: anyone can ask

    @gl.public.write
    def check(self, deal: int) -> dict:
        """Look for the three numbers in both lists. Before the lock a hit ends the deal; after it a hit freezes the deal. Two clear checks end a freeze."""
        d = self._deal(deal)
        self._in(d, "ACCEPTED", "ACTIVE", "FROZEN")
        r, counts = self._look(d, "CHECK", self._wanted(d)), None
        if d["state"] == "ACCEPTED":
            d["clear_at"] = r["at"] if r["state"] == "CLEAR" else ""
            if r["state"] == "HIT":
                d["state"], d["closed_how"] = "REFUSED", "a number was on a list before the money was locked"
        elif r["state"] == "HIT":
            self._freeze(d, r, r["hits"])
        elif d["state"] == "FROZEN":
            f = d["freeze"]
            now_in = [KINDS[role] + "|" + number for role, number in d["numbers"].items()]
            counts = all(r["dates"][k.rsplit("|", 1)[1]] > date for k, date in f["seen"].items() if k.rsplit("|", 1)[0] in now_in)
            if counts and not f["clear"]:
                f["clear"] = {"check": r["id"], "at": r["at"]}
            elif counts and seconds_of(r["at"]) - seconds_of(f["clear"]["at"]) >= WAIT:
                d["state"], d["freeze"], d["past_freezes"] = "ACTIVE", None, d["past_freezes"] + 1
        self._save(d)
        return self._answer(d, r) if counts is None else self._answer(d, r, counts_towards_reopening=counts)

    @gl.public.write
    def pay(self, deal: int, stage: int) -> dict:
        """Look for the three numbers in both lists and, in the same step, pay a stage that is done. A hit pays nothing and freezes the deal."""
        d = self._deal(deal)
        self._in(d, "ACTIVE")
        s = self._stage(d, stage)
        if s["state"] != "DONE":
            refuse(f"stage {stage} is {s['state']}; only a stage that is DONE can be paid")
        r = self._look(d, f"PAY {stage}", self._wanted(d))
        if r["state"] == "HIT":
            self._freeze(d, r, r["hits"])
        else:
            self._unlock(d, s, "PAID", d["owner"])
            if not self._unpaid(d):
                d["state"], d["closed_how"] = "CLOSED", "every stage has ended"
                d["proposal"] = None
        self._save(d)
        return self._answer(d, r, stage=stage, stage_state=s["state"])

    # ---- is a stage done?

    @gl.public.write
    def claim(self, deal: int, stage: int) -> dict:
        """The owner says that a stage is done. Stages are claimed in their order, until the end date."""
        d = self._deal(deal)
        self._by(d, "owner")
        self._in(d, "ACTIVE", "FROZEN")
        s = self._stage(d, stage)
        if s["state"] != "WAITING" or any(x["state"] == "WAITING" for x in d["stages"][:stage - 1]):
            refuse("only the first stage that is WAITING can be claimed")
        if self._seconds() >= self._end(d["end_date"]):
            refuse("the end date has passed")
        s["state"], s["claimed_at"] = "CLAIMED", self._now()
        self._save(d)
        return {"deal": deal, "stage": stage, "stage_state": "CLAIMED"}

    @gl.public.write
    def answer(self, deal: int, stage: int, done: bool) -> dict:
        """The charterer says whether a claimed stage is done. No sends it to the referee; the charterer can still say yes later."""
        d = self._deal(deal)
        self._by(d, "charterer")
        self._in(d, "ACTIVE", "FROZEN")
        s = self._stage(d, stage)
        if type(done) is not bool:
            refuse("done is true or false")
        if s["state"] != "CLAIMED" and not (s["state"] == "DISPUTED" and done):
            refuse(f"stage {stage} is {s['state']}; only a stage that is CLAIMED can be answered")
        s["state"], s["decided_by"] = ("DONE", "charterer") if done else ("DISPUTED", "")
        self._save(d)
        return {"deal": deal, "stage": stage, "stage_state": s["state"]}

    @gl.public.write
    def decide(self, deal: int, stage: int, done: bool) -> dict:
        """The referee decides a disputed stage, or one that the charterer has not answered for 7 days. The referee never decides about a list."""
        d = self._deal(deal)
        self._by(d, "referee")
        self._in(d, "ACTIVE", "FROZEN")
        s = self._stage(d, stage)
        if type(done) is not bool:
            refuse("done is true or false")
        if s["state"] != "DISPUTED" and not (s["state"] == "CLAIMED" and self._seconds() - seconds_of(s["claimed_at"]) >= SILENCE):
            refuse("the referee decides a stage that is DISPUTED, or CLAIMED for 7 days without an answer")
        s["state"], s["decided_by"] = ("DONE", "referee") if done else ("WAITING", "")
        if not done:
            s["claimed_at"] = ""
        self._save(d)
        return {"deal": deal, "stage": stage, "stage_state": s["state"]}

    # ---- changes that need both sides

    def _change(self, d: dict, what, value) -> tuple:
        if what == "END_DATE":
            if self._seconds() >= self._end(d["end_date"]):
                refuse("the end date has passed")
            if day_of(self._end_date(value)) <= day_of(d["end_date"]):
                refuse("the end date can only move to a later day")
        elif what in KINDS:
            if what == "OWNER" and d["state"] == "FROZEN":
                refuse("the owner's number can not be changed during a freeze")
            if self._number(value, KINDS[what]) == d["numbers"][what]:
                refuse("that is the number the deal has now")
        else:
            refuse("what is SHIP, OWNER, MANAGER or END_DATE")
        return what, value

    @gl.public.write
    def propose(self, deal: int, what: str, value: str) -> dict:
        """The charterer or the owner proposes another ship, owner, manager or a later end date. A new proposal takes the place of the one before."""
        d = self._deal(deal)
        by = self._by(d, "charterer", "owner")
        self._in(d, "ACTIVE", "FROZEN")
        what, value = self._change(d, what, value)
        d["proposal"] = {"what": what, "value": value, "by": by, "at": self._now()}
        self._save(d)
        return {"deal": deal, "proposal": d["proposal"]}

    @gl.public.write
    def agree(self, deal: int, what: str, value: str) -> dict:
        """The other side types the same change. A new number is looked for in both lists in the same step, together with the present numbers."""
        d = self._deal(deal)
        by, p = self._by(d, "charterer", "owner"), d["proposal"]
        self._in(d, "ACTIVE", "FROZEN")
        if not p or p["by"] == by or (p["what"], p["value"]) != (what, value):
            refuse("the other side has not proposed exactly this change")
        self._change(d, what, value)
        if what == "END_DATE":
            d["end_date"], d["proposal"] = value, None
            self._save(d)
            return {"deal": deal, "state": d["state"], "changed": True, "end_date": value}
        r = self._look(d, "CHANGE " + what, self._wanted(d) + [["NEW", KINDS[what], value]])
        new, present = [h for h in r["hits"] if h["role"] == "NEW"], [h for h in r["hits"] if h["role"] != "NEW"]
        frozen = d["state"] == "FROZEN"
        if not new and r["why"] and (frozen or not present):
            self._not_read(r["why"])
        changed = not new and (frozen or not present)
        if changed:
            d["numbers"][what] = value
            if frozen:
                d["freeze"]["clear"] = None
        if present:
            self._freeze(d, r, present)
        d["proposal"] = None
        self._save(d)
        return self._answer(d, r, changed=changed, numbers=d["numbers"])

    # ---- the end

    @gl.public.write
    def give_back(self, deal: int) -> dict:
        """The owner gives up everything that is not paid yet."""
        d = self._deal(deal)
        self._by(d, "owner")
        self._in(d, "ACTIVE", "FROZEN")
        return self._return(d, self._unpaid(d), "the owner gave the rest back")

    @gl.public.write
    def close(self, deal: int) -> dict:
        """After the end date, by anyone. A deal that has been frozen for 30 days gives everything that is not paid back to the charterer. Otherwise only
        stages that are not done go back; a stage that is DONE can still be paid, for one more year."""
        d = self._deal(deal)
        self._in(d, "ACTIVE", "FROZEN")
        late = self._seconds() - self._end(d["end_date"])
        if late < 0:
            refuse(f"the end date is {d['end_date']}; the deal can be closed after that day (universal time)")
        if late >= LAST:
            return self._return(d, self._unpaid(d), "not paid one year after the end date")
        if d["state"] == "FROZEN":
            if self._seconds() - seconds_of(d["freeze"]["at"]) < GRACE:
                refuse("a freeze gets at least 30 days before the money goes back")
            return self._return(d, self._unpaid(d), "still frozen after the end date")
        if late < AFTER_END and any(s["state"] in ("CLAIMED", "DISPUTED") for s in d["stages"]):
            refuse("a claimed stage must be decided first; 30 days after the end date it counts as not done")
        back = [s for s in d["stages"] if s["state"] in ("WAITING", "CLAIMED", "DISPUTED")]
        return self._return(d, back, "the end date passed") if back else refuse("nothing can go back: what is left is done and can be paid")

    def _return(self, d: dict, stages: list, how: str) -> dict:
        for s in stages:
            self._unlock(d, s, "RETURNED", d["charterer"])
        if not self._unpaid(d):
            d["state"], d["closed_how"], d["proposal"] = "CLOSED", how, None
        self._save(d)
        return {"deal": d["id"], "state": d["state"], "returned": str(sum(int(s["amount"]) for s in stages))}

    @gl.public.write
    def withdraw(self) -> dict:
        """Send the caller everything that is credited to it. The transfer happens when this transaction is finalized."""
        me = self._me()
        amount = int(self.credits.get(me) or 0)
        if amount <= 0:
            refuse("nothing is credited to this account")
        self.credits[me] = u256(0)
        self.credited = u256(int(self.credited) - amount)
        self.withdrawn = u256(int(self.withdrawn) + amount)
        _Wallet(Address(me)).emit_transfer(value=u256(amount))
        return {"amount": str(amount)}

    # ---- views

    @gl.public.view
    def get_deal(self, deal: int) -> dict:
        return self._deal(deal)

    @gl.public.view
    def get_check(self, check: int) -> dict:
        return json.loads(self.checks[check - 1]) if type(check) is int and 1 <= check <= len(self.checks) else refuse("there is no check with this number")

    @gl.public.view
    def credit_of(self, account: str) -> str:
        return str(int(self.credits.get(self._address(account)) or 0))

    @gl.public.view
    def totals(self) -> dict:
        """paid_in = withdrawn + credited + held, always."""
        i, w, c, h = int(self.paid_in), int(self.withdrawn), int(self.credited), int(self.held)
        return {"deals": len(self.deals), "checks": len(self.checks), "paid_in": str(i), "withdrawn": str(w), "credited": str(c), "held": str(h), "adds_up": i == w + c + h,
                "dates_of_lists": {k: self.dates[k] for k in LISTS if k in self.dates}}

    @gl.public.view
    def get_list(self, name: str) -> dict:
        """The list as the contract has it: its date, when it was read, and every ship and company number with its entries. This is not a check: it does not ask if the list is still the latest."""
        return json.loads(self.lists[name]) if isinstance(name, str) and name in LISTS and name in self.lists else refuse("the contract has not read a list with this name; the names are US and UK")

    @gl.public.view
    def get_rules(self) -> dict:
        return {
            "lists": {"US": US_LIST, "UK": UK_LIST}, "last_published": {"US": US_INDEX + "<year>/<month>", "UK": UK_INDEX},
            "clear": "both lists count, and none of the three numbers is on either. It does not say that the ship is allowed.",
            "hit": "a number is on a list that counts, whatever the other list does",
            "counts": "the contract has read the whole list less than 24 hours ago, and the government's own page still gives the same time of the last publication",
            "numbers": "exactly the same IMO number; leading zeros do not count. They are looked for in the fields of the listed ships, companies and persons that are for IMO numbers or have the letters IMO. The exact rules are in spec/rules.md.",
            "not_covered": "ships and companies that are listed without a number, companies that belong to a listed party without being listed, other lists, and whether these companies really own or manage the ship",
            "why_not": WHY_NOT, "seconds": {"list_can_be_used": DAY, "between_two_clear_checks": WAIT, "clear_check_before_lock": FRESH, "charterer_silent": SILENCE, "undecided_after_end": AFTER_END, "freeze_before_close": GRACE, "unpaid_after_end": LAST}}
