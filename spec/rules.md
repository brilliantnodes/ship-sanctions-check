# Ship Sanctions Check: the exact rules

Everything the contract stores or pays follows from this text. No model is asked and no names are compared. All times are universal time (UTC).

## 1. Official numbers

A number is typed as text of exactly seven digits 0-9. Its last digit must be the check digit. 0000000 is refused.

- **Ship number:** multiply the first six digits by 7, 6, 5, 4, 3, 2 and add. The check digit is the last digit of the sum.
- **Company number:** multiply the first six digits by 8, 6, 4, 2, 9, 7 and add. The check digit is (11 - (sum mod 11)) mod 10.

A deal has three numbers: SHIP (a ship number), OWNER and MANAGER (company numbers). OWNER and MANAGER may be the same.

## 2. The two lists

| | US | UK |
|---|---|---|
| File | https://sanctionslistservice.ofac.treas.gov/api/PublicationPreview/exports/SDN.XML | https://sanctionslist.fcdo.gov.uk/docs/UK-Sanctions-List.xml |
| Whole file ends with (white space after it does not count) | `</sdnList>` | `</Designations>` |
| Date, once in the first 5,000 characters | `<Publish_Date>` month/day/year, 2+2+4 digits | `<DateGenerated>` day/month/year, 2+2+4 digits |
| One entry | `<sdnEntry>` ... `</sdnEntry>` | `<Designation>` ... `</Designation>` |
| Number of entries | at least 10,000, equal to the one `<Record_Count>` in the first 5,000 characters, and as many opened (also with attributes) as read | at least 3,000, and as many opened (also with attributes) as read |
| Name of an entry | its first `<uid>`, digits only | its one `<UniqueID>` |
| Numbers that can be read | at least 800 different ship numbers and 300 different company numbers | at least 350 different ship numbers and 5 different company numbers |
| Ships without a number | at most 1 in 20 Vessel entries | at most 1 in 20 Ship entries |
| Kind of an entry | its one `<sdnType>`: Individual, Entity, Vessel or Aircraft | its one `<IndividualEntityShip>`: Individual, Entity or Ship |

The date must be a real date. A file that breaks any line of this table has the reason LAYOUT. A file that does not come with status 200 has the reason FETCH.

Tags are written exactly as shown. Only the tags inside an entry that hold the texts used below may also carry attributes; if one of these is missing, empty or not closed, it just gives no number.

**Plain form of a text.** XML signs such as `&amp;` are resolved once, then the text is taken in Unicode's compatibility form (NFKC), in capitals, without white space at the ends.

**The numbers of a text** (in its plain form) are
- every unbroken row of 6 or more digits 0-9, and
- neighbouring rows that have 1 to 3 signs between them, none of them a letter A-Z, and exactly 7 digits together. `907 4729` and `9.074.729` give 9074729. In a longer chain every part of neighbouring rows with 7 digits counts: `2 907 4729` gives 9074729 too.

**A text is marked** if its plain form has the letters IMO with no letter A-Z directly before them. `IMO 9074729`, `9074729 (IMO)` and `IMOnumber: 9074729` are marked. `MAXIMO 9074729` is not.

**US list.** Each `<id>` of an entry gives, for every `<idNumber>` in it, one text: the idType as it is printed (nothing if there is none), a colon, and the idNumber.
- Vessel entry: the numbers of the idNumber are ship numbers if the idType is exactly `Vessel Registration Identification`. All numbers of any other such text, and of `<remarks>`, are ship numbers if the text is marked.
- Individual or Entity entry: the numbers of every marked text of this kind, and of every marked `<remarks>`, are company numbers.
- Aircraft entries are not used.

**UK list.** The other texts of an entry are all its fields that have no field inside them, except `IMONumber` and `UKStatementofReasons` (a story, often with the numbers of other ships).
- In every entry, the numbers of every `<IMONumber>` are ship numbers; in an Individual or Entity entry they are company numbers as well.
- Ship entry: the numbers of its other texts, if marked, are ship numbers too.
- Individual or Entity entry: the numbers of its other texts, if marked, are company numbers. The UK list has no field of its own for them; they stand in fields such as `OtherInformation` (`IMO NUMBER: 1234567.`) or `BusinessRegistrationNumber` (`1234567 (IMO COMPANY NUMBER)`).

All numbers of a marked text count, also if one of them is something else, such as another registration. This errs on the safe side.

**Same number** means: the same digits once zeros at the front are left out (a list number with fewer than 6 printed digits is not read at all, see above). Nothing else counts as the same: no part of a longer number, no other kind (a company number never fits a ship and the other way round).

## 3. Reading a list: read_list

Anyone can ask the contract to read one list, `US` or `UK`. Every validator loads the whole file and the government's own page about the last publication:

| | US | UK |
|---|---|---|
| Last publication | Treasury's index https://sanctionslistservice.ofac.treas.gov/changes/history/YYYY/MM, a list of records with `datePublished`. Read this month; if it is an empty list `[]`, the month before; then the one before that. The latest `datePublished` (as text) in the first month that has records | https://www.gov.uk/api/content/government/publications/the-uk-sanctions-list, the text of `public_updated_at` |

This text is kept as it is printed. In every record its first ten signs must be a real day, and it has at most 40 signs.

The call is refused, and nothing is stored, with the first of these reasons that is true:

1. FETCH: the file does not come with status 200.
2. LAYOUT: the file breaks a line of the table in section 2.
3. INDEX: the last publication can not be read (not status 200, not the expected form, a record without a real day, three empty months; for the UK also another `base_path` or a `withdrawn_notice` that is not empty).
4. OLD: the date of the list is before the day of the last publication (as it is written, without changing a time zone), or before the date of the same list that the contract has.
5. FUTURE: the date of the list is more than one day after today.

Otherwise the contract keeps the list, in place of the one it had: its date, the text of the last publication, the time of the reading, all ship and company numbers with the names of their entries, and how many Vessel or Ship entries had no number at all. One stored list serves all deals.

A majority of validators must get exactly the same result, letter by letter. The same is true for section 4.

## 4. The result of a check

At every check, payment and change of a number, every validator reads the text of the last publication again, for both lists. A stored list **counts** only if none of these reasons is true, tried in this order:

1. MISSING: the contract has never read it.
2. AGED: it was read 86,400 seconds ago or earlier.
3. INDEX: the last publication can not be read now.
4. CHANGED: the text of the last publication is not the same as when the list was read.

A list that does not count is not used at all, neither for a match nor for its absence.

- **HIT:** a wanted number is on a list that counts. It does not matter if the other list does not.
- **CLEAR:** both lists count and no wanted number is on either.
- **NOT_READ:** everything else. The call is refused with the reasons, and nothing at all is stored.

HIT and CLEAR are stored as a check, with every match (role, number, list, name of the entry), the dates of the lists that counted, and how many ships on them had no number.

## 5. The deal

Three different accounts: the charterer (pays), the owner (is paid), the referee. Capitals in an account make no difference. Stages count from 1.

States: OFFERED, ACCEPTED, ACTIVE, FROZEN; and the final ones CANCELLED, REFUSED, CLOSED.

1. **offer** (charterer): the owner's and the referee's account, the three numbers, 2 to 6 stages (name of 1 to 60 plain keyboard characters without a space at either end; whole amount from 1 to 10^27), an end date after today and at most 730 days away. State OFFERED.
2. **accept** (owner, types the same three numbers) and **accept_referee** (referee), once each, in any order, while OFFERED. After both: ACCEPTED.
3. **decline** (any of the three) while OFFERED or ACCEPTED: CANCELLED.
4. **check** (anyone) while ACCEPTED: HIT makes the deal REFUSED for good. CLEAR is noted with its time.
5. **lock** (charterer, with money) while ACCEPTED: exactly the total, before the end of the end date, at most 86,400 seconds after the last CLEAR. State ACTIVE. Money that does not fit any of these is credited back to the sender and changes no deal.

The end date ends with its last second: from 00:00:00 of the next day it "has passed".

## 6. Is a stage done?

All of this works while ACTIVE and while FROZEN. Stage states: WAITING, CLAIMED, DISPUTED, DONE; and the final ones PAID, RETURNED.

- **claim** (owner, with the number of the stage): becomes CLAIMED. Only the first stage that is WAITING can be claimed; any other number is refused. Not after the end date has passed.
- **answer** (charterer): yes makes a CLAIMED or DISPUTED stage DONE. No makes a CLAIMED stage DISPUTED.
- **decide** (referee): a DISPUTED stage, or one that has been CLAIMED for 604,800 seconds or more. Yes makes it DONE. No makes it WAITING again.

The referee has no say about the lists.

## 7. Payment and freeze

- **pay** (anyone) while ACTIVE, for a DONE stage: looks for the numbers in the same step (section 4). CLEAR pays the stage: its money is credited to the owner. HIT pays nothing and the deal is FROZEN.
- **check** (anyone) while ACTIVE: HIT makes the deal FROZEN. CLEAR is stored and changes nothing in the deal.
- While FROZEN nothing is paid.

For a freeze the contract remembers every match of a number the deal has at that moment: the kind (ship or company), the number, the list, and the date of the list that showed it. Later matches of the deal's own numbers while FROZEN are added, or move the date to that of the list just used, and a noted first clear check is then forgotten. The memory ends with the freeze.

**Reopening.** A CLEAR **check** while FROZEN counts only if, for every remembered match of a number **that the deal has now**, that list has a later date than the remembered one. The first that counts is noted. One that counts 86,400 seconds or more after the noted one makes the deal ACTIVE again. A CLEAR check that does not count changes nothing.

## 8. Changes, by both sides

While ACTIVE or FROZEN, the charterer or the owner **proposes** SHIP, OWNER, MANAGER (a right number that is not the present one) or END_DATE (a later day than the present end date, at most 730 days from today, and only before the present end date has passed). A new proposal replaces the old one. The other side **agrees** by typing the same change. The conditions of the proposal must still hold then; if they do not, the call is refused and the proposal stays. OWNER can not be proposed or agreed while FROZEN.

END_DATE changes at once and the proposal is gone; a noted first clear check stays. For a number, the lists are used in the same step (section 4), for the new number and the three present ones:

| Match | While ACTIVE | While FROZEN |
|---|---|---|
| The new number has one | not changed; FROZEN if a present number also has one | not changed |
| Only present numbers have one | not changed, FROZEN | changed, if both lists count |
| None | changed, if both lists count | changed, if both lists count |

- The new number is clear only if both lists count. If one does not and the new number has no match, the call is refused with NOT_READ and nothing is stored; the only exception is a match of a present number while ACTIVE, which freezes the deal.
- Matches of present numbers, the replaced one included, are remembered for the freeze as in section 7. A match of the new number alone is not remembered and does not touch a noted first clear check.
- A changed number while FROZEN also forgets a noted first clear check, so two clear checks 86,400 seconds apart always have to follow. The memory of the replaced number stays, but counts only if that number comes back.
- After a HIT or CLEAR the proposal is gone, whether the number was changed or not.

## 9. The end

- A deal is CLOSED as soon as every stage is PAID or RETURNED.
- **give_back** (owner) while ACTIVE or FROZEN: every unpaid stage goes back to the charterer.
- **close** (anyone) after the end date has passed:
  - FROZEN: every unpaid stage goes back to the charterer, also a DONE one, but not before 2,592,000 seconds (30 days) after the freeze began.
  - ACTIVE: stages that are not DONE go back. It is refused while a stage is CLAIMED or DISPUTED, until 2,592,000 seconds after the end date has passed; from then on such a stage counts as not done. A DONE stage stays, the deal stays ACTIVE, and the stage can still be paid. If there is nothing to give back it is refused.
  - 31,536,000 seconds (365 days) or more after the end date has passed, ACTIVE or FROZEN, whatever the lines above say: everything unpaid goes back to the charterer. So money is never held for good, even if a list can never be read again.
- **withdraw** (anyone with a credit): sends out the whole credit.

Money received = withdrawn + credited + held in deals, always.

## 10. What these rules leave open, on purpose

- A ship or company that is listed without its IMO number, or whose number stands in a text that is not marked, is not found.
- If both sides agree on another ship or manager during a freeze, that number decides from then on. The contract can not know whether the replacement is real.
- Only the checks that somebody asks for exist. A number that was listed and removed between two checks is not seen.
- "The latest" means what the government's own page says. If a new file is on the server before the page or index shows it (about two minutes for the UK file of 30 December 2026), the stored list still counts until the page changes. If the page changes first and the server still gives an older file of the same day, that file is used until a later reading gets the new one; a reading is needed at least every 24 hours.
- If a government changes its page or index without a new list file, dates its file a day earlier, or changes the form of its file, the contract does not take the list. Nothing is paid until a list can be read again, while the end date and the 30 days of a freeze go on.
- A list with fewer numbers than the least counts of section 2 is refused as LAYOUT, also if a government really removed so many.
- Silence helps the charterer: a stage that nobody has decided 30 days after the end date goes back. A referee's No after the end date can not be followed by a new claim.
