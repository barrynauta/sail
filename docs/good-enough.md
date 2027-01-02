# Good enough, patch and extend

When a run is done, and how later work builds on an accepted build. Back to the [README](../README.md).

## Principle: the code is disposable

In spec-driven development the specifications, the decisions, the rules and the tests are what people maintain. The code is generated from them and can be thrown away and generated again. A change starts in a specification or a decision, never in the code.

What this means for the factory:

- **The assets to keep healthy** are the specifications, decisions, glossary, rules and the test suite. Their quality decides the quality of every future build.
- **The build is judged at its boundaries**: the API, the UI, the events, and the quality targets (performance, limits, security, resources). Its internal structure is not judged for its own sake (see [`guidelines/excluded.md`](../guidelines/excluded.md) for why there are no design pattern rules).
- **Regenerating must be cheap and safe**, as cheap as patching. That needs one command for a whole run, a strong suite as the safety net, and repeatable results.

What is not disposable:

- **Stored data** and the way it moves from one version to the next. A new build must read the data of the old one.
- **Published contracts.** A regenerated build keeps the contract, or the change follows the versioning rules (MACH-05, MSV-11).
- **Urgent security fixes.** Until regenerating is as fast as patching, a fix may go into the build first; the specification or decision follows, so the next build keeps it.
- **An accepted build within a cycle.** Generating again is not yet repeatable: a new build brings old bugs back and new ones in. So within a cycle, an accepted build is the baseline and fixes are patches on it. Generate again when the specification changes (next section).

## Good enough: when a run is done (10 December 2026)

The factory ran in circles. Every round added a check, every check found something, and any single finding blocked the run, so every run ended with new blockers. Off-boarding run 6 passed 306 of 306 scenarios; run 7 added coverage and "failed" on new findings. Onboarding runs 4, 5 and 6 each ended on a different blocker. The fix is one fixed definition and a stop rule, as in a normal release with release notes.

**Definition.** A run is good enough when three measured checks hold:

1. No earlier bug comes back: every regression test passes, unless a person marked that bug as minor.
2. Fuzzing causes no server error.
3. At least 90 % of the tested criteria pass all their tests.

Everything else goes on the known-issues list, which every run gets, and never decides: technology stack, coverage, accessibility, scans, design review, unstable scenarios, failed scenarios below the 90 % line, and questions for the owners. The verdict has two values, GOOD ENOUGH or NOT GOOD ENOUGH, written by `pipeline/acceptance.py` to `report/acceptance.md`. A third, CANNOT VERIFY, is ready for the next cycle (25 Dec 2026): no blocking check failed, but a blocking check has no result, or fewer than half of the live criteria have a scenario. A check whose step the SAT skips on purpose (fuzzing for a personal app) is not applicable, not missing. In the current cycle the report only names what would make a run CANNOT VERIFY; it decides once a new cycle sets `acceptance.cannot_verify: true`. The idea is from QA.tech's "Past the Bottleneck" (second edition, December 2026): a verdict that says a change could not be verified is worth more than a green tick that covers the same gap. The report also says who made the build: "factory alone", or "factory plus operator" with the number of hand fixes, their kind and how many the factory has taken over since (a specification, the engine, a check or a prompt now catches them). Hand fixes are allowed and never decide; the count shows whether the factory needs fewer of them run after run. They are listed in `report/OPERATOR-PATCH.md` (or `HAND-FIXES.md`) and counted by [`operator_fixes.py`](../pipeline/operator_fixes.py).

**Rules around it.**

- **One bar per cycle.** The definition and its numbers are frozen when a cycle starts (`acceptance` in build.yaml). A new check is reported only, for the whole cycle; it can join the three in the next cycle, by a person's decision.
- **When a cycle starts.** A new cycle starts with a new release of the specifications, or by a decision of the AI team, for example to make an observed check blocking. Not by the calendar. `acceptance.cycle` records the date the current bar was frozen; the cycle of 10 December 2026 is still running.
- **Four kinds of failure, four routes.** A build bug is fixed and becomes a regression (column `Severity` in REGRESSIONS.md: blocker, major or minor; none means major; only a person sets minor). A test bug is fixed in the suite, with no new build. A spec gap goes to the owners. An environment fault is noted.
- **Patch, do not regenerate.** A good enough build is the baseline of the cycle. `./factory baseline <component> <baseline-run> <new-run>` copies it, and `./factory run <component> <new-run> --from stack` runs one fix round and the checks again. Generate from scratch only when the specification changes.
- **Extend an accepted build (22 December 2026).** When the scope grows but the accepted part stays (Quadrant: the app on top of a frozen core and CLI), `./factory extend <component> <base-run> <new-run>` prepares a new run from the current specs, decisions and build profile, and copies the GOOD ENOUGH build and its suite into it (without the suite results). The writers keep what is there, add the new scope, change a part named in `build.yaml` `scope.frozen` only where a story in scope needs it, and list those changes in `EXTEND-NOTES.md`. Then `./factory run <component> <new-run> --from write`; the old scenarios run again, so a regression shows.
- **Native macOS apps in step 60 (22 December 2026).** With `tests.ui_driver: macos-ax` in `build.yaml`, the UI test writer drives the app through the macOS accessibility interface instead of a browser: [`pipeline/support/macax.py`](../pipeline/support/macax.py) starts the app with the scenario's settings, finds controls by their visible names, presses, types, waits for text and checks that every control has a label. The terminal that runs the suite needs Accessibility permission, granted once by a person.
- **Stop rule.** At most 2 patch rounds per cycle. After that a person decides: take the build with its known issues, or escalate the blocker. There is no third round.
- **Good enough comes before a release (2 January 2027).** A release owner approves only a build with the verdict GOOD ENOUGH (step 90c). The trial install of step 90b may run on any build, is observed only, and never changes the verdict.
- **Good enough is not done.** Good enough is the bar for a run. Done is what the project's Definition of Done says (next section); the report maps every run to it.
- **For a replacement, compare with upstream too:** the same tests on both. Onboarding run 6 passes 431 of 436 API scenarios, upstream 3.0.4 passes 217.

First baselines, judged on 10 December 2026: Off-boarding run 7, Onboarding run 6 and Schema Manager run 2 are GOOD ENOUGH. Schema Manager is close to the line (91.0 % of the tested criteria). Off-boarding run 8 (13 December 2026) meets every check, blocking and observed (208 of 208 criteria, 0 unstable, stack 46 of 46, held-out 54 of 54), as factory plus operator: 13 hand fixes, 2 of them taken over by the factory. Schema Manager run 3 (13 December 2026) passes 183 of 183 tested criteria, 0 unstable, stack 43 of 43, interfaces 0 errors, as factory plus operator: 5 hand fixes, 1 taken over. Its fix round first lowered the criteria from 161 to 148 (an `aria-label` broke the suite's row lookup), and nothing in the engine stopped that yet: a fix round that lowers the passing criteria should be flagged or rolled back.
