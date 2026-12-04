#!/usr/bin/env python3
"""toast_pipe.py — the desktop client's ONE unsolicited-message pipe.

Zak's order (2026-12-04): "swap out popup mechanisms entirely and
have it pipe through systems toast messages pipe that it sets up on
launch."

Why this exists: the model-advice modal dialog was
scheduled with GLib.idle_add and returned True on success — and an
idle callback that returns a truthy value is RESCHEDULED forever by
GLib. On the Debian build guest the dialog call raised (returning
False), so the defect slept; on Zak's Arch GTK it succeeded, and the
app spawned modal windows endlessly (851 counted, then 3,282, on
2026-12-04) until it was killed. A modal is also the wrong shape for
advice the landing page already carries in full.

The pipe's rules, all hard:

- Created ONCE at app launch (ai-client.on_activate) and handed to
  the pages; nothing else in the app presents anything unbidden.
- post(key, title, body, action_label=None, on_action=None): a key
  posts AT MOST ONCE per process unless explicitly re-armed with
  rearm(key) — dedupe is the pipe's job, not each caller's.
- Two surfaces, both windowless: an in-app Adw.Toast through an
  Adw.ToastOverlay (non-modal, auto-dismissing, creates no window),
  and a Gio notification through the application (the OS's own
  notification system). A toast action / notification button invokes
  the stored on_action by key.
- Queue is serial: posts are presented in arrival order, one call
  never blocks on another, and no post ever creates a Gtk.Window or
  Gtk.Dialog.
- Failures degrade silently: a broken surface drops its copy; the
  landing text (which callers still render) carries the message.

The core class imports no Gtk at module level — the Gtk/Gio
presenters are built by the bind_* / *_presenter helpers, which
import gi lazily — so the pipe is unit-testable headless, like the
rest of the suite.
"""
import threading


class ToastPipe:
    """Deduping, serial, never-blocking post box for toasts."""

    def __init__(self, presenters=()):
        self._presenters = list(presenters)
        self._seen = set()
        self._queue = []
        self._actions = {}
        self._lock = threading.Lock()

    # ------------------------------------------------------------ API
    def post(self, key, title, body="", action_label=None,
             on_action=None):
        """Post one message under `key`. Returns True if this call
        actually posted, False if the key was already spent (dedupe)
        — the caller never has to keep its own once-guard."""
        item = {"key": key, "title": title, "body": body or "",
                "action_label": action_label}
        with self._lock:
            if key in self._seen:
                return False
            self._seen.add(key)
            if on_action is not None:
                self._actions[key] = on_action
            self._queue.append(item)
        self._pump()
        return True

    def rearm(self, key):
        """Let `key` post again (explicit re-arm; nothing re-arms
        implicitly — that implicit loop was the defect)."""
        with self._lock:
            self._seen.discard(key)
            self._actions.pop(key, None)

    def posted(self, key):
        with self._lock:
            return key in self._seen

    def pending_keys(self):
        with self._lock:
            return [i["key"] for i in self._queue]

    def invoke_action(self, key):
        """Run the action stored for `key` (toast button / OS
        notification button). Silent no-op for an unknown key."""
        with self._lock:
            fn = self._actions.get(key)
        if fn is None:
            return False
        try:
            fn()
        except Exception:
            pass
        return True

    def add_presenter(self, fn):
        with self._lock:
            self._presenters.append(fn)

    # -------------------------------------------------------- internals
    def _pump(self):
        # Present in arrival order. Presenters never raise out of
        # here: a dead surface must not take the poster down with it.
        while True:
            with self._lock:
                if not self._queue:
                    return
                item = self._queue.pop(0)
                presenters = list(self._presenters)
            for present in presenters:
                try:
                    present(item, self)
                except Exception:
                    pass


# ------------------------------------------------------ Gtk presenters
# Everything below imports gi lazily, inside the call, so importing
# this module headless (tests, the floor) never touches Gtk.

def bind_overlay(pipe, overlay):
    """Present the pipe's posts as Adw.Toasts on `overlay` (an
    Adw.ToastOverlay wrapping the main window's content)."""
    import gi
    gi.require_version("Adw", "1")
    from gi.repository import Adw, GLib

    def present(item, pipe):
        # Presenters can be called from any thread (the Conduit
        # crawl posts from its worker); Gtk work must land on the
        # main loop, so the toast itself is built inside idle_add —
        # whose callback returns False, explicitly, because a truthy
        # return is rescheduled forever (the 2026-12-04 defect).
        def show():
            text = item["title"]
            if item["body"]:
                text = f"{text} — {item['body']}"
            toast = Adw.Toast.new(text)
            toast.set_timeout(12)
            if item["action_label"]:
                toast.set_button_label(item["action_label"])
                key = item["key"]
                toast.connect("button-clicked",
                              lambda *_: pipe.invoke_action(key))
            overlay.add_toast(toast)
            return False

        GLib.idle_add(show)

    pipe.add_presenter(present)
    return present


def notification_presenter(app, pipe):
    """Present the pipe's posts as Gio notifications through the
    application — the OS notification system is the second surface.
    The button (when the post carries an action) fires the app's
    `toast-action` action with the post's key; install it once with
    install_notification_action()."""
    import gi
    gi.require_version("Gio", "2.0")
    from gi.repository import Gio

    def present(item, pipe):
        note = Gio.Notification.new(item["title"])
        if item["body"]:
            note.set_body(item["body"])
        if item["action_label"]:
            note.add_button(item["action_label"],
                            "app.toast-action::" + item["key"])
        app.send_notification("ai-core-toast-" + item["key"], note)

    return present


def install_notification_action(app, pipe):
    """Register the `toast-action` action on the application so an
    OS notification button can reach the pipe's stored on_action."""
    import gi
    gi.require_version("Gio", "2.0")
    gi.require_version("GLib", "2.0")
    from gi.repository import Gio, GLib

    action = Gio.SimpleAction.new(
        "toast-action", GLib.VariantType.new("s"))
    action.connect(
        "activate",
        lambda _a, param: pipe.invoke_action(param.get_string()))
    app.add_action(action)
    return action
