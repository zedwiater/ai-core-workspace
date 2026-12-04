"""Window chrome pins (field report, Zak, 2026-11-18): the
window had no titlebar — nothing to drag, no X to close it —
and its sizing was weird. The cause: set_content(notebook)
with no header bar anywhere (GTK4 on Wayland draws no
server-side decoration to fall back on), plus a
non-scrollable 13-tab notebook and natural-size propagation
forcing the window's minimum.

Correction (2026-12-02): the original fallback,
win.set_titlebar(Gtk.HeaderBar()), is fatal on an
Adw.ApplicationWindow under libadwaita 1.2 ("gtk_window_
set_titlebar() is not supported for AdwWindow"), and
Adw.ToolbarView only exists in libadwaita 1.4+. The chrome
is therefore capability-checked: ToolbarView where the API
exists, a header-bar-topped box where it does not, and no
set_titlebar call on the AdwWindow anywhere."""
import os
import unittest

SRC = os.path.join(os.path.dirname(__file__), "..", "source",
                   "app", "ai-client.py")
PAGES = os.path.join(os.path.dirname(__file__), "..", "source",
                     "app", "conduit_pages.py")


class ChromeTests(unittest.TestCase):
    def setUp(self):
        self.src = open(SRC).read()
        self.pages = open(PAGES).read()

    def test_header_bar_present(self):
        self.assertIn("Adw.ToolbarView", self.src)
        self.assertIn("Adw.HeaderBar", self.src)
        self.assertIn("add_top_bar", self.src)
        # The notebook rides inside the toast pipe's ToastOverlay
        # (2026-12-04); the ToolbarView's content is that overlay.
        self.assertIn("toolbar.set_content(content)",
                      self.src)
        self.assertIn("Adw.ToastOverlay", self.src)
        self.assertIn("self.toast_overlay.set_child(self.notebook)",
                      self.src)
        # the bare no-chrome set_content must not survive in
        # any path: the notebook always rides under a header
        # bar (ToolbarView top bar, or the fallback box).
        self.assertEqual(
            self.src.count("self.win.set_content(self.notebook)"),
            0)
        self.assertIn("self.win.set_content(box)", self.src)

    def test_titlebar_fallback(self):
        # ToolbarView is a libadwaita 1.4 API; older floors
        # take the box fallback. The capability check is the
        # pin, and set_titlebar on the AdwWindow is banned:
        # libadwaita 1.2 raises it as a fatal error.
        self.assertIn('hasattr(Adw, "ToolbarView")', self.src)
        self.assertIn("_chrome_fallback", self.src)
        self.assertNotIn("self.win.set_titlebar(", self.src)

    def test_sizing_guards(self):
        self.assertIn("set_scrollable(True)", self.src)
        self.assertIn("set_size_request(720, 480)", self.src)
        self.assertIn("set_propagate_natural_height(False)",
                      self.src)
        self.assertIn("set_propagate_natural_width(False)",
                      self.pages)


class CssLoadTests(unittest.TestCase):
    """The CSS load is Gtk-version tolerant (first launch on
    Zak's Arch Gtk, 2026-12-04: the bare load_from_data(CSS)
    raised TypeError -- current bindings require the length
    argument, and Gtk 4.12+ deprecates the call in favor of
    load_from_string). The helper tries the modern call, then
    both legacy shapes; on_activate goes through it, and the
    bare one-argument call must not survive."""

    def setUp(self):
        self.src = open(SRC).read()

    def test_css_load_is_tolerant(self):
        self.assertIn("def _load_css(provider, css)", self.src)
        self.assertIn("load_from_string", self.src)
        self.assertIn("load_from_data(*args)", self.src)
        self.assertIn("(data, len(data))", self.src)
        self.assertIn("_load_css(provider, CSS)", self.src)
        self.assertNotIn("provider.load_from_data(CSS)", self.src)


if __name__ == "__main__":
    unittest.main()
