# Library loans: deployment check (step 8)

Written by the step 90 agent of the factory (`pipeline/90-deploy.md`), checked by the release owner. The agent installed the release in a clean environment with the guide alone. Every command is in INSTALL-LOG.md.

Release: <version>, run <run id>, manifest SHA-256 <digest>. Environment: <kind and version>. Known differences with the real target: <list, or none known>.

| # | Check | Result | Evidence |
|---|---|---|---|
| 1 | Digests match the manifest | passed | INSTALL-LOG 1 |
| 2 | Install with the guide alone | failed | INSTALL-LOG 4: the guide does not name the database secret |
| 3 | Configuration | passed | INSTALL-LOG 6 |
| 4 | Smoke test | passed | INSTALL-LOG 7 to 9 |
| 5 | Restart | passed | INSTALL-LOG 10 |
| 6 | Upgrade with data | not applicable | first release |
| 7 | Rollback with data | not applicable | first release |
| 8 | Uninstall | cannot verify | the environment ran out of disk |

Results: passed, failed, not applicable, cannot verify.

## Findings

| # | Finding | Cause | Goes to |
|---|---|---|---|
| Y1 | The operator guide does not say that the database secret must exist before the install | guide | step 7 |

Causes: guide, package, build, environment, unknown.

## Release owner

| Decision | Name | Date | Manifest SHA-256 | Note |
|---|---|---|---|---|
| | | | | approved, or returned with the rows to fix |
