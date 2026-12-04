"""Tests for the toast pipe (Zak, 2026-12-04: popups swapped out
entirely for the launch-time toast pipe) and for the defect class
that made the swap necessary.

The defect, pinned here so it cannot quietly return: GLib reschedules
any idle_add callback that returns a truthy value. The old
model-advice dialog returned True on success, so on Gtk builds where
the dialog call worked it re-fired forever — thousands of modal
windows on 2026-12-04. The guest never caught it because there the
call raised and returned False.
"""
import ast, json, os, sys, tempfile, unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..",
                                "source"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..",
                                "source", "app"))

import conduit_pages as cp
import toast_pipe

APP_DIR = os.path.join(os.path.dirname(__file__), "..", "source",
                       "app")


class TestToastPipeDedupe(unittest.TestCase):
    def test_key_posts_at_most_once(self):
        seen = []
        pipe = toast_pipe.ToastPipe(
            presenters=[lambda item, p: seen.append(item["key"])])
        self.assertTrue(pipe.post("k1", "Title", "body"))
        self.assertFalse(pipe.post("k1", "Title", "body"))
        self.assertFalse(pipe.post("k1", "Other", "other"))
        self.assertEqual(seen, ["k1"])

    def test_distinct_keys_and_serial_order(self):
        seen = []
        pipe = toast_pipe.ToastPipe(
            presenters=[lambda item, p: seen.append(item["key"])])
        pipe.post("a", "A")
        pipe.post("b", "B")
        pipe.post("c", "C")
        self.assertEqual(seen, ["a", "b", "c"])

    def test_rearm_lets_key_post_again(self):
        seen = []
        pipe = toast_pipe.ToastPipe(
            presenters=[lambda item, p: seen.append(item["key"])])
        pipe.post("k", "T")
        pipe.rearm("k")
        self.assertTrue(pipe.post("k", "T"))
        self.assertEqual(seen, ["k", "k"])

    def test_broken_presenter_never_raises(self):
        def boom(item, p):
            raise RuntimeError("surface down")
        pipe = toast_pipe.ToastPipe(presenters=[boom])
        self.assertTrue(pipe.post("k", "T"))  # degrades silently

    def test_action_invoked_by_key(self):
        calls = []
        pipe = toast_pipe.ToastPipe()
        pipe.post("k", "T", action_label="Do it",
                  on_action=lambda: calls.append(1))
        self.assertFalse(pipe.invoke_action("nope"))
        self.assertTrue(pipe.invoke_action("k"))
        self.assertEqual(calls, [1])


class TestModelAdviceToast(unittest.TestCase):
    def capture(self):
        posts = []

        def fake_post(key, title, body, action_label=None,
                      on_action=None):
            posts.append({"key": key, "title": title, "body": body,
                          "action_label": action_label,
                          "on_action": on_action})
            return True
        return posts, fake_post

    def test_no_pipe_means_landing_text_only(self):
        advice = {"state": "keep", "resident": "george-14",
                  "fitted": "qwen2.5:14b", "message": "keep it"}
        self.assertFalse(cp.post_model_advice(advice, lambda m: None,
                                              None))

    def test_keep_advice_action_keeps_resident(self):
        posts, fake = self.capture()
        picked = []
        advice = {"state": "keep", "resident": "george-14",
                  "fitted": "qwen2.5:14b", "message": "keep it"}
        self.assertTrue(cp.post_model_advice(advice, picked.append,
                                             fake))
        self.assertEqual(posts[0]["key"], "model-advice")
        self.assertEqual(posts[0]["title"], "Your models, your call")
        self.assertEqual(posts[0]["body"], "keep it")
        self.assertEqual(posts[0]["action_label"], "Keep george-14")
        posts[0]["on_action"]()
        self.assertEqual(picked, ["george-14"])

    def test_upgrade_advice_action_records_seat_request(self):
        posts, fake = self.capture()
        advice = {"state": "upgrade", "resident": "qwen2.5:3b",
                  "fitted": "qwen2.5:14b", "message": "take the fit"}
        with tempfile.TemporaryDirectory() as tmp:
            old = cp.STATE_DIR
            cp.STATE_DIR = tmp
            try:
                self.assertTrue(cp.post_model_advice(
                    advice, lambda m: None, fake))
                self.assertEqual(posts[0]["action_label"],
                                 "Seat qwen2.5:14b")
                posts[0]["on_action"]()
                with open(os.path.join(tmp,
                                       "seat-request.json")) as f:
                    req = json.load(f)
            finally:
                cp.STATE_DIR = old
        self.assertEqual(req["model"], "qwen2.5:14b")
        self.assertEqual(req["resident"], "qwen2.5:3b")
        self.assertEqual(req["via"], "conduit model advice")


class TestSeatRequestRecording(unittest.TestCase):
    def test_record_seat_request_writes_json_and_log(self):
        advice = {"state": "none", "fitted": "qwen2.5:14b",
                  "message": "seat it"}
        with tempfile.TemporaryDirectory() as tmp:
            req = cp.record_seat_request(advice, state_dir=tmp)
            with open(os.path.join(tmp, "seat-request.json")) as f:
                on_disk = json.load(f)
            with open(os.path.join(tmp, "seat.log")) as f:
                log = f.read()
        self.assertEqual(on_disk, req)
        self.assertEqual(req["model"], "qwen2.5:14b")
        self.assertIsNone(req["resident"])
        self.assertIn("seat requested: qwen2.5:14b", log)


class TestNoPopupMechanism(unittest.TestCase):
    def test_no_alert_dialog_anywhere_in_app(self):
        for name in os.listdir(APP_DIR):
            if name.endswith(".py"):
                text = open(os.path.join(APP_DIR, name)).read()
                self.assertNotIn("AlertDialog", text, name)
                self.assertNotIn("_show_model_dialog", text, name)


# ------------------------------------------------ the idle_add audit
# Every GLib.idle_add callback in the two app files must be provably
# non-truthy: a defined function whose returns are all falsy, a Gtk
# void setter (returns None), or a lambda pinned to `... or False`.

VOID_SETTERS = {"set_text", "set_label", "set_markup",
                "set_tooltip_text"}


def _falsy(node):
    return node is None or (isinstance(node, ast.Constant)
                            and not node.value)


def _returns_ok(fn):
    return all(_falsy(n.value) for n in ast.walk(fn)
               if isinstance(n, ast.Return))


def _lambda_ok(lam):
    body = lam.body
    if _falsy(body):
        return True
    # `expr or False` — the established guard shape.
    return (isinstance(body, ast.BoolOp)
            and isinstance(body.op, ast.Or)
            and _falsy(body.values[-1]))


class TestIdleCallbacksNeverTruthy(unittest.TestCase):
    def check_file(self, name):
        path = os.path.join(APP_DIR, name)
        tree = ast.parse(open(path).read())
        funcs = {}
        for node in ast.walk(tree):
            if isinstance(node, ast.FunctionDef):
                funcs.setdefault(node.name, []).append(node)
        bad = []
        for node in ast.walk(tree):
            if not (isinstance(node, ast.Call)
                    and isinstance(node.func, ast.Attribute)
                    and node.func.attr == "idle_add"
                    and node.args):
                continue
            cb = node.args[0]
            if isinstance(cb, ast.Lambda):
                if not _lambda_ok(cb):
                    bad.append(f"line {node.lineno}: lambda")
            elif isinstance(cb, (ast.Name, ast.Attribute)):
                cb_name = cb.id if isinstance(cb, ast.Name) else cb.attr
                if cb_name in VOID_SETTERS:
                    continue
                defs = funcs.get(cb_name)
                if not defs:
                    bad.append(f"line {node.lineno}: {cb_name} "
                               "not defined in this file")
                elif not all(_returns_ok(d) for d in defs):
                    bad.append(f"line {node.lineno}: {cb_name} "
                               "can return a truthy value")
            else:
                bad.append(f"line {node.lineno}: unhandled "
                           f"callback shape {type(cb).__name__}")
        self.assertEqual(bad, [], f"{name}: " + "; ".join(bad))

    def test_ai_client_idle_callbacks(self):
        self.check_file("ai-client.py")

    def test_conduit_pages_idle_callbacks(self):
        self.check_file("conduit_pages.py")


if __name__ == "__main__":
    unittest.main()
