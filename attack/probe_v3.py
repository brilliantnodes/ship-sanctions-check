"""Attack 3, P1: a throwaway contract of mine that loads the real files and compares the unchanged reader of the contract with my own reader (rules_v3.py), and looks for numbers that both do not see.
Only numbers, names of entries, field names, counts and masked words leave it (every word that is not in KEEP becomes x).
python3 attack/probe_v3.py deploy | look US | look UK | pages <mark> | heads | other"""
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "runs" / "attack-v3-probe.json"

BODY = r'''
KEEP = set("IMO I.M.O INTERNATIONAL MARITIME ORGANIZATION ORGANISATION NUMBER NUMBERS NO NOS COMPANY REGISTERED OWNER OWNED OWNS OWNERS SHIP SHIPS VESSEL VESSELS TANKER TANKERS MMSI FORMERLY AND OR OF THE BY REG REGISTRATION BUSINESS ID OPERATOR OPERATED OPERATES MANAGER MANAGERS MANAGED MANAGES PREVIOUSLY IDENTIFICATION UNIQUE CALL SIGN TAX UNKNOWN LISTED FLAG HULL LLOYD LLOYDS REGISTER".split())
LOOSE = re.compile("[I\u0406\u0399\u0131l1|]\\W{0,3}[M\u041c\u039c]\\W{0,3}[O\u041e\u039f0]|MARITIME ORGANI[SZ]|LLOYD|\\bLR\\b|(?:SHIP|VESSEL|OWNER|MANAGER|OPERATOR|COMPANY) (?:ID|IDENTIFICATION|IDENTIFIER)\\b", re.I)
SEA = re.compile("SHIP|VESSEL|TANKER|CARRIER|MMSI|FLEET|MARITIME")
CUT2 = re.compile(r"(<[A-Za-z_/!?][^>]*>)")


def mask(t):
    t = re.sub(r"[^\W\d_]+", lambda m: m[0].upper() if m[0].upper() in KEEP else "x", html.unescape(t))
    return re.sub(r"(x[ .,'-]*)+", "x ", t)


def nodes(b):
    tag, out = "", []
    for part in CUT2.split(b):
        if part[:1] == "<" and re.match(r"<[A-Za-z_/!?]", part):
            m = re.match(r"<([\w:.-]+)", part)
            tag = m[1] if m else "after " + part[:30].strip("<>/")
        elif part.strip():
            out.append((tag, part))
    return out


def sevens(t):
    return [(re.sub(r"[^0-9]", "", m[0]), m.start(), m.end()) for m in re.finditer(r"(?<![0-9])[0-9](?:[ .,/\u00a0\u2010-\u2015-]{0,3}[0-9]){6}(?![0-9])", t)]


def up(c, k):
    c[k] = c.get(k, 0) + 1


def look(name):
    address = LISTS[name][0] if name in LISTS else US_HOST + "api/PublicationPreview/exports/CONSOLIDATED.XML"
    status, text = load(address)
    out = {"status": status, "bytes": len(text)}
    if status != 200:
        return out
    which = "UK" if name == "UK" else "US"
    entry, entries = ("Designation", "Ship") if which == "UK" else ("sdnEntry", "Vessel")
    blocks = [x.split("</" + entry + ">")[0] for x in text.split("<" + entry + ">")[1:]]
    got = LISTS[name][1](text) if name in LISTS else None
    mine, without, odd, loose, sea, firms_of_ships, no_number, kinds, types, tags, days = {"ship": {}, "company": {}}, 0, [], [], [], [], [], {}, {}, {}, {}
    several = []
    for b in blocks:
        e = r_entry(which, b)
        if not e:
            up(out, "entries_that_break_the_table")
            continue
        uid, kind, ships, firms = e
        up(kinds, kind)
        is_ship = kind == entries
        for k, ns in (("ship", ships), ("company", firms)):
            for n in ns:
                mine[k].setdefault(n, []).append(uid)
        if is_ship and not ships:
            no_number.append([uid, [[t, mask(v)[:50]] for t, v in nodes(b) if re.search("[0-9]", v)][:12]])
        if is_ship and len(ships) > 1:
            several.append([uid, sorted(ships)])
        if which == "UK":
            for d in re.findall("<LastUpdated>([^<]*)<", b)[:1]:
                up(days, d[6:] + "-" + d[3:5] + "-" + d[:2])
        for tag, raw in nodes(b):
            t = r_plain(raw)
            if tag == "idType":
                up(types, kind + ":" + t)
            if not re.search("[0-9]", t):
                continue
            m = r_marked(t)
            nums = r_numbers(t)
            if m and not is_ship and not {n for n in nums if r_right(n, "company") or r_right(n, "ship")} and kind != "Aircraft":
                odd.append([uid, kind, tag, re.findall("[0-9]+", t)[:4], mask(raw)[:80]])
            if m and is_ship:
                c = [n for n in nums if r_right(n, "company") and not r_right(n, "ship")]
                if c:
                    firms_of_ships.append([uid, tag, c])
            for n, i, j in sevens(t):
                z = n.lstrip("0")
                if z in ships or z in firms or not (r_right(z, "ship") or r_right(z, "company")) or kind == "Aircraft":
                    continue
                near = LOOSE.search(t[max(0, i - 60):j + 40])
                row = [uid, kind, tag, n, r_right(z, "ship"), r_right(z, "company"), mask(raw[max(0, i - 70):j + 40])[:130]]
                if near and len(loose) < 120:
                    loose.append(row)
                elif is_ship and r_right(z, "ship") or SEA.search(t) and (r_right(z, "ship") or r_right(z, "company")):
                    if len(sea) < 160:
                        sea.append(row)
                else:
                    up(tags, kind + ":" + tag)
    out.update(entries=len(blocks), kinds=kinds, ship=mine["ship"], company=mine["company"], no_number=no_number, several=several[:80], marked_but_no_right_number=odd[:80], loose=loose, sea=sea, company_numbers_in_ships_entries=firms_of_ships[:60],
               seven_digits_that_fit_by_tag=tags, id_types_of_ships={k: v for k, v in types.items() if k.startswith("Vessel:")}, last_updated={k: v for k, v in sorted(days.items())[-60:]},
               id_types=sorted(([v, k] for k, v in types.items() if LOOSE.search(k) or SEA.search(k)), reverse=True)[:40], head=mask(text[:900])[:500])
    if got:
        books = {k: {n: sorted(set(v)) for n, v in got[1][k].items()} for k in ("ship", "company")}
        own = {k: {n: sorted(set(v)) for n, v in mine[k].items()} for k in ("ship", "company")}
        out.update(date=got[0], without=got[2], same_as_contract=books == own and got[2] == len(no_number), different=[[k, n, books[k].get(n), own[k].get(n)] for k in books for n in sorted(set(books[k]) | set(own[k])) if books[k].get(n) != own[k].get(n)][:40])
    elif name in LISTS:
        out["contract_reader"] = "refuses the file"
    return out


def pages(now):
    out = {}
    for m in months_until(now) + ["2027/01", "2027/02"]:
        s, t = load(US_INDEX + m)
        try:
            rows = json.loads(t)
            out[m] = [s, len(rows), [str(r.get("datePublished")) for r in rows][:40], sorted({k for r in rows for k in r})[:20]]
        except Exception:
            out[m] = [s, "not JSON", t[:200]]
    s, t = load(UK_INDEX)
    try:
        page = json.loads(t)
        h = (page.get("details") or {}).get("change_history") or []
        out["UK"] = [s, page.get("public_updated_at"), page.get("updated_at"), len(h), [str(x.get("public_timestamp")) for x in h][:60]]
    except Exception:
        out["UK"] = [s, "not JSON", t[:200]]
    out["what_the_contract_reads"] = published_now(load, now + "T00:00:00Z")
    return out


def heads():
    out = {}
    for name, url in (("US", US_LIST), ("UK", UK_LIST)):
        try:
            r = gl.nondet.web.head(url)
            out[name] = [int(r.status), {k.lower(): (v.decode("utf-8", "replace") if isinstance(v, bytes) else str(v)) for k, v in r.headers.items() if k.lower() in ("last-modified", "content-length", "etag", "content-type", "cache-control")}]
        except Exception as e:
            out[name] = [0, str(e)[:100]]
    return out


class Probe(gl.Contract):
    results: TreeMap[str, str]

    def __init__(self):
        pass

    def _keep(self, name, r) -> dict:
        text = json.dumps(r, sort_keys=True)
        self.results[name] = text + " " * (len(text) % 32 == 0)
        return {"name": name, "size": len(text), "status": str(r.get("status", ""))}

    @gl.public.write
    def look_at(self, name: str) -> dict:
        return self._keep(name, agreed(lambda: look(name)))

    @gl.public.write
    def look_at_pages(self, mark: str) -> dict:
        now = clean_stamp(gl.message_raw["datetime"])
        return self._keep("pages " + mark, dict(agreed(lambda: pages(now[:10])), time_of_the_call=now))

    @gl.public.write
    def look_at_heads(self) -> dict:
        return self._keep("heads", agreed(heads))

    @gl.public.view
    def result(self, name: str) -> str:
        return self.results[name] if name in self.results else ""
'''


def build() -> str:
    s = (ROOT / "contracts" / "ship_sanctions_check.py").read_text()
    engine = s[s.index("# ==== engine: begin"):s.index("# ==== engine: end ====")]
    plumbing = s[s.index("def load(url: str)"):s.index("def refuse(why: str)")]
    r = (ROOT / "attack" / "rules_v3.py").read_text()
    return s[:s.index("\n") + 1] + "\nfrom genlayer import *\n\n" + engine + "\n\n" + plumbing + "\n\n" + r[r.index("# ---- own rules: begin"):r.index("# ---- own rules: end")] + BODY


def main():
    os.environ.setdefault("LIVE_KEY_DIR", "/root/keys")
    sys.path.insert(0, str(ROOT / "tools"))
    import studio
    what, more = sys.argv[1], sys.argv[2:]
    d = json.loads(OUT.read_text()) if OUT.exists() else {"lane": "probe", "calls": []}
    who = f"p{more[0].replace(' ', '')}" if what == "look" else "p" + what
    studio.make_accounts("ssc-attack-v3-probe", [who], fund=100)
    c, a = studio.ACCTS[who]
    fees = studio._backoff(lambda: studio._fees(c, a), "fee estimate", False)
    if what == "deploy":
        tx = c.deploy_contract(code=build(), args=[], fees=fees, consensus_max_rotations=0)
        r = studio.wait(c, tx)
        d["address"], d["deploy_tx"] = (r.get("data") or {}).get("contract_address") or r.get("to_address") or r.get("recipient"), tx
        studio.log(f"deployed {d['address']} {studio.result(r)['status']} {studio.result(r)['execution']}")
        OUT.write_text(json.dumps(d, indent=1))
        return
    fn, args, key = {"look": ("look_at", more, more[0] if more else ""), "pages": ("look_at_pages", more, "pages " + (more[0] if more else "")), "heads": ("look_at_heads", [], "heads"), "other": ("look_at", ["CONSOLIDATED"], "CONSOLIDATED")}[what]
    tx = c.write_contract(address=d["address"], function_name=fn, args=args, value=0, fees=fees, consensus_max_rotations=0)
    studio.log(f"{fn} {args} sent {tx}")
    r = studio.wait(c, tx, seconds=1500)
    made, r = r.get("created_at"), studio.result(r)
    studio.log(f"{r['status']} {r['execution']} {str(r['result'])[:300]} {sorted(r['votes'].values())}")
    got = studio.view(d["address"], "result", [key])
    d = json.loads(OUT.read_text())
    d["calls"].append({"call": fn, "args": args, "tx": tx, "at": str(made), "status": r["status"], "execution": r["execution"], "votes": r["votes"], "result": json.loads(got) if got else r["result"]})
    OUT.write_text(json.dumps(d, indent=1))


if __name__ == "__main__":
    main()
