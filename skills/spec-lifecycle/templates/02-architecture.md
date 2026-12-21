# Library loans: architecture (step 2)

Status: draft. Approver: architect. Drafted by AI from the approved step 1, against the programme's patterns, guideline rules and reuse catalogue. The architect decides; open points are in [QUESTIONS.md](QUESTIONS.md).

Traces to: LIB-R01 to LIB-R06, BP-LIB.01 to BP-LIB.04

## 1. Context

Who and what takes part, and what lies outside. One mermaid diagram.

```mermaid
flowchart LR
  M[Member] --> UI[Loans UI]
  L[Librarian] --> UI
  UI --> LS[Loan service]
  LS --> CAT[Catalogue service]
  LS --> NS[Notification service]
```

## 2. Components

| Component | New or existing | What it does in this process | Owner (role) | Requirements |
|---|---|---|---|---|
| Loan service | new | Registers loans, renewals and returns; sends reminders through the notification service | loans team | LIB-R01 to LIB-R04 |
| Catalogue service | existing, unchanged | Tells whether an item is available | catalogue team | LIB-R01 |
| Notification service | existing, reused | Sends the reminder e-mails | platform team | LIB-R04 |

## 3. State model

The states of the main entity and every transition, with the requirement or decision that allows it.

```mermaid
stateDiagram-v2
  [*] --> Active: borrow (LIB-R01)
  Active --> Renewed: renew (LIB-R03)
  Active --> Returned: return
  Renewed --> Returned: return
```

## 4. Sequences

One sequence for the successful path and one per failure exit of step 1 (mermaid). Each names the process step it shows.

### 4.1 Successful path (BP-LIB.01, BP-LIB.02)

### 4.2 Failure exit: item not available (BP-LIB.01)

## 5. Interfaces

Each call between components, with its owner and its contract.

| Id | From | To | Operation | Contract | Owner (role) | New or existing |
|---|---|---|---|---|---|---|
| I1 | Loans UI | Loan service | createLoan | openapi/loans-v1.yaml | loans team | new |
| I2 | Loan service | Catalogue service | getItemAvailability | published catalogue API | catalogue team | existing |
| I3 | Loan service | Notification service | sendEmail (event) | published notification event | platform team | existing |

## 6. Mechanisms

Security (authentication, roles per operation), errors (one format, see the OpenAPI), retries, idempotency, logging and metrics. Cite the guideline rule ids applied.

## 7. Architecture decisions

Level: the lowest specification level that holds the decision (bp-overview, bp-detailed, l1, story, contract, nfr, design, glossary). Principles: the architecture principles it applies (`PRI-..` of PRINCIPLES.md). Rules: the guideline rule ids it follows or departs from.

| Id | Decision | Alternatives considered | Level | Principles | Rules | Requirements |
|---|---|---|---|---|---|---|
| AD-01 | A new Loan service owns loans; the catalogue keeps owning items. | Loans inside the catalogue service | design | PRI-03 | (rule ids, for example the MSV and DDD rules) | LIB-R01 |
| AD-02 | The loan period is one setting per library, 21 days by default. | A period per item type | l1 | PRI-01 | none | LIB-R01, A2 |
| AD-03 | Errors use one problem format (RFC 9457), media type application/problem+json. | Per-endpoint error bodies | contract | PRI-05 | (the error format rule of the API guidelines) | all |

## 8. Known limits

What this architecture does not do, and why it is accepted (with the question or decision id).

## 9. Coverage

Every requirement and process step, with the parts of this architecture that cover it. Nothing may be missing; anything left out on purpose is listed with the reason.

| Id | Covered by |
|---|---|
| LIB-R01 | AD-01, AD-02, I1, I2, 4.1 |
| BP-LIB.01 | 4.1, 4.2 |
