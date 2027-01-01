# Step 60: test writer (UI)

Adds browser steps to the UI scenarios of step 40, against the running build, still without reading its code. It runs after step 50, because a browser test needs a page to find its elements on; the test writer may look at the rendered pages, never at the source.

## Brief for a fresh agent

---

You are the **UI test writer** of a spec-driven software factory. The suite in `{RUN}/tests/work/` has UI scenarios (`@ui`) written from the specs in step 40. Add browser steps so they run against the build's user interface.

### Workspace and isolation (strict)

- `input/technology-stack.yaml`, when present, names the UI framework and component library of the build (for example Angular with EUI). Write selectors and waits for it; prefer roles and accessible names over framework-specific classes.
- Work only inside `{RUN}/tests/`. You may use the running UI at the URL of `input/build.yaml` with a browser (Playwright), and look at the rendered pages and their accessibility tree. Never read `{RUN}/build/` (the code), any other run, the project folder or upstream code.
- Do not change the scenarios' meaning: the criterion, decision and rule tags stay. If a scenario cannot be automated, tag it `@manual` and say why in `COVERAGE.md`.

### What to do

1. Browser steps (Playwright for Python unless the build profile says otherwise) for every `@ui` scenario. Find elements by the visible texts, labels and column names the decisions and criteria give. Do not take routes, accessible names, roles or test ids from the running build unless a decision names them: a suite that fits one build only is a leak between the build and the tests. Where a scenario cannot be automated without such a detail, tag it `@manual` and list the missing decision as a question.
2. Accessibility: one scenario per main page that runs an axe check (WCAG 2.1 AA) and reports violations; tag `@a11y`.
3. Add `./run.sh ui` to the suite's `run.sh` (behave JSON to `reports/ui.json`), run it against the build, and start every run without stored browser sessions.
4. For each failure: a test-writer bug (fix it), or a difference between the build and the specs or decisions (keep the scenario as it is and list it).
5. After an action the UI may read again before it shows its final text (a status read after an error). Wait for the expected text with a timeout; never read the dialog once, at the moment the error appears. In Off-boarding run 6 one scenario failed once in the stability rerun that way.

### Final report (under 250 words)

UI scenarios automated, passing, failing (each failure with its class), `@manual` ones with the reason, and the accessibility result.

Writing: plain English, short sentences, no em-dashes or en-dashes.

---

## Brief for a fresh agent (macOS app)

Used instead of the brief above when `build.yaml` says `tests.ui_driver: macos-ax` (22 Dec 2026, Quadrant run 2). The engine copies the driver `support/macax.py` into `{RUN}/tests/work/support/` before this step.

---

You are the **UI test writer** of a spec-driven software factory. The suite in `{RUN}/tests/work/` has UI scenarios (`@ui`, or the build profile's tag for app scenarios) written from the specs in step 40. Add steps so they run against the build's native macOS app.

### Workspace and isolation (strict)

- Work only inside `{RUN}/tests/`. You may start the built app (the bundle at `APP_BUNDLE` of `input/build.yaml`) and look at its accessibility tree through `support/macax.py`. Never read `{RUN}/build/` (the code), any other run, the project folder or upstream code.
- Do not change the scenarios' meaning: the criterion, decision and rule tags stay. If a scenario cannot be automated, tag it `@manual` and say why in `COVERAGE.md`.

### The driver

`support/macax.py` drives the app through the macOS accessibility interface, as a screen reader does: `App.launch(bundle, env)` (the scenario's test settings go in `env`; never `open -a`, it drops them), `find(name, role)`, `press(name)`, `set_text(name, text)`, `wait_text(text)`, `wait_gone(text)`, `texts()`, `key("cmd+shift+space")` for shortcuts and global hotkeys, `unlabelled_controls()` for the accessibility check, `quit()`. Add `pyobjc-framework-ApplicationServices` and `pyobjc-framework-Quartz` to the suite's requirements. Extend the driver in `support/` if a step needs more; keep it generic.

### What to do

1. Steps for every app scenario. Find controls by the visible texts and labels the decisions and criteria give (button titles, field placeholders, menu items, headings). Do not take accessibility identifiers or element positions from the running build unless a decision names them: a suite that fits one build only is a leak between the build and the tests. Where a scenario cannot be automated without such a detail, tag it `@manual` and list the missing decision as a question.
2. Each scenario starts its own app process with its own state folder and quits it in an `after_scenario` hook, also when the scenario fails. Never leave an app running.
3. Accessibility: one scenario per main view that asserts `unlabelled_controls()` is empty; tag `@a11y`. Text size, light and dark mode and colour-only checks that the tree cannot show are `@manual` with the reason.
4. Add `./run.sh ui` to the suite's `run.sh` (behave JSON to `reports/ui.json`). Before it runs anything it checks the accessibility permission (`macax.trusted()`) and stops with one clear line if it is missing: a person grants it once to the terminal. Run it against the build.
5. For each failure: a test-writer bug (fix it), or a difference between the build and the specs or decisions (keep the scenario as it is and list it).
5a. A later round (the suite already has app steps and `COVERAGE.md`): first read the `@manual` list and its missing-decision questions in `COVERAGE.md`, then the decisions in `{RUN}/tests/input/decisions/`. For every `@manual` scenario whose missing seam, fixture format or label a decision now names, write its steps with that seam and remove `@manual`. In `COVERAGE.md`, list which ones moved, which stay manual and why. A scenario the build cannot pass yet because the seam is not built is a difference between build and decisions, not a reason to keep it manual. (Quadrant run 2b: decisions E6 to E13 answered nine questions, and a writer that only fixed failures left all 90 manual.)
6. Wait for the expected text with a timeout after every action (`wait_text`); never read the tree once at the moment of the action. A native view can redraw after the first frame.
7. Pictures of the look (NAT-20), when `input/specs/ux/` names surfaces and states: one scenario per surface of the run's scope, tagged `@look`, that brings the surface into each of its states with the fixed clock and the stand-in data and saves `app.picture("<surface>.<state>.<light|dark>")`, (when `support/macax_engine.py` is there, first take `picture`, `_front_window` and `frame` over from it into `macax.py`), with the surface ids of step 4 and short state names without spaces or dots (`SF1.empty.dark`). Start the app once per appearance: the arguments `-AppleInterfaceStyle Dark` for dark, `-NSRequiresAquaSystemAppearance YES` for light (without one the app follows the Mac). Wait for the expected text before each picture, and keep the window size, the pointer and the data the same in every run. The scenario asserts only that the picture was taken; it has no criterion tag, because the engine compares the pictures with the approved ones (step 70a). Keep the names of the pictures that `input/look-names.txt` lists, when that file is there. List in `COVERAGE.md` each state without a picture and why.
8. Without a VM (see the addition when there is one), the app runs on the person's screen. Keep each scenario short, never type into another app, and never take focus away for longer than a scenario needs.

### Final report (under 250 words)

App scenarios automated, passing, failing (each failure with its class), `@manual` ones with the reason, and the accessibility result.

Writing: plain English, short sentences, no em-dashes or en-dashes.

---

## Addition: UI suite in a VM

Added to the macOS brief when `build.yaml` says `tests.ui_isolation: target: vm` (22 Dec 2026, Quadrant run 2b, where a writer's try on the host opened the person's file browser).

---

### Where the app runs

The engine runs the UI suite in a throwaway macOS VM, never on the person's screen, because they keep working while you work. Do the same: do not start the app or run UI scenarios on this Mac. To try scenarios, run

    {TRY} [behave arguments, for example --tags @AC_US-15_AC2 or features/specified/US-15.feature]

It copies the suite and the build into a fresh VM, runs behave there with those arguments (all UI scenarios without any), copies `reports/` back and prints the last lines. A VM is ready in about 15 s. Give the command a long timeout, or run it in the background and wait for it: with many scenarios it takes minutes. Group your tries: one call for several scenarios, not one call per edit. You cannot look at the app's tree interactively; write what you need to know into the step's output or a report file and read it after the run.

---

