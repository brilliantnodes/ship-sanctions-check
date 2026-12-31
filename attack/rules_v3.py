"""Attack 3: my own reading of sections 1 and 2 of spec/rules.md (numbers, and what a list contains), written from the text and not from the contract. It cuts a file at its
tags instead of searching for patterns. It is used offline (fuzz_v3.py) and inside the probe that runs on Studio over the two real files (probe_v3.py)."""
import html
import re
import unicodedata

# ---- own rules: begin
WORDS = ("VESSEL", "SHIP", "COMPANY", "OWNER", "MANAGER", "OPERATOR")
SHAPES = {"a", "b", "br", "div", "em", "font", "i", "li", "p", "span", "strong", "u", "ul"}


def r_plain(t):
    return " ".join(unicodedata.normalize("NFKC", html.unescape(t)).upper().split())


def r_rows(t):
    rows, at = [], None
    for i, c in enumerate(t + " "):
        if "0" <= c <= "9":
            at = i if at is None else at
        elif at is not None:
            rows.append((at, i))
            at = None
    return rows


def r_numbers(t):
    """t is plain. Without zeros at the front."""
    rows, out = r_rows(t), set()
    for i, (a, b) in enumerate(rows):
        if b - a >= 6:
            out.add(t[a:b])
        digits = t[a:b]
        for (a1, b1), (a2, b2) in zip(rows[i:], rows[i + 1:]):
            gap = t[b1:a2]
            if len(gap) > 3 or any("A" <= c <= "Z" for c in gap):
                break
            digits += t[a2:b2]
            if len(digits) == 7:
                out.add(digits)
            if len(digits) >= 7:
                break
    return {d.lstrip("0") for d in out} - {""}


def r_marked(t):
    """t is plain."""
    t = t.replace("I.M.O", "IMO")
    i = t.find("IMO")
    while i >= 0:
        todo = [i]
        while todo:
            k = todo.pop()
            if k == 0 or not "A" <= t[k - 1] <= "Z":
                return True
            todo += [k - len(w) for w in WORDS if t[:k].endswith(w)]
        i = t.find("IMO", i + 1)
    return False


def r_right(n, kind):
    z = "0" * (7 - len(n)) + n
    if len(z) != 7 or z == "0000000" or kind == "ship" and z[0] == "0":
        return False
    d = [int(c) for c in z]
    if kind == "ship":
        return (7 * d[0] + 6 * d[1] + 5 * d[2] + 4 * d[3] + 3 * d[4] + 2 * d[5]) % 10 == d[6]
    return (11 - (8 * d[0] + 6 * d[1] + 4 * d[2] + 2 * d[3] + 9 * d[4] + 7 * d[5]) % 11) % 10 == d[6]


def r_tag(piece):
    """(name, 'open' 'close' 'single') of a tag, or None for text."""
    if len(piece) < 3 or piece[0] != "<" or piece[-1] != ">":
        return None
    body, how = piece[1:-1], "open"
    if body[0] == "/":
        body, how = body[1:], "close"
    elif body[-1] == "/":
        body, how = body[:-1], "single"
    name = body.split()[0] if body.split() else ""
    return (name, how) if name and (name[0].isalpha() or name[0] == "_") and body.startswith(name) else None


CUT = re.compile(r"(</?[A-Za-z_][^<>]*>)")


def r_pieces(entry):
    """The entry as a row of tags and texts, after notes, tags that shape a text and empty tags have become spaces."""
    while "<!--" in entry:
        a = entry.index("<!--")
        b = entry.find("-->", a + 4)
        if b < 0:
            break
        entry = entry[:a] + " " + entry[b + 3:]
    p = [x for x in CUT.split(entry) if x]
    p = [" " if (r_tag(x) or ("",))[0].lower() in SHAPES else x for x in p]
    out, i = [], 0
    while i < len(p):
        t = r_tag(p[i])
        if t and t[1] == "single":
            out.append(" ")
        elif t and t[1] == "open" and i + 1 < len(p) and p[i + 1] == "</" + t[0] + ">":
            out.append(" ")
            i += 1
        else:
            out.append(p[i])
        i += 1
    glued = []
    for x in out:                                          # neighbouring texts are one text
        if glued and not r_tag(x) and not r_tag(glued[-1]):
            glued[-1] += x
        else:
            glued.append(x)
    return glued


def r_fields(p):
    """(name, text) of every tag with only text inside."""
    return [(r_tag(p[i])[0], p[i + 1]) for i in range(len(p) - 2) if r_tag(p[i]) and r_tag(p[i])[1] == "open" and not r_tag(p[i + 1]) and p[i + 2] == "</" + r_tag(p[i])[0] + ">"]


def r_inside(p, name):
    """The pieces inside every <name> ... </name>, up to the first end."""
    out, i = [], 0
    while i < len(p):
        if r_tag(p[i]) == (name, "open"):
            j = next((k for k in range(i + 1, len(p)) if p[k] == "</" + name + ">"), None)
            if j is None:
                break
            out.append(p[i + 1:j])
            i = j
        i += 1
    return out


def r_text(p):
    return "".join(" " if r_tag(x) else x for x in p)


def r_entry(which, entry):
    """(name, kind, ship numbers, company numbers) of one entry, or None if the entry breaks the table."""
    p = r_pieces(entry)
    f = r_fields(p)
    if which == "US":
        kinds, names = [v for t, v in f if t == "sdnType"], [v for t, v in f if t == "uid"]
        if len(kinds) != 1 or kinds[0] not in ("Individual", "Entity", "Vessel", "Aircraft") or not names or not names[0].isascii() or not names[0].isdigit():
            return None
        kind, name = kinds[0], names[0]
        if kind == "Aircraft":
            return name, kind, set(), set()
    else:
        kinds, names = [v for t, v in f if t == "IndividualEntityShip"], [v for t, v in f if t == "UniqueID"]
        if len(kinds) != 1 or kinds[0] not in ("Individual", "Entity", "Ship") or len(names) != 1:
            return None
        kind, name = kinds[0], r_plain(names[0])
    of_ship, found, both = kind in ("Vessel", "Ship"), set(), set()
    for tag, v in f:
        if which == "UK" and of_ship and tag == "UKStatementofReasons":
            continue
        t = r_plain(v)
        if "imo" in tag.lower() or r_marked(t):
            found |= r_numbers(t)
        if which == "UK" and tag == "IMONumber":
            both |= r_numbers(t)
    if which == "US":
        for x in r_inside(p, "id"):
            for ty in [r_text(q) for q in r_inside(x, "idType")] or [""]:
                for v in [r_text(q) for q in r_inside(x, "idNumber")]:
                    t = r_plain(ty + ":" + v)
                    if r_marked(t):
                        found |= r_numbers(t)
                    if of_ship and r_plain(ty) == "VESSEL REGISTRATION IDENTIFICATION":
                        found |= r_numbers(r_plain(v))
    ships = {n for n in found if r_right(n, "ship")}
    if of_ship:
        return name, kind, ships, set()
    firms = {n for n in found if r_right(n, "company")}
    return name, kind, ships - firms | {n for n in both if r_right(n, "ship")}, firms
# ---- own rules: end


def r_list(which, text, least=None):
    """(date, {"ship": {number: [entries]}, "company": ...}, ships without a number), or None. least: (entries, ships, companies)."""
    least = least or ((15000, 1200, 400) if which == "US" else (5000, 500, 8))
    end, tag, entry = ("</sdnList>", "Publish_Date", "sdnEntry") if which == "US" else ("</Designations>", "DateGenerated", "Designation")
    if not text.rstrip().endswith(end):
        return None
    top = text[:5000]
    d = [x.split("<")[0] for x in top.split(f"<{tag}>")[1:] if x[x.find("<"):].startswith(f"</{tag}>")]
    if len(d) != 1 or [len(x) for x in d[0].split("/")] != [2, 2, 4] or not d[0].replace("/", "").isdigit() or not d[0].isascii():
        return None
    a, b, y = d[0].split("/")
    m, day = (a, b) if which == "US" else (b, a)
    try:
        import datetime
        date = datetime.date(int(y), int(m), int(day)).isoformat()
    except ValueError:
        return None
    blocks = [x.split(f"</{entry}>")[0] for x in text.split(f"<{entry}>")[1:] if f"</{entry}>" in x]
    opened = len(re.findall(rf"<{entry}[\s>]", text))
    if which == "US":
        c = [x.split("<")[0] for x in top.split("<Record_Count>")[1:] if x[x.find("<"):].startswith("</Record_Count>")]
        if len(c) != 1 or not c[0].isdigit() or int(c[0]) != len(blocks):
            return None
    if len(blocks) != opened or len(blocks) < least[0]:
        return None
    book, ships, without, firms = {"ship": {}, "company": {}}, 0, 0, 0
    for x in blocks:
        e = r_entry(which, x)
        if not e:
            return None
        name, kind, s, f = e
        for k, ns in (("ship", s), ("company", f)):
            for n in ns:
                if name not in book[k].setdefault(n, []):
                    book[k][n].append(name)
        ships += kind in ("Vessel", "Ship")
        without += kind in ("Vessel", "Ship") and not s
        firms += bool(f)
    if without * 20 > ships or ships - without < least[1] or firms < least[2]:
        return None
    return date, book, without
