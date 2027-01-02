# Library loans: a new process through the eight steps

One folder per step. People approve each step before the next one starts. The journal is in [JOURNAL.md](JOURNAL.md); decisions that change more than one step are in [DECISIONS.md](DECISIONS.md).

Inputs are limited to the approved requirements, the public architecture and guidelines of the programme, and public component documentation. No correspondence, contract positions or meeting notes.

| Folder | Step | Who writes | Approver | Status | Counts |
|---|---|---|---|---|---|
| [01-requirements](01-requirements/REQUIREMENTS.md) | 1 Requirements | People dictate, AI helps write down and checks | business owner | draft | 0 requirements, 0 process steps, 0 open questions |
| [02-architecture](02-architecture/ARCHITECTURE.md) | 2 Architecture | AI drafts against patterns and API rules | architect | not started | |
| [03-stories](03-stories/README.md) | 3 User stories and acceptance criteria | People dictate stories and main criteria, AI adds corner cases | product owner | not started | |
| [04-ux-ui](04-ux-ui/SCREENS.md) | 4 UX and UI | AI and the designer together | designer | not started | |
| [05-code](05-code/HANDOVER.md) | 5 Code | AI (factory step 50) | gates (operator) | not started | |
| [06-testing](06-testing/README.md) | 6 Testing | AI (factory steps 40, 45, 60, 70) | gates (operator) | not started | |
| [07-documentation](07-documentation/DOC-CHECK.md) | 7 Documentation | AI (factory step 80) | document owner | not started | |
| [08-deployment](08-deployment/DEPLOY-CHECK.md) | 8 Deployment | AI tries the install (factory step 90) | release owner | not started | |

Status values: not started, draft, in validation, waiting for decisions, approved (date), changed by a later decision (date, decision id). The counts come from `scripts/counts.py`, never typed by hand.

Changing course is part of the method. When a later decision changes an earlier step, the change is made in that step and carried to every step that traces to it. Each step names the ids it traces to, so the reach of a change can be found.
