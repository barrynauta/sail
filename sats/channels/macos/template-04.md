# <App>: macOS surfaces (step 4)

Status: draft. Approver: designer. Follows the Apple Human Interface Guidelines (NAT-01) and the accessibility rule (NAT-13).

## 1. Surfaces

| Id | Surface | Kind | Reached from | Stories |
|---|---|---|---|---|
| SF1 | Main view | menu bar popover | menu bar icon | |
| SF2 | Main view, detached | window | detach action in SF1 | |
| W1 | Widget, small | widget | Notification Centre, desktop | |

Kinds: menu bar popover, window, sheet, settings window, widget (small, medium, large, extra large), notification, global panel (for example a quick-capture box).

## 2. Per surface

Purpose; elements, each with the text key of every visible text and its accessibility label; every state (first run and empty, loading, normal, each failure exit from the criteria, offline, an outside change arriving, a conflict, light and dark); what each action does (core operation, next surface); keyboard shortcuts that stay (system ones).

## 3. Widgets

Per family: what it shows, its timeline (when it changes), what a tap opens, and its look on a tinted or clear Home Screen or desktop.

## 4. Notifications

Each notification: trigger, title and body keys, actions, sound.

## 5. Navigation

How each surface is reached and left; one mermaid diagram.

## 6. Patterns

Shared patterns, P1, P2, ...: undo instead of confirm where the platform does so, a destructive action, an outside change, a running timer, drag and drop.

## 7. Design tokens

The look of the app, in `tokens.json` next to this file (STD-14, NAT-19). The code uses these names only. Prefer system values (semantic colours, Dynamic Type styles, SF Symbols) and name them here, so the look follows the system and still stays the same from build to build.

| Token | Kind | Light | Dark | Used for |
|---|---|---|---|---|
| color.accent | colour | system accent | system accent | selection, primary action |
| type.body | type style | .body | .body | task titles |
| space.m | spacing | 8 pt | 8 pt | gap between rows |
| radius.card | corner radius | 8 pt | 8 pt | cards, quadrants |
| icon.done | icon | checkmark.circle | checkmark.circle | done control |

Reference screenshots (STD-15, NAT-20) are made in step 6, one per surface and state of section 2, in light and dark, after the first build whose look the designer approves. Their names are `<surface>.<state>.<light|dark>`, so give every state a short name without spaces or dots.

## 8. UI criteria mapping

| Criterion | Surface and element |
|---|---|
