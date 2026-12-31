"""Deploy both builds to Studio with fresh throwaway accounts and run the easy cases with the real, whole lists. Every transaction is sent once, with
consensus_max_rotations=0. Only when Studio itself failed, or a list could not be loaded (FETCH, INDEX), a reading is sent again, at most twice; every send is recorded.
Keys stay in LIVE_KEY_DIR, outside this repository. usage: python tools/easy_run.py <tag>"""
import json
import os
import sys
import threading
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

os.environ.setdefault("LIVE_KEY_DIR", str(Path.home() / "keys"))
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import rehearsal  # noqa: E402
import studio  # noqa: E402
from studio import ACCTS, _backoff, _fees, log, result, wait  # noqa: E402

GEN = 10 ** 18
CLEAN = ("9074729", "1234567", "5551238")        # a ship and two companies that are on neither list; the companies are invented, see right_digit
ON_BOTH, ON_UK, LISTED_FIRM, UK_FIRM = "7303803", "7808401", "0101799", "0427410"
DAY = lambda n: (datetime.now(timezone.utc) + timedelta(days=n)).strftime("%Y-%m-%d")


def right_digit(number):
    """The same number with the right check digit of a company number."""
    return number[:6] + str((11 - sum(int(a) * b for a, b in zip(number, (8, 6, 4, 2, 9, 7))) % 11) % 10)


CLEAN = (CLEAN[0], right_digit(CLEAN[1]), right_digit(CLEAN[2]))


def send(role, addr, fn, args, value=0):
    c, a = ACCTS[role]
    fees = _backoff(lambda: _fees(c, a, addr, fn, args, value), "fee estimate", False)
    tx = _backoff(lambda: c.write_contract(address=addr, function_name=fn, args=args, value=value, fees=fees, consensus_max_rotations=0), fn)
    return tx, result(wait(c, tx))


def put(role, code):
    c, a = ACCTS[role]
    fees = _backoff(lambda: _fees(c, a), "fee estimate", False)
    tx = _backoff(lambda: c.deploy_contract(code=code, args=[], fees=fees, consensus_max_rotations=0), "deploy")
    r = wait(c, tx)
    addr = (r.get("data") or {}).get("contract_address") or r.get("to_address") or r.get("recipient")
    log(f"deployed {addr} {result(r)['status']} {result(r)['execution']}")
    return addr, tx


def main():
    tag = sys.argv[1]
    sets = {x: [f"{x}_{r}" for r in ("charterer", "owner", "referee")] for x in ("real", "trial")}
    accts = studio.make_accounts(f"ssc-{tag}", sum(sets.values(), []), fund=100)
    addr, tx = put("real_charterer", (ROOT / "contracts" / "ship_sanctions_check.py").read_text())
    addr2, tx2 = put("trial_charterer", rehearsal.build())
    out = {"tag": tag, "address": addr, "deploy_tx": tx, "rehearsal_address": addr2, "rehearsal_tx": tx2, "accounts": accts, "started": studio.utc(), "cases": []}
    lock = threading.Lock()

    def save():
        (ROOT / "runs" / f"easy-{tag}.json").write_text(json.dumps(out, indent=1, default=str))

    def runner(kind, where):
        def step(role, fn, args, want, value=0, left=2):
            """want: the keys and values that the answer must have, or the words of the refusal."""
            t0 = time.time()
            try:
                t, res = send(f"{kind}_{role}", where, fn, args, value)
            except Exception as e:
                t, res = None, {"status": "SEND_ERROR", "result": str(e)[:300], "votes": {}}
            got = res.get("result")
            text = json.dumps(got) if isinstance(got, dict) else str(got)
            good = res["status"] == "ACCEPTED" and (isinstance(got, dict) and all(got.get(k) == v for k, v in want.items()) if isinstance(want, dict) else not isinstance(got, dict) and want in text)
            broken = not good and (res["status"] in ("SEND_ERROR", "LEADER_TIMEOUT", "VALIDATORS_TIMEOUT", "CANCELED") or "enVM crashed" in text or ": FETCH" in text or ": INDEX" in text)
            with lock:
                out["cases"].append({"contract": kind, "by": role, "call": fn, "args": args, "value": str(value), "want": want, "ok": good, "failed_outside": broken, "tx": t, "at": studio.utc(), "seconds": round(time.time() - t0), **res})
                save()
                log(f"{'ok ' if good else 'OUTSIDE' if broken else 'BAD'} {kind} {fn} {str(args)[:80]} -> {res['status']} {text[:230]} {sorted((res.get('votes') or {}).values())} {round(time.time() - t0)} s")
            if broken and left and fn in ("check", "pay", "agree", "read_list"):
                time.sleep(45)
                return step(role, fn, args, want, value, left - 1)
            return got if isinstance(got, dict) and res["status"] == "ACCEPTED" else {}

        def deal(numbers, stages, end):
            n = step("charterer", "offer", [accts[kind + "_owner"], accts[kind + "_referee"], *numbers, stages, end], {"state": "OFFERED"}).get("deal", 0)
            step("owner", "accept", [n, *numbers], {"state": "OFFERED"})
            step("referee", "accept_referee", [n], {"state": "ACCEPTED"})
            return n
        return step, deal

    def real():
        step, deal = runner("real", addr)
        step("referee", "read_list", ["US"], {"list": "US"})
        step("referee", "read_list", ["UK"], {"list": "UK"})
        n = deal(CLEAN, [["loading", 2 * GEN], ["delivery", 3 * GEN]], DAY(20))
        step("owner", "check", [n], {"result": "CLEAR", "state": "ACCEPTED"})
        step("charterer", "lock", [n], {"ok": True, "state": "ACTIVE"}, 5 * GEN)
        for i in (1, 2):
            step("owner", "claim", [n, i], {"stage_state": "CLAIMED"})
            step("charterer", "answer", [n, i, True], {"stage_state": "DONE"})
            step("referee", "pay", [n, i], {"result": "CLEAR", "stage_state": "PAID", "state": "ACTIVE" if i == 1 else "CLOSED"})
        step("owner", "withdraw", [], {"amount": str(5 * GEN)})
        for numbers, hits in (((ON_BOTH, CLEAN[1], CLEAN[2]), None), ((ON_UK, CLEAN[1], CLEAN[2]), None), ((CLEAN[0], LISTED_FIRM, CLEAN[2]), None), ((CLEAN[0], CLEAN[1], LISTED_FIRM), None), ((CLEAN[0], CLEAN[1], UK_FIRM), None)):
            n = deal(numbers, [["loading", GEN], ["delivery", GEN]], DAY(20))
            step("owner", "check", [n], {"result": "HIT", "state": "REFUSED"})
        step("charterer", "lock", [n], {"ok": False, "credited_back": str(2 * GEN)}, 2 * GEN)
        step("charterer", "withdraw", [], {"amount": str(2 * GEN)})
        out["totals"] = studio.view(addr, "totals", [])

    def trial():
        """Listed in the middle of the voyage: frozen, another ship, two clear checks, paid."""
        step, deal = runner("trial", addr2)
        step("referee", "read_list", ["UK"], {"list": "UK"})
        step("referee", "read_list", ["US"], {"list": "US"})
        other = "9176187"
        n = deal(CLEAN, [["loading", 2 * GEN], ["delivery", 3 * GEN]], DAY(20))
        step("owner", "check", [n], {"result": "CLEAR"})
        step("charterer", "lock", [n], {"ok": True}, 5 * GEN)
        step("owner", "claim", [n, 1], {"stage_state": "CLAIMED"})
        step("charterer", "answer", [n, 1, True], {"stage_state": "DONE"})
        step("referee", "test_lists", [{"add": [["Vessel", "IMO " + CLEAN[0]]], "date": DAY(0)}, {}], {})
        step("referee", "read_list", ["US"], {"list": "US", "date": DAY(0)})
        step("owner", "pay", [n, 1], {"result": "HIT", "state": "FROZEN", "stage_state": "DONE"})
        step("owner", "pay", [n, 1], "FROZEN")
        step("owner", "propose", [n, "SHIP", other], {"deal": n})
        step("charterer", "agree", [n, "SHIP", other], {"changed": True, "state": "FROZEN"})
        step("owner", "check", [n], {"result": "CLEAR", "counts_towards_reopening": True, "state": "FROZEN"})
        step("owner", "test_clock", [86400], {})
        step("owner", "check", [n], "AGED")
        step("referee", "read_list", ["US"], {"list": "US"})
        step("referee", "read_list", ["UK"], {"list": "UK"})
        step("owner", "check", [n], {"result": "CLEAR", "state": "ACTIVE"})
        step("owner", "pay", [n, 1], {"result": "CLEAR", "stage_state": "PAID"})
        step("owner", "test_clock", [20 * 86400], {})
        step("referee", "close", [n], {"state": "CLOSED", "returned": str(3 * GEN)})
        step("charterer", "withdraw", [], {"amount": str(3 * GEN)})
        step("owner", "withdraw", [], {"amount": str(2 * GEN)})
        out["rehearsal_totals"] = studio.view(addr2, "totals", [])

    th = [threading.Thread(target=f) for f in (real, trial)]
    [t.start() for t in th]
    [t.join() for t in th]
    save()
    sent = [c for c in out["cases"] if not c["failed_outside"]]
    log(f"{len(out['cases']) - len(sent)} sends failed outside the contract. {sum(c['ok'] for c in sent)} of {len(sent)} steps as expected")


if __name__ == "__main__":
    main()
