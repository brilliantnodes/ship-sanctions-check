# Report of the second independent attack, v2

## Verdict: FAIL, on a narrow point

- **No answer broke `spec/rules.md`**, and no number that really stands on one of the two lists was cleared or paid. The fault of version 1 is closed.
- **Four payments with invented list entries went through although a person who reads the entries would say "listed"** (F04, F05, F08, E04). The rules allow each of them. The README does not state them as limits, and for one of them (F04, the manager) it says the opposite. The brief asks for zero wrong payments, by the rules and by common sense, so I can not call it a pass.
- None of these four can happen with the lists of today. What is needed is true sentences in the README, or small changes in the code (see "What would close this").

## Counts

- **534 transactions**: 520 calls in 9 lanes and their 9 deployments, 3 calls in lane *time2*, and 2 for my probe of the real lists.
- **126 different cases** (125 in lanes, and the probe P1), all sent once. Against the rules: **0 wrong**. Against common sense: **4 payments, invented entries only**.
- 0 undecided, 0 repeated, 0 failed sends. 3 calls are only recorded (M15 to M17: money sent along with calls that fail; it stayed with the sender).
- 52 readings of the lists: 42 stored, 10 refused, all 10 on purpose. 14 readings of the UK list at least 185 seconds apart, none failed for the limit of the UK server. The probe is not counted here.
- Every call had at least 3 votes "agree" and none "disagree". In 388 of the 520 lane calls two of the five validators stayed idle, in 112 one.
- Studio was slow: 30 seconds for the middle call, 323 seconds for the slowest.
- Offline: 1,200 random voyages (about 260 steps each) against my own model of the rules, 0 differences in the final run; 400,000 random texts against my own reading of "the numbers of a text", 0 differences; the contract's own 74 tests pass.

## Payments against common sense (invented entries, rehearsal build)

| Case | What the list says | Payment | Does the README state it? |
|---|---|---|---|
| F04 | SHIP: US ship with `VesselIMO: 2001254` (a letter directly before IMO, not in the registration field) | `0x727287dd5a1953069ce39a0da61bf4f6f0f4ea26d59a564fd6f9101fa99f4471` | No, only the rules |
| F04 | OWNER: UK company, "IMO number ..." in its own `UKStatementofReasons` | same payment | No, only the rules |
| F04 | MANAGER: UK company, number in a field named `CompanyIMONumber` | same payment | **No, it says the opposite** (finding 1) |
| F05 | SHIP: bare number in a US type `Vessel registration identification` (other capitals). OWNER: `CompanyIMO ...`. MANAGER: `Company IMO<br/>...` | `0x98ce10552b895dc497cc2e80a8ba2860c806c3da82b5acf195a6058c87d54d36` | No, only the rules |
| F08 | SHIP: a ship that the entry of a listed UK company names after the letters IMO as its own | `0x0552296fc2513a01e392983ac4bcc00eafe7b4f041f4ff0f4d0229c24e91f57c` | Not clearly. It names such ships only as a cause of false hits |
| E04 | Second publication on one day: the page shows it, the server still gives the first file of that day. The older file counts as the latest for up to 24 hours | `0xfc48a6fcd853595dd34998bc9ce37f7b7fda7f0427f8bcf5cf4f614501de3424` | No, only section 10 of the rules |

In E04 the second file is only supposed; the contract can not see it. It makes this easier than it must be: it loads the file first and the page after it. In the other order a publication between the two loads would be noticed at the next check.

The entries of F04, F05 and F08 were put in with the rehearsal switch, partly by writing extra fields into the text of the number.

## The real lists (P1, `0x7d24d41712fc1d8d782e2456b33f227806a0908f68bfe9361cb715e2326c6396`, 3 votes, all agree)

The probe searched the whole text of all 19,635 US and 6,478 UK entries. Every number next to the letters IMO is found by the contract in its entry, except one: ship 9333591 in the story of UK entry RUS3703, and that ship is found through its own UK entry. All 22 ships that entry DPR0181 names are listed themselves on the US list. So F08 has no real example today, and the planned cases N10, N11 and N20 to N22 had no number to try. The numbers in `get_list` of the live contract are the same as in the probe (V04).

## Sentences that are not true, or that are missing

1. **README: "If a government ... changes the form of the file, the contract does not take the list."** Only some changes are noticed. In F04 the list was taken and the listed manager was paid. Section 10 of the rules says the same thing. The least count of 5 UK company numbers does not help: the one entry DPR0181 gives 23 of the 38 numbers, so all other 15 companies could lose theirs unnoticed (offline).
2. **README, "Whole": "the right first and last lines, the number of entries that the list itself gives".** The UK file gives no number of entries, and the first lines are not looked at, only the date. Offline a UK file with 340 entries missing, the listed ship among them, was taken as whole and gave CLEAR; so was one with 3,038 of 6,478 entries.
3. **README: an owner's or manager's number that has the digits of one of the 22 ships is answered with "listed".** That can not happen: none of the 22 is a right company number, so the offer is refused (E06, `0x182ed4ad07432386bda6b504cc477c65c7a91ac13a460583f1b191b5d6ac51e9`).
4. **README: 11 US ships are listed without a number and can not be found.** It is 13. Entries 37479 and 37482 have a 6-digit registration number of another kind, which the contract counts as a number. The stored `ships_without_number` has the same fault.
5. **Missing in the README:** a number in `UKStatementofReasons` is not read, and neither is one whose letters IMO have a letter directly before them. "A number that the list prints without the letters IMO is not found" lets the reader think that all others are.
6. **Missing in the README:** a ship that stands only in the entry of a listed company is CLEAR (F08). "These three numbers are not on these two lists" would then be false.
7. **Missing in the README:** two publications on one day (E04).
8. **README step 4: "A listed number ends the deal before any money moves."** Not if it is listed after the clear check. In E02 the contract already had the list with the ship and still took the money (`0x0a0b833ce0d03be0d90023fbdce013803fd0bd6766949aab2086fe472bb54ca5`); the next payment froze it. The rules allow it.
9. **Missing in the README:** six US company entries print an IMO number with a wrong check digit (23513, 51029, 51079, 52169, 52330, 55219). They can not be typed as printed (E06, second offer, `0x2a7678067f6d9def9e589138619cc6c1ac00c47cd7bed9e0eb7ea1a0f327916f`).
10. Rules, section 2: `UKStatementofReasons` is "a story, often with the numbers of other ships". In the whole list I found one such number (RUS3703).
11. `get_rules()` says that ship numbers are looked for "in the number fields of the listed ships". Remarks and other marked fields count too.
12. "Every validator loads the whole file" (README step 3): on Studio two of the five are often idle. "A majority must get the same" (rules) is right.
13. From reading the code, not tried: anybody can ask for `read_list` again and again, also while the stored list still counts. That can use up the limit of the UK server so that nobody can check. In a freeze this helps the charterer, who gets everything back after the end date and 30 days. The README names the limit, not that a party can cause it.
14. Harmless: an open proposal stays in the record of a deal that is closed by its last payment, but not of one that is closed in another way. The rules do not say.

## What held

- **Findings of attack 1:** manager and owner 0427410 are hits (N02, N03, N15); 0000001 is clear (E05); the forms of F04 to F07 of attack 1 are found (F01, F02); the refusal of a change names the list and the reason (Z19).
- **Lists:** 62 ways of writing a number in two readings, all in the books where the rules put them. Never read, page changed, page unreadable, half, old, future, not loaded, one entry too many, unknown kind: each refused with the right reason, and the list that was there stayed and still counted (D08). A hit counts while the other list is missing, changed or too old (E01, D13, D17). A stored list decided nothing any more after 24 hours or a change of the page.
- **Freeze:** not ended by a list of the same date, by one clear check, 27 seconds too early, by swapping the ship back, or with a new hit in between. A listed replacement was refused and the noted clear check stayed. A change could not hide a present listed number (Z08, Z20, E03).
- **Limits of time**, on both sides: 24 hours of a list and between two clear checks, 24 hours before the lock, the end date (L03, L05), 7, 30 and 365 days, the empty index of January 2027, three empty months (D20, D25).
- **Money:** paid once when two payments came together, wrong sums and strangers credited back, all roles kept apart. In all 9 contracts the balance is what the contract owes (`runs/attack-v2-balances.json`, before T25 to T27); after T27 lane *time* holds 0 and the money arrived in the account.

## What would close this

- Text only: correct findings 1 to 4 and 8, and state 5, 6, 7 and 9 as limits.
- In the code, if there is a round left: count a field whose name has the letters IMO; read `UKStatementofReasons` in entries of companies; load the page before the file.

## Not done, and my own errors

- N10, N11 and N20 to N22: no real number fits (see above).
- Three calls came to Studio one second before the limit instead of after it (L03, D20, T23). The answers were right for that second. The other side was tried again as L05, D25 and T25.
- The voyage lane was the first to start, but it stood still for about 40 minutes because my runner asked again and again for a list that was not there yet. The other lanes overtook it.
- In 24 hours "to the second" the live calls came some seconds before and after; the exact second was tried only offline (86,399 counts, 86,400 does not).
- Lanes *forms* and *extra* ended without a withdrawal; their balances were compared afterwards.
- `attack/audit_v2.py` compared all 520 lane calls with Studio: call and arguments are the same in all of them.

## Lanes

| Lane | Build | Contract | Transactions | Cases |
|---|---|---|---|---|
| voyage | unchanged | `0x0Cb8145b85599f3135BDE406b5cA888644D14d8e` | 24 | 4 |
| real | unchanged | `0x1c31C1f09608De992eA29848Cc1C3443680753e0` | 49 | 15 |
| money | unchanged | `0x2b1Cd7502BC05c4450501dda8F69Ff2Eb7f4350b` | 95 | 17 |
| forms | rehearsal | `0x138f21548598305CaF33a4F287FD2ddb64fC6315` | 40 | 8 |
| dates | rehearsal | `0x0de7a92037D3eAE43AD83F86ceD2E58Ac71aeB38` | 73 | 22 |
| freeze | rehearsal | `0x03C7cE9807b016fd0A659c9bE3D2e4816cBEd216` | 108 | 23 |
| time, time2 | rehearsal | `0x28592f79F53c377f1c83505baC547634eD37d0b4` | 78 + 3 | 25 + 3 |
| extra | rehearsal | `0x21bA527bF3a9AD5b58c98c361abBfac702ad137f` | 43 | 6 |
| extra2 | rehearsal | `0xa3a6C799b977bdAecE6F1a74B470bC2898B23dfa` | 19 | 2 |
| probe | probe | `0x5E19f3886b8D6EF2ccFe7374e647D88Dcc115E64` | 2 | 1 |

Plan with all added cases: `attack/plan-v2.md`. Raw results: `runs/attack-v2-*.json`.
