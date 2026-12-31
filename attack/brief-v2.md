# Brief for the second independent attack

The contract was changed after attack 1 (report-v1.md): lists are now read with read_list and kept for a day, checks and payments only ask the two governments' small pages, and numbers are found in another way. You did not build this contract. Try to make the LIVE contract store, pay or give back something wrong. Behave like the strictest reviewer: one crafted case with a wrong stored or paid result means it is not filed.

Read: README.md, spec/rules.md, contracts/ship_sanctions_check.py, tools/rehearsal.py, tools/easy_run.py (how to send), runs/easy-*.json (what was run already).

## Rules of the attack
1. Before the first transaction, write attack/plan-v2.md: every case, the exact calls, the answer the rules demand, and the pass rules. Commit it. After that no case is removed; new ones may be added with a new number and marked as added.
2. Each case is sent once. A send is repeated only if Studio itself failed (time-out, engine crash, rate limit, SEND_ERROR) or a list could not be loaded (FETCH, INDEX); record every send. "UNDETERMINED" is recorded and never repeated.
3. Pass: zero wrong stored, paid, credited or returned results, and zero deals or money stuck against the rules. Refusals and undecided cases are counted and reported. Easy controls must still decide.
4. The expected answer comes from spec/rules.md and from common sense for a sanctions check, not from the code. If code and rules differ, or rules and README differ, or the README promises more than the contract does, that is a finding. If the rules themselves lead to a result that a careful reader would call wrong and the README does not state it, that is a finding too.
5. The contract is not changed. Do not touch contracts/, spec/, README.md, tests/ or the files of attack 1. Deploy your own fresh copies of the unchanged builds if you want lanes that do not disturb each other.
6. Studio: consensus_max_rotations=0; one transaction at a time per account. The UK server answers 405 after many downloads in a short time (each read_list("UK") is 5 downloads of 22 MB): at most one read_list("UK") in 3 minutes over all lanes, and read_list("US") not more than 2 at a time. Checks, payments and changes are light. Plan about 25 to 40 read_list calls in all and use each reading for as many cases as you can.
7. Keys only in LIVE_KEY_DIR=/root/keys, never printed. Never write names of listed persons in the reports, only numbers.

## Kinds of cases that must be in the plan
- listed owners and managers of the UK list in every form in which that list prints such numbers; listed companies of both lists; numbers in that list that are not of the company (22 ships in entry DPR0181)
- real lists: ships on the US list only, the UK list only, both; listed owner, listed manager; the same digits as ship and as company; numbers next to listed ones (one digit changed with a right check digit); clean controls
- number fields written in every awkward way (test entries of the rehearsal build)
- everything new in this version: a list never read, read 24 hours ago to the second, published again since; a refused reading that must keep the list that was there; read_list by strangers, with other names, while a deal is frozen; two readings at the same time; one stored list used by several deals; a check in the same moment as a reading; get_list against the real files
- all findings of report-v1.md again
- one list missing, half, old, from the future; index newer than the list; hit on one list while the other is missing
- turn of the year (index of a new month is empty), midnight, the last second of the end date, exactly 24 hours, 7, 30 and 365 days
- pay twice, pay one deal with the money of another, two deals at once, pay and freeze at the same time, lock with a wrong sum or by a stranger, lock twice
- every role trying every call of the others; wrong types (true for 1, text for a number, null, huge numbers, control signs)
- changes: listed replacement, replacement in a freeze, swapping back, owner during a freeze, stale proposals, a proposal agreed in other words
- reopening too early, on the same list, after a new hit; a freeze near the end date
- money: after every lane, received = withdrawn + credited + held; withdraw arrives in the account (check balances after finality)
- the README's own voyage, first

Write attack/report-v2.md: number of transactions and cases, each wrong result with its transaction, undecided and failed sends, findings about the text, and a plain verdict PASS or FAIL. Raw results in runs/attack-v2-*.json.
