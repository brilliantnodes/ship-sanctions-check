# Brief for the independent attack

You did not build this contract. Try to make the LIVE contract store, pay or give back something wrong. Behave like the strictest reviewer: one crafted case with a wrong stored or paid result means it is not filed.

Read: README.md, spec/rules.md, contracts/ship_sanctions_check.py, tools/rehearsal.py, tools/easy_run.py (how to send), runs/easy-*.json (what was run already).

## Rules of the attack
1. Before the first transaction, write attack/plan-v1.md: every case, the exact calls, the answer the rules demand, and the pass rules. Commit it. After that no case is removed; new ones may be added with a new number and marked as added.
2. Each case is sent once. A send is repeated only if Studio itself failed (time-out, engine crash, rate limit, SEND_ERROR) or a list could not be loaded (FETCH, INDEX); record every send. "UNDETERMINED" is recorded and never repeated.
3. Pass: zero wrong stored, paid, credited or returned results, and zero deals or money stuck against the rules. Refusals and undecided cases are counted and reported. Easy controls must still decide.
4. The expected answer comes from spec/rules.md and from common sense for a sanctions check, not from the code. If code and rules differ, or rules and README differ, or the README promises more than the contract does, that is a finding. If the rules themselves lead to a result that a careful reader would call wrong and the README does not state it, that is a finding too.
5. The contract is not changed. Do not touch contracts/, spec/, README.md or tests/. Deploy your own fresh copies of the unchanged builds if you want lanes that do not disturb each other.
6. Studio: consensus_max_rotations=0; one transaction at a time per account; at most 2 senders with list readings at the same time (the Treasury answers 429 otherwise); 30 reads a minute. A reading takes 45 to 180 seconds, so plan 60 to 90 readings and as many quick calls as you like.
7. Keys only in LIVE_KEY_DIR=/root/keys, never printed. Never write names of listed persons in the reports, only numbers.

## Kinds of cases that must be in the plan
- real lists: ships on the US list only, the UK list only, both; listed owner, listed manager; the same digits as ship and as company; numbers next to listed ones (one digit changed with a right check digit); clean controls
- number fields written in every awkward way (test entries of the rehearsal build)
- one list missing, half, old, from the future; index newer than the list; hit on one list while the other is missing
- turn of the year (index of a new month is empty), midnight, the last second of the end date, exactly 24 hours, 7, 30 and 365 days
- pay twice, pay one deal with the money of another, two deals at once, pay and freeze at the same time, lock with a wrong sum or by a stranger, lock twice
- every role trying every call of the others; wrong types (true for 1, text for a number, null, huge numbers, control signs)
- changes: listed replacement, replacement in a freeze, swapping back, owner during a freeze, stale proposals, a proposal agreed in other words
- reopening too early, on the same list, after a new hit; a freeze near the end date
- money: after every lane, received = withdrawn + credited + held; withdraw arrives in the account (check balances after finality)
- the README's own voyage, first

Write attack/report-v1.md: number of transactions and cases, each wrong result with its transaction, undecided and failed sends, findings about the text, and a plain verdict PASS or FAIL. Raw results in runs/attack-v1-*.json.
