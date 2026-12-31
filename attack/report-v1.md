# Report of the independent attack, v1

## Verdict: FAIL

A manager whose IMO company number stands on the UK sanctions list was checked as CLEAR and the stage was paid, on the unchanged build with today's real lists. The contract does what `spec/rules.md` says; the rules and the README rest on a statement about the UK list that is not true.

Apart from that I found no stored, paid, credited or returned result that breaks `spec/rules.md`, no way to end a freeze early, and no money that was lost or stuck.

## Counts

- **668 transactions** in the records (22 of them deployments, one of those my probe), **157 different cases**. One more transaction of mine, `0xcbe3ac1ca61e9d667329a3aa7150b9415cc4e6ca789a30eac51fd6c03ccad108`, was sent while I restarted my runner; it is not in the record and its answer was right (HIT).
- 632 answers and stored states as the rules demand, 63 sends without a result (below), 9 undecided, 18 only recorded (no rule to compare with, or my own error, see "My own errors").
- 164 readings of the lists: 94 with the result that the rules demand, 59 refused because a list did not load, 9 undecided, 2 with a wrong setting of mine.
- **Against the rules: 0 wrong results. Against common sense: 3 with real entries (R20, R21, R22) and 4 with invented entries (F04 to F07).**

## Wrong results

### 1. A listed manager and a listed owner are clear, and the money is paid (R20, R21)

Real lists, unchanged build, contract `0xA48D95752de67729F046Bd1185723c86b127877d`. The UK list prints 0427410 as an IMO company number in entry RUS3703. It is not on the US list.

| Case | Call | Result | Transaction |
|---|---|---|---|
| R20 | check, MANAGER 0427410 | stored CLEAR | `0x4895268ab01f8268eb861e66db14c41441ca0c065787ab13497720fc47f3a9fb` |
| R20 | pay stage 1 | **PAID**, 1 GEN credited to the owner | `0x2ede9b27392f54ecf0fb3b7cecb0f5dba689f9c28a795ace0d073bb747960de5` |
| R21 | check, OWNER 0427410 | stored CLEAR | `0x2ff6e66f04b872eb50d1f031a8c4c578f1849c6b96800fac287851879742f329` |

My probe (`0x0c6c76b0c6db1d14784c40c654ebf8e81ebc85112045446354b8638971458018`, 5 of 5 validators agree) counted 16 IMO company numbers in the UK list: 15 in the field OtherInformation, one in BusinessRegistrationNumber.

### 2. A company number that nobody has is a hit (R22)

OWNER 0000001 gives HIT and the deal ends as REFUSED, because a web address in US entry 9339 has the letters IMO and a 1 in it: `0x8f18850b4258d35c1cea40b9eeffc949c2ad72853551b3c30cad62469c50a892`. It errs to the safe side and follows the rules ("letters IMO anywhere"). No real company is likely to have this number.

### 3. Numbers in other forms are not found (F04 to F07, invented entries)

Rehearsal build, contract `0x37AA2ea7878C8AaAED68cEC4639c53dbA1Eb21Af`. A person who reads the entry would say "listed"; the rules do not count the field, and the stage was paid. None of the ship forms (F04 to F06) stands in a ship's entry of today's lists, so no real ship is missed today. For the company form (F07) I did not check the real list.

| Case | Text on the list | Paid in |
|---|---|---|
| F04 | US ship, `IMO 907 4729 / 917 6187` | `0x058e6c0525b27bf1e408fcd0dcab86c137100de16877c3dc9e38be95ea254b87` |
| F05 | US ship, `9074729; 9176187` | `0xb9d5c6c6bcddee132c18948b023256f5c542ed69b2bf2efa8401b90aeebfb6d6` |
| F06 | UK ship, `907 4729 (2)` | `0x6e87a62f192d9dfc29022146ae6c07ece9b926a04ad8c7ae2ac690f3eda1aa5e` |
| F07 | US company, type "IMO Company Number", number `1234565` alone | `0xe99e24640d6cbd5788ded8cc67ef7ab02fb6bfa25730b62481aa681513b7c2b5` |

## Findings about the text

1. **"The UK list prints no company numbers"** (README, `spec/rules.md` section 2, `get_rules()`) is false, see R20. With it, "These three numbers are not on these two lists" is not true for such a CLEAR.
2. README: "15 on the US list" are ships without a number. The contract itself stores 13 with the list of 2026-12-18 (UK: 1, as written).
3. The README does not say which written forms are missed (F04 to F07).
4. When a change is agreed and the other list could not be read, the refusal names neither the list nor the reason. Section 4 of the rules says that a NOT_READ names the reasons. Example: `0x6aaba6fbf6f992973c27cff7ed38f3de316858aa423708236d1fae21152f35f7`.
5. README step 7 says that a freeze ends "on newer lists than the ones that had the number". After a replacement the same lists are enough: in lane *swap2* the deal was open again and paid while the old ship was still listed and the lists had the same dates (B21 to B23, payment `0x830bb38b95724708d4ebccb31a72c0b0a2234a4a5e0e590d07ef8a3f310d59cf`). The rules allow it, the README does not say it. It also does not say that two clear checks 24 hours apart are still needed then.
6. README step 8 leaves out that a claimed stage without a decision blocks **close** for up to 30 days after the end date (T09, T17, T18).
7. The README says the rehearsal build can add entries and move the clock. The switch can also set a list's date and publication day, and make a list missing or half.
8. `get_rules()` speaks only of number fields with the letters IMO. Bare numbers in a US registration field of a ship and every UK IMONumber field count too.
9. The README still has the placeholder `LIVE_RUNS`.
10. The README does not say how often a reading fails. Here 59 of 164 readings ended without a result because a list did not load. In 57 the message names the UK list; in two (finding 4) it names none.
11. From reading the code, not tried live: a first `<uid>` that is not made of digits is skipped, while the rules say the first uid must be digits.

## Undecided (9, none repeated)

Three validators disagreed with the leader each time, and nothing was stored. I did not find out why; in three of them the leader itself had no UK list.

| Case | Call | Leader's answer | Validators against | Transaction |
|---|---|---|---|---|
| forms F03+ | check | would have been CLEAR | 3 | `0x3b620d5fb0abb2f6785fa41fc2b5384dbb934fc7a3a713e2b4a51cb401fb0406` |
| lock L02 | check | would have been NOT_READ (UK list: FETCH) | 3 | `0xf2aa374685c79e2c7643de37df7e4ca8d49415809f286a2a06e5ea2cb5638fb0` |
| lock L02+ | check | would have been CLEAR | 3 | `0xec79d4e4cf3d6c097b9d609185e4e201f99d07a8b5e0697e5c8e4c90b51dd87d` |
| lock L02++ | check | would have been CLEAR | 3 | `0xa6b1b7dc34b96d2ec271057f1f2dab567e232220e29d7eead8b265f17a367756` |
| roles W07 | check | would have been CLEAR | 3 | `0x7d24d83f826ab0d062fa27b31541037e3464e8439235367b415f52e44725c649` |
| swap B07 | check | would have been HIT | 3 | `0x3d3dbbaef92a0c1c9d6375f275da993133a47473061def4595840f95bcbf0dec` |
| swap B08 | agree | would have been HIT | 3 | `0x53c88cf58c9930c9643944070789e13c774baa71dc4841384f1baa6979955b88` |
| time T01 | check | would have been NOT_READ (UK list: FETCH) | 3 | `0x2af1aa10ea0434edd58c85b6dda77a39542925ee4e9baaac6c4174d895e701c7` |
| time T01+ | check | would have been NOT_READ (UK list: FETCH) | 3 | `0xb164ff94c3bf25d6c4a4454a4abb4b4e2526809dc4051d063115ad8049445f4d` |

## Sends without a result (63)

- 57: "UK list: FETCH". 14 readings in a row failed between 15:31 and 15:40 UTC. After that I began readings at least 100 seconds apart and paused 4 minutes after each failure; 4 of the 46 readings after that failed this way. That fits a limit on the UK site, but I have not shown it.
- 2: `agree` with "the other list could not be read" (B06 above; B19 `0x5f56fa87eb85ee7454bafa1ee4f5dbae1ca26d24db98060efda1298a013f1127`).
- 3: Studio gave no result in 15 to 31 minutes: R06 `0xfd1d61b068b67303fe9ae72116fb8e1dcb1dabc0cc966e70183f62f8f5c5be86` (it became final later, with the right answer HIT), D12 `0x16ab09d6f602d18d7694ab4e7cf9829848c3b9860fe779132c37699eb5d6a3cb` and `0x434cb8a16eb397cce19bf9f072b2ab4d34b39b09f4f63375a4e93bb590b56cc3` (list switch, no reading).
- 1: Studio's gateway gave an error page; the call never arrived and was sent again (W08).

## Planned cases that got no live result

All lanes ran to their end except *lock* and *reala*, whose open cases were added again (L11 to L13, R26 to R28). These cases were sent but never got their reading:

- **F03** (all fields that the rules do not count, in one check). F04 to F07 cover four of the fields.
- **Z03, Z04** (clear checks on a list of the same date, also after 24 hours, do not end a freeze). Z15, B11 and B16 cover one such check; two of them 24 hours apart were tried only offline.
- **D07** (payment in the first seconds of 2027). D08 (two empty months) and D09 (February 2027, index not there yet) had a result.
- **B08** (a listed ship is agreed during a freeze and an earlier clear check must stay noted): undecided. In *swap* the earlier clear check was missing anyway, because B07 was undecided.
- Checks before a lock that got no reading or were undecided (L02, T01, R10, W07) were done again with a new deal, as planned.
- Z05, D02, B06, B07 and the cases of lanes *lock* and *reala* had no result at first, and have one under their new numbers (Z15, D22, B19, B21, L11 to L14, R26 to R28).
- **Z17** was meant to be a few seconds less than 24 hours, but the reading had to wait and came after 24 hours. The last seconds before were tried only offline.

## What held

- The README's voyage (R01) and all clean controls that got a reading. Listed ships on the US list, the UK list and both, a listed owner and a listed manager on the US list; the same digits as ship and as company; numbers one digit away.
- Freeze: not ended by an older or equal list, not by one clear check, not after a new hit in between (Z15 to Z21). Replacement by a listed ship refused, owner not replaceable, stale and differently worded proposals refused.
- Lists missing, half, old or from the future: refused with the right reason. A hit on one list counts while the other is missing.
- Money: pay twice, pay with the other deal's stage, wrong sums, strangers, two calls at once, money sent along with calls that fail. Contract balances after the last withdrawal were what the contract owes in all lanes where I looked (*voyage*, *money*, *realb*, *stray*, *time*).
- Exactly 24 hours after the check the lock is allowed (L11: 86,400 seconds by the contract's own clock), 40 seconds later it is refused (L14).
- Offline: the contract and `second.py` gave the same answers in two random runs (12,013 and 26,918 calls), and in all my lanes but *stray*, which can not run offline, the contract did what my own model of the rules says, except R22, where the invented list lacks the real web address.

## My own errors, corrected in the records

- *freeze* Z06, Z07: after a restart my runner sent them against the list of Z08 and took one transaction for another call. It reported three wrong results. With the list that was really set, HIT and FROZEN are right. The cases ran again as Z15 to Z21. After this I compared every record with Studio (`attack/audit.py`, `runs/attack-v1-audit.json`): call and arguments are the same in all of them.
- *lock2* L11, L12: reported as wrong because my runner guessed the time 5 seconds too late. The contract's stored times show that it was right.
- *swap* B06: first reported as wrong, because my runner did not know the wording of finding 4.
- *stray*: a restart emptied the record. I rebuilt it from the log and from Studio; its balances are the rounded ones that were printed.
- From 15:46 UTC a reading whose list did not load was sent up to 6 times instead of 3, and I kept to the pace above. The work took a little over 5 hours instead of 4.

## Lanes

| Lane | Build | Contract | Transactions | Cases | OK | Refused by a list that did not load, or Studio failed | Undecided | Recorded only |
|---|---|---|---|---|---|---|---|---|
| change | rehearsal | `0x29F859044fdc391cDc433036ff56AC651E09e705` | 28 | 6 | 29 | 2 | 0 | 0 |
| dates | rehearsal | `0x55Aa073407462681D2Ba46Bac85B4B249EdF79b5` | 50 | 12 | 41 | 10 | 0 | 0 |
| forms | rehearsal | `0x37AA2ea7878C8AaAED68cEC4639c53dbA1Eb21Af` | 46 | 6 | 38 | 8 | 1 | 5 |
| freeze | rehearsal | `0x01793ecdBC74CE88F3aea633a3F68A4eE1be8700` | 32 | 8 | 19 | 12 | 0 | 3 |
| freeze2 | rehearsal | `0x6980bE27Ba1F71D4caF0aA92c4177d450FA7C59D` | 26 | 7 | 26 | 3 | 0 | 0 |
| lock | rehearsal | `0x425330d821081371B5C2303B8b85188cF7E56B77` | 18 | 2 | 13 | 1 | 3 | 0 |
| lock2 | rehearsal | `0x6B6DCCBC05d20Ff6c8Db5202585161543e031cA7` | 27 | 3 | 23 | 5 | 0 | 0 |
| lock3 | rehearsal | `0xE7d299e56b12a98F7037f32466653FCC91E996e5` | 7 | 1 | 7 | 0 | 0 | 0 |
| money | unchanged | `0x7133b5328c23AEEdde2D14dF0312bC69ed7f17Ca` | 39 | 12 | 42 | 1 | 0 | 0 |
| offers | unchanged | `0x10e76bE9d6be55543a52C96bbAafAD52931CbFD7` | 47 | 7 | 47 | 0 | 0 | 0 |
| probe | probe | `0xe27999269A89a529d6861B9d73170aD2D0E7941D` | 2 | 1 | 0 | 0 | 0 | 1 |
| race | rehearsal | `0xF281C24823b51cda90470DA7b07b34D0C0F4065f` | 17 | 3 | 17 | 2 | 0 | 0 |
| reala | unchanged | `0xFbE8c4bc2c831f2589259cE560B57FD771033cBe` | 23 | 5 | 25 | 1 | 0 | 0 |
| reala2 | unchanged | `0xD4C258DE3B46AFef51966b29101b1595ecf6E11D` | 13 | 3 | 15 | 0 | 0 | 0 |
| realb | unchanged | `0xFF1F7AbB29Cd480B5B11B0Ac8500fdFFBb4562D0` | 33 | 8 | 33 | 6 | 0 | 0 |
| roles | unchanged | `0xb724f0a551a0a3E7423bc1Ae9a65de7b13A2506F` | 89 | 15 | 87 | 2 | 1 | 0 |
| stray | unchanged | `0x5Cf73E27AD8d8ED5d4b103A987C73bb86E1c654d` | 8 | 7 | 8 | 0 | 0 | 6 |
| swap | rehearsal | `0xc48F0aC5503b699B8CA829Fb93eb67411B954787` | 46 | 16 | 47 | 2 | 2 | 0 |
| swap2 | rehearsal | `0x6371e97a503E443fc36E5B143D37A23d13020281` | 23 | 8 | 22 | 4 | 0 | 0 |
| time | rehearsal | `0xf8B8468a0E4f8AA309D23B4868E5EBc1544FBBc5` | 59 | 23 | 58 | 3 | 2 | 0 |
| ukfirm | unchanged | `0xA48D95752de67729F046Bd1185723c86b127877d` | 18 | 3 | 17 | 1 | 0 | 3 |
| voyage | unchanged | `0x1f97D9523EFB70CE1773910b591fD2fb77Fc075b` | 17 | 1 | 18 | 0 | 0 | 0 |

"OK" also counts looks at the stored state. Plan: `attack/plan-v1.md`. Raw results: `runs/attack-v1-*.json`. In the records the marks `+` and `++` are the same case with a new deal.
