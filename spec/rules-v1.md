# Ship Sanctions Check: the exact rules

Everything the contract stores or pays follows from this text. No model is asked and no names are compared. All times are universal time (UTC).

## 1. Official numbers

A number is typed as text of exactly seven digits 0-9. Its last digit must be the check digit.

- **Ship number:** multiply the first six digits by 7, 6, 5, 4, 3, 2 and add. The check digit is the last digit of the sum.
- **Company number:** multiply the first six digits by 8, 6, 4, 2, 9, 7 and add. The check digit is (11 - (sum mod 11)) mod 10.

A deal has three numbers: SHIP (a ship number), OWNER and MANAGER (company numbers). OWNER and MANAGER may be the same.

## 2. The two lists

| | US | UK |
|---|---|---|
| File | https://sanctionslistservice.ofac.treas.gov/api/PublicationPreview/exports/SDN.XML | https://sanctionslist.fcdo.gov.uk/docs/UK-Sanctions-List.xml |
| Whole file ends with (spaces and line ends after it do not count) | `</sdnList>` | `</Designations>` |
| Date, once in the first 5,000 characters | `<Publish_Date>` month/day/year, 2+2+4 digits | `<DateGenerated>` day/month/year, 2+2+4 digits |
| One entry | `<sdnEntry>` ... `</sdnEntry>` | `<Designation>` ... `</Designation>` |
| Number of entries | equal to the one `<Record_Count>` in the first 5,000 characters, and at least 10,000 | every opened entry is also closed, and at least 3,000 |
| Name of an entry | its first `<uid>` | its one `<UniqueID>` |
| Kind of an entry | its one `<sdnType>`: Individual, Entity, Vessel or Aircraft | its one `<IndividualEntityShip>`: Individual, Entity or Ship |

The date must be a real date. A file that breaks any line of this table has the reason LAYOUT. A file that does not come with status 200 has the reason FETCH.

**Numbers in the US list.** Each `<id>` ... `</id>` of an entry has one `<idType>` and one `<idNumber>`.
- In a Vessel entry, the numbers printed after the word IMO in any idNumber are ship numbers. If an idNumber has none and its idType is `Vessel Registration Identification`, an idNumber of digits only is a ship number too.
- In an Individual or Entity entry, the numbers printed after the word IMO in any idNumber are company numbers, whatever the idType says.
- Aircraft entries are not used.

**Numbers in the UK list.** In every entry, each `<IMONumber>` gives ship numbers: the numbers printed after the word IMO, or else the whole text if it is digits only. The UK list prints no company numbers.

**"Printed after the word IMO"** means: read the text with XML signs such as `&amp;` resolved, in Unicode's compatibility form (NFKC), in capitals. The word IMO has no letter A-Z or digit directly before it and no letter A-Z directly after it. Then 0 to 20 signs that are not digits. Then the digits, all of them, with no letter A-Z directly after them.

**Same number** means: the same digits once zeros at the front are left out. Nothing else counts as the same: no part of a longer number, no other kind (a company number never fits a ship and the other way round).

## 3. Is the list current?

| | US | UK |
|---|---|---|
| Last publication | Treasury's index https://sanctionslistservice.ofac.treas.gov/changes/history/YYYY/MM, a list of records with `datePublished`. Read this month; if it is an empty list `[]`, the month before; then the one before that. The newest day in the first month that has records | https://www.gov.uk/api/content/government/publications/the-uk-sanctions-list, the day in `public_updated_at` |

- INDEX: this day can not be read (not status 200, not the expected form, a record without a real day, three empty months; for the UK also another `base_path` or a `withdrawn_notice` that is not empty).
- OLD: the date of the list is before that day, or before the newest date of the same list that the contract has already stored a check with.
- FUTURE: the date of the list is more than one day after today.

For each list the reasons are tried in this order: FETCH, LAYOUT, INDEX, OLD, FUTURE. A list without a reason counts as **read**. A list with a reason is not used at all, neither for a match nor for its absence.

## 4. The result of one reading

- **HIT:** a wanted number is on a list that was read. It does not matter if the other list was not read.
- **CLEAR:** both lists were read and no wanted number is on either.
- **NOT_READ:** everything else. The call is refused with the reasons, and nothing at all is stored.

HIT and CLEAR are stored as a check, with every match (role, number, list, name of the entry), the dates of the lists that were read, and how many Vessel or Ship entries had no number. The contract also keeps the date of each list that was read as the newest one.

A majority of validators must get exactly the same result, letter by letter.

## 5. The deal

Three different accounts: the charterer (pays), the owner (is paid), the referee.

States: OFFERED, ACCEPTED, ACTIVE, FROZEN; and the final ones CANCELLED, REFUSED, CLOSED.

1. **offer** (charterer): the owner's and the referee's account, the three numbers, 2 to 6 stages (name of 1 to 60 plain keyboard characters without a space at either end; whole amount from 1 to 10^27), an end date after today and at most 730 days away. State OFFERED.
2. **accept** (owner, types the same three numbers) and **accept_referee** (referee), once each, in any order, while OFFERED. After both: ACCEPTED.
3. **decline** (any of the three) while OFFERED or ACCEPTED: CANCELLED.
4. **check** (anyone) while ACCEPTED: HIT makes the deal REFUSED for good. CLEAR is noted with its time.
5. **lock** (charterer, with money) while ACCEPTED: exactly the total, before the end of the end date, at most 86,400 seconds after the last CLEAR. State ACTIVE. Money that does not fit any of these is credited back to the sender and changes no deal.

The end date ends with its last second: from 00:00:00 of the next day it "has passed".

## 6. Is a stage done?

All of this works while ACTIVE and while FROZEN. Stage states: WAITING, CLAIMED, DISPUTED, DONE; and the final ones PAID, RETURNED.

- **claim** (owner): the first stage that is WAITING becomes CLAIMED. Not after the end date.
- **answer** (charterer): yes makes a CLAIMED or DISPUTED stage DONE. No makes a CLAIMED stage DISPUTED.
- **decide** (referee): a DISPUTED stage, or one that has been CLAIMED for 604,800 seconds or more. Yes makes it DONE. No makes it WAITING again.

The referee has no say about the lists.

## 7. Payment and freeze

- **pay** (anyone) while ACTIVE, for a DONE stage: reads both lists in the same step. CLEAR pays the stage: its money is credited to the owner. HIT pays nothing and the deal is FROZEN.
- **check** (anyone) while ACTIVE: HIT makes the deal FROZEN.
- While FROZEN nothing is paid.

For a freeze the contract remembers each role and list with a match, with the date of the list that showed it. A later HIT while FROZEN adds its matches, or moves their dates to the date of the list just read, and any first clear check is forgotten.

**Reopening.** A CLEAR **check** while FROZEN counts only if, for every remembered role and list, that list now has a later date than the remembered one. The first that counts is noted. One that counts 86,400 seconds or more after the noted one makes the deal ACTIVE again. A CLEAR check that does not count changes nothing.

## 8. Changes, by both sides

While ACTIVE or FROZEN, the charterer or the owner **proposes** SHIP, OWNER, MANAGER (a right number that is not the present one) or END_DATE (a later day than now, at most 730 days from today, and only before the end date has passed). A new proposal replaces the old one. The other side **agrees** by typing the same change. The conditions of the proposal must still hold then. OWNER can not be proposed or agreed while FROZEN.

END_DATE changes at once. For a number, both lists are read in the same step, for the new number and the three present ones:

| Match | While ACTIVE | While FROZEN |
|---|---|---|
| The new number has one | not changed; FROZEN if a present number also has one | not changed; matches of present numbers are remembered |
| Only present numbers have one | not changed, FROZEN | changed if the new number is clear on both lists. What was remembered for the replaced number is forgotten; matches of the other present numbers are remembered |
| None | changed | changed; what was remembered for the replaced number is forgotten |

- The new number counts as clear only if both lists were read. If one was not read and the new number has no match, the call is refused with NOT_READ and nothing is stored; the only exception is a match of a present number while ACTIVE, which freezes the deal.
- Every change made while FROZEN also forgets a noted first clear check. If a freeze has nothing left to remember, two clear checks 86,400 seconds apart still have to follow.
- After the reading the proposal is gone, whether the number was changed or not.

## 9. The end

- A deal is CLOSED as soon as every stage is PAID or RETURNED.
- **give_back** (owner) while ACTIVE or FROZEN: every unpaid stage goes back to the charterer.
- **close** (anyone) after the end date has passed:
  - FROZEN: every unpaid stage goes back to the charterer, also a DONE one.
  - ACTIVE: stages that are not DONE go back. It is refused while a stage is CLAIMED or DISPUTED, until 2,592,000 seconds after the end date has passed; from then on such a stage counts as not done. A DONE stage stays and can still be paid. If there is nothing to give back it is refused.
- **withdraw** (anyone with a credit): sends out the whole credit.

Money received = withdrawn + credited + held in deals, always.
