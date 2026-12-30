# Running it beyond an experiment, and AI risk

Back to the [README](../README.md).

## Running it beyond an experiment

Today the factory runs on one laptop, with one AI vendor for both writers. To run it for a programme, it needs:

| Layer | What | Why |
|---|---|---|
| Sandbox | A machine of its own: command line, admin rights inside the sandbox only, installs through a package mirror or allowlist, Docker | The agents install, build and test by themselves |
| Model per role | A small model for extraction (a local one only for input that is not public), the strongest coding model for the code writer, a different model family for the test writer | Each role needs a different model; checks stay independent |
| Model access | An API, not a chat page; EU-located at least, EU-managed for production | Runs repeat without a person copying input and answers |
| Gateway | One entry point in front of all models | Keys, budgets, logs and routing in one place |
| Computing power | Sandbox: about 8 to 16 cores, 32 to 64 GB memory, 200 GB disk, no GPU. Own models: about one GPU for a small model, 2 to 4 for a large coding model, a full 8-GPU server for the largest open models | Rough sizes, to check with the host |
| Records | Every run logged: inputs, model, settings, cost, results (`RUN.json`, and every step in detail in `report/RUNLOG.jsonl`) | Repeatable and auditable |

The sandbox is thrown away and rebuilt from a script, holds no secrets, and reaches only the model API, the Git platform and the package mirror.

### Team size: why a few experts, not a big team

SAIL is run by a small team of experts, with AI doing the volume work. Two well-known findings support the small-team half of that model. Brooks (*The Mythical Man-Month*, 1975) showed that communication paths grow as n(n-1)/2, so every extra person adds coordination work. Putnam's software equation (*IEEE Transactions on Software Engineering*, 1978; the SLIM model of QSM) shows that compressing a schedule with more people raises the effort by roughly the fourth power, and that below a minimum time no number of people delivers. QSM's team-size studies of completed projects found that large teams finish only slightly sooner than small ones, at several times the effort and with more defects; teams of about 3 to 7 people did best.

This data comes from development before AI. It supports keeping the team small; it proves nothing yet about how much AI adds. SAIL can measure that itself: `RUN.json` records the cost and duration of every run, and over time these records form a reference class to compare against the traditional figures.

### AI risk, set in the governance layer and checked per run

The AI risk classification belongs to the governance ring, not to a component: it is set once by the people who own governance, in the project's `governance/ai-risk.yaml`, and every component inherits it. A component may only make it stricter in its `build.yaml` (`ai_risk`, for example a higher `data_level` for a run fed with Jira content); a looser value is refused. `project.yaml` `ai_risk` is read as the governance value when the file is absent.

```yaml
# governance/ai-risk.yaml
ai_risk:
  ai_act_tier: minimal   # the EU AI Act tier of the system built: prohibited, high-risk, limited, minimal
  data_level: 1          # what the run feeds to AI: 1 PA, 2 Commission use, 3 SNC, 4 EU classified
  rationale: why these two values
  confirmed_by: the person who checked it
  account: corporate     # corporate accounts, not personal ones (Commission work)
```

The gate of step 30b ([`pipeline/ai_risk.py`](../pipeline/ai_risk.py), called by [`check_gate.py`](../pipeline/check_gate.py)) and `run.py`, before any step, refuse the run when the governance declaration is missing or a component loosens it, the tier is prohibited, the data level is 4, a high-risk tier or level 3 has no `confirmed_by`, the account is personal without a recorded exception (Commission work), or a model, provider or tool in `build.yaml` is not allowed at the declared level. The allow-list is [`guidelines/ai-risk.yaml`](../guidelines/ai-risk.yaml); a project can override it.

**Two types of work.** SAIL started with Commission work, but it is not limited to it. A project says once, in the same file, what it is; a project that says nothing is Commission work, so nothing gets looser by accident, and a component cannot change it.

| | `work: commission` (default) | `work: personal` |
|---|---|---|
| Account | corporate, or a recorded `account_exception` | your own |
| What may go to which model | the data levels below | `private_data: false`: any provider of the allow-list; `true`: a local model only, no web tools |
| Line in the report | © European Union, made with AI | made with AI |
| EU AI Act tier, `rationale`, allow-list of models | the same | the same |
| Gates, tests and reviews | the same | the same |

```yaml
# governance/ai-risk.yaml of a personal project
ai_risk:
  work: personal
  ai_act_tier: minimal
  private_data: false    # no private data, passwords or keys go to an agent
  rationale: why
  confirmed_by: the person who checked it
```

Commission material is never personal work: a `data_level` above 1 with `work: personal` is refused.

| Data level | Examples | Providers allowed |
|---|---|---|
| 1 Publicly available (PA) | published specs and code (EUPL), published pages | external with a corporate account, cleared corporate services, Commission internal, local |
| 2 Commission use (CU) | Jira, Confluence, minutes, drafts | corporate services cleared for CU, Commission internal (GPT@EC, Mistral on AI@EC), local; no web tools |
| 3 Sensitive non-classified (SNC) | personal data, unfixed security findings, offers | Commission internal cleared for SNC only (Mistral on AI@EC); no web tools; needs `confirmed_by` |
| 4 EU classified | RESTREINT UE and higher | none: the run is refused |

The four data levels are **provisional, to confirm against the AI@EC risk-level guidance**: they follow the Commission's information markings as the AI@EC Platform documentation uses them (each provider has a `max_level`: GPT@EC up to CU, the Mistral models also SNC), with the Commission's guide for staff on generative AI and CNECT's conditions for a contractor's use of AI (no non-public data in external tools, corporate accounts, a last human eye, an acknowledgement line). A data space component such as a Simpl-Open service is most likely `minimal` under the AI Act: it takes no decisions about natural persons, is not an Annex III use and does not talk to people as an AI. That is a working assumption, not legal advice.

**To do:** obtain the official AI@EC risk-level guidance and which corporate services are cleared for Commission use, then confirm or correct the four data levels and the allow-list in `guidelines/ai-risk.yaml`; until then every gate report marks the classification provisional.

The final report gets an "AI use" section from the engine (not from an agent): the tier, the level, the providers and models, who confirmed it, the last-human-eye note and the acknowledgement line, for example `© European Union 2026. Some content was created using Claude Code (Anthropic, models sonnet).` Tests: [`pipeline/test_ai_risk.py`](../pipeline/test_ai_risk.py).
