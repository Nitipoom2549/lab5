import io
import os
import tempfile
import unittest
from contextlib import redirect_stdout

from src.main import main


class TestCli(unittest.TestCase):
    def _run(self, argv):
        buffer = io.StringIO()
        with redirect_stdout(buffer):
            code = main(argv)
        return code, buffer.getvalue()

    def test_probe_prints_id_and_region(self):
        code, out = self._run(
            ["--idss", "8", "--vp", "-4", "--vgs", "-2", "--vds", "1"]
        )
        self.assertEqual(code, 0)
        self.assertIn("1.500", out)
        self.assertIn("ohmic", out)

    def test_probe_cutoff_prints_warning(self):
        code, out = self._run(
            ["--idss", "8", "--vp", "-4", "--vgs", "-4", "--vds", "10"]
        )
        self.assertEqual(code, 0)
        self.assertIn("cutoff", out)
        self.assertIn("WARNING", out)

    def test_probe_requires_both_flags(self):
        code, out = self._run(["--idss", "8", "--vp", "-4", "--vgs", "-2"])
        self.assertEqual(code, 2)
        self.assertIn("--vgs and --vds", out)

    def test_invalid_vp_exits_2(self):
        code, out = self._run(
            ["--idss", "8", "--vp", "4", "--vgs", "-2", "--vds", "1"]
        )
        self.assertEqual(code, 2)
        self.assertIn("VP", out)

    def test_warning_case_returns_zero(self):
        with tempfile.TemporaryDirectory() as tmp:
            code, out = self._run(
                [
                    "--idss", "8", "--vp", "-4", "--vdd", "6",
                    "--rd", "2", "--rs", "1", "--outdir", tmp,
                ]
            )
        self.assertEqual(code, 0)
        self.assertIn("WARNING", out)

    def test_invalid_vgs_neg_rejected_before_output(self):
        code, out = self._run(
            ["--idss", "8", "--vp", "-4", "--vgs-neg", "1", "--outdir", "unused"]
        )
        self.assertEqual(code, 2)
        self.assertIn("--vgs-neg", out)
        self.assertNotIn("IDQ", out)

    def test_vgs_neg_below_vp_rejected(self):
        code, out = self._run(
            ["--idss", "8", "--vp", "-4", "--vgs-neg", "-10", "--outdir", "unused"]
        )
        self.assertEqual(code, 2)
        self.assertIn("--vgs-neg", out)

    def test_invalid_vds_max_rejected(self):
        code, out = self._run(
            ["--idss", "8", "--vp", "-4", "--vds-max", "0", "--outdir", "unused"]
        )
        self.assertEqual(code, 2)
        self.assertIn("--vds-max", out)

    def test_mode_filter_only_affects_output_curves(self):
        with tempfile.TemporaryDirectory() as tmp:
            code, _ = self._run(
                ["--idss", "8", "--vp", "-4", "--mode", "vgs0", "--outdir", tmp]
            )
            self.assertEqual(code, 0)
            report = os.path.join(tmp, "report.html")
            with open(report, encoding="utf-8") as handle:
                text = handle.read()
            for mode in ("vgs0", "vgsneg", "cutoff"):
                self.assertIn(f"<td>{mode}</td>", text)
            for name in (
                "output_curves.png",
                "transfer_curve.png",
                "jfet_states.png",
                "report.html",
                "interactive.html",
            ):
                self.assertTrue(os.path.exists(os.path.join(tmp, name)))


if __name__ == "__main__":
    unittest.main()
