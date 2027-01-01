# Ship Sanctions Check

**The problem.** A charterer hires a ship and pays in parts: at signing, at loading, at delivery. A ship that was clean at signing can be put on a sanctions list in the middle of the voyage. Ships change their names and flags, but their official number, the IMO number, stays the same for life. Somebody has to look it up again before every payment.

**The solution.** This GenLayer Intelligent Contract holds the money of the whole voyage. Validators load two whole official sanctions lists, the SDN list of the US Treasury and the one of the United Kingdom, and the contract keeps the ship and company numbers that it finds on them for less than 24 hours. Before each payment every validator that votes asks both governments if these are still their latest lists, and code looks for three numbers: the ship, its owner and its manager. Checking and paying are one step. One number on one list freezes everything that is not paid yet.

No model is asked and no names are compared. The exact rules, enough to write the program again, are in [spec/rules.md](spec/rules.md).

> Research tool with test money. Not legal advice and not a full sanctions check.

## A voyage

1. **offer**: the charterer writes the deal: three numbers, 2 to 6 stages with amounts, an end date, the owner's account and a referee.
2. **accept**, **accept_referee**: the owner types the same three numbers again; the referee accepts.
3. **read_list**: anyone, once for "US" and once for "UK". Every validator that votes loads the whole file. One reading serves all deals for less than 24 hours, and only until the government publishes again.
4. **check**: anyone. A listed number ends the deal here, before money is locked.
5. **lock**: the charterer pays in exactly the total, at most 24 hours after a clear check. The money is credited back if the contract has read in the meantime that a number is listed. If it has not read the new list yet, the next payment after the new reading finds it, and until then nothing is paid.
6. **claim**, **answer**, **decide**: the owner says a stage is done and the charterer says yes or no. The referee decides if they disagree or if the charterer is silent for 7 days. The referee has no say about the lists.
7. **pay**: anyone. In the same step every validator that votes asks both governments if the lists are still the latest, and the three numbers are looked for again:

| What the lists show | What happens |
|---|---|
| Both lists count, none of the three numbers is there | The stage is paid |
| A number is on a list that counts | Nothing is paid and the deal is frozen |
| One list does not count, no number on the other | Nothing is paid, nothing is stored. The answer says why, for example that the list must be read again |

8. **A freeze** ends after two clear checks at least 24 hours apart, on newer lists than the ones that had the number. Both sides can agree on another ship or another manager (**propose**, **agree**), which must be clear on both lists. After such a change two clear checks 24 hours apart must follow, and then the listed number that was replaced no longer matters. The owner's number can not be changed during a freeze.
9. **close**, **give_back**, **withdraw**: after the end date, stages that are not done go back to the charterer. A stage that was claimed and not decided holds this up for at most 30 days. A deal that is still frozen gives everything unpaid back, at the earliest 30 days after the freeze began. One year after the end date everything unpaid goes back, so no money is held for good. Whatever is paid or goes back is a credit; each account fetches its own with **withdraw**.

## When does a list count?

Only if it is whole and still the latest.

- **Whole**, as far as that can be seen when it is read: the date near the top, the right last line, a least count of entries and of numbers, and a number for at least 19 of 20 listed ships. The US list also says how many entries it has, and that must fit. The UK list does not, so a UK file with some entries missing would not be noticed. Its date is not before the government's last publication and not before the list that the contract has. The US list prints dates month first, the UK list day first; each has its own reader.
- **Still the latest**, at every check and payment: it was read less than 24 hours ago, and the government's own page gives the same time of the last publication as then.

## What it does not do

- **Clear is a narrow word.** These three numbers are not on these two lists. It does not mean that the ship is allowed.
- Some ships are listed without a number (13 on the US list, 1 on the UK list in December 2026), and most listed companies are listed without an IMO number. They can not be found.
- **Where numbers are looked for:** in fields that are made for IMO numbers and in fields with the letters IMO in their name or text. The UK list has no field of its own for company numbers; 16 listed companies have theirs in other texts, with the letters IMO. A number without these letters (in December 2026 we know of one, in UK entry RUS2091; the US list prints it too), or written in a way that [the rules](spec/rules.md) do not name, is not found.
- **Ships that a listed company's entry names count as listed too.** One UK entry names 22 ships that the company runs. If a story ever names a ship or company only as a victim, it is stopped as well; the answer names the entry, so people can look. About 1 in 10 ship numbers is also a right company number. In a company's entry such a number is taken for a company, and the ship is found only through an entry of its own.
- Other ships in the story of a listed ship on the UK list are not counted.
- 6 US entries print a company number that can not be right (5 wrong check digits, one with 8 digits). The right numbers of these companies are not found.
- The Treasury's smaller list of other sanctions is not read. In December 2026 it has no IMO numbers.
- Companies that belong to a listed party without being listed, and other lists (European Union, United Nations), are not covered.
- It can not prove who really owns or manages the ship, or that a replacement ship is real. Both sides type the numbers and agree.
- Only the checks somebody asks for exist. A number that was listed and removed between two checks is not seen.
- Real law can demand that frozen money stays blocked and does not go back. Giving it back is a rule of this test contract.
- "The latest" means what the government's own page says. A new file that is on the server before the page shows it (about one and a half minutes for the UK file of 30 December 2026) is not known yet. If a government publishes twice on one day (the UK did so on 7 days between October and December 2026) and its server still gives the first file, that one is used until the list is read again, which is needed at least every 24 hours.
- If a government changes its page without a new list file, or the file no longer fits the checks above, the contract does not take the list. The list that it has still counts until 24 hours after its reading, if the page still gives the same time. After that, or at once if the page has changed, nothing is paid until a list can be read again. A smaller change of form, such as a new field for numbers without the letters IMO, would not be noticed.
- **The UK server refuses many large downloads in a short time.** read_list then answers `FETCH` and nothing is stored: ask again some minutes later. Anyone can ask for a reading at any time, so somebody could use this to hold up payments. Checks and payments do not load the large files.
- If both sides are silent or the referee does not answer, the money goes back to the charterer in the end.

## Not the same as Cyber Sanctions Check

Our contract [Cyber Sanctions Check](https://github.com/brilliantnodes/cyber-sanctions-check) reads the same US file. It answers another question: an entry was removed, is the same party still listed under another number? It compares names and birth dates and leaves the payment to somebody else. This one compares exact official numbers in two lists, and holds and pays the money of a voyage itself.

## Tests

`python -m pytest -q tests` (genlayer-test 0.29.2, no network).

- `test_engine.py`, `test_contract.py`: the lists, the numbers, the dates, and every call of a deal.
- `test_earlier_faults.py`: the kinds of fault that earlier contracts of ours had.
- `test_second.py`: a second program, `second.py`, was written from the rules alone by a helper that had not seen the contract; three short places were later changed by the author, as its first lines say. Random readings and random voyages must give the same answers, states and amounts in both. Before the third attack: 40,000 readings and 78,000 calls, all the same.
- `test_rehearsal.py`: the rehearsal build.

**Rehearsal build.** Nobody can put a real ship on a sanctions list for a demonstration. `tools/rehearsal.py` makes a copy with two test switches: the first adds invented entries to the real lists after they were loaded, and can give a list another date or day of publication, cut it in half or make it missing; the second moves the clock forward. All other rules stay the same. The ship and company numbers in tests and demonstrations are only examples with a right check digit. They say nothing about a real ship or company.

## Live attacks

An independent helper attacks each version on Studio before it is filed. Plans, reports and every transaction are in [attack/](attack) and [runs/](runs).

- **Attack 1** (668 transactions, first version): failed. A manager whose number stands only in the UK list was cleared and paid, because the rules said that the UK list has no company numbers. It has 16. The rules, the contract and the way the lists are read were changed.
- **Attack 2** (534 transactions, second version): failed on a narrow point. No number on the real lists was missed, but four payments went through although an invented test entry named the number in a way the contract did not read, or in one case because the test showed an older file of the same day behind a page that was already newer. Five sentences of this README were not exact. The contract now reads these forms, looks at the lists it has before it takes money, and this text says what is left.
- **Attack 3** (735 transactions, 168 cases, the version that is filed): passed. No wrong stored, paid, credited or returned result, no undecided case, and the real turn of the year was part of it. Two readings of the UK list failed at the UK server and one call never reached Studio; each was sent once more. After it nothing in the contract was changed, only sentences here and in section 10 of the rules.
