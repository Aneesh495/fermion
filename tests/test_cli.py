import contextlib
import io
import unittest
from unittest.mock import patch

from runtime import cli


class TestDemoStatus(unittest.TestCase):
    def test_failed_stage_stops_demo(self):
        stages = ("cmd_diagnostics", "cmd_qpe", "cmd_anyon", "cmd_ecc", "cmd_chsh")
        for failing in stages:
            with self.subTest(failing=failing), contextlib.ExitStack() as stack:
                out = stack.enter_context(contextlib.redirect_stdout(io.StringIO()))
                mocks = {
                    stage: stack.enter_context(patch.object(cli, stage, return_value=int(stage == failing)))
                    for stage in stages
                }
                self.assertEqual(cli.cmd_demo(object()), 1)
                mocks[failing].assert_called_once()
                for later in stages[stages.index(failing) + 1:]:
                    mocks[later].assert_not_called()
                self.assertNotIn("All Subsystems Verified Successfully", out.getvalue())

    def test_successful_demo_reports_success(self):
        with contextlib.ExitStack() as stack:
            out = stack.enter_context(contextlib.redirect_stdout(io.StringIO()))
            for stage in ("cmd_diagnostics", "cmd_qpe", "cmd_anyon", "cmd_ecc", "cmd_chsh"):
                stack.enter_context(patch.object(cli, stage, return_value=0))
            self.assertEqual(cli.cmd_demo(object()), 0)
            self.assertIn("All Subsystems Verified Successfully", out.getvalue())


class TestCliHelp(unittest.TestCase):
    def test_help_is_available_before_installing_solver_dependencies(self):
        import subprocess
        import sys

        result = subprocess.run(
            [sys.executable, "-E", "-S", "-m", "runtime.cli", "--help"],
            capture_output=True,
            text=True,
            timeout=15,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("usage: fermion", result.stdout)
        self.assertIn("ecc", result.stdout)


class TestMissingQdk(unittest.TestCase):
    def test_diagnostics_without_qdk_explains_the_install(self):
        import subprocess
        import sys

        run = subprocess.run(
            [sys.executable, "-E", "-S", "-m", "runtime.cli", "diagnostics"],
            capture_output=True, text=True, timeout=15,
        )
        self.assertEqual(run.returncode, 2, run.stdout + run.stderr)
        self.assertIn("QDK is not installed", run.stderr)
        self.assertIn("python -m pip install qdk scipy networkx", run.stderr)
        self.assertNotIn("Traceback", run.stderr)


class TestQpeArguments(unittest.TestCase):
    def test_precision_that_overflows_qsharp_integer_shifts_is_rejected_by_cli(self):
        import subprocess
        import sys

        for bits in ("63", "64"):
            with self.subTest(bits=bits):
                run = subprocess.run(
                    [sys.executable, "-E", "-S", "-c",
                     "import sys, types; from runtime import cli; "
                     "driver = types.ModuleType('runtime.driver'); driver.FermionDriver = object; "
                     "sys.modules[driver.__name__] = driver; cli.cmd_qpe = lambda *a, **kw: 0; cli.main()",
                     "qpe", "--bits", bits],
                    capture_output=True, text=True, timeout=15,
                )
                self.assertEqual(run.returncode, 2, run.stdout + run.stderr)
                self.assertIn("--bits: must not exceed 62", run.stderr)
                self.assertNotIn("Traceback", run.stderr)

    def test_nonpositive_precision_fails_before_loading_the_simulator(self):
        import subprocess
        import sys

        for value in ("0", "-1"):
            with self.subTest(value=value):
                result = subprocess.run(
                    [sys.executable, "-m", "runtime.cli", "qpe", "--bits", value],
                    capture_output=True,
                    text=True,
                    timeout=15,
                )
                self.assertEqual(result.returncode, 2, result.stderr)
                self.assertIn("--bits: must be a positive integer", result.stderr)
                self.assertNotIn("Traceback", result.stderr)


class TestCHSHResult(unittest.TestCase):
    def test_demonstration_does_not_claim_success_without_violation(self):
        from unittest.mock import Mock

        driver = Mock()
        driver.run_chsh_test.return_value = {
            "E00": 0.5, "E01": 0.5, "E10": 0.5, "E11": -0.5,
            "S": 2.0, "violates_classical": False,
        }
        with contextlib.ExitStack() as stack:
            out = stack.enter_context(contextlib.redirect_stdout(io.StringIO()))
            for stage in ("cmd_diagnostics", "cmd_qpe", "cmd_anyon", "cmd_ecc"):
                stack.enter_context(patch.object(cli, stage, return_value=0))
            self.assertEqual(cli.cmd_demo(driver), 1)
        driver.run_chsh_test.assert_called_once_with(shots=500)
        self.assertIn("No Bell inequality violation observed", out.getvalue())
        self.assertNotIn("All Subsystems Verified Successfully", out.getvalue())
