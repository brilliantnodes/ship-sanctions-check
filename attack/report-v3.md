# Report of the third independent attack, v3

Contract under test: `contracts/ship_sanctions_check.py` at commit 20f9df6, unchanged, on GenLayer Studio with test money, 31 December 2026 and 1 January 2027 (UTC). Plan: `attack/plan-v3.md` (committed in 220646b before the first transaction; added cases marked as added, 0922ab4 and 484be70). Raw results: `runs/attack-v3-*.json`.

## Verdict: PASS

(a) **Wrong results: none.** No wrong stored, paid, credited or returned result, and no deal or money stuck.
(b) **Text that is not exact: 9 places** (below). None of them is about a wrong payment. Two should be corrected before filing (T1 and T2), the others are small.

## Numbers

- **735 transactions**: 712 calls in 11 lanes and their 11 deployments, 10 calls of my two probe contracts and their 2 deployments. One more send never became a transaction (below).
- **168 different cases** in the lanes, and the probes P1 to P9. Every case was sent once; 3 calls were sent a second time because the first send failed.
- **0 wrong, 0 undecided, 3 failed sends.** All 735 transactions were accepted (7 were already final when I read them), no validator voted "disagree". 131 of the 712 calls were refused by the contract or by its argument check; but for the 2 failed readings the plan demanded each refusal or only recorded it (M17 to M19).
- 63 readings of the lists: 30 US and 21 UK stored, 12 refused (2 of them by the UK server, the others on purpose). The probes loaded each file a few times more.
- The middle call took 15 seconds, the slowest 93.

- The answers that were demanded came from my own program for the rules (`attack/model_v3.py`) and my own reader of the lists (`attack/rules_v3.py`), both written from `spec/rules.md`. Every answer of every call was compared; after most cases also the whole stored deal, the sums and the stored lists.
- `attack/audit_v3.py` asked Studio for all transactions of my accounts: every record holds the call, the arguments and the account that Studio has, and no transaction is missing from the records.
- `attack/balances_v3.py`: in every lane each account has 300 GEN less what it paid in plus what it withdrew, but for less than 0.005 GEN of fees. Each contract holds exactly what it still owes to open deals.

| Lane | Build | Contract | Transactions | What was tried |
|---|---|---|---|---|
| voyage | unchanged | 0x4f042717Ab5d7caE0C653A9199DBc814bF5F8EFb | 24 | the README's own voyage, an open proposal at the last payment, the stored lists against my reading |
| real | unchanged | 0x1f350A918BE77416def87C608227ec88D2Be50Aa | 80 | all 16 UK companies, 8 ships of DPR0181, other listed numbers, numbers next to them, stated limits |
| year | unchanged | 0xF0467dcF18336d9AfEFe0b2B0470895F79D2aBA1 | 41 | the real turn of the year |
| money | unchanged | 0xd616d6a74fa6a7a5307cAaED13469A47a74BD023 | 113 | wrong sums, strangers, two calls at once, every role, wrong types, stray money |
| forms | rehearsal | 0x2597BEB626D4505Bf60Ce52D076C93985fBB0cd8 | 59 | every form of section 2 and its neighbours, broken lists |
| dates | rehearsal | 0x4C335b62F35A959F888128061eBc6898dfFA49A3 | 79 | when a stored list counts, refused readings, 24 hours to the second |
| lock | rehearsal | 0x88c0a4E3C8693142F2271EFaFD2fE9D18fdC16fc | 65 | lock after new readings, with lists that no longer count |
| freeze | rehearsal | 0x6363EF0058238bC5A46176d5b6e2aC40570DF218 | 119 | freeze, reopening, changes, swapping back |
| time | rehearsal | 0x9a662F840a97566c96F2b4de78dd41dEcfBEf1F8 | 57 | end date, 7, 30 and 365 days |
| extra | rehearsal | 0x6719D0d4e15F95f068a288f5Dcfd2a317AAc970C | 61 | added: hit while a list was never read, section 6 in a freeze, payment and change together |
| twice | rehearsal | 0xC2Fd4fE1C509aF0Dc1df2C64f1c5f434CD312b7A | 25 | added: two publications on one day (attack 2's E04) |

### Failed sends

Two UK readings that Studio's validators could not load (`FETCH`, nothing stored), and one call that Studio answered with a web page instead of taking it. Each was sent once more, as the brief allows, and was then decided.

- D01: 0xfb2c4dadf2a396997b5d8f365e907935e6bb9ad4f2cb02aaa107c1bef57c0891
- F15: 0x9e721b20ede4256e0afa08fa94173619d605584b14921d7cc491e5a7dc8324b8
- Y10, `claim` by the owner at 00:03:08 UTC: no transaction came of it (the audit finds none on Studio); sent again as 0x01a58bd6afef642185d47432c70e165566c073d9190562a496218ac3875e5e19

### One line marked WRONG in the raw results is my own error

D08 in `runs/attack-v3-dates.json` is a view of the stored US list after two readings at the same time (D01). My runner took the wrong one of the two for the later. Studio made F's reading at 21:42:44 (0x98aa1018b0a6d768c175dc3f16f7a680dd8458ed74540964a060004f25e3fa42) and S's at 21:42:46 (0xb96e17a2d66d1364ab98ee750fc3b24dbfa5247132505e211f9e7ef4bcdbd246); the contract keeps the time of the later one, 21:42:46. That is what the rules demand. I left the line as it was recorded.

## The turn of the year

Studio's validators read the Treasury's index of 2027/01 as an empty list `[]` with status 200: before midnight (21:35 UTC), at 00:00:08 and at 00:12:06 UTC. It was never missing and never answered anything else in this time. 2027/02 answers the same. The contract then uses 2026/12, as the rules say. Probes: 0xbe42d198e119871fe32424ca14b9564d75fb468b00b04af4611aa430587b175d, 0x53fdb5a5c46835d1c038cb40437c8fa13ffd15c309808a6a69e5d06f06bf33fc, 0xad21a44f929c99d7f718118ef30c854131df68ccf9b4a8db37f5113e9516b1ff. I looked until 00:12 UTC; what the index answers when January gets its first record is not known from this run.

On the unchanged contract (lane *year*, real clock):

- paid in the last seconds of 2026 (23:59:54): 0x21deb5fd99005495aeb5819faf0a24cb3b1151d13b1c00c6b9aab7ad98b34c2e, and in the first second of 2027 (00:00:01), on the lists read the evening before: 0xba7eccc420084d298c559b46f1c5d18a4a527b1e402f8783477331ca29d0f9e2
- an offer with the end date 2027-01-01 was taken at 23:59:54 and refused at 00:00:15, as it must be: 0xc6c23537402b4acc29f850cbf064e9a370c045a765a46dcc503161c694f9e07f, 0x3218175ef08abc21a4d0196c0bbaf627a16abc961fb73440c03f60daf57389a9. Two offers with the end date 2028-12-31 were taken at 00:00:01 and 00:00:18. I had aimed the first of them at 23:59:55, where it would have been one day too far away; Studio made it after midnight, so that refusal was not seen.
- first US reading of 2027 at 00:00:45: 0x425835d212fdd94a77a0aaa39af9232e36519f4e69bde791b4da5abd44f5aaca; first UK reading at 00:02:26: 0x6f6ae40653d47aaf6fd9a62433ea6c2b66e979ed88b92c516ab52ef4efccfb4a
- a listed ship was refused (0xef92edaaa4c606b79a72a23bba2c68700b70761b336eac0191727d871196bb21), a clear check of 2026 was enough to lock, and three more stages were paid.

## The real files

- My reader and the contract's reader ran over the same two real files on Studio and gave the same books, number by number and entry by entry: US 19,635 entries, 1,543 ship numbers, 591 company numbers, 13 ships without a number; UK 6,478 entries (694 ships), 715 ship numbers, 16 company numbers, 1 ship without a number. The lists that the unchanged contract stored are the same.
- A loose search through the whole text of every entry (other alphabets, 1M0, blanks between the letters, "Lloyd", words like ship or vessel near seven digits) found no number of a listed ship or company that is written near something like IMO and missed.
- All 16 companies of the UK list were stopped as owner or manager, and the 8 ships of entry DPR0181 that were tried. All 22 ships of that entry are also listed by themselves.
- One company number is printed without the letters IMO: UK entry RUS2091 has 5344160 as a business registration number. US entry 46768 prints the same number with the letters, so the contract stops it today. If the US entry went away, this UK company would be CLEAR. The README states this limit ("a number without the letters IMO"), so it is not a wrong result, and with one entry it is not too large. Eight other unmarked numbers in entries of UK companies and persons are right by their check digit; they are passports, company registers and part of a web address (0xa6d0b13ce759035a11f6aa967e92de7f3609bfb2ad9c438f0b84111f9a984423).

## Stated limits that let a payment through

These are not wrong results, because the README or section 10 names them. The payments are:

- N15, real lists: owner 6348960 (US entry 52330 prints this company's number with eight digits), manager 4218020 (a register number in a UK entry, not an IMO number), paid: 0xe347c6c55f26b01bc21deb1229dfa834cbc9b67533f8cd687823eb6e11291de4
- F08, invented entries: four signs between digits, `OperatorsIMO`, IMO in Cyrillic letters, paid: 0xf61bdc7d2a10626ec6ef60fdf0d1b05c5299c20e58860332eccec2ac35825e31
- F09, invented entries: a ship in a US company's entry whose number is also a right company number, five digits in a row, number and letters in two fields, paid: 0x67636e5e138dd980fa79364ced6ab6f0fe1a7b4e0186c680909091249490650d

- E03 and E04 (lane *twice*, attack 2's fourth payment again): the US page shows a second publication of the same day and the server still gives the first file. The first payment is refused (CHANGED), but after a new reading of the first file two stages are paid: 0x1a8fd601ffea1abb277f1fd49f3969365c93e5bae9645865ad7593169f7358dd and 0xb63fec0e58544a5a4effb6a57ec8472d39327a1c1f749d3ea5e45789d63b7b62. As soon as somebody asks for the second file the next payment freezes the deal: 0x67d264c5d0aa8881ad191cb27b43fe42063324389a900af24d57c98f0950c12c. The README and section 10 state this now.

I think that none of them is too large to be a limit.

## Text that is not exact

**T1. README line 44 and rules section 10: "7 US entries print a company number that can not be right (6 wrong check digits, one with 8 digits)."** I find 6, not 7. Five have a wrong check digit: 23513 (543400), 51029 (9207391), 51079 (642068), 52169 (6498685), 55219 (6245207). One has eight digits: 52330 (26348960). The seventh in the list of attack 2, 681106, stands in entry 9339. That is a person, and the row is part of a personal tax or population code in which the letters IMO happen to stand; it is no company number (look-up: 0x055b59599733f0a026c9ddc2110e33553571a597a1ad13bcd20236ce67739a95).
Proposed: "6 US entries print a company number that can not be right (5 wrong check digits, one with 8 digits)." In section 10: "(6 US entries in December 2026: 5 wrong check digits, one with 8 digits)".

**T2. README line 50: "... the contract does not take the list. Nothing is paid then until a list can be read again."** This promises more than the contract does. After a refused reading the list that is stored still counts for the rest of its 24 hours if the government's page is unchanged, and a stage can be paid on it. Section 10 of the rules says it right. Seen in D10: reading refused with LAYOUT (0x973e77d9426b4318522f341152c53f5ce5126d640d93a9ea523a512eaa8e5184), then paid (0xb5ca8b1b78220b88899cf5730682d7d5f9b6df9a00b66a20be0dddcc3860476a), as the rules demand.
Proposed: "... the contract does not take the list. The list that it has still counts until 24 hours after its reading, if the page still gives the same time; after that, or at once if the page has changed, nothing is paid until a list can be read again."

**T3. README line 41: "16 listed companies have theirs in other texts."** RUS2091 is a 17th, without the letters IMO (above).
Proposed: "16 listed companies have theirs in other texts, with the letters IMO. A number without these letters (in December 2026 we know of one, in UK entry RUS2091; the US list prints it too), or written in a way that the rules do not name, is not found."

**T4. README, "The solution": "the contract keeps every ship and company number on them for one day".** Not every number: see README's own limits. And less than one day if the government publishes.
Proposed: "the contract keeps the ship and company numbers that it finds on them for less than 24 hours".

**T5. README step 5 "The money is sent back", and "goes back to the charterer" in step 9 and in the limits.** It is credited, and the account has to fetch it with `withdraw`. Section 5 of the rules says "credited back".
Proposed for step 5: "The money is credited back, to be fetched with **withdraw**, if ...". For step 9: "Whatever is paid or goes back is a credit; each account fetches its own with **withdraw**."

**T6. README step 5: "If it has not read the new list yet, the next payment finds it."** Not at once: once the government's page has changed, the payment is refused (CHANGED) until somebody asks for the new list.
Proposed: "If it has not read the new list yet, the next payment after the new reading finds it; until then nothing is paid."

**T7. README, "The solution": "two whole official sanctions lists, the one of the US Treasury and ...".** The Treasury has two list files. The contract reads the SDN list. The other one (CONSOLIDATED.XML, sanctions other than SDN: 486 entries, dated 4 November 2026) has no IMO number today, so nothing is missed (0x12d886db46b29b252467eef26e9b8839e3aa6347ee0669d8eff4d23d51f4d7a5).
Proposed: "the SDN list of the US Treasury", and under the limits: "The Treasury's smaller list of other sanctions is not read; in December 2026 it has no IMO numbers."

**T8. README line 49 and rules section 10: "about two minutes for the UK file of 30 December 2026".** By the server's own times the file is of 10:27:41 and the page of 10:29:03, that is 82 seconds (0x1a69df011e727ebf3083d1fbd55e7503a4b9e59383e650a6c589f1e39c54dd31).
Proposed: "about one and a half minutes". In the same line: publishing twice on one day is not rare on GOV.UK. Its page shows more than one publication on 7 of 32 publication days in October to December 2026. The US index shows none in these months. Proposed addition: "(this happened on 7 days between October and December 2026 for the UK list)".

**T9. README, "Attack 2": "because an older file of the same day was still on the server".** That was a state made with the switches of the rehearsal build, not something that the real server did.
Proposed: "because the test showed an older file of the same day behind a page that was already newer".

## What held

- **Forms of numbers:** every form of section 2, each with its own number in invented entries of both lists, was in the stored books, and the neighbours just outside were not. The entries that attack 2 got paid (its F04, F05 and F08) are now stopped (F02, F03 and F05).
- **Lists in time:** a list never read; a hit on one list while the other was never read; 86,395 to 86,398 seconds counted and 86,418 seconds did not; pages changed; refused readings for OLD, FUTURE, FETCH, INDEX and LAYOUT all kept the list that was there; strangers' readings during a freeze.
- **lock:** refused, with the money credited, when a number was on a stored list, also on one that no longer counted; accepted after readings that list nothing.
- **Freeze:** no reopening too early, on the same list or after a new hit; replaced, swapped back and stale proposals; owner not changeable.
- **Ends:** the last second of the end date, 7, 30 and 365 days, the end date moved in its last seconds.
- **Money:** wrong sums, strangers, two calls at once, paid twice, locked twice, every role trying the others' calls, wrong types. Money that was sent along with a call that fails stayed with the sender (M17 to M19).
- **Offline**, unchanged code: 363,000 random lists read by both readers, 40 random voyages, all lanes before they were sent: no difference. The contract's own tests: 88 passed.

## Not done, and my own errors

- `tools/easy_run.py v3` was no longer running when I looked at 21:25 UTC. The last line of its log is of 21:19:17 ("real withdraw"); the line "N of N steps as expected" is missing. I did not start or stop it. I started to send at 21:34. The easy run should be repeated or looked at before filing.
- **I broke the limit on UK readings once.** I ran the lane "extra" in a second process, and the two processes did not see each other's readings: 22:59:56, 23:02:45 and 23:03:02 UTC, so 169 and 17 seconds apart instead of 180. All three were answered. All other UK readings were at least 185 seconds apart.
- My runner stood still for about 43 minutes in the lane "voyage" (21:42 to 22:25), because it repeated a view of lists that had never been read. No call was lost.
- `BARE_FIRM` was changed from 5344160 to 4218020 before it was sent, because the first one is on the US list. It is noted in the plan. Lane *twice* was added at 23:20 UTC, because my plan had left out the fourth payment of attack 2.
- All voting validators agreed in every transaction; the others were idle because Studio stops them after the quorum. So a case in which validators really disagree was not seen live.
- A real new publication did not come during the run. CHANGED was tried live only with the switches of the rehearsal build. A clock moved forward is a switch of the rehearsal build too; only the turn of the year was real.
