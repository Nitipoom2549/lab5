import os
import tempfile
import unittest

from src.interactive import write_interactive_page


class TestInteractivePage(unittest.TestCase):
    def _write(self, tmp, **over):
        args = dict(
            idss_ma=8,
            vp_v=-4,
            vdd_v=15,
            rd_kohm=2,
            rs_kohm=1,
            vgs_neg_v=-2,
            vds_max_v=10,
        )
        args.update(over)
        path = os.path.join(tmp, "interactive.html")
        self.assertEqual(write_interactive_page(**args, out_path=path), path)
        with open(path, encoding="utf-8") as handle:
            return handle.read()

    def test_writes_controls_with_defaults(self):
        with tempfile.TemporaryDirectory() as tmp:
            text = self._write(tmp)
        for name in ("idss", "vp", "vdd", "rd", "rs", "vgsneg", "vdsmax"):
            self.assertIn(f'id="{name}"', text)
        self.assertIn('id="reset"', text)
        self.assertIn('value="8"', text)
        self.assertIn('value="-4"', text)

    def test_has_no_external_resources(self):
        with tempfile.TemporaryDirectory() as tmp:
            text = self._write(tmp)
        self.assertNotIn("http://", text)
        self.assertNotIn("https://", text)
        self.assertNotIn("<script src=", text)

    def test_embeds_model_and_selfcheck(self):
        with tempfile.TemporaryDirectory() as tmp:
            text = self._write(tmp)
        for name in (
            "function drainCurrent",
            "function transferCurrent",
            "function solveQPoint",
            "function runSelfCheck",
        ):
            self.assertIn(name, text)
        for case in ("AC-01", "AC-02", "AC-03", "AC-04", "AC-05", "AC-06", "AC-07"):
            self.assertIn(case, text)

    def test_draws_curves_and_conditions(self):
        with tempfile.TemporaryDirectory() as tmp:
            text = self._write(tmp)
        for name in ("out0", "out1", "out2", "transfer"):
            self.assertIn(f'id="{name}"', text)
        for fn in ("function drawOutput", "function drawTransfer", "function drawStates"):
            self.assertIn(fn, text)
        for cond in ("VGS = 0 V", "VP &lt; VGS &lt; 0", "VGS &lt;= VP"):
            self.assertIn(cond, text)

    def test_has_self_bias_circuit(self):
        with tempfile.TemporaryDirectory() as tmp:
            text = self._write(tmp)
        self.assertIn('id="circuit"', text)
        for label in (
            "+VDD",
            "RD",
            "Q1 (N-JFET)",
            "RG",
            "1 MΩ (typical)",
            "RS",
            "GND",
            "IG ≈ 0",
        ):
            self.assertIn(label, text)
        for name in ("c-vdd", "c-rd", "c-rs"):
            self.assertIn(f'id="{name}"', text)


if __name__ == "__main__":
    unittest.main()
