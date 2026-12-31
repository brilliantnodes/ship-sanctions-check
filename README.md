# Ship Sanctions Check

**The problem.** A charterer hires a ship and pays in parts: at signing, at loading, at delivery. A ship that was clean at signing can be put on a sanctions list in the middle of the voyage. Ships change their names and flags, but their official number, the IMO number, stays the same for life. Somebody has to look it up again before every payment.

**The solution.** This GenLayer Intelligent Contract holds the money of the whole voyage. Before each payment, every validator loads two whole official sanctions lists for itself, the one of the US Treasury and the one of the United Kingdom, and code looks for three numbers: the ship, its owner and its manager. Checking and paying are one step. One number on one list freezes everything that is not paid yet.

No model is asked and no names are compared. The exact rules, enough to write the program again, are in [spec/rules.md](spec/rules.md).

> Research tool with test money. Not legal advice and not a full sanctions check.

## A voyage

1. **offer**: the charterer writes the deal: three numbers, 2 to 6 stages with amounts, an end date, the owner's account and a referee.
2. **accept**, **accept_referee**: the owner types the same three numbers again; the referee accepts.
3. **check**: anyone. A listed number ends the deal before any money moves.
4. **lock**: the charterer pays in exactly the total, at most 24 hours after a clear check.
5. **claim**, **answer**, **decide**: the owner says a stage is done and the charterer says yes or no. The referee decides if they disagree or if the charterer is silent for 7 days. The referee has no say about the lists.
6. **pay**: anyone. Both lists are read again in the same step:

| What the lists show | What happens |
|---|---|
| Both were read, none of the three numbers is there | The stage is paid |
| A number is on a list that was read | Nothing is paid and the deal is frozen |
| One list could not be read, no number on the other | Nothing is paid, nothing is stored. Ask again |

7. **A freeze** ends after two clear checks at least 24 hours apart, on newer lists than the ones that had the number. Both sides can agree on another ship or another manager (**propose**, **agree**), which must be clear on both lists. The owner's number can not be changed during a freeze.
8. **close**, **give_back**, **withdraw**: after the end date, stages that are not done go back to the charterer. A deal that is still frozen gives everything unpaid back, at the earliest 30 days after the freeze began. One year after the end date everything unpaid goes back, so no money is held for good.

## When does a list count?

Only if it is whole and current. Whole: the right first and last lines, the number of entries that the list itself gives, and a least count of entries and of numbers. Current: its date is not before the last publication in the government's own index, and not before a list that this contract has seen. The US list prints dates month first, the UK list day first; each has its own reader.

## What it does not do

- **Clear is a narrow word.** These three numbers are not on these two lists. It does not mean that the ship is allowed.
- Some ships are listed without a number (15 on the US list, 1 on the UK list in December 2026). They can not be found. Every stored check says how many there were.
- The UK list prints no company numbers. **Owner and manager are looked for on the US list only.**
- Companies that belong to a listed party without being listed, and other lists (European Union, United Nations), are not covered.
- It can not prove who really owns or manages the ship, or that a replacement ship is real. Both sides type the numbers and agree.
- Only the readings somebody asks for exist. A number that was listed and removed between two readings is not seen.
- Real law can demand that frozen money stays blocked and does not go back. Giving it back is a rule of this test contract.
- If a government changes its index or page without a new list file, the list counts as old and nothing is paid until the next publication.
- Dates are compared by day: two lists of the same day can not be told apart.

## Not the same as Cyber Sanctions Check

Our contract [Cyber Sanctions Check](https://github.com/brilliantnodes/cyber-sanctions-check) reads the same US file. It answers another question: an entry was removed, is the same party still listed under another number? It compares names and birth dates and leaves the payment to somebody else. This one compares exact official numbers in two lists, and holds and pays the money of a voyage itself.

## Tests

`python -m pytest -q tests` (genlayer-test 0.29.2, no network).

- `test_engine.py`, `test_contract.py`: the lists, the numbers, the dates, and every call of a deal.
- `test_earlier_faults.py`: the kinds of fault for which earlier contracts of ours were sent back.
- `test_second.py`: a second program, `second.py`, was first written from the rules alone by a helper that had not seen the contract. Random readings and random voyages must give the same answers, states and amounts in both.
- `test_rehearsal.py`: the rehearsal build.

**Rehearsal build.** Nobody can put a real ship on a sanctions list for a demonstration. `tools/rehearsal.py` makes a copy with two test switches: invented entries are added to the real lists after they were loaded, and the clock can be moved forward. All other rules stay the same.

LIVE_RUNS
