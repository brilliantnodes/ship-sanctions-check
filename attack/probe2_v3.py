"""Attack 3, P8 and P9 (added): a second throwaway contract. fits: every row of seven digits in an entry of a company or person that is right as a company or ship number and that the contract does not take from
this entry, with its field, the type of the number and masked words. find: where a given row of digits stands. Only numbers, names of entries, field names and masked words leave it.
python3 attack/probe2_v3.py deploy | fits US | fits UK | find US 681106,..."""
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "attack")]
import probe_v3 as P  # noqa: E402

OUT = ROOT / "runs" / "attack-v3-probe2.json"
MORE = r'''
def fits(name, wanted):
    status, text = load(LISTS[name][0])
    out = {"status": status, "rows": []}
    if status != 200:
        return out
    entry = "Designation" if name == "UK" else "sdnEntry"
    for b in [x.split("</" + entry + ">")[0] for x in text.split("<" + entry + ">")[1:]]:
        if wanted:
            hit = [w for w in wanted if w in b]
            if not hit:
                continue
        e = r_entry(name, b)
        uid, kind, ships, firms = e
        if not wanted and kind in ("Vessel", "Ship", "Aircraft"):
            continue
        last = ""
        for tag, raw in nodes(b):
            t = r_plain(raw)
            if tag == "idType":
                last = t[:60]
            if wanted:
                for w in hit:
                    if w in t:
                        i = t.index(w)
                        out["rows"].append([uid, kind, tag, last if tag.startswith("id") else "", w, mask(t[max(0, i - 80):i + 60])[:160], r_marked(t)])
                continue
            if "HONE" in tag.upper() or "PASSPORT" in tag.upper() or "PASSPORT" in last or "uid" == tag:
                continue
            for m in re.finditer(r"(?<![0-9])[0-9]{7}(?![0-9])", t):
                z = m[0].lstrip("0")
                if z and z not in ships and z not in firms and (r_right(z, "company") or r_right(z, "ship")):
                    out["rows"].append([uid, kind, tag, last if tag.startswith("id") else "", m[0], ("c" if r_right(z, "company") else "") + ("s" if r_right(z, "ship") else "")])
    return out


class Probe(gl.Contract):
    results: TreeMap[str, str]

    def __init__(self):
        pass

    @gl.public.write
    def look_at(self, name: str, wanted: str) -> dict:
        ws = [w for w in wanted.split(",") if w]
        text = json.dumps(agreed(lambda: fits(name, ws)), sort_keys=True)
        self.results[name + wanted] = text + " " * (len(text) % 32 == 0)
        return {"size": len(text)}

    @gl.public.view
    def result(self, name: str) -> str:
        return self.results[name] if name in self.results else ""
'''


def main():
    os.environ.setdefault("LIVE_KEY_DIR", "/root/keys")
    sys.path.insert(0, str(ROOT / "tools"))
    import studio
    what, more = sys.argv[1], sys.argv[2:]
    d = json.loads(OUT.read_text()) if OUT.exists() else {"lane": "probe2", "calls": []}
    studio.make_accounts("ssc-attack-v3-probe2", [what + "".join(more)[:9]], fund=100)
    c, a = next(iter(studio.ACCTS.values()))
    fees = studio._backoff(lambda: studio._fees(c, a), "fee estimate", False)
    if what == "deploy":
        s = P.build()
        tx = c.deploy_contract(code=s[:s.index("class Probe(")] + MORE.strip("\n") + "\n", args=[], fees=fees, consensus_max_rotations=0)
        r = studio.wait(c, tx)
        d["address"], d["deploy_tx"] = (r.get("data") or {}).get("contract_address") or r.get("to_address") or r.get("recipient"), tx
        studio.log(f"deployed {d['address']} {studio.result(r)['status']} {studio.result(r)['execution']}")
    else:
        args = [more[0], more[1] if len(more) > 1 else ""]
        tx = c.write_contract(address=d["address"], function_name="look_at", args=args, value=0, fees=fees, consensus_max_rotations=0)
        r = studio.wait(c, tx, seconds=1500)
        made, r = r.get("created_at"), studio.result(r)
        studio.log(f"{r['status']} {r['execution']} {str(r['result'])[:300]} {sorted(r['votes'].values())}")
        got = studio.view(d["address"], "result", ["".join(args)])
        d = json.loads(OUT.read_text())
        d["calls"].append({"call": "look_at", "args": args, "tx": tx, "at": str(made), "status": r["status"], "execution": r["execution"], "votes": r["votes"], "result": json.loads(got) if got else r["result"]})
    OUT.write_text(json.dumps(d, indent=1))


if __name__ == "__main__":
    main()
