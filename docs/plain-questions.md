# Plain questions

Back to the [README](../README.md).

## Plain questions (beginner's mind review, 9 December 2026)

The questions a newcomer to testing would ask on the first day, answered honestly, with Barry's decisions of 9 December 2026. The line between the experiment and later is deliberate: in the experiment agents may check agents where the code is disposable; beyond it a person reads the tests and all of the code. Spec gaps are fixed in the specification first; a coding bug is fixed and keeps its test.

| # | Question | Answer today | Proposed fix | Status |
|---|---|---|---|---|
| 1 | Does every bug get a test? | Yes for coding bugs, since 9 Dec 2026: the component's `regressions/` register, taken into every suite (steps 40, 45, 70). Spec gaps go to a decision. | Done | done |
| 2 | Does an old bug that comes back stop the release? | Yes, since 9 Dec 2026: `verify.py` lists a failing regression, or a live one without a scenario (exit 3), and `acceptance.py` decides by its severity: blocker and major stop the run, minor does not (since 10 Dec 2026). The run still gets its report. | Only a person lifts it: a decision with status `approved` or `confirmed`, named in `Retired by` of the register | done |
| 3 | Does someone check the tests themselves, not only whether they pass? | In the experiment: a second agent reviews the suite (step 45), which is enough for now (Barry, 9 Dec 2026). | Beyond the experiment: a person reads the tests (human in the loop, always) | decided: agent now, person later |
| 4 | Does the generated code run anywhere outside the factory? | Only off-boarding, on the full Simpl stack (49 of 49 smoke). Vocabulary Manager and Onboarding ran only against their stubs, and Onboarding's suite against upstream. | Every accepted build runs once on a real stack before it is called done, with the smoke results in the run report (agreed 9 Dec 2026) | agreed, to build |
| 5 | Are the results stable, or do some tests pass one time and fail the next? | Since 9 Dec 2026: step `rerun` runs the API and UI suites a second time on the same build (`reports/rerun/`); `verify.py` counts a scenario whose result changed as unstable and failed, and lists it. Off with `tests.rerun: false` in build.yaml. | Done | done |
| 6 | Can someone else repeat a run and get the same result? | The inputs are frozen and recorded (`SOURCES.json`, `RUN.json`). The code differs per run, and that is the point: the code is disposable; the specifications, the tests and the output are what matter (Barry, 9 Dec 2026). | The claim is "same inputs, same tests pass", not "same code" | decided |
| 7 | Who reads the generated code? | In the experiment nobody needs to: the code is disposable (question 6); an agent reviews the design (70c). | Beyond the experiment: a person reads all of the code, and a dedicated security scan runs on it. Human in the loop, always (Barry, 9 Dec 2026) | decided: not in the experiment, always later |
