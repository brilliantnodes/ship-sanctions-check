"""Added T25 to T27: finishes lane time. T23 reached Studio one second before the 365 days were over, so the answer 'refused' was right and the return after a year was not tried live."""
import json
import os
import sys
from pathlib import Path

os.environ["LIVE_KEY_DIR"] = "/root/keys"
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "tools")]
import studio  # noqa: E402

d = json.loads((ROOT / "runs" / "attack-v2-time.json").read_text())
G, addr, out = 10 ** 18, d["address"], []
for r in "CS":
    studio.load_account("ssc-attack-v2-time", f"time:{r}")
for case, who, fn, args, want in (("T25", "S", "close", [1], {"state": "CLOSED", "returned": str(2 * G)}), ("T26", "S", "close", [5], {"state": "CLOSED", "returned": str(3 * G)}), ("T27", "C", "withdraw", [], {"amount": str(5 * G)})):
    c, a = studio.ACCTS[f"time:{who}"]
    before = studio.balance(a.address)
    fees = studio._backoff(lambda: studio._fees(c, a, addr, fn, args, 0), "fees", False)
    tx = c.write_contract(address=addr, function_name=fn, args=args, value=0, fees=fees, consensus_max_rotations=0)
    r = studio.wait(c, tx)
    res = studio.result(r)
    ok = res["status"] in ("ACCEPTED", "FINALIZED") and isinstance(res["result"], dict) and all(res["result"].get(k) == v for k, v in want.items())
    row = {"case": case, "by": who, "call": fn, "args": args, "value": "0", "want": want, "verdict": "OK" if ok else "WRONG", "tx": tx, "created_at": r["created_at"], **res}
    if fn == "withdraw":
        studio.wait_final(tx, 1500)
        t = studio.view(addr, "totals", [])
        row["after"] = {"contract": str(studio.balance(addr)), "totals": t, "account_before": str(before), "account_after": str(studio.balance(a.address))}
    out.append(row)
    print(case, row["verdict"], res["status"], res["result"], sorted(res["votes"].values()), tx, row.get("after", ""), flush=True)
    (ROOT / "runs" / "attack-v2-time2.json").write_text(json.dumps({"lane": "time2", "build": "rehearsal", "address": addr, "deploy_tx": d["deploy_tx"], "steps": out}, indent=1))
