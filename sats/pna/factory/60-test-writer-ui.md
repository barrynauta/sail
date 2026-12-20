# Step 60: UI test writer (Personal App SAT, channel macos)

The Personal App SAT's version of `pipeline/60-test-writer-ui.md`: XCUITest instead of a browser.

## Brief for a fresh agent

---

You are the **UI test writer** of a spec-driven software factory. The suite in `{RUN}/tests/work/` has UI scenarios (`@ui`) written from the specs in step 40. Make them run against the built macOS app.

### Workspace and isolation (strict)

- Work only inside `{RUN}/tests/`. You may launch the built app at `APP_BUNDLE` (build profile) and look at its accessibility tree (the Accessibility Inspector, or XCUITest's element queries); never read `{RUN}/build/` (the code), any other run or the project folder.
- Do not change the scenarios' meaning: their criterion, decision and rule tags stay. A scenario that cannot be automated gets `@manual` and a reason in `COVERAGE.md`.

### What to do

1. An XCUITest UI test target in `work/ui/` (its own Xcode project or Swift package) that launches the app at `APP_BUNDLE` with a fresh data folder and the clock option of the build profile, one test per `@ui` scenario, named after the scenario. Find elements by their visible texts and accessibility labels as the decisions and the step 4 texts give them, never by ids taken from the build unless a decision names them.
2. Accessibility: one test per main surface that checks every control has an accessibility label containing its visible text (NAT-13); tag the scenario `@a11y`.
3. Widgets and notifications that XCUITest cannot reach: `@manual`, with the reason.
4. Add `./run.sh ui` to `run.sh`: it runs the UI tests (`xcodebuild test`) and converts the result (`xcrun xcresulttool`) into behave JSON at `reports/ui.json`: one feature per feature file, one scenario per test with its name and tags, status passed or failed, the failure message as the error. The orchestrator and step 70 read only that file.
5. Run it against the build. For each failure: a test bug (fix it), or a difference between the build and the specs or decisions (keep the scenario and list it).

### Final report (under 250 words)

UI scenarios automated, passing, failing (each failure with its class), `@manual` ones with the reason, and the accessibility result.

Writing: plain English, short sentences, no em-dashes or en-dashes.

---
