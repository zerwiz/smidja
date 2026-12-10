"""One agent turn runs the roster's harness, not the machine's extensions."""
import os
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _deps  # noqa: E402

_deps.require()
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "templates" / "smidja"))
from smidja_modules import agent_pi, agents  # noqa: E402
from smidja_modules.data_types import PiRequest  # noqa: E402


def request(**extra):
    base = dict(prompt="hello", system_prompt="sys", model="p/m", thinking="low",
                session_id="s", session_dir="/d", raw_output_path="/d/raw.jsonl",
                tools=["read"], extensions=["ext.ts"], cwd="/d")
    base.update(extra)
    return PiRequest(**base)


class Command(unittest.TestCase):
    def setUp(self):
        self.saved = os.environ.pop("SMIDJA_PI_SEAT_EXTENSIONS", None)

    def tearDown(self):
        os.environ.pop("SMIDJA_PI_SEAT_EXTENSIONS", None)
        if self.saved is not None:
            os.environ["SMIDJA_PI_SEAT_EXTENSIONS"] = self.saved

    def test_the_machine_extensions_stay_out_and_the_declared_ones_load(self):
        cmd = agent_pi.build_command(request(), "p", "m")
        self.assertIn("--no-extensions", cmd)
        self.assertEqual(cmd[cmd.index("-e") + 1], "ext.ts")
        self.assertEqual(cmd[-1], "hello")

    def test_the_operator_may_ask_for_them(self):
        os.environ["SMIDJA_PI_SEAT_EXTENSIONS"] = "1"
        self.assertNotIn("--no-extensions", agent_pi.build_command(request(), "p", "m"))


class Resolver(unittest.TestCase):
    def test_the_fleet_path_is_found(self):
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            door = Path(tmp) / "bin" / "fleet" / "agents-config.sh"
            door.parent.mkdir(parents=True)
            door.write_text("")
            self.assertEqual(agents._resolver(Path(tmp)), door)
            self.assertIsNone(agents._resolver(Path(tmp) / "none"))


if __name__ == "__main__":
    unittest.main()
