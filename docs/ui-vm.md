# UI tests in a virtual machine

A native macOS UI suite drives the real mouse and keyboard. On your own screen, your clicks and the suite's collide, and the results lie (Quadrant run 2: 3 UI failures became 29 while Barry worked). With `tests.ui_isolation: target: vm` the UI suite runs in a throwaway copy of a macOS VM instead. Decided in the pna SAT; the code is `pipeline/ui_vm.py`.

## Per run

1. `tart clone <image> sail-ui-<run>-<time>`, started without a window (`tart run --no-graphics`).
2. Wait until SSH answers and the desktop session is up.
3. Copy `tests/work` (without `.venv` and `reports`) and the paths in `APP_CLI`, `APP_BUNDLE` and `RELEASE_BUNDLE` (the app as the user gets it), to the same place relative to the run folder.
4. `bash run.sh ui` in the VM, with the suite's variables.
5. Copy `reports/` back, then stop and delete the clone, also after an error.

## Tries of the UI test writer

The writer tries its scenarios the same way before the suite counts. Without a sandbox it runs `pipeline/ui_vm.py` itself. In the sandbox of `agents.writer_sandbox` it cannot start a virtual machine, so the engine does it (1 Jan 2027, [`ui_tries.py`](../pipeline/ui_tries.py)): the writer runs `pipeline/shims/ui-try`, which packs the suite into `tests/ui-tries/`; the engine runs it in a fresh clone and puts the output and the reports back. This works only while that agent runs, one try at a time. Each try is an event `ui_try` in the run log.

The writer chooses the arguments of behave and the suite, nothing else. The engine opens the files without following links and unpacks them where no agent can come. Inside the virtual Mac the suite can read the built app, as before, and not its source.

## In build.yaml

```yaml
tests:
  ui_isolation:
    target: vm
    image: quadrant-ui            # tart VM name
    user: admin
    ssh_key: ~/.ssh/quadrant_ui_vm
    python_bin: ~/suite-venv/bin  # first on PATH in the VM, so run.sh finds a python3
```

## Making the image (once)

Needs [tart](https://github.com/openai/tart) on the host (Apple Silicon).

1. `tart create --from-ipsw latest --disk-size 80 <image>`, then `tart set <image> --memory 8192 --cpu 4 --display 1440x900`. The guest macOS must be at least the app's minimum.
2. `tart run <image>` and go through the setup assistant: an admin account, no Apple Account, no FileVault (automatic login needs it off), no location, no analytics.
3. In the guest, System Settings, General, Sharing: Remote Login on.
4. From the host: put the public half of a new key (`ssh-keygen -t ed25519 -f ~/.ssh/<key>`) in the guest's `~/.ssh/authorized_keys`.
5. Over SSH: passwordless sudo (`/etc/sudoers.d/<user>`), automatic login (`/etc/kcpassword` and `autoLoginUser`), `pmset -a sleep 0 displaysleep 0`, automatic updates off.
6. A Python for the suite without the Xcode tools: copy `uv` in, `uv python install 3.13`, `uv venv ~/suite-venv`. `/usr/bin/python3` alone asks to install the command line tools.
7. In the guest, Privacy and Security, System & App Protection Override (macOS 27; Accessibility before): `+`, `sshd-keygen-wrapper` (it shows under Recently Requested after one SSH login), Override System Protections, confirm each item, Allow. Check over SSH: `python -c "import ApplicationServices as A; print(A.AXIsProcessTrusted())"` prints True. For pictures of the look (NAT-20) the same program also needs Screen Recording; without it `screencapture` says "could not create image from display" (Kade run 1). Check over SSH: `screencapture -x /tmp/a.png && ls -l /tmp/a.png`.
8. Reboot once to check automatic login and the permission, then shut down. Never run the image itself for tests: each run uses a clone.

The image holds no personal data, which is why the broad override in step 7 is acceptable.

**Not for the trial install of step 90.** This image lets the test tools control other programs, so an install in it could hide a permission problem. Step 90b ([90-deploy.md](../pipeline/90-deploy.md)) needs its own clean image: the same steps, without step 7.
