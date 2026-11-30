import importlib.util
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch


def load_switch():
    path = Path(__file__).resolve().parents[1] / "scripts/switch-alpha-release.py"
    spec = importlib.util.spec_from_file_location("switch_alpha_release", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class AndroidInstallTest(unittest.TestCase):
    def test_stream_size_and_post_install_readback(self):
        switch = load_switch()
        with tempfile.TemporaryDirectory() as directory:
            apk = Path(directory) / "candidate.apk"
            apk.write_bytes(b"apk fixture")
            def receive(argv, *, stdin, **kwargs):
                self.assertEqual(argv, switch.ANDROID + ["install", "-r", "-S", "11"])
                self.assertEqual(stdin.read(), b"apk fixture")
                return subprocess.CompletedProcess(argv, 0, "Success", "")
            with patch.object(switch, "installed", side_effect=["old", "new"]) as readback, \
                 patch.object(switch.subprocess, "run", side_effect=receive):
                switch.install(apk, "new")
                self.assertEqual(readback.call_count, 2)

    def test_success_message_with_wrong_installed_hash_is_rejected(self):
        switch = load_switch()
        with tempfile.TemporaryDirectory() as directory:
            apk = Path(directory) / "candidate.apk"
            apk.write_bytes(b"apk")
            with patch.object(switch, "installed", return_value="old"), \
                 patch.object(switch.subprocess, "run", return_value=subprocess.CompletedProcess([], 0, "Success", "")), \
                 self.assertRaises(RuntimeError):
                switch.install(apk, "new")
