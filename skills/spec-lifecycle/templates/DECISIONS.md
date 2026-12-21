# Library loans: decisions across steps

Decisions that change more than one step, or that change course after a step was approved. A decision inside one step stays in that step's QUESTIONS.md. Each row names who decided (the role), what follows, and every step it reaches, so the carrier can carry it and the journal can count it.

| # | Date | From | Decision | Approver | What follows | Steps affected | Carried |
|---|---|---|---|---|---|---|---|
| D1 | <date> | V3 (step 3 validation) | Overdue fines are out of scope; the reminder e-mail stays. | business owner | LIB-R09 removed; LOAN-7 and its criteria removed; text keys fine.* removed | 1, 3, 4 | <date>, JOURNAL entry "D1 carried" |

Each row says the decision as it holds now. When a later answer changes it, the carrier rewrites the row and ends it with `*Updated <date>: <ids>.*`; a row never only points to a later one ("changed by D7"), and `check_files.py` fails on that (F-STALE).

"Carried" stays empty until the carrier has changed every step named, the checks pass again, and the journal has an entry.
