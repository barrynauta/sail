# EU institutions on AI coding assistants and AI-generated code

State as of 11 December 2026. Research for the spec factory comparison report and the move to EIRA at DIGIT.

How to read this note:

- **[KB]** means the source is in Barry's knowledge base (path given).
- **[read]** means I read the primary text in this session.
- **[snippet]** means I saw it only in search results or secondary coverage. Treat as unverified.
- **[not found]** means I searched and found nothing public.
- Gate column: what the factory's AI-risk gate already does (EU AI Act tier, four data levels, allowed providers, corporate accounts, last human eye, acknowledgement line). See `README.md`, section "AI risk, set in the governance layer".

## 1. Short answer

- There is **no public EU-institution guidance written for AI coding assistants** in particular. Not from DIGIT, the Commission OSPO, code.europa.eu, Interoperable Europe, CERT-EU, ENISA, EUIPO, the Parliament, the Council or the Court of Auditors. Searched, not found.
- The binding text for Commission work is the **SG staff guidelines on generative AI of 3 July 2025**. They also apply to **contractors**. They cover code as "content", but say nothing specific about software beyond a pointer to an intranet IP FAQ.
- The most concrete contractor terms are **CNECT's own**: the 15 April 2026 mail to SC-1 and the SC5 Terms of Reference clause. These are where the factory's gate comes from.
- The most concrete technical guidance comes from an **EU agency (eu-LISA, 2026)** and from **national agencies (ANSSI and BSI, October 2024)**. Both ask for things the gate does not check yet: mandatory static analysis, software composition analysis against hallucinated packages, sandboxing of agents, MCP vetting, flagging AI code blocks.
- **Licensing of AI output under the EUPL** has no official answer. Not found on Joinup or Interoperable Europe.

## 2. European Commission

### 2.1 SG guidelines for staff on generative AI (3 July 2025) [KB] [read]

Source: `~/knowledge-base/inbox/20260518_AI Guide for staff on the use of online available generative Artificial Intelligence.md` (PDF import, appears to stop after rule 4; later rules not in the KB copy). Public trace: an AsktheEU request for the July 2025 revision, https://www.asktheeu.org/request/i_would_like_access_to_guideline [snippet]. The older version is on FragDenStaat, https://media.frag-den-staat.de/files/foi/810911/guidelines-on-the-use-of-online-generative-artificial-intelligence-tools.pdf [snippet, undated].

Key wording (from the KB copy):

- Scope, footnote 1: "These guidelines apply to all Commission staff (...) as well as to seconded national experts, trainees, contractors, and other service providers."
- Scope: "Generative AI tools refer to systems capable of creating new content (text, images, code, etc.)".
- Rule 1: "staff must use the Commission's internal tools as the default option (...) External AI tools may only be considered if no suitable internal alternative is available."
- Rule 2: "Never input into external AI tools any information that is not already public or any personal data." GPT@EC and GPT@JRC "offer optional settings for handling" Sensitive Non-Classified (SNC) information. "the handling of Classified information is strictly prohibited in any generative AI tool, including Commission-internal ones."
- Rule 2, data protection: "a human review of outputs is necessary"; no decisions with legal effects "based solely on automated processing".
- Rule 3: "Staff must always verify all AI-generated content (...) Treat AI-generated content only as an initial draft (...) Staff remain fully responsible for the final result."
- Rule 4: "Always assess whether generated output might violate intellectual property rights. For more guidance (such as for images, videos or software), see this FAQ". Also: "outputs from generative AI tools should not be copy-pasted in documents meant to be published."
- AI Act: most uses are "limited-risk or general-purpose"; for the risk level of a use case "consult the guidelines and trainings available through the AI@EC portal". (The KB text cites "Regulation (EU) 2024/1624"; the AI Act is 2024/1689. Likely a typo in the source or the import. Not checked.)

| Requirement | Gate |
|---|---|
| Internal tools first, external only if no internal fits | **Partly.** The allow-list ranks providers per data level, but at level 1 external providers are allowed without a "no internal alternative" check. Missing: a recorded reason why GPT@EC or AI@EC was not used. |
| No non-public or personal data in external tools | **Covered** by data levels 2 and 3 (external providers refused). |
| Classified never, also not internal | **Covered**: level 4 refuses the run. |
| SNC only in internal tools cleared for SNC | **Covered**: level 3 allows Mistral on AI@EC only, needs `confirmed_by`. |
| Human review, staff fully responsible | **Covered** in name (last human eye). The gate records it, it does not prove a person read the code. |
| IP check of output; no copy-paste into published documents | **Missing.** No licence or snippet-match scan of generated code. Published EUPL code is "published", so rule 4 is a real tension for a factory whose output is published code. |
| Applies to contractors | Relevant for EIRA: the factory run by a contractor falls under these rules too. |

### 2.2 AI@EC and GPT@EC [KB] [snippet]

- GPT@EC launched 22 October 2024, https://commission.europa.eu/news-and-media/news/commission-launches-new-general-purpose-ai-tool-gptec-2024-10-22_mt [snippet].
- The AI@EC "risk level" guidance named in the staff guidelines is intranet only. Not public, not in the KB. The factory README already marks its four levels as provisional for this reason.
- The DIGIT Management Plan 2025 has a result indicator on use of the "corporate general-purpose generative AI solution": `~/knowledge-base/iop/DIGIT/digit-mp-2025-en.md` (line ~463) [KB]. That is adoption, not rules.
- **[not found]** Any public DIGIT rule on coding assistants (GitLab Duo on code.europa.eu, Copilot, Claude Code) or a DIGIT framework contract clause on AI-generated code. Ask at DIGIT after the move: the AI@EC risk-level page, the list of corporate services cleared for Commission Use, and the IP FAQ on software.

### 2.3 DG CNECT conditions for contractors [KB] [read]

**Mail of 15 April 2026**, Laure Pagniez to SC-1 (Sovereign-X), "Use of AI tools in the activities carried out by SC1". Source: `~/knowledge-base/simpl/mails/20260518_RE [SC1] Use of AI tools in the activities carried out by SC1.md`. Asked about "AI tools (e.g.Claude code)". Conditions, in short:

1. Outline the deliverables for which AI is used and which tools.
2. "Not feed the AI tool with data that are not yet public"; CNECT decided to publish business processes, requirements and user stories under EUPL to make this workable.
3. "Ensure that corporate accounts are used, not developer's personal account".
4. "Guarantee that the code is not creating Intellectual Property obligations that conflict with the project's licences."
5. Comply with "the AI Act provisions on good practices using AI for code development", including a "last-human-eye" principle, the acknowledgement "© European Union 2023. Some content was created using [name of AI tool]", keeping the documentation for the contract and guarantee period, and a risk assessment; for document deliverables AI is limited to "text and data mining purposes".
6. A Jira risk dashboard for AI risks, by 24 April 2026.

Follow-up 8 May 2026: SC-1 asked where "non-public" ends (task titles, statuses, metrics versus source code). No answer in that thread. Decision trace: `~/knowledge-base/simpl/meetings/20260330_Weekly internal.md` ("Allow AI tool usage with conditions").

**SC5 Terms of Reference (1 October 2025)**, `~/knowledge-base/inbox/20261007_Simpl_SC5_Terms of Reference_20251001.md` (around line 695 to 722). Same clause in contract form: specify per task the AI tools, the added value and the risks; "The final decision on whether the use of AI will be permitted will be taken by the contracting authority during the project inception phase"; acknowledgement line; "only permitted to the extent that contractor can guarantee that there is no infringement of copyright"; "last-human-eye"; breach lets the contracting authority "revoke the possibility of using such tools". This builds on framework contract CNECT/2022/OP/0132.

| Requirement | Gate |
|---|---|
| List tools per deliverable | **Covered**: providers and models are in the run report "AI use" section. |
| Only public data | **Covered**: data level 1 is the only level open to external providers. |
| Corporate accounts | **Covered**: `account: corporate`, personal refused. |
| No IP obligations that conflict with the licence (EUPL) | **Missing as a check.** Only a declaration. No licence scan or snippet-provenance check. |
| Last human eye | **Covered** as a recorded field. |
| Acknowledgement line | **Covered**: engine writes it. |
| Keep documentation for contract plus guarantee period | **Partly.** Run reports exist; no stated retention. |
| Written AI risk assessment and Jira risk dashboard | **Missing.** The gate has a `rationale`, not a per-deliverable risk and mitigation list. |
| Prior approval by the contracting authority | **Partly.** `confirmed_by` exists but is only required for high-risk or level 3. Missing: a named contracting-authority approval reference at level 1 and 2. |
| Documents: AI only for text and data mining | **Missing.** The factory writes specs and reports with AI. Check whether factory documents count as "document deliverables". |

### 2.4 Interoperable Europe, EUPL, code.europa.eu

- The EUPL is the default licence for Commission software under Decision C(2021) 8759 [snippet via Interoperable Europe EUPL pages, https://interoperable-europe.ec.europa.eu/collection/eupl].
- **[not found]** Any official EUPL FAQ or Joinup position on AI-generated code, copyrightability of AI output, or how to license it. Only user forum threads, for example "Copyright: time to update law on computer program protection?" (May 2025), https://interoperable-europe.ec.europa.eu/collection/eupl/discussions [snippet].
- **[not found]** A code.europa.eu or EC OSPO policy on AI contributions.

Gate: **missing**. The factory assumes EUPL output. Open points: is AI-generated code a "copyrighted Work" the EU can license; how to treat third-party snippets reproduced by a model.

### 2.5 Public procurement: EU model contractual clauses for AI (MCC-AI) [snippet]

- Updated by the Community of Practice on Public Procurement of AI, 5 March 2025. Two versions: high-risk and "MCC-AI-Light" for non-high-risk systems. Non-binding. They "do not contain any conditions concerning intellectual property". https://public-buyers-community.ec.europa.eu/communities/procurement-ai/resources/updated-eu-ai-model-contractual-clauses
- They are for **buying an AI system**, not for a contractor **using** AI to write code. Not a direct fit.

Gate: not applicable today. Relevant only if the factory itself is procured as an AI system.

## 3. Other EU institutions and bodies

### 3.1 eu-LISA, "Generative AI in Software Development", Technology Monitoring Report (2026) [read]

URL: https://www.eulisa.europa.eu/sites/default/files/documents/eu-lisa_tmr_genai-for-coding.pdf. Date: not printed in the text I extracted; the PDF metadata says last modified 6 July 2026 and it cites sources up to February 2026. Not a binding rule, but the only EU-body document on coding assistants I found. It names Claude Code.

Key wording:

- "AI-generated code should be subjected to mandatory code review using code quality tools and static code analysis tools (e.g. SonarQube), and to a security-focused review targeting common AI failure modes (e.g. hard-coded secrets)."
- "Software composition analysis tools (e.g. (...) OWASP dependency-check) can help identify outdated or vulnerable dependencies (e.g. non-existing packages)."
- Input layer: "Verify that terms of service explicitly prohibit telemetry / logging data for use in model training"; "Use providers offering EU data residency or sovereign cloud"; local isolated deployment as the strongest option.
- Agent layer: "Run agentic tools in fully sandboxed cloud environments"; "Vet MCP servers: enforce access controls (...)".
- Conclusion: "ultimately, human beings bearing responsibility for the security and performance of code will need to decide whether AI tools can be trusted"; a "robust cost-benefit analysis needs to be performed".

| Recommendation | Gate |
|---|---|
| Mandatory static analysis and security review of AI code | **Missing in the gate.** Check whether factory steps already run SAST; if so, make the gate require it. |
| SCA for hallucinated or vulnerable packages | **Missing.** |
| Provider terms: no training on prompts, EU residency | **Partly**: "corporate account" implies it, but the allow-list does not record the terms checked. |
| Sandboxed agents, MCP vetting | **Missing.** No gate field for where agents run or which MCP servers are allowed. |
| Human decides | **Covered** (last human eye). |

### 3.2 EDPS, revised Orientations on generative AI (28 October 2025) [snippet]

https://www.edps.europa.eu/system/files/2025-10/25-10_28_revised_genai_orientations_en.pdf. For EU institutions under Regulation 2018/1725. Version 2, about 40 pages, with a compliance checklist. Data protection focus, not code. Not read in full.

Gate: **covered in spirit** by level 3 (personal data). Missing: a pointer to a DPO or record of processing when personal data enters a run.

### 3.3 Parliament, Council, ENISA, CERT-EU, EUIPO, Court of Auditors [not found]

No public guidance on AI coding assistants or AI-generated code found within the search budget. EUIPO and the Parliament have published on AI and copyright in general (not checked this session). Mark as an open gap, not as "none exists".

## 4. EU rules that touch it

| Rule | What it says for AI-written code | Source and status | Gate |
|---|---|---|---|
| AI Act Art. 4, AI literacy | Providers and deployers must ensure staff have sufficient AI literacy. Applies from 2 February 2025. | General knowledge, not re-checked this session. | **Missing**: no field for who in the team is trained. |
| AI Act Art. 50, transparency | Marking of synthetic content by providers (50(2)); deployer disclosure for deepfakes and for text published to inform the public on matters of public interest (50(4)). Source code is not an obvious case. Final Code of Practice published 10 June 2026; Commission assessment 9 July 2026. Obligations from 2 August 2026; secondary sources say the Digital Omnibus moves 50(2) for providers to 2 December 2026. | https://digital-strategy.ec.europa.eu/en/news/commission-publishes-code-practice-marking-and-labelling-ai-generated-content [snippet]; Omnibus date unverified. | **Covered more than required**: the acknowledgement line already labels AI use. |
| AI Act tiers | The system built is classified, not the tool used. | Factory README. | **Covered**: `ai_act_tier`. |
| Cyber Resilience Act (Reg. 2024/2847) | No AI-specific text found. It applies to the product whoever wrote the code: secure by design, vulnerability handling, SBOM, due diligence on components (Art. 13(5)). Reporting from 11 September 2026, most duties from 11 December 2027. Commission CRA guidance 27 July 2026. | https://www.orrick.com/fr-FR/Insights/2026/09/EU-Cyber-Resilience-Act-New-Guidance-Clarifies-Scope-Reporting [snippet]. | **Missing**: no SBOM or dependency due diligence in the gate. Matters if Simpl-Open or EIRA software is placed on the market by a manufacturer; Commission-run software may be out of scope (not checked). |
| Product Liability Directive (Dir. 2024/2853) | Software is a product; transposition deadline 9 December 2026. No AI-code clause. | General knowledge, not verified this session. | Not a gate item. Note for the report: liability attaches to the product, not to how the code was written. |
| Copyright of AI output | No EU text settles whether AI-generated code is protected. | [not found] official position. | **Missing**: a stated position in the factory on what the EUPL covers. |

## 5. National public-sector guidance (member states)

### 5.1 ANSSI (France) and BSI (Germany), "AI Coding Assistants", 4 October 2024 [read]

Page: https://cyber.gouv.fr/en/publications/jointly-led-international-publications/ai-coding-assistants/. PDF: https://allianz-fuer-cybersicherheit.de/SharedDocs/Downloads/EN/BSI/KI/ANSSI_BSI_AI_Coding_Assistants.pdf

Key wording:

- "AI coding assistants are no substitute for experienced developers. An unrestrained use of the tools can have severe security implications."
- "A systematic risk analysis should be performed before introducing AI tools (including an assessment of the trustworthiness of providers and involved third-parties)."
- "Gain in productivity of development teams must be compensated by appropriate scaling measures in quality assurance teams (AppSec, DevSecOps)."
- "Generated source code should generally be checked and reproduced by the developers."
- "The use of uncontrolled access to coding assistants (e.g. through private accounts of employees) in the cloud should be prohibited for business software development."
- "Employees must have clear guidelines on which tools they can use with what data for what purposes."
- "Automatic function tests should be employed." Automated vulnerability scanners or "source code critics" can reduce the risk.
- "It might be beneficial to flag AI generated code blocks and to document the used AI tools."
- Packages: "Unknown libraries should be checked for plausibility"; whitelisting of permitted packages.
- Prompt injection: providers of IDE plugins "should clearly communicate which information can end up in the" model context.

| Recommendation | Gate |
|---|---|
| No private accounts | **Covered**. |
| Which tools with which data | **Covered**: data levels and allow-list. |
| Provider trustworthiness assessment | **Partly**: allow-list exists; no recorded assessment per provider. |
| Scale QA with productivity | **Missing** as a gate item (factory has suites and a second-agent review; in the experiment no human QA scaling). |
| Developers check and reproduce code | **Partly**: last human eye; the README says in the experiment agents check agents. This is the biggest gap against ANSSI/BSI. |
| Automated tests, vulnerability scanners | Tests **covered** by the factory pipeline; scanners **missing** from the gate. |
| Flag AI code blocks, document tools | Tools **covered**; per-block flagging **missing** (the whole output is AI, so a per-file header would do). |
| Package whitelisting, plausibility | **Missing**. |

### 5.2 Netherlands [snippet]

- Government-wide position on generative AI, 22 April 2025, replacing the December 2023 interim position: https://www.rijksoverheid.nl/actueel/nieuws/2025/04/22/overheid-verruimt-standpunt-inzet-generatieve-ai. Conditions on development, procurement and use; no consumer terms; preference for open source and EU partners.
- "Guide Generative AI", 18 September 2025: https://www.rijksoverheid.nl/documenten/2025/09/18/guide-generative-ai. Content not read.
- [not found] Dutch rules specific to coding assistants.

Gate: no-consumer-terms is **covered** (corporate account). EU-partner preference is **partly** covered (levels 2 and 3 push to internal or EU models; level 1 allows US providers).

## 6. Gaps for the factory, in order

1. **No public AI@EC risk-level text and no DIGIT coding rule.** The four levels stay provisional. Ask at DIGIT for the AI@EC risk page, the cleared-services list and the software IP FAQ.
2. **Licence and provenance check of generated code** (CNECT condition 4, staff rule 4, SC5 ToR copyright clause). Today only declared.
3. **Security tooling as a gate condition**: SAST, secret scan, SCA for hallucinated packages, package allow-list (eu-LISA, ANSSI/BSI).
4. **Agent containment**: where agents run, which MCP servers and web tools are allowed (eu-LISA). The gate covers "no web tools" at levels 2 and 3 only.
5. **Human review that is more than a field.** ANSSI/BSI want developers to check and reproduce code; the experiment lets agents check agents. Already decided as "person later"; the report should say this is the main gap against national guidance.
6. **Contracting-authority approval and risk register** per deliverable (CNECT mail, SC5 ToR). Add an approval reference at every level and a risk list in the run report.
7. **Internal-first justification** (staff rule 1): record why an external provider was used at level 1.
8. **AI literacy** (AI Act Art. 4) and **retention period** of run records.
9. **CRA readiness**: SBOM per build, if the output is ever placed on the market.

## 7. Not verified

- The full July 2025 staff guidelines beyond rule 4 (KB copy ends there).
- Exact publication date of the eu-LISA report.
- Digital Omnibus change to Art. 50(2) dates.
- AI Act Art. 4 date and PLD transposition date (general knowledge).
- Absence of guidance from Parliament, Council, ENISA, CERT-EU, EUIPO and the Court of Auditors: only "not found in about 11 searches", not proven.
