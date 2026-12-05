"""Baseline: core.loop — tool dispatch formatting + the cycle itself."""
import unittest
from unittest import mock

from tests import __init__ as _path  # noqa: F401
from core import loop, websearch


def _fake_call_factory(responses):
    def call(port, payload, **kw):
        return responses.get((port, payload.get("action")),
                             {"status": "error", "message": "nope"})
    return call


class TestDispatch(unittest.TestCase):
    def test_files_read(self):
        call = _fake_call_factory(
            {(9101, "read"): {"status": "ok", "size": 3,
                              "content": "abc"}})
        out = loop.execute_tool_payload(
            'TOOL:files:read:{"path": "/x"}', call=call)
        self.assertIn("abc", out)

    def test_memory_get(self):
        call = _fake_call_factory(
            {(9108, "get"): {"status": "ok", "value": "hello"}})
        out = loop.execute_tool_payload(
            'TOOL:memory:get:{"key": "k"}', call=call)
        self.assertEqual(out, "Memory: hello")

    def test_vision_list(self):
        call = _fake_call_factory(
            {(9103, "list"): {"status": "ok", "count": 2,
                              "cameras": ["a", "b"]}})
        out = loop.execute_tool_payload(
            "TOOL:vision:list:{}", call=call)
        self.assertIn("Cameras (2)", out)

    def test_error_surfaces(self):
        call = _fake_call_factory({})
        out = loop.execute_tool_payload(
            'TOOL:files:read:{"path": "/x"}', call=call)
        self.assertIn("Files error: nope", out)

    def test_unknown_tool(self):
        out = loop.execute_tool_payload(
            "TOOL:bogus:act:{}", call=_fake_call_factory({}))
        self.assertEqual(out, "Unknown tool command.")

    def test_malformed_token_is_tool_error(self):
        out = loop.execute_tool_payload("TOOL:broken",
                                        call=_fake_call_factory({}))
        self.assertTrue(out.startswith("Tool error:"))


class TestCycle(unittest.TestCase):
    def test_tool_then_answer(self):
        replies = iter(['TOOL:memory:get:{"key": "k"}', "the answer"])
        emitted = []
        history = []
        loop.run_tool_loop(
            history,
            chat=lambda h: next(replies),
            emit=lambda text, sender: emitted.append((sender, text)),
            execute=lambda tok: "stored-value")
        senders = [s for s, _ in emitted]
        self.assertIn("system", senders)
        self.assertEqual(emitted[-1], ("ai", "the answer"))
        self.assertEqual(history[-1],
                         {"role": "assistant", "content": "the answer"})
        self.assertTrue(any("TOOL_RESULT" in h.get("content", "")
                            for h in history))

    def test_chat_error_breaks_cleanly(self):
        emitted = []

        def bad_chat(h):
            raise RuntimeError("model down")

        loop.run_tool_loop([], chat=bad_chat,
                           emit=lambda t, s: emitted.append(t))
        self.assertTrue(any("model down" in t for t in emitted))


class TestWebFallback(unittest.TestCase):
    """Seat failure falls through to the web leg (repair, 2026-12-05)."""

    def _history(self):
        return [{"role": "user",
                 "content": "how old is the oldest carbon dated item?"}]

    def test_seat_timeout_falls_back_to_web(self):
        emitted = []
        history = self._history()
        stub_results = ([{"title": "Oldest carbon-dated item",
                          "url": "https://example.org/old",
                          "snippet": "About 50,000 years."}], 1.16)

        def bad_chat(h):
            raise RuntimeError("didn't answer: timed out")

        with mock.patch.object(websearch, "search",
                               return_value=stub_results) as stub:
            loop.run_tool_loop(
                history, chat=bad_chat,
                emit=lambda t, s: emitted.append((s, t)),
                execute=lambda tok: "unused")
        stub.assert_called_once()
        ai_texts = [t for s, t in emitted if s == "ai"]
        self.assertTrue(any("Oldest carbon-dated item" in t
                            for t in ai_texts))
        self.assertTrue(any("DuckDuckGo" in t for t in ai_texts))
        self.assertEqual(history[-1]["role"], "assistant")
        self.assertIn("Oldest carbon-dated item",
                      history[-1]["content"])

    def test_seat_and_web_down_surfaces_error_with_tried_line(self):
        emitted = []

        def bad_chat(h):
            raise RuntimeError("model timed out hard")

        def bad_search(q, n):
            raise OSError("network unreachable")

        with mock.patch.object(websearch, "search", bad_search):
            loop.run_tool_loop(
                self._history(), chat=bad_chat,
                emit=lambda t, s: emitted.append(t),
                execute=lambda tok: "unused")
        self.assertTrue(any("model timed out hard" in t
                            for t in emitted))
        self.assertTrue(any("tried a web search" in t
                            for t in emitted))

    def test_successful_chat_never_searches(self):
        emitted = []
        calls = []

        def counting_search(q, n):
            calls.append(q)
            return ([{"title": "x", "url": "u", "snippet": "s"}], 0.1)

        with mock.patch.object(websearch, "search", counting_search):
            loop.run_tool_loop(
                self._history(), chat=lambda h: "four",
                emit=lambda t, s: emitted.append((s, t)),
                execute=lambda tok: "unused")
        self.assertEqual(calls, [])
        self.assertEqual(emitted[-1], ("ai", "four"))

    def test_tool_failure_does_not_fall_back(self):
        emitted = []
        calls = []

        def counting_search(q, n):
            calls.append(q)
            return ([{"title": "x", "url": "u", "snippet": "s"}], 0.1)

        def bad_execute(tok):
            raise RuntimeError("tool blew up")

        replies = iter(['TOOL:memory:get:{"key": "k"}'])
        with mock.patch.object(websearch, "search", counting_search):
            loop.run_tool_loop(
                self._history(), chat=lambda h: next(replies),
                emit=lambda t, s: emitted.append(t),
                execute=bad_execute)
        self.assertEqual(calls, [])
        self.assertTrue(any("tool blew up" in t for t in emitted))


if __name__ == "__main__":
    unittest.main()
