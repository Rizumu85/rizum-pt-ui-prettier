"""Exercise the check launchers without starting Painter or using the registry."""

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from tools import painter_close_check as close_check, painter_perf_check as perf_check


class PainterCheckTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.script = self.root / "plugins" / "kit" / "tools" / "check.py"
        self.script.parent.mkdir(parents=True)
        self.script.touch()
        (self.root / "startup").mkdir()
        self.run_dir = self.root / "results"
        self.run_dir.mkdir()
        self.process = mock.Mock(pid=42)
        self.process.poll.return_value = None
        self.commands = []

    def run_check(self, tool, other_running):
        def command(args, **kwargs):
            self.commands.append(args)
            if args[0] == "tasklist":
                return mock.Mock(stdout='"Painter","23","Console"' if other_running else "")
            if args[:2] == ["reg", "export"]:
                Path(args[3]).touch()

        with (
            mock.patch.dict(sys.modules, {"painter_close_check": close_check}),
            mock.patch.dict(os.environ, {"LOCALAPPDATA": str(self.root)}),
            mock.patch.object(tool, "__file__", str(self.script)),
            mock.patch.object(tempfile, "mkdtemp", return_value=str(self.run_dir)),
            mock.patch.object(close_check, "_export_settings", side_effect=[{"Rizum": ("before.reg", b"old")}, {}]),
            mock.patch.object(subprocess, "run", side_effect=command),
            mock.patch.object(subprocess, "Popen", return_value=self.process),
            mock.patch("time.sleep"),
        ):
            self.assertEqual(tool.main(["--painter", str(self.script), "--timeout", "0"]), 2)
        self.assertFalse((self.root / "startup" / tool.STARTUP_NAME).exists())

    def test_close_check_waits_for_termination_before_restoring_settings(self):
        self.run_check(close_check, False)
        self.process.terminate.assert_called_once()
        self.process.wait.assert_called_once()
        self.assertIn(["reg", "import", "before.reg"], self.commands)

    def test_close_check_leaves_another_session_settings_alone(self):
        self.run_check(close_check, True)
        self.assertFalse(any(cmd[:2] == ["reg", "import"] for cmd in self.commands))

    def test_perf_check_leaves_another_session_recent_projects_alone(self):
        self.run_check(perf_check, True)
        self.assertFalse(any(cmd[:2] == ["reg", "import"] for cmd in self.commands))
