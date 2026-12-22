import os
import re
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

    def test_defaults_outside_nominal_ranges_are_preserved(self):
        with tempfile.TemporaryDirectory() as tmp:
            text = self._write(
                tmp,
                idss_ma=50,
                vp_v=-12,
                vdd_v=12.5,
                rd_kohm=20,
                rs_kohm=10,
                vgs_neg_v=-10.3,
                vds_max_v=60,
            )

        def tag(name):
            match = re.search(r'<input[^>]*id="%s"[^>]*>' % name, text)
            self.assertIsNotNone(match)
            return match.group(0)

        self.assertIn('max="50"', tag("idss"))
        self.assertIn('value="50"', tag("idss"))
        self.assertIn('min="-12"', tag("vp"))
        self.assertIn('value="-12"', tag("vp"))
        self.assertIn('step="any"', tag("vdd"))
        self.assertIn('value="12.5"', tag("vdd"))
        self.assertIn('min="-12"', tag("vgsneg"))
        self.assertIn('value="-10.3"', tag("vgsneg"))
        self.assertIn('max="60"', tag("vdsmax"))
        self.assertIn('"idss": 50', text)
        self.assertIn('"vp": -12', text)

    def test_runtime_conditions_keep_inequality(self):
        with tempfile.TemporaryDirectory() as tmp:
            text = self._write(tmp)
        self.assertIn("VGS <= VP (", text)
        self.assertIn("vgsNeg === 0", text)

    def test_self_check_expectations_match_python_model(self):
        from src.interactive import self_check_cases
        from src.jfet_model import drain_current
        from src.self_bias import solve_q_point

        cases = {case["id"]: case for case in self_check_cases()}
        self.assertEqual(
            sorted(cases),
            ["AC-01", "AC-02", "AC-03", "AC-04", "AC-05", "AC-06", "AC-07"],
        )
        id_ma, region = drain_current(8, -4, 0, 10)
        self.assertAlmostEqual(cases["AC-01"]["expected_id"], id_ma, places=6)
        self.assertEqual(cases["AC-01"]["expected_region"], region)
        q5 = solve_q_point(15, 2, 1, 8, -4)
        self.assertAlmostEqual(cases["AC-05"]["expected"]["idq"], q5["idq_ma"], places=6)
        self.assertAlmostEqual(cases["AC-05"]["expected"]["vgsq"], q5["vgsq_v"], places=6)
        self.assertAlmostEqual(cases["AC-05"]["expected"]["vdsq"], q5["vdsq_v"], places=6)
        self.assertEqual(cases["AC-05"]["expected"]["region"], q5["region"])
        q6 = solve_q_point(6, 2, 1, 8, -4)
        self.assertEqual(cases["AC-06"]["expected"]["status"], q6["status"])
        self.assertTrue(cases["AC-06"]["expected"]["status"].startswith("WARNING"))
        with self.assertRaises(ValueError):
            solve_q_point(15, 2, 1, 8, 4)
        self.assertTrue(cases["AC-07"]["expected_error"])
        with tempfile.TemporaryDirectory() as tmp:
            text = self._write(tmp)
        self.assertIn("var CASES = ", text)
        self.assertIn(q6["status"], text)

    def test_outputs_interactive_page_is_current(self):
        with tempfile.TemporaryDirectory() as tmp:
            generated = self._write(tmp)
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        path = os.path.join(root, "outputs", "interactive.html")
        with open(path, encoding="utf-8") as handle:
            committed = handle.read()
        self.assertEqual(committed, generated)


if __name__ == "__main__":
    unittest.main()
