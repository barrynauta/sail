# Requirements and tools

Back to the [README](../README.md).

## Requirements

Python 3.11 or later with PyYAML. Step 70 also uses Schemathesis 4.x for API fuzzing and Trivy for the scans, when installed. Two open-source tools from Aikido, added 17 Dec 2026, both report only until the next cycle:

- **Opengrep** (open fork of Semgrep CE, LGPL 2.1) scans the build next to Semgrep, with a local copy of the open [opengrep-rules](https://github.com/opengrep/opengrep-rules) (`$OPENGREP_RULES`, default `~/src/opengrep-rules`; folders in `security.opengrep_configs`). No registry call, nothing leaves the machine. Its findings are listed as observed and do not enter the cycle comparison. First try on Schema Manager run 3: 18 warnings, none blocking.
- **Safe Chain** (`npm i -g @aikidosec/safe-chain`, then `safe-chain setup-ci`) puts its shims first on the agents' PATH, so every npm, npx, yarn, pnpm and pip install goes through a local proxy that blocks known malware before install scripts run. Tokenless, no build data sent; it downloads the public Aikido malware list, which can be mirrored (`SAFE_CHAIN_MALWARE_LIST_BASE_URL`). Maven is not covered. Off with `security.safe_chain: false`; the log is `report/security/safe-chain-<agent>.log`.

The Aikido cloud platform itself is not used: it runs on AWS in Ireland, EU-located but not EU-managed. Step 10 reads public GitLab projects without a token. The user stories and their acceptance criteria are public too: the Simpl-Open requirements are published on code.europa.eu under [`simpl-open/foundations/requirements`](https://code.europa.eu/simpl/simpl-open/foundations/requirements). `collect_stories.py` reads them from there (`--from-requirements`), without a token or a model. Before they were published, the first runs fetched the stories from the programme's Jira with a personal access token (`JIRA_PAT`) and converted them on a local model through Ollama, so the text did not leave the machine; that mode is kept for a project whose stories are not public (`stories.source: jira` in the manifest). A Jira token is still needed when a manifest lists its stories by a Jira query instead of by key. The *b* parts were written for Claude Code agents; `run.py` calls them through the Claude Code CLI (`claude -p`).
