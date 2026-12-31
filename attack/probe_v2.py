"""Second attack, reconnaissance: a throwaway contract that loads both real lists once and compares what the unchanged reader of the contract under test finds with a
naive search through the WHOLE text of every entry. Only numbers, entry names, field names, counts and masked words leave it (every word that is not in KEEP becomes x)."""
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

BODY = r'''
KEEP = set("IMO I.M.O INTERNATIONAL MARITIME ORGANIZATION ORGANISATION NUMBER NUMBERS NO NOS COMPANY REGISTERED OWNER OWNED OWNS OWNERS SHIP SHIPS VESSEL VESSELS TANKER TANKERS MMSI FORMERLY AND OR OF THE BY REG REGISTRATION BUSINESS ID OPERATOR OPERATED OPERATES MANAGER MANAGERS MANAGED MANAGES PREVIOUSLY IDENTIFICATION UNIQUE CALL SIGN TAX UNKNOWN LISTED FLAG HULL TOTAL COUNT RECORDS DESIGNATIONS GENERATED DATE".split())


def mask(t):
    t = re.sub(r"[^\W\d_]+", lambda m: m[0].upper() if m[0].upper() in KEEP else "x", html.unescape(t))
    return re.sub(r"(x[ .,'-]*)+", "x ", t)


def add(c, k, v=None):
    if v is None:
        c[k] = c.get(k, 0) + 1
    elif len(c.setdefault(k, [])) < 60:
        c[k].append(v)


def nodes(b):
    """(field, text) of every piece of text, by cutting at every tag: nothing can be skipped."""
    tag, out = "", []
    for part in re.split(r"(<[A-Za-z_/!?][^>]*>)", b):
        if part[:1] == "<" and re.match(r"<[A-Za-z_/!?]", part):
            m = re.match(r"<([\w:.-]+)", part)
            tag = m[1] if m else "after " + part[:30].strip("<>/")
        elif part.strip():
            out.append((tag, part))
    return out


def digits_of(t):
    """Every 7 digits in a row, or split by blanks, dots, commas, hyphens, slashes: naive, as a reader would see them."""
    out = []
    for m in re.finditer(r"(?<![0-9])[0-9](?:[ .,\u00a0\u2013-]{0,2}[0-9]){6}(?![0-9])", t):
        out.append((re.sub(r"[^0-9]", "", m[0]), m.start(), m.end()))
    for m in re.finditer(r"[0-9]{7,}", t):
        if len(m[0]) > 7:
            out.append((m[0], m.start(), m.end()))
    return out


def ok7(n, kind):
    return len(n) == 7 and check_digit_ok(n, kind)


def survey(name, text, got, entry_tag, id_of, kind_of):
    out, book = {"date": got[0], "without": got[2], "head": mask(text[:1500])[:700], "bytes": len(text), "ascii": text.isascii()}, got[1]
    mine = {}
    for kind in ("ship", "company"):
        for n, es in book[kind].items():
            for e in es:
                mine.setdefault(e, {"ship": set(), "company": set()})[kind].add(n)
    imo_nodes, imo_glued, missed_imo, wrong_kind, missed_ship, party_ship, odd, no_real, uncovered, other_words, reason, types = {}, {}, [], [], [], [], [], [], {}, {}, {"entries": 0, "with_foreign_ship": 0, "samples": []}, {}
    firm_marked, mixed = {}, []
    for b in re.findall("<" + entry_tag + ">(.*?)</" + entry_tag + ">", text, re.S):
        uid, kind = id_of(b), kind_of(b)
        e = plain(uid) if name == "UK" else uid
        m0 = mine.get(e, {"ship": set(), "company": set()})
        add(types, kind)
        isship = kind in ("Vessel", "Ship")
        ns = nodes(b)
        seen = {(t, plain(v)) for t, v in fields(b)}
        for tag, raw in ns:
            t = plain(raw)
            if (tag, t) not in seen and not tag.startswith("after"):
                add(uncovered, kind + ":" + tag)
            nums = digits_of(t)
            at = [m for m in re.finditer(r"I\.? ?M\.? ?O\b|IMO|\u0406\u041c\u041e", t)]
            real = [m for m in at if not re.search(r"[A-Z]$", t[:m.start()][-1:]) and not re.match(r"[A-Z]", t[m.end():m.end() + 1])]
            if at:
                add(imo_nodes, kind + ":" + tag)
                for m in at:
                    if m not in real:
                        add(imo_glued, kind + ":" + tag)
            for n, i, j in nums:
                near = any(abs(m.start() - j) < 60 or abs(i - m.end()) < 60 for m in real)
                b0, ctx = bare(n), mask(t[max(0, i - 60):j + 40])[:150]
                if near and b0 not in m0["ship"] and b0 not in m0["company"] and len(missed_imo) < 60:
                    missed_imo.append([e, kind, tag, n, ok7(n, "ship"), ok7(n, "company"), ctx])
                if isship and ok7(n, "ship") and b0 not in m0["ship"] and len(missed_ship) < 60:
                    missed_ship.append([e, tag, n, ctx])
                if tag == REASONS and isship and ok7(n, "ship") and b0 not in m0["ship"]:
                    add(reason, "foreign")
                if not isship and (near or re.search(r"SHIP|VESSEL|TANKER", t)) and ok7(n, "ship") and not ok7(n, "company") and len(party_ship) < 90:
                    party_ship.append([e, kind, tag, n, b0 in m0["company"], b0 in m0["ship"], b0 in ALL["US"]["ship"], b0 in ALL["UK"]["ship"], ok7(n, "company"), ctx[:90]])
            if re.search(r"MARITIME ORGANI[SZ]ATION|LLOYD.{0,20}[0-9]{7}|\bLR ?(?:NO|NUMBER)", t):
                add(other_words, kind + ":" + tag)
        if name == "US":
            for x in inside("id", b):
                for t in inside("idType", x) or [""]:
                    for v in inside("idNumber", x):
                        if t == SHIP_ID and not isship:
                            for n in numbers_in(plain(v)):
                                odd.append([e, kind, mask(v), n, ok7(n.zfill(7), "ship"), ok7(n.zfill(7), "company"), n in ALL["US"]["ship"], n in ALL["UK"]["ship"]])
        if not isship and m0["company"]:
            add(firm_marked, kind)
            if len(m0["company"]) > 1:
                mixed.append([e, kind, sorted(m0["company"])])
        if isship and not any(ok7(n.zfill(7), "ship") for n in m0["ship"]):
            no_real.append([e, sorted(m0["ship"]), [[t, mask(v)[:60]] for t, v in ns if re.search("[0-9]", v)][:9]])
    bad = lambda kind: [[n, book[kind][n][:3]] for n in sorted(book[kind]) if not ok7(n.zfill(7), kind)]
    out.update(types=types, imo_in=imo_nodes, imo_glued_to_a_letter=imo_glued, near_imo_but_not_found=missed_imo, ship_number_in_a_ships_entry_not_found=missed_ship, ship_numbers_in_entries_of_parties=party_ship,
               registration_type_in_entries_of_parties=odd, ships_without_a_right_imo_number=no_real, fields_not_seen_by_fields=uncovered, other_words=other_words, reasons=reason, entries_with_company_numbers=firm_marked,
               entries_with_more_than_one=mixed[:40], ship_numbers_with_wrong_digit=bad("ship"), company_numbers_with_wrong_digit=bad("company"), ship=sorted(book["ship"]), company=sorted(book["company"]))
    return out


ALL = {}


def both():
    s1, us = load(US_LIST)
    s2, uk = load(UK_LIST)
    out = {"status": [s1, s2], "index": {}}
    for m in ("2027/03", "2027/02", "2027/01", "2026/12"):
        s, t = load(US_INDEX + m)
        try:
            out["index"][m] = [s, [str(r.get("datePublished")) for r in json.loads(t)][:4]]
        except Exception:
            out["index"][m] = [s, t[:60]]
    out["uk_index"] = load(UK_INDEX)[0], last_uk(load, "2026-12-31")
    a, k = read_us(us) if s1 == 200 else None, read_uk(uk) if s2 == 200 else None
    if not a or not k:
        return dict(out, layout=[bool(a), bool(k)])
    ALL["US"], ALL["UK"] = a[1], k[1]
    out["US"] = survey("US", us, a, "sdnEntry", lambda b: re.search(r"<uid>([^<]*)</uid>", b)[1], lambda b: only(r"<sdnType>([^<]*)</sdnType>", b))
    out["UK"] = survey("UK", uk, k, "Designation", lambda b: only(r"<UniqueID>([^<]*)</UniqueID>", b), lambda b: only(r"<IndividualEntityShip>([^<]*)</IndividualEntityShip>", b))
    return out


class Probe(gl.Contract):
    last: str

    def __init__(self):
        self.last = ""

    @gl.public.write
    def look_once(self) -> dict:
        r = agreed(both)
        self.last = json.dumps(r, sort_keys=True) + " "
        return {"status": r["status"], "size": len(self.last)}

    @gl.public.view
    def result(self) -> str:
        return self.last
'''


def build() -> str:
    s = (ROOT / "contracts" / "ship_sanctions_check.py").read_text()
    engine = s[s.index("# ==== engine: begin"):s.index("# ==== engine: end ====")]
    plumbing = s[s.index("def load(url: str)"):s.index("def refuse(why: str)")]
    return s[:s.index("\n") + 1] + "\nfrom genlayer import *\n\n" + engine + "\n\n" + plumbing + BODY


def main():
    """P1 (P2): deploy it, call it once, keep the whole result in runs/attack-v2-lists.json."""
    os.environ.setdefault("LIVE_KEY_DIR", "/root/keys")
    sys.path.insert(0, str(ROOT / "tools"))
    import studio
    tag = sys.argv[1] if len(sys.argv) > 1 else "P1"
    studio.make_accounts(f"ssc-attack-v2-probe-{tag}", ["p"], fund=100)
    c, a = studio.ACCTS["p"]
    fees = studio._backoff(lambda: studio._fees(c, a), "fee estimate", False)
    d = c.deploy_contract(code=build(), args=[], fees=fees, consensus_max_rotations=0)
    r = studio.wait(c, d)
    addr = (r.get("data") or {}).get("contract_address") or r.get("to_address") or r.get("recipient")
    studio.log(f"deployed {addr} {studio.result(r)['status']} {studio.result(r)['execution']}")
    tx = c.write_contract(address=addr, function_name="look_once", args=[], value=0, fees=fees, consensus_max_rotations=0)
    studio.log("sent " + tx)
    r = studio.result(studio.wait(c, tx, seconds=1500))
    studio.log(f"{r['status']} {r['execution']} {str(r['result'])[:300]} {sorted(r['votes'].values())}")
    got = studio.view(addr, "result", [])
    (ROOT / "runs" / f"attack-v2-lists-{tag}.json").write_text(json.dumps({"address": addr, "deploy_tx": d, "tx": tx, "status": r["status"], "votes": r["votes"], "at": studio.utc(), "lists": json.loads(got) if got else r["result"]}, indent=1))


if __name__ == "__main__":
    main()
