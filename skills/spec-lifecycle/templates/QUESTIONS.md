# Library loans: open questions (step N)

Every point the inputs leave open, with a proposed answer and the reason. A proposed answer that rules something out ends with "Rules out: ...": what a person then cannot do, in everyday words. The approver decides in the last column; the writer never fills it. The step follows the proposed answers until then. "Level" is the specification level the answer lands in (bp-overview, bp-detailed, l1, story, contract, nfr, design, glossary). "Affects" names the ids the answer changes, so the carrier can find them.

Id letters: Q requirements, A architecture, S stories, C criteria, U UX and UI, V validation round, O open with another owner.

| # | Question | Proposed answer | Why | Level | Affects | Approver |
|---|---|---|---|---|---|---|
| A1 | May a member renew a loan that another member has reserved? LIB-R05 allows renewals, LIB-R07 gives a reservation priority. | No: refuse the renewal with 409 and the problem type reservationPending. Rules out: a member who is halfway through a book cannot keep it when somebody waits. | LIB-R07 is the stronger rule; a renewal would delay the reserving member. | contract | LIB-R05, AD-04, renewLoan | |
| A2 | Is the loan period the same for every item type? | Yes, 21 days, one setting per library. Rules out: a librarian cannot give a new film a shorter loan. | The requirements name no item types. | l1 | AD-02 | |

## Validation round 1 (V1 to Vn)

From `validation/<step>-r1/VERIFIED.md`. Each row is a kept finding that needs a choice; plain corrections are listed in VERIFIED.md and carried after approval of the round.

| # | Finding | Proposed answer | Why | Level | Affects | Approver |
|---|---|---|---|---|---|---|
| V1 | (finding id and one line) | | | | | |

## Open with other owners (O1 to On)

| # | Question | Owner (role) | Default in the step until answered | From |
|---|---|---|---|---|
| O1 | Does the catalogue service keep the item status after a withdrawal? | catalogue owner | treat a withdrawn item as not lendable | A3 |

Approver cell: empty or "proposed" while open; "<date>: accepted as proposed", "<date>: yes", or "<date>: changed to ..." once decided.
