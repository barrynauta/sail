# SAIL Status

A menu bar view of SAIL runs, a native macOS app (Swift, no packages). Every 5 seconds while a run is going (else every 30), it reads [`pipeline/status.py`](../../pipeline/status.py) `--json` from the SAIL engine, so the two change together in this repository. It never changes a run.

- Menu bar: a sailboat. While a run is going it also shows the time and the step, for example `1h12m · suite`, in the accent colour; orange on a warning (an agent near its cost limit, a step over an approved amount) or a pause; red when the latest run failed or stopped.
- Menu: the latest runs, each with its steps, agents' cost, finish line and warnings; open the run folder, report or run log; Watch in Terminal (`status.py --watch`); Open at Login.
- Notifications when a run starts, finishes, pauses for you, fails or stops.

Engine path: `~/src/spec-factory`, or `defaults write be.nauta.sail-status enginePath <path>`.

Build: `./build.sh` (signs with the local certificate when present, else ad hoc); `./build.sh install` copies it to ~/Applications and starts it. Tests: `swift test`.

Requirements: macOS 15 or later, Swift 6 (Xcode or the command line tools), and `/usr/bin/python3` for `status.py`.
