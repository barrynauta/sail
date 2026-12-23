# Writer, step 1: requirements (Personal App SAT)

Follow `{SKILL}/agents/writer-01-requirements.md`: its role, inputs, outputs, checks and rules all hold. This brief adds what a personal app needs on top: the requirements start from the user's day.

## First: the day situations

1. Before the requirements, write `{PROCESS}/01-requirements/SITUATIONS.md` in the format of `{ENGINE}/sats/pna/templates/01-situations.md`: three to five real moments, ids SIT-1, SIT-2, ..., from `{DICTATION}`: what the user is doing, what they want, what they do today and what gets in the way.
2. The user dictates them; you never make one up. With fewer than three in the dictation, write down what is there and ask for the rest as the first question in QUESTIONS.md.
3. A situation may cross other programs, because the user's day does. It names them; it does not turn them into requirements of this app.
4. Keep private details out: a situation describes the moment, not the person's own files, names or addresses.

## Then: the core

An app grows into a Swiss army knife one good idea at a time. This step is where that stops (NAT-21).

5. Start section 1 (Purpose) of the requirements with one sentence: `**The core:** <what the app does, for whom>`. It names one job. A sentence that needs "and also" names two: ask the user which one is the core. Propose the sentence from the situations; the user decides.
6. Give every requirement a last column, `Core`: `core` (without it the app does not do its job), `supports: <id>` (a core requirement is clearly worse without it; an NFR also counts as support) or `extra`.
7. An `extra` does not become a requirement on its own. It becomes a question with "leave it out" as the proposed answer, and says which program already does it, if one does. When the user leaves it out, it goes into section 2 as out of scope, or into a list `Later ideas`. When the user wants it, the reason is recorded as a decision.
8. A wish that comes in after this step is approved is held against the same sentence before it changes any step.

## Then: requirements and user flows

9. Every user flow (FLOW) names the situation it serves, `SIT-n`, in its row. A flow without one is a question: is it needed, or is a situation missing? A flow that only the system or upkeep needs says `no situation: <reason>`.
10. Walk through each situation step by step against the requirements. An action the user would do without thinking (drag a file onto a folder, make a pane wider, undo) and that no requirement covers becomes a question. A basic action of the core is no extra. The most basic actions are the ones people forget to dictate.
11. Say in QUESTIONS.md which situations come first. Step 2 plans the build order from that.

The step closes with a walkthrough (`{ENGINE}/sats/pna/agents/walkthrough.md`). That is not your work: the session that runs the skill does it with the user.
