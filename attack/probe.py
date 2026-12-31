"""Reconnaissance, not the contract under test: a throwaway contract of the attacker that loads the two real lists once and reports only shapes, counts and numbers.
The government sites are not reachable from the attacker's machine, the validators can reach them. It takes the reader of the contract under test (the engine block, unchanged)
and compares it with a naive search through the whole text of every entry. Every word that is not on a short list is masked with x, so no name leaves the validators."""
from pathlib import Path

BODY = r'''
KEEP = {"IMO", "NUMBER", "NUMBERS", "NO", "NOS", "COMPANY", "REGISTERED", "OWNER", "OWNERS", "SHIP", "SHIPS", "VESSEL", "VESSELS", "MMSI", "FORMERLY", "AND", "OR", "REG", "REGISTRATION", "BUSINESS", "ID", "OPERATOR", "MANAGER", "MANAGERS", "PREVIOUSLY", "IDENTIFICATION", "UNIQUE", "CALL", "SIGN", "TAX", "UNKNOWN", "N", "A"}


def mask(t, digits=False):
    t = re.sub(r"[^\W\d_]+", lambda m: m[0].upper() if m[0].upper() in KEEP else "x", html.unescape(t))
    t = re.sub(r"(x[ .,'-]*)+", "x ", t)
    return re.sub(r"[0-9]", "9", t) if digits else t


def top(c, n=40):
    return [[k, v] for k, v in sorted(c.items(), key=lambda kv: (-kv[1], kv[0]))[:n]]


def add(c, k):
    c[k] = c.get(k, 0) + 1


def nodes(b):
    return re.findall(r"<([A-Za-z_]+)(?:\s[^>]*)?>([^<]+)</", b)


def around(t, i, j):
    return mask(t[max(0, i - 25):j + 25])[:80]


def survey(us, uk):
    out = {"us_bytes": len(us), "uk_bytes": len(uk), "us_ascii": us.isascii(), "uk_ascii": uk.isascii()}
    a, k = read_us(us), read_uk(uk)
    if not a or not k:
        return dict(out, layout=[bool(a), bool(k)], us_tail=mask(us[-200:]), uk_tail=mask(uk[-200:]))
    ub, kb = a[1], k[1]
    out.update(us_date=a[0], uk_date=k[0], us_without=a[2], uk_without=k[2], us_ships=len(ub["ship"]), us_firms=len(ub["company"]), uk_ships=len(kb["ship"]))
    vi, vn, vt, fi, ft, els, sam, missed, wo, badship, badfirm = {}, {}, {}, {}, {}, {}, [], [], [], [], []
    ublocks = re.findall(r"<sdnEntry>(.*?)</sdnEntry>", us, re.S)
    out["us_entries"] = len(ublocks)
    types = {}
    for b in ublocks:
        kind, uid = only(r"<sdnType>([^<]*)</sdnType>", b), re.search(r"<uid>([0-9]+)</uid>", b)[1]
        add(types, kind)
        got = {n for d in ub.values() for n, e in d.items() if uid in e} if kind == "Vessel" else set()
        for x in inside("id", b):
            t = "|".join(inside("idType", x))
            for v in inside("idNumber", x):
                has = "IMO" in plain(v)
                if kind == "Vessel":
                    add(vi if has else vn, t + " : " + mask(v, True))
                elif has:
                    add(fi, kind + " : " + t + " : " + mask(v, True))
                if "IMO" in t.upper():
                    add(ft, kind + " : " + t)
        for tag, t in nodes(b):
            if tag == "idNumber":
                continue
            for m in re.finditer(r"\bIMO\b", t, re.I):
                add(els, kind + " : " + tag)
                if len(sam) < 25:
                    sam.append([uid, kind, tag, around(t, m.start(), m.end() + 15)])
        if kind == "Vessel":
            for tag, t in nodes(b):
                for m in re.finditer(r"(?<![0-9])[0-9]{7}(?![0-9])|(?<![0-9])[0-9]{3} [0-9]{4}(?![0-9])", t):
                    n = m[0].replace(" ", "")
                    if check_digit_ok(n, "ship") and bare(n) not in got and len(missed) < 40 and tag != "uid":
                        missed.append([uid, tag, n, around(t, m.start(), m.end())])
            if not any(6 <= len(n) <= 8 for n in got):
                wo.append([uid, ["|".join(inside("idType", x)) + " : " + "|".join(mask(v) for v in inside("idNumber", x)) for x in inside("id", b)][:6], [mask(t)[:120] for t in inside("remarks", b)][:2]])
    out.update(us_types=types, us_vessel_fields_with_imo=top(vi), us_vessel_fields_without_imo=top(vn), us_firm_fields_with_imo=top(fi), us_idtypes_with_imo=top(ft), us_imo_elsewhere=top(els), us_imo_elsewhere_samples=sam,
               us_missed=missed, us_ships_without=wo)
    wrong = lambda book, kind: [n for n in sorted(book) if len(n) in (6, 7, 8) and not check_digit_ok(n.zfill(7), kind)]
    out.update(us_ship_bad_digit=wrong(ub["ship"], "ship")[:20], us_firm_bad_digit=wrong(ub["company"], "company")[:20], uk_ship_bad_digit=wrong(kb["ship"], "ship")[:20],
               us_ship_odd=[n for n in sorted(ub["ship"]) if len(n) != 7][:20], us_firm_odd=[n for n in sorted(ub["company"]) if len(n) != 7][:20], uk_ship_odd=[n for n in sorted(kb["ship"]) if len(n) != 7][:20])
    vi, els, sam, missed, wo, firms, tags, types = {}, {}, [], [], [], {}, {}, {}
    for b in re.findall(r"<Designation>(.*?)</Designation>", uk, re.S):
        kind, uid = only(r"<IndividualEntityShip>([^<]*)</IndividualEntityShip>", b), only(r"<UniqueID>([^<]*)</UniqueID>", b)
        add(types, kind)
        for v in inside("IMONumber", b):
            add(vi, kind + " : " + mask(v, True))
        got = {n for v in inside("IMONumber", b) for n in runs(plain(v))}
        for tag, t in nodes(b):
            if tag == "IMONumber":
                continue
            hit = False
            for m in re.finditer(r"(?<![0-9])[0-9]{7}(?![0-9])|(?<![0-9])[0-9]{3} [0-9]{4}(?![0-9])", t):
                n = m[0].replace(" ", "")
                near = "IMO" in t[max(0, m.start() - 40):m.end() + 40].upper()
                if kind == "Ship" and check_digit_ok(n, "ship") and bare(n) not in got and len(missed) < 40:
                    missed.append([uid, tag, n, around(t, m.start(), m.end())])
                if kind != "Ship" and near and check_digit_ok(n, "company"):
                    firms.setdefault(n, []).append(uid)
                    add(tags, kind + " : " + tag)
                    if len(sam) < 30:
                        sam.append([uid, kind, tag, n, around(t, m.start(), m.end())])
            for m in re.finditer(r"\bIMO\b", t, re.I):
                add(els, kind + " : " + tag)
        if kind == "Ship" and not any(6 <= len(n) <= 8 for n in got):
            wo.append([uid, [tag + " : " + mask(t)[:100] for tag, t in nodes(b) if re.search(r"[0-9]", t)][:12]])
    out.update(uk_types=types, uk_fields=top(vi), uk_imo_elsewhere=top(els), uk_company_number_tags=top(tags), uk_company_samples=sam, uk_missed=missed, uk_ships_without=wo,
               uk_company_numbers=len(firms), uk_companies_not_us=sorted(n for n in firms if bare(n) not in ub["company"])[:40], uk_companies_also_us=sorted(n for n in firms if bare(n) in ub["company"])[:10])
    ok = lambda ns, kind: [n.zfill(7) for n in sorted(ns) if len(n) <= 7 and check_digit_ok(n.zfill(7), kind)]
    s1, s2, f1 = set(ub["ship"]), set(kb["ship"]), set(ub["company"])
    out.update(pick_us_only=ok(s1 - s2, "ship")[:6], pick_uk_only=ok(s2 - s1, "ship")[:6], pick_both=ok(s1 & s2, "ship")[:6], pick_firms=ok(f1, "company")[:6], n_us_only=len(s1 - s2), n_uk_only=len(s2 - s1), n_both=len(s1 & s2),
               ship_digits_as_company=[n for n in ok(s1 | s2, "ship") if check_digit_ok(n, "company") and bare(n) not in f1][:6], company_digits_as_ship=[n for n in ok(f1, "company") if check_digit_ok(n, "ship") and bare(n) not in s1 | s2][:6],
               both_kinds=[n for n in ok(s1 | s2, "ship") if bare(n) in f1][:6], zero_firms=[n for n in ok(f1, "company") if n[0] == "0"][:6], zero_ships=[n for n in ok(s1 | s2, "ship") if n[0] == "0"][:6])
    return out


def both():
    s1, us = load(US_LIST)
    s2, uk = load(UK_LIST)
    out = {"status": [s1, s2]}
    idx = {}
    for m in ("2027/02", "2027/01", "2026/12", "2026/11"):
        s, t = load(US_INDEX + m)
        try:
            idx[m] = [s, [str(r.get("datePublished"))[:19] for r in json.loads(t)][:12]]
        except Exception:
            idx[m] = [s, t[:60]]
    s, t = load(UK_INDEX)
    out["index"] = idx
    try:
        out["uk_index"] = [s, json.loads(t).get("public_updated_at"), json.loads(t).get("withdrawn_notice")]
    except Exception:
        out["uk_index"] = [s, t[:60]]
    return dict(out, **survey(us, uk)) if s1 == 200 and s2 == 200 else out


class Probe(gl.Contract):
    last: str

    def __init__(self):
        self.last = ""

    @gl.public.write
    def look_once(self) -> str:
        self.last = json.dumps(agreed(both), sort_keys=True)
        return self.last

    @gl.public.view
    def result(self) -> str:
        return self.last
'''


def build() -> str:
    s = (Path(__file__).resolve().parents[1] / "contracts" / "ship_sanctions_check.py").read_text()
    engine = s[s.index("# ==== engine: begin"):s.index("# ==== engine: end ====")]
    plumbing = s[s.index("def load(url: str)"):s.index("def refuse(why: str)")]
    return s[:s.index("\n") + 1] + "\nfrom genlayer import *\n\n" + engine + "\n\n" + plumbing + BODY


def main():
    """P1: deploy it, call it once, keep the result and take the numbers for the cases: always the smallest that fits."""
    import json
    import os
    import sys
    sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parents[1] / "tools")]
    import attack_v1
    b = attack_v1.Live(os.environ.get("TAG", "v1"))
    t = attack_v1.Lane(b, "probe", build(), "S")
    row = t.send("P1", "S", "look_once", raw=True)
    got = json.loads(row["result"])
    runs = Path(__file__).resolve().parents[1] / "runs"
    (runs / "attack-v1-lists.json").write_text(json.dumps({"tx": row["tx"], "status": row["status"], "votes": row["votes"], "lists": got}, indent=1))
    one = lambda k: (got.get(k) or [""])[0]
    picks = {"US_ONLY": one("pick_us_only"), "UK_ONLY": one("pick_uk_only"), "BOTH": one("pick_both"), "FIRM": one("pick_firms"), "SHIP_AS_FIRM": one("ship_digits_as_company"), "FIRM_AS_SHIP": one("company_digits_as_ship"), "ZERO_FIRM": one("zero_firms")}
    (runs / "attack-v1-picks.json").write_text(json.dumps(picks, indent=1))
    print(picks)


if __name__ == "__main__":
    main()
