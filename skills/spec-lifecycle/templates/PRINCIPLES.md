# Architecture principles

The principles of the inner ring (22 Dec 2026): the general rules and guidelines that steer every architecture decision, in the TOGAF format (The Open Group, TOGAF Standard, "Architecture Principles": name, statement, rationale, implications). They are owned by the organisation or the programme, approved once by people, and changed only through an ADR (`ADR.md`), like the entries of `STANDARDS.md`.

Copy this file to the process folder, or keep one per programme and point `lifecycle.yaml` (`principles:`) at it. A programme can adopt an existing set, for example the twelve underlying principles of the European Interoperability Framework (EIF), and add its own. The rows below are examples of the kinds to list, not a recommendation.

**How they are used.** Step 2 cites, per architecture decision, the principles it applies (column Principles of ARCHITECTURE.md section 7); the architecture reviewer checks every decision against them; a decision that goes against a principle needs an approved ADR. `scripts/check_ids.py` reports a cited principle that is not in this file (PR-UNRES, error) and a principle no decision cites (PR-UNUSED, warning).

**Design principles of the build.** The engine's rules PRIN-01 to PRIN-06 (keep it simple, build only what is asked, an abstraction needs a second use, size measured, configure what varies, convention over configuration) are SAIL's own application and technology principles for the code. They apply to every project through the core rule pack; a project lists them here only to change or exclude one (with an ADR).

## Principles

| Id | Group | Name | Status | Owner | ADR |
|---|---|---|---|---|---|
| PRI-01 | Business | Primacy of the principles | approved | architecture board | |
| PRI-02 | Data | Data is an asset | approved | data owner | |
| PRI-03 | Application | Reuse before buy before build | approved | architect | |
| PRI-04 | Technology | Technology independence | approved | architect | |
| PRI-05 | Interoperability | Openness (EIF underlying principle 2) | approved | architect | |

Groups: Business, Data, Application, Technology (TOGAF), and Interoperability for an adopted EIF set. Status values as in `STANDARDS.md`: approved, proposed, deprecated, retired.

### PRI-01 Primacy of the principles

- **Statement:** These principles apply to every component and every decision of the programme.
- **Rationale:** Only when all decisions follow the same principles does the result stay consistent and can a decision be explained.
- **Implications:** Every architecture decision names the principles it applies. A departure is an ADR, approved by the principle's owner, before it is built.

### PRI-02 Data is an asset

- **Statement:** Data has value to the organisation and is managed as such: every data set has an owner, a definition in the conceptual data model and a known quality.
- **Rationale:** Decisions are only as good as the data behind them; data shared without an owner or a definition is misread.
- **Implications:** Every entity of the architecture has a place in the conceptual data model and an owner; a new data store states its owner and its retention.

### PRI-03 Reuse before buy before build

- **Statement:** A capability that already exists in the programme is reused; one that a maintained product offers is bought or adopted; only the rest is built.
- **Rationale:** Every component that is built must be maintained; reuse lowers cost and risk.
- **Implications:** A new component states which existing capabilities and products were considered and why they do not fit (the engine's REUSE rules check the build).

### PRI-04 Technology independence

- **Statement:** Applications do not depend on one specific technology or vendor beyond what a decision names.
- **Rationale:** Technology changes faster than the business; lock-in makes change expensive and limits sovereignty.
- **Implications:** Interfaces use open standards; a vendor-specific feature is a decision with its exit path.

### PRI-05 Openness (EIF underlying principle 2)

- **Statement:** Data, specifications and software are open where no legal reason prevents it.
- **Rationale:** Openness enables reuse and interoperability across organisations and borders.
- **Implications:** Specifications are published under an open licence; open standards are preferred in every interface.

## How the list changes

As in `STANDARDS.md`: adopting, changing, departing from or retiring a principle is an ADR, status Proposed, linked in the ADR column; the row changes only when the owner approves the ADR. A departure for one process is an ADR scoped to that process.
