# Walkthrough: the end of step 1 (Personal App SAT)

For the session that runs the skill, with the user. It comes after the requirements have been validated and before step 1 is approved, so before the architecture starts. It finds what a review of the text cannot: what the user does without thinking and nobody wrote down. It takes the user about 15 minutes, and a few minutes for the second look.

## Prepare

1. Make a rough clickable mock-up in `{PROCESS}/04-ux-ui/mockups/` that can play every situation of `01-requirements/SITUATIONS.md`. One HTML file is enough, with made-up data only. For a command line: a script or a page that answers the commands of the situation. Do not polish it: step 4 designs the real thing.
2. Play each situation yourself first, by script where possible, so that an error in the mock-up is not taken for a finding.
3. Where the requirements leave something out, the mock-up leaves it out too. Never fill a gap silently: the gap is what you want to find.

## Walk

4. Give the user one situation at a time, as a task in their own words, never as steps ("the insurance letter has to go to your house folder", not "drag it to the sidebar").
5. Ask them to think aloud. Do not help, hint or explain before they have tried.
6. Write down every hesitation, wrong turn, "I expected" and "what is this?", in `{PROCESS}/01-requirements/WALKTHROUGH.md` (template `{ENGINE}/sats/pna/templates/01-walkthrough.md`), ids H1, H2, ... Write down what worked well too.
7. Something that only the mock-up does wrong is marked as such; it is no finding about the requirements.
8. At the end, ask one question about the whole: "What could go without you missing it?" Each answer is a finding, with "leave it out" as the proposal (NAT-21).

## Decide

9. Give each finding the requirement it touches and a proposal: change a requirement, ask a question, or leave it. The user decides on each one. A remark in passing ("fine", "let's continue") is not a decision.
10. The carrier writes the answers into step 1 and into the mock-up.

## Second look

11. Let the user play the same situations once more in the changed mock-up, and click around freely. New findings follow the same way. Record the date in the `Second look` line.
12. Then the step is ready for approval. `health.py --approve 01` refuses while WALKTHROUGH.md is missing, has no second look, or has a finding without a decision. A project that cannot do it says why in lifecycle.yaml: `walkthrough_skipped: "<reason>"`.
