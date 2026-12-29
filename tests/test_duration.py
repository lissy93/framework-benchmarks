import sys
import unittest
from contextlib import ExitStack
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

from click.testing import CliRunner

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from verify import lint, test


class FormatDurationTests(unittest.TestCase):
    def test_duration_boundaries(self):
        cases = (
            (-119960, "-120.0s"),
            (-1, "-0.0s"),
            (0, "0.0s"),
            (60, "0.1s"),
            (3600, "3.6s"),
            (59949, "59.9s"),
            (59960, "1m 0.0s"),
            (60000, "1m 0.0s"),
            (60010, "1m 0.0s"),
            (119949, "1m 59.9s"),
            (119960, "2m 0.0s"),
            (3599949, "59m 59.9s"),
            (3599960, "60m 0.0s"),
            (3600000, "60m 0.0s"),
            (7259960, "121m 0.0s"),
        )
        for module in (lint, test):
            for milliseconds, expected in cases:
                with self.subTest(module=module.__name__, milliseconds=milliseconds):
                    self.assertEqual(module.format_duration(milliseconds), expected)

    def test_commands_display_carried_duration(self):
        config = {"frameworks": [{"id": "example", "build": {"lintFiles": ["*.js"]}}]}
        commands = (
            (lint, "lint", "run_command", (True, "")),
            (test, "test", "run_test_with_timeout_and_parsing", (True, 1, 0, 0, [])),
        )
        for module, command_name, runner_name, runner_result in commands:
            with self.subTest(command=command_name), ExitStack() as stack:
                stack.enter_context(patch.object(module, "get_frameworks_config", return_value=config))
                stack.enter_context(patch.object(module, runner_name, return_value=runner_result))
                stack.enter_context(patch.object(
                    module, "time", SimpleNamespace(time=Mock(side_effect=[0, 0, 119.961, 119.961]))
                ))
                if module is lint:
                    stack.enter_context(patch.object(module, "check_lint_command_exists", return_value=True))
                result = CliRunner().invoke(getattr(module, command_name))
                self.assertEqual(result.exit_code, 0, result.output)
                self.assertIn("2m 0.0s", result.output)
                self.assertNotIn("1m 60.0s", result.output)


if __name__ == "__main__":
    unittest.main()
