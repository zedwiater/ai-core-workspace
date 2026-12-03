"""Seat-on-select (Zak's play session, 2026-11-17): selecting a
model must prove its seat — on the seat stack (2026-12-02) that
means the llama.cpp seat answers /health with the model resident
in /v1/models — and the app must refuse a seat the machine
cannot hold BEFORE the kernel kills the service doing it."""
import json
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..",
                                "source"))
from core import models  # noqa: E402


class FitCheckTests(unittest.TestCase):
    def test_the_laptop_case_refuses_the_8b(self):
        ok, line = models.fit_check(5.2, 3.1)
        self.assertFalse(ok)
        self.assertIn("killed by the kernel", line)
        self.assertIn("6.8", line)  # 5.2 x 1.3, named

    def test_the_paired_3b_fits(self):
        ok, line = models.fit_check(2.0, 3.1)
        self.assertTrue(ok)
        self.assertIn("fits", line)

    def test_boundary_is_the_need(self):
        ok, _line = models.fit_check(2.0, 2.6)
        self.assertTrue(ok)
        ok, _line = models.fit_check(2.0, 2.59)
        self.assertFalse(ok)


class FakeOpener:
    """A seat-shaped fake: /health + /v1/models, nothing else."""

    def __init__(self, resident="qwen2.5:3b", down=False):
        self.calls = []
        self.resident = resident
        self.down = down

    def __call__(self, method, url, payload=None, timeout=5,
                 headers=None):
        self.calls.append((method, url, payload))
        if self.down:
            raise ConnectionError("refused")
        if url.endswith("/health"):
            return 200, {"status": "ok"}
        if url.endswith("/v1/models"):
            data = [{"id": self.resident}] if self.resident else []
            return 200, {"data": data}
        raise AssertionError(url)


class SeatTests(unittest.TestCase):
    def test_seat_proven_when_model_is_resident(self):
        op = FakeOpener(resident="qwen2.5:3b")
        ok, line = models.seat_model("qwen2.5:3b", opener=op)
        self.assertTrue(ok)
        self.assertIn("Seated", line)

    def test_unproven_seat_is_reported_not_claimed(self):
        op = FakeOpener(resident="someone-else:7b")
        ok, line = models.seat_model("qwen2.5:3b", opener=op)
        self.assertFalse(ok)
        self.assertIn("not seated", line)

    def test_silent_seat_is_honest(self):
        op = FakeOpener(down=True)
        ok, line = models.seat_model("qwen2.5:3b", opener=op)
        self.assertFalse(ok)
        self.assertIn("could not be seated", line)

    def test_discover_sizes(self):
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            gguf = os.path.join(d, "m.gguf")
            with open(gguf, "wb") as f:
                f.truncate(2 * 1024 ** 3)
            table = os.path.join(d, "seats.json")
            with open(table, "w") as f:
                json.dump([{"name": "qwen-seat",
                            "kind": "llama-server", "port": 11434,
                            "model": "qwen2.5:3b",
                            "model_file": gguf,
                            "flags": ["--alias", "qwen2.5:3b"]}], f)
            sizes = models.discover_sizes(path=table)
        self.assertEqual(sizes["qwen2.5:3b"], 2.0)
        self.assertEqual(sizes["qwen-seat"], 2.0)


class ClientWiringTests(unittest.TestCase):
    def test_selection_seats_and_the_header_says_so(self):
        src = open(os.path.join(os.path.dirname(__file__), "..",
                                "source", "app",
                                "ai-client.py")).read()
        self.assertIn("target=self._seat_current_model", src)
        self.assertIn("model_stacks.seat_model(name)", src)
        # the seat gate is the MACHINE fit (2026-11-18 doctrine:
        # a momentary free-memory check refused the paired
        # voice on a busy desktop); the header speaks in short
        # states, details in the tooltip
        self.assertIn("model_stacks.machine_fit(", src)
        self.assertIn("● seated", src)
        self.assertIn("too big for this machine", src)


if __name__ == "__main__":
    unittest.main()
