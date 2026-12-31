"""Where did the money of every account go? 300 GEN at the start, less what it paid in with calls that were carried out, plus what it fetched with withdraw, must be its balance on Studio but for small fees.
python3 attack/balances_v3.py [lane ...]     reads only. Writes runs/attack-v3-balances.json."""
import glob
import json
import sys
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parent)]
from audit_v3 import ROOT, ask  # noqa: E402

if __name__ == "__main__":
    out = ROOT / "runs" / "attack-v3-balances.json"
    res = json.loads(out.read_text()) if out.exists() else {}
    for f in sorted(glob.glob(str(ROOT / "runs" / "attack-v3-*.json"))):
        d = json.loads(Path(f).read_text())
        if "steps" not in d or sys.argv[1:] and d["lane"] not in sys.argv[1:]:
            continue
        want = {r: 300 * 10**18 for r in d["accounts"]}
        for s in d["steps"]:
            if not s.get("tx") or s.get("execution") != "SUCCESS":
                continue
            want[s["by"]] -= int(s.get("value") or 0)
            if s["call"] == "withdraw":
                want[s["by"]] += int(s["result"] if not isinstance(s["result"], dict) else next(v for k, v in s["result"].items() if k in ("withdrawn", "amount", "paid", "sent")))
        r = {}
        for who, a in d["accounts"].items():
            have = int(ask("eth_getBalance", [a, "latest"]), 16)
            r[who] = {"should": str(want[who]), "has": str(have), "missing": str(want[who] - have)}
        r["contract"] = str(int(ask("eth_getBalance", [d["address"], "latest"]), 16))
        r["paid_in_less_withdrawn"] = str(sum(300 * 10**18 - w for w in want.values()))
        res[d["lane"]] = r
        out.write_text(json.dumps(res, indent=1))
        print(d["lane"], "contract", r["contract"], "should hold", r["paid_in_less_withdrawn"], {k: round(int(v["missing"]) / 1e18, 6) for k, v in r.items() if isinstance(v, dict)}, flush=True)
