"""Counts of all recorded steps: python3 attack/summary.py [full]"""
import glob
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
total, reads, votes = Counter(), Counter(), Counter()
cases, txs = {}, 0
for f in sorted(glob.glob(str(ROOT / "runs" / "attack-v1-*.json"))):
    d = json.loads(Path(f).read_text())
    if "steps" not in d:
        continue
    c = Counter(s["verdict"] for s in d["steps"])
    n = sum(1 for s in d["steps"] if s.get("tx")) + 1
    txs += n
    total += c
    for s in d["steps"]:
        k = (d["lane"], s["case"])
        cases.setdefault(k, []).append(s["verdict"])
        if s["call"] in ("check", "pay", "agree", "look_once") and s.get("tx") and (isinstance(s["result"], dict) or "NOT_READ" in str(s["result"]) or s["status"] == "UNDETERMINED"):
            reads[s["verdict"]] += 1
        if s["verdict"] in ("WRONG", "UNDECIDED", "OUTSIDE") or "full" in sys.argv:
            print(d["lane"], s["case"], s.get("by", ""), s["call"], str(s["args"])[:80], s["verdict"], s.get("difference") or "", s["status"], str(s["result"])[:200] if s["verdict"] != "WRONG" else "", s.get("tx"))
    print(f"== {d['lane']}: {n} transactions, {dict(c)}  {d['address']}")
print(txs, "transactions,", len({k for k in cases}), "cases,", dict(total), "readings:", dict(reads))
