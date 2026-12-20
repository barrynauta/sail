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

## 7. UI criteria mapping

| Criterion | Surface and element |
|---|---|
