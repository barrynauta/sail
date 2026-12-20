# <App>: architecture (step 2)

Status: draft. Approver: architect. Drafted by AI from the approved step 1, against the Personal App SAT (SAT.md) and the process rules (RULES.md). The architect decides; open points are in [QUESTIONS.md](QUESTIONS.md).

Traces to: <requirement ids>, <FLOW ids>

## 1. Context

The user, the app's front ends, and every other program that reads or writes the same data (agents, sync, scripts, other apps). One mermaid diagram. Name which of them can change the data while the app runs.

## 2. Parts

| Part | Kind | What it does | Requirements |
|---|---|---|---|
| Core | Swift package | domain model, storage protocol, rules, clock | |
| App | macOS app (front end) | screens of step 4 | |
| CLI | command line (front end) | the commands of section 5.2 | |
| <backend> | storage backend | | |

Every front end uses the core and holds no domain logic of its own (NAT-04).

## 3. Domain model and state model

The entities with their fields and identity (a stable id per item, NAT-07), and per entity its states and transitions, each with the requirement or decision that allows it (mermaid stateDiagram).

## 4. Sequences

One per user flow of step 1 (main path) and one per failure exit, plus: an outside change while the app runs; a conflict; sleep and wake during a timer; a restart. Mermaid.

## 5. Interfaces

| Id | Kind | Between | Contract (section) | New or existing |
|---|---|---|---|---|
| I1 | storage protocol | core and each backend | 5.1 | new |
| I2 | CLI commands | user, scripts, agents and the core | 5.2 | new |
| I3 | file format | backends and other programs | 5.3 | new |

### 5.1 Storage protocol

The operations (signature, what each may throw, which are atomic), and the shared contract test suite every backend passes (NAT-05).

### 5.2 Command line

Per command: syntax, options, output (plain and `--json` with its fields), exit codes, errors on stderr (NAT-15).

### 5.3 File format

A grammar with examples and a version number; what a reader does with what it does not understand (NAT-16).

## 6. Mechanisms

With the rule ids applied: atomic and coordinated writes (NAT-06), picking up outside changes and merging by id (NAT-07), offline and fallbacks (NAT-08), the clock and timers (NAT-09), sandbox, entitlements and bookmarks (NAT-10), Keychain and logging (NAT-11), idle cost (NAT-12), input from other apps (NAT-18).

## 7. NFRs

Each NFR of SAT.md with its measure, target and condition (NFR-02), and how step 6 tests or measures it (NFR-13).

| NFR | Measure | Target | Condition | Test or measurement |
|---|---|---|---|---|

## 8. Architecture decisions

| Id | Decision | Alternatives considered | Level | Rules | Requirements |
|---|---|---|---|---|---|

## 9. Known limits

## 10. Coverage

| Id | Covered by |
|---|---|
