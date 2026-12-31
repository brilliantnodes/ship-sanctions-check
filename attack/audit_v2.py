"""Does every recorded step hold what Studio really has? For every account of every lane: the transactions on Studio against the record (call, arguments, value).
python3 attack/audit_v2.py [lane ...]     reads only, one request in 4 seconds. Writes runs/attack-v2-audit.json."""
import base64
import glob
import json
import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "tools")]
import requests  # noqa: E402
from genlayer_py.abi import calldata  # noqa: E402

URL = "https://studio.genlayer.com/api"


def ask(method, params):
    for i in range(6):
        time.sleep(4)
        try:
            return requests.post(URL, json={"jsonrpc": "2.0", "id": 1, "method": method, "params": params}, timeout=60).json()["result"]
        except Exception:
            pass
    raise RuntimeError(method)


def norm(x):
    if isinstance(x, dict):
        return {k: norm(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [norm(v) for v in x]
    return x if x is None or isinstance(x, (bool, int, str)) else str(getattr(x, "as_hex", x)).lower()


def call_of(t):
    d = t.get("data") or {}
    c = d.get("calldata") if isinstance(d, dict) else None
    if isinstance(c, dict):
        c = c.get("base64") or c.get("raw")
    if not c:
        return None
    c = norm(calldata.decode(base64.b64decode(c)))
    return {"method": c.get("", c.get("method")), "args": c.get("args", [])}


if __name__ == "__main__":
    out = ROOT / "runs" / "attack-v2-audit.json"
    res = json.loads(out.read_text()) if out.exists() else {}
    for f in sorted(glob.glob(str(ROOT / "runs" / "attack-v2-*.json"))):
        d = json.loads(Path(f).read_text())
        if "steps" not in d or sys.argv[1:] and d["lane"] not in sys.argv[1:]:
            continue
        seen = {}
        for a in d["accounts"].values():
            for t in ask("sim_getTransactionsForAddress", [a]):
                if str(t.get("from_address")).lower() == a.lower() and t.get("type") == 2 and str(t.get("to_address")).lower() == str(d["address"]).lower():
                    seen[t["hash"]] = t
        d = json.loads(Path(f).read_text())
        rec = {s["tx"]: s for s in d["steps"] if s.get("tx")}
        r = {"same": 0, "other_call": [], "not_in_record": [], "not_on_studio": [h for h in rec if h not in seen], "unread": 0}
        for h, t in seen.items():
            c = call_of(t)
            m, args = (c or {}).get("method"), (c or {}).get("args", [])
            if h not in rec:
                r["not_in_record"].append([h, t.get("created_at"), t.get("status"), m, str(args)[:300]])
            elif not c:
                r["unread"] += 1
            elif (m, json.dumps(args, sort_keys=True)) != (rec[h]["call"], json.dumps(norm(rec[h]["args"]), sort_keys=True)):
                r["other_call"].append([h, "studio", m, str(args)[:300], "record", rec[h]["case"], rec[h]["call"], str(rec[h]["args"])[:300]])
            else:
                r["same"] += 1
        res[d["lane"]] = r
        out.write_text(json.dumps(res, indent=1))
        print(d["lane"], json.dumps(r, indent=1), flush=True)
