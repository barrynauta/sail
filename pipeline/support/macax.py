"""A small driver for native macOS apps through the accessibility interface, for behave UI steps (step 60).

What Playwright is for a web build, this is for a Mac app: start it, find controls by what a person sees
(role and visible name), press them, type, read text and wait for it. It reads the app from outside, as
a screen reader does, so the suite stays black-box and never needs the build's code.

Needs: pyobjc-framework-ApplicationServices and pyobjc-framework-Quartz in the suite's virtual environment,
and Accessibility permission for the program that runs the suite (System Settings, Privacy and Security,
Accessibility: the terminal, granted once by a person). Without it every call fails with a clear message.

Copied into tests/work/support/ by the engine when build.yaml says tests.ui_driver: macos-ax (22 Dec 2026).
"""
import os
import subprocess
import time
from pathlib import Path

import ApplicationServices as AX
import Quartz

NAME_ATTRS = ("AXTitle", "AXDescription", "AXValue", "AXPlaceholderValue", "AXLabel", "AXHelp")


class AXError(RuntimeError):
    pass


def trusted():
    return bool(AX.AXIsProcessTrusted())


def require_trust():
    if not trusted():
        raise AXError("no Accessibility permission for this process: a person grants it once in System Settings, "
                      "Privacy and Security, Accessibility, for the terminal that runs the suite")


def attr(el, name):
    err, val = AX.AXUIElementCopyAttributeValue(el, name, None)
    return val if err == 0 else None


def role(el):
    return attr(el, "AXRole") or ""


def names(el):
    """The texts a person or a screen reader sees for an element."""
    out = []
    for a in NAME_ATTRS:
        v = attr(el, a)
        if isinstance(v, str) and v.strip():
            out.append(v.strip())
    return out


def children(el):
    return list(attr(el, "AXChildren") or [])


def walk(el, depth=60):
    """Every element under el, breadth first."""
    queue, seen = [(el, 0)], 0
    while queue:
        cur, d = queue.pop(0)
        yield cur
        seen += 1
        if d < depth:
            queue.extend((c, d + 1) for c in children(cur))


class App:
    """One running app. Start it with App.launch(bundle, env) so the scenario's test settings reach it."""

    def __init__(self, pid, proc=None):
        require_trust()
        self.pid, self.proc = pid, proc
        self.el = AX.AXUIElementCreateApplication(pid)

    @classmethod
    def launch(cls, bundle, env=None, args=(), wait=10.0):
        """Starts the app's executable directly, so env reaches it (open -a would drop it)."""
        bundle = Path(bundle)
        exe = bundle / "Contents/MacOS" / _executable(bundle)
        proc = subprocess.Popen([str(exe), *args], env={**os.environ, **(env or {})},
                                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        app = cls(proc.pid, proc)
        t0 = time.time()
        while time.time() - t0 < wait:
            if attr(app.el, "AXRole"):
                return app
            time.sleep(0.1)
        raise AXError(f"{bundle.name} did not answer the accessibility interface within {wait} s")

    def quit(self, timeout=5.0):
        if self.proc and self.proc.poll() is None:
            self.proc.terminate()
            try:
                self.proc.wait(timeout)
            except subprocess.TimeoutExpired:
                self.proc.kill()

    # ---------- finding ----------
    def roots(self):
        """The app's windows, its menu bar and its menu bar extra (a status item lives there)."""
        out = list(attr(self.el, "AXWindows") or [])
        for a in ("AXMenuBar", "AXExtrasMenuBar"):
            v = attr(self.el, a)
            if v is not None:
                out.append(v)
        return out or [self.el]

    def find_all(self, name=None, role_=None, exact=False):
        hits = []
        for r in self.roots():
            for el in walk(r):
                if role_ and role(el) != role_:
                    continue
                if name is not None:
                    ns = names(el)
                    if not (name in ns if exact else any(name.lower() in n.lower() for n in ns)):
                        continue
                hits.append(el)
        return hits

    def find(self, name=None, role_=None, exact=False, timeout=5.0):
        """The first element with this visible name (and role), waiting up to timeout seconds."""
        t0 = time.time()
        while True:
            hits = self.find_all(name, role_, exact)
            if hits:
                return hits[0]
            if time.time() - t0 > timeout:
                raise AXError(f"no element {role_ or ''} named {name!r} after {timeout} s")
            time.sleep(0.15)

    def wait_text(self, text, timeout=5.0):
        """Waits until some element shows text. Never read once at the moment of an action (step 60, point 5)."""
        return self.find(text, timeout=timeout)

    def wait_gone(self, text, timeout=5.0):
        t0 = time.time()
        while self.find_all(text):
            if time.time() - t0 > timeout:
                raise AXError(f"{text!r} still shown after {timeout} s")
            time.sleep(0.15)

    def texts(self):
        """Every visible text of the app, in tree order: for asserting what a view shows."""
        return [n for r in self.roots() for el in walk(r) for n in names(el)]

    # ---------- acting ----------
    def press(self, el_or_name, role_=None, timeout=5.0):
        el = self.find(el_or_name, role_, timeout=timeout) if isinstance(el_or_name, str) else el_or_name
        if AX.AXUIElementPerformAction(el, "AXPress") != 0:
            click(el)
        return el

    def set_text(self, el_or_name, text, role_="AXTextField", timeout=5.0):
        el = self.find(el_or_name, role_, timeout=timeout) if isinstance(el_or_name, str) else el_or_name
        AX.AXUIElementSetAttributeValue(el, "AXFocused", True)
        if AX.AXUIElementSetAttributeValue(el, "AXValue", text) != 0:
            type_text(text)
        return el

    # ---------- pictures of the look (NAT-20) ----------
    def picture(self, name, el=None, folder="reports/look"):
        """Saves the app's front window as <folder>/<name>.png, or with el only the part of the screen it fills
        (a menu bar item). name is <surface>.<state>.<light|dark>, with the ids of step 4: SF1.idle.dark."""
        path = Path(folder) / f"{name}.png"
        path.parent.mkdir(parents=True, exist_ok=True)
        if el is None:
            where = ["-o", "-l", str(self._front_window())]        # -o: without the shadow
        else:
            (x, y), (w, h) = frame(el)
            where = ["-R", f"{x:.0f},{y:.0f},{w:.0f},{h:.0f}"]
        r = subprocess.run(["/usr/sbin/screencapture", "-x", *where, str(path)], capture_output=True, text=True)
        if r.returncode or not path.exists():
            raise AXError(f"no picture {name}: {r.stderr.strip() or 'screencapture wrote no file'}. The program that "
                          "runs the suite needs the Screen Recording permission (docs/ui-vm.md, step 7)")
        return path

    def _front_window(self):
        """The window number of the app's frontmost window; the list of macOS goes from front to back."""
        for w in Quartz.CGWindowListCopyWindowInfo(Quartz.kCGWindowListOptionOnScreenOnly, Quartz.kCGNullWindowID) or []:
            if w.get("kCGWindowOwnerPID") == self.pid and w["kCGWindowBounds"]["Height"] > 60:   # not the status item
                return w["kCGWindowNumber"]
        raise AXError("the app shows no window to take a picture of")

    # ---------- accessibility check (FOC-R82 style) ----------
    def unlabelled_controls(self):
        """Controls a screen reader cannot name: the native counterpart of the axe check of a web build."""
        ctrl = {"AXButton", "AXCheckBox", "AXRadioButton", "AXPopUpButton", "AXMenuButton", "AXTextField",
                "AXSlider", "AXComboBox", "AXLink", "AXDisclosureTriangle"}
        chrome = {"AXCloseButton", "AXMinimizeButton", "AXZoomButton", "AXFullScreenButton"}   # the window's own buttons
        out = []
        for r in self.roots():
            for el in walk(r):
                if role(el) in ctrl and attr(el, "AXSubrole") not in chrome and not names(el):
                    x, y = center(el)
                    out.append(f"{role(el)} at {x:.0f},{y:.0f}")
        return out


def _executable(bundle):
    import plistlib
    with open(bundle / "Contents/Info.plist", "rb") as fh:
        return plistlib.load(fh)["CFBundleExecutable"]


def frame(el):
    pos, size = attr(el, "AXPosition"), attr(el, "AXSize")
    p, s = AX.AXValueGetValue(pos, AX.kAXValueCGPointType, None)[1], AX.AXValueGetValue(size, AX.kAXValueCGSizeType, None)[1]
    return (p.x, p.y), (s.width, s.height)


def center(el):
    (x, y), (w, h) = frame(el)
    return x + w / 2, y + h / 2


def click(el):
    x, y = center(el)
    for t in (Quartz.kCGEventLeftMouseDown, Quartz.kCGEventLeftMouseUp):
        Quartz.CGEventPost(Quartz.kCGHIDEventTap, Quartz.CGEventCreateMouseEvent(None, t, (x, y), Quartz.kCGMouseButtonLeft))
        time.sleep(0.03)


def type_text(text):
    for ch in text:
        for down in (True, False):
            ev = Quartz.CGEventCreateKeyboardEvent(None, 0, down)
            Quartz.CGEventKeyboardSetUnicodeString(ev, len(ch), ch)
            Quartz.CGEventPost(Quartz.kCGHIDEventTap, ev)
        time.sleep(0.01)


KEYCODES = {"return": 36, "escape": 53, "tab": 48, "space": 49, "delete": 51, "up": 126, "down": 125,
            "left": 123, "right": 124, **{c: k for c, k in zip("asdfhgzxcv", (0, 1, 2, 3, 4, 5, 6, 7, 8, 9))},
            "b": 11, "q": 12, "w": 13, "e": 14, "r": 15, "y": 16, "t": 17, "o": 31, "u": 32, "i": 34, "p": 35,
            "l": 37, "j": 38, "k": 40, "n": 45, "m": 46}
MODS = {"cmd": Quartz.kCGEventFlagMaskCommand, "shift": Quartz.kCGEventFlagMaskShift,
        "alt": Quartz.kCGEventFlagMaskAlternate, "ctrl": Quartz.kCGEventFlagMaskControl}


def key(combo):
    """A key or a shortcut, for example 'return', 'cmd+shift+space' (a global hotkey such as quick capture)."""
    parts = combo.lower().split("+")
    flags = 0
    for m in parts[:-1]:
        flags |= MODS[m]
    code = KEYCODES[parts[-1]]
    for down in (True, False):
        ev = Quartz.CGEventCreateKeyboardEvent(None, code, down)
        Quartz.CGEventSetFlags(ev, flags)
        Quartz.CGEventPost(Quartz.kCGHIDEventTap, ev)
        time.sleep(0.02)
