# SAIL image briefs: nautical concepts

One brief per image, to hand to Gemini (or any image model) together with `sail-logo.jpg`. Each brief has three parts:

- **In SAIL**: what the concept stands for in the pipeline, so the image (and the slide it goes on) says the right thing.
- **Picture**: what the image shows.
- **Prompt**: the text to paste, after the shared style block below.

Save each result in this folder as `<slug>.png` (the slug is in the heading). The step names in the code stay as they are; these images are visual language for the README and the decks, not new names in the pipeline.

## Shared style block (paste before every prompt)

> Use the attached SAIL logo as the style reference. Same visual language: dark navy background with a faint blueprint grid and thin glowing guide lines, the subject drawn as glowing cyan and electric-blue low-poly line art with small bright nodes at the vertices, soft glow, subtle reflections on water where it fits. Centered subject, plenty of dark space around it, 16:9, no text, no letters, no numbers, no logos, no people's faces. Clean, calm, technical, premium.

---

## 1. Anchor (`anchor`)

**In SAIL:** the frozen input. Before a run starts, every source (user stories, OpenAPI files, data models, business processes) is pinned to one commit in `SOURCES.json`, and every generated file carries the engine commit. Nothing can drift during a run: what the test writer and the code writer read is exactly what was validated.

**Picture:** a ship's anchor resting on the sea bed, its chain rising up and taut, small nodes along the chain like pinned points.

**Prompt:** A large ship's anchor resting firmly on a sea bed, its chain rising straight up out of frame and pulled taut, the chain links drawn as a line of connected glowing nodes. Feeling: fixed, immovable, holding position.

## 2. Nautical chart (`chart`)

**In SAIL:** the specifications themselves. SAIL sails by them, and assumes they can be wrong: that is why it checks them before building.

**Picture:** an unrolled nautical chart with coastline, depth lines and a plotted course.

**Prompt:** An unrolled nautical chart seen from slightly above, showing a coastline, depth contour lines and a dashed course plotted across open water, with a pair of navigation dividers lying on it. All drawn as glowing line art.

## 3. Depth sounding (`sounding`)

**In SAIL:** validation, steps 20 to 23. Reviewer agents read the specs the way a builder would and find where they are incomplete, ambiguous or contradict each other (Vocabulary Manager run 13: 94 points, 14 blocking). Measuring the depth before you sail.

**Picture:** a ship's hull from below with sonar rings going down to an uneven sea bed, a few shallow spots highlighted.

**Prompt:** Cross-section view of a ship's hull on the water surface, sonar pulses travelling down as concentric glowing arcs to an uneven sea bed; two or three shallow spots on the sea bed glow brighter as warnings.

## 4. Reefs and shoals (`reef`)

**In SAIL:** blocking findings. Gaps in the specs that would make the build fail or build the wrong thing. A blocker stops the run until a person closes it with a decision.

**Picture:** a reef just under the surface, a safe channel around it.

**Prompt:** A jagged reef just below a calm water surface, its sharp edges glowing brighter as a danger zone, with a clear safe channel of open water curving around it.

## 5. Notices to Mariners (`notices`)

**In SAIL:** decisions, step 30. Every gap found in validation is closed with a recorded decision in `decisions.json`: what was decided, by whom, when. Like the official chart corrections sailors receive, dated and with an owner. The questions that lead to them go to the spec owners in step 29.

**Picture:** a chart with a correction patch being applied, a stamped notice next to it.

**Prompt:** A nautical chart with a small rectangular correction patch being laid onto it, the patch glowing brighter than the chart, next to it a document with a seal-like stamp mark (no readable text). Feeling: official, dated, recorded.

## 6. Harbour pilot (`pilot`)

**In SAIL:** the person who approves. AI drafts, checks and reviews; a person approves every decision and the gate, accepts a build or escalates it. The pilot comes aboard exactly at the dangerous part.

**Picture:** a small pilot boat alongside a large ship, a rope ladder between them.

**Prompt:** A small pilot boat alongside the hull of a large ship at the harbour entrance, a rope ladder hanging down between them, the pilot boat glowing slightly brighter. No visible faces.

## 7. Lock gate (`lock`)

**In SAIL:** the gate (`check_gate`). No test or code is written until every blocking finding is closed with a decision. The water only passes when the level is right.

**Picture:** a canal lock with closed gates, water at two levels.

**Prompt:** A canal lock seen from above at an angle, two massive closed gates holding water at two different levels, a ship waiting in the lower chamber. The gates glow as the controlling element.

## 8. Buoys and channel markers (`buoys`)

**In SAIL:** the guidelines as 405 numbered, checkable rules (DDD, MACH, OWASP Top 10 and API Top 10, REUSE, NFR, SOA, Belgif and others), used in validation, build and design review. They mark the safe channel, and each one has a number.

**Picture:** a row of channel buoys marking a lane on dark water.

**Prompt:** Two rows of channel marker buoys on dark water forming a safe lane that leads into the distance, each buoy with a small glowing light at its top, reflections on the water.

## 9. Bulkheads (`bulkheads`)

**In SAIL:** independence. The test writer and the code writer never see each other's work; a second reader reviews the test suite (step 45). One wrong assumption does not leak into both the code and its tests.

**Picture:** a ship's hull cut open showing watertight compartments, one compartment flooded, the rest dry.

**Prompt:** Cutaway side view of a ship's hull divided into watertight compartments by vertical bulkheads, one compartment filled with water, all the others dry, the bulkhead walls glowing as the strong lines.

## 10. Sealed orders (`sealed-orders`)

**In SAIL:** the sealed test suite. After review the suite is sealed with a SHA-256 hash; if the code writer edits a test, the run stops. Nobody on board can change the orders.

**Picture:** an envelope with a wax seal on a captain's desk.

**Prompt:** A heavy envelope closed with a round wax seal lying on a captain's desk next to a compass, the seal glowing brightest. Feeling: closed, untouchable.

## 11. Sea trials (`sea-trials`)

**In SAIL:** verification, step 70. The built component is run against the suite traced to the acceptance criteria, plus fuzzing (Schemathesis), a load test, security scans, design review, interface checks and the hidden checks, then gets an acceptance verdict.

**Picture:** a new ship at speed on open water, wake behind it, measurement lines around it.

**Prompt:** A newly built ship at speed on open water, a long wake behind it, thin glowing measurement lines and small node markers around the hull as if it is being tested and measured.

## 12. Heavy-weather trial (`heavy-weather`)

**In SAIL:** fuzzing and the load test: unexpected input and heavy traffic. The rule is no server error under fuzzing.

**Picture:** the ship climbing a large wave in a storm.

**Prompt:** A ship climbing a steep storm wave, spray flying, rain lines in the background, the hull lines staying sharp and intact. Feeling: rough sea, ship holds.

## 13. Hidden checks (`keel-inspection`)

**In SAIL:** held-out checks in `verify_build.py` that no agent can read, kept outside every run folder (Off-boarding run 8: 54 of 54). They catch a build that only learned to pass the visible tests.

**Picture:** a diver inspecting the keel under water, where nobody on board can see.

**Prompt:** Underwater view of a ship's keel and hull bottom, a diver silhouette with a light inspecting it, the surface far above. No face visible.

## 14. Leak detection and bilge pump (`leak-detection`)

**In SAIL:** the security scans: gitleaks (secrets, literally leaks), Trivy (vulnerable dependencies and images), Semgrep and Opengrep (code patterns).

**Picture:** a bilge with a pump and a small leak detected and highlighted.

**Prompt:** Inside a ship's bilge, pipes and a bilge pump, one small leak in the hull highlighted by a bright ring of glow, a scanning beam sweeping across the hull plates.

## 15. Plimsoll line (`plimsoll`)

**In SAIL:** the definition of done. Fixed per cycle: no regression, no server error under fuzzing, at least 90 % of tested criteria pass. You may not load the ship below that line.

**Picture:** the circle-and-bar load line on a hull, water level just below it.

**Prompt:** Close-up of a ship's hull side at the waterline showing the Plimsoll load line mark (a circle crossed by a horizontal bar, with short marks beside it, no letters), the water level just below the bar.

## 16. Lighthouse (`lighthouse`)

**In SAIL:** the same definition of done, seen from the cycle: it is frozen for the whole cycle. No new blockers are added halfway, so results stay comparable.

**Picture:** a lighthouse on a rock at night, one steady beam.

**Prompt:** A lighthouse on a rocky point at night, one steady beam of light across the dark sea, calm water. Feeling: fixed reference, visible from far.

## 17. Ship's log (`logbook`)

**In SAIL:** `RUN.json`: for every step the model, cost and duration, plus the engine commit. Together with `SOURCES.json` and `decisions.json` it is the ledger: every output tied to a version, reviewed and recorded.

**Picture:** an open logbook with ruled columns, a pen, a lantern.

**Prompt:** An open ship's logbook on a chart table with ruled columns of entries drawn as abstract lines (no readable text), a fountain pen and a small lantern beside it.

## 18. Sails and their trim (`sails`)

**In SAIL:** model routing per role. Each step gets a model tier (writer, reviewer, verifier), the provider follows from the model name, and an independence check warns when writer and reviewer are the same model. The right sail for the wind.

**Picture:** a sailing ship with several different sails set.

**Prompt:** A sailing ship with several different sails set at different angles, a jib, a mainsail and a spinnaker, each sail drawn in slightly different shades of blue, wind lines flowing across them.

## 19. Compass calibration (`compass`)

**In SAIL:** the model benchmark. Models are compared on the same frozen, sealed test suite (DeepSeek V4 Pro: 156 of 208 criteria; Mistral: 37 of 208), so the numbers compare. Planned as a recurring run per role.

**Picture:** a ship's compass with a deviation card next to it.

**Prompt:** A ship's binnacle compass seen from above, the compass rose glowing, a small deviation card beside it drawn as a grid of lines (no readable numbers).

## 20. Signal flags (`signal-flags`)

**In SAIL:** the API contracts between components (OpenAPI). How components understand each other.

**Picture:** a line of signal flags between two masts.

**Prompt:** A line of maritime signal flags strung between two masts, flags of different geometric patterns (crosses, diagonals, blocks) drawn in blue tones, fluttering slightly.

## 21. Convoy (`convoy`)

**In SAIL:** interface checks with the neighbouring components: neighbour contracts, stub lint and an outbound check, so the new component keeps formation with the ones it talks to in the data space.

**Picture:** several ships sailing in formation, connected by faint lines.

**Prompt:** Several ships sailing in a tidy formation seen from above, thin glowing lines connecting them like a network.

## 22. Near miss (`near-miss`)

**In SAIL:** the NEAR_MISS rule: two API paths that differ only in upper or lower case or a separator (`/vocabularies` versus `/Vocabularies`). They almost match, which is how integrations break. Near miss is a real term from maritime collision reporting.

**Picture:** two ships passing very close, their wakes almost touching.

**Prompt:** Two ships passing each other very closely on crossing courses, seen from above, their wakes almost touching, a small bright warning glow in the narrow gap between them.

## 23. Ballast (`ballast`)

**In SAIL:** seed data: the fixed test data a run starts with, so the trials are stable and repeatable.

**Picture:** a hull cutaway with ballast tanks low in the ship.

**Prompt:** Cutaway of a ship's hull showing ballast tanks low in the bottom, filled and glowing softly, the ship floating level and stable.

## 24. Dive survey of a wreck (`wreck-survey`)

**In SAIL:** retro-documentation (step 13). Read the existing code back into stories and criteria, then diff them against the Jira stories: what the code does that no story asks for, and the other way round. Next: back every recovered statement with a test against the existing code.

**Picture:** divers with lights mapping a wreck on the sea bed with a grid.

**Prompt:** A sunken ship on the sea bed with a survey grid of glowing lines laid over it, two diver silhouettes with lights measuring it. No faces visible.

## 25. Repair at sea (`repair-at-sea`)

**In SAIL:** the planned bug-fix workflow. The bug first becomes a failing test against the existing code, that test is sealed, a fix agent patches the code, and the verdict is: bug test passes, no regression, hidden checks hold. The same test can judge another party's fix.

**Picture:** a ship at sea with a small repair being done on its hull, a patch glowing.

**Prompt:** A ship at sea with a welding patch on its hull side glowing bright, sparks drawn as small nodes, the sea calm around it.

## 26. Dry dock (`dry-dock`)

**In SAIL:** modernisation. An assessment per component (test results against upstream, CVEs, guideline violations, outdated dependencies), then a rebuild that must pass the same suite as the original: the behaviour is locked, the inside renewed.

**Picture:** a ship out of the water in a dry dock with scaffolding.

**Prompt:** A ship standing in an empty dry dock, supported by blocks, scaffolding along its hull, cranes above. Feeling: thorough overhaul.

## 27. Turn back after two attempts (`turn-back`)

**In SAIL:** the stop rule. At most two patch rounds; if the build still fails, it is escalated to a person instead of trying forever. Hand fixes are counted separately ("factory alone" versus "factory plus operator").

**Picture:** a ship's wake making a clean U-turn back towards a harbour light.

**Prompt:** A ship's wake seen from above making a clean U-turn on dark water, heading back towards a small harbour light on the horizon.

## 28. Classification society (`classification`)

**In SAIL:** the positioning. Contractors are the shipyards: they build. SAIL is the classification society (like Lloyd's Register or Bureau Veritas): it inspects any ship from any yard against the same rules before it may sail. The same sealed suite judges an upstream release and a SAIL build (Onboarding: upstream 3.0.4 passes 217 API scenarios, SAIL run 6 passes 431 of 436).

**Picture:** two different ships side by side in a harbour, one inspection light frame over both.

**Prompt:** Two different ships moored side by side in a harbour, one larger one smaller, a single frame of glowing inspection lines and measurement nodes spanning over both of them equally. Feeling: one standard for every ship.
