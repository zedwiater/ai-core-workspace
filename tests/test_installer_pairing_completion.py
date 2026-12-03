"""The installer's seat step completes the base function (Zak,
2026-11-18, carried into the seat era 2026-12-02): the resident
model is read and proven from the seat's /v1/models whenever the
door answers — not only on a fresh machine — and the installer
stays hands-off an owner's stack: it never installs, enables,
pulls or creates a model door."""
import os
import unittest

ROOT = os.path.join(os.path.dirname(__file__), "..")
SRC = open(os.path.join(ROOT, "install.sh")).read()


class PairingCompletionTests(unittest.TestCase):
    def test_resident_model_read_whenever_the_door_answers(self):
        self.assertIn("EXISTING_MODELS=$(", SRC)
        self.assertIn("/v1/models", SRC)
        self.assertIn('SED_MODEL=$(echo "$EXISTING_MODELS"', SRC)
        self.assertNotIn("ollama pull", SRC)

    def test_no_model_is_rebuilt_or_created(self):
        self.assertNotIn("ollama create", SRC)
        self.assertIn("merge mode", SRC)
        self.assertIn("nothing installed,", SRC)

    def test_settings_live_in_the_seat_table_not_a_modelfile(self):
        self.assertNotIn("PARAMETER temperature", SRC)
        self.assertNotIn("PARAMETER num_gpu", SRC)
        self.assertIn("seats.json", SRC)

    def test_installer_never_installs_or_enables_a_door(self):
        self.assertNotIn("/etc/systemd/system/ollama.service.d", SRC)
        self.assertNotIn("enable --now ollama", SRC)
        self.assertNotIn("ollama pull", SRC)
        self.assertNotIn("ollama create", SRC)

    def test_seat_is_proven_and_counted(self):
        self.assertIn("Seated and proven by /v1/models", SRC)
        self.assertIn("SEAT_CHECKED", SRC)
        self.assertIn("talking model seated (proven by the seat's "
                      "/v1/models)", SRC)
        self.assertIn("INCOMPLETE: the talking model did not seat",
                      SRC)


if __name__ == "__main__":
    unittest.main()
