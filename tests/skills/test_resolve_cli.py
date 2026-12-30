"""Unit tests for skills/core/tuyaopen-start/scripts/resolve_cli.py."""

import json
import os
import sys
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "skills", "core", "tuyaopen-start", "scripts"))
import resolve_cli


class TestResolveCli(unittest.TestCase):
    def test_find_node_finds_executable(self):
        node = resolve_cli.find_node()
        self.assertTrue(os.path.isfile(node) or node == "node")

    def test_resolve_via_env_override(self):
        fake_cli = "/tmp/fake_tuyaopen_cli.js"
        with mock.patch.dict(os.environ, {"TUYAOPEN_CLI_PATH": fake_cli}):
            with mock.patch("os.path.isfile", side_effect=lambda p: p == fake_cli):
                res = resolve_cli.resolve_cli()
                self.assertTrue(res["ok"])
                self.assertEqual(res["type"], "env")
                self.assertEqual(res["executable"], os.path.abspath(fake_cli))

    def test_resolve_via_path(self):
        with mock.patch.dict(os.environ, {}, clear=True):
            with mock.patch("shutil.which", return_value="/usr/bin/tuyaopen-cli"):
                with mock.patch("os.path.isfile", return_value=True):
                    res = resolve_cli.resolve_cli()
                    self.assertTrue(res["ok"])
                    self.assertEqual(res["type"], "path")
                    self.assertEqual(res["executable"], "/usr/bin/tuyaopen-cli")

    def test_release_before_ide_discovery(self):
        launcher = 'tuyaopen-cli.cmd' if sys.platform == 'win32' else 'tuyaopen-cli'
        expected = os.path.expanduser(os.path.join('~', '.tuya-emb', 'bin', launcher))
        with mock.patch.dict(os.environ, {'TUYAOPEN_CLI_PATH': ''}), \
                mock.patch('shutil.which', return_value=None), \
                mock.patch('os.path.isfile', side_effect=lambda p: p == expected), \
                mock.patch('os.access', return_value=True):
            found = resolve_cli.resolve_cli()
            self.assertEqual(found['type'], 'release')
            self.assertEqual(found['command'], [expected])

    def test_version_checks_the_selected_binary_with_time_for_verification(self):
        for payload in ({"version": "1.2.3"}, {"ok": True, "data": {"version": "1.2.3"}}):
            result = {"command": ["path with spaces", "cli.js"]}
            with mock.patch("subprocess.check_output", return_value=json.dumps(payload)) as check:
                resolve_cli.probe_version(result)
            self.assertEqual(result["version"], "1.2.3")
            self.assertEqual(check.call_args.args[0], result["command"] + ["--version", "--json"])
            self.assertEqual(check.call_args.kwargs["timeout"], 30)
            self.assertNotIn("versionError", result)

    def test_version_failure_is_diagnostic_and_does_not_switch_launcher(self):
        for exc, reason in (
            (resolve_cli.subprocess.TimeoutExpired("hidden", 30), "timeout"),
            (OSError("hidden"), "launch_failed"),
            (ValueError("hidden"), "invalid_response"),
        ):
            result = {"command": ["cli"], "resolved": True}
            with mock.patch("subprocess.check_output", side_effect=exc) as check:
                resolve_cli.probe_version(result)
            check.assert_called_once()
            self.assertTrue(result["resolved"])
            self.assertEqual(result["versionError"], reason)
            self.assertEqual(result["version"], "unknown")
            self.assertNotIn("hidden", json.dumps(result))

    def test_resolve_not_found(self):
        with mock.patch.dict(os.environ, {}, clear=True):
            with mock.patch("shutil.which", return_value=None):
                with mock.patch("os.path.isfile", return_value=False):
                    with mock.patch("glob.glob", return_value=[]):
                        with mock.patch("subprocess.check_output", side_effect=Exception("no npm")):
                            res = resolve_cli.resolve_cli()
                            self.assertFalse(res["ok"])
                            self.assertIn("not found", res["error"])


if __name__ == "__main__":
    unittest.main()
