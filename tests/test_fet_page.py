import io
import json
import os
import re
import tempfile
import unittest
from contextlib import redirect_stdout

from src.fet_bias import CASE_SPECS, limit_cases, sensitivity_studies, solve_case
from src.fet_page import write_fet_analyzer_page
from src.main import main


class TestFetAnalyzerPage(unittest.TestCase):
    def _write(self, tmp):
        path = os.path.join(tmp, "fet_analyzer.html")
        self.assertEqual(write_fet_analyzer_page(path), path)
        with open(path, encoding="utf-8") as handle:
            return handle.read()

    def _embedded(self, text, name):
        match = re.search(r"var %s = (.*?);\n" % re.escape(name), text)
        self.assertIsNotNone(match, f"missing embedded {name}")
        return json.loads(match.group(1))

    def test_writes_ui_controls_and_result_ids(self):
        with tempfile.TemporaryDirectory() as tmp:
            text = self._write(tmp)
        for element_id in (
            "preset",
            "family",
            "bias",
            "params",
            "reset",
            "case-note",
            "circuit",
            "transfer-plot",
            "loadline-plot",
            "status-badge",
            "idq",
            "vgsq",
            "vdsq",
            "vdssat",
            "region",
            "vg",
            "vs",
            "vd",
            "eq-device",
            "eq-bias",
            "eq-node",
            "eq-check",
            "coverage-body",
            "limits-body",
            "sensitivity-body",
            "selfcheck-summary",
        ):
            self.assertIn(f'id="{element_id}"', text)
        self.assertIn("Lab 06", text)
        self.assertIn("FET Bias &amp; Q-Point Analyzer", text)

    def test_has_no_external_resources(self):
        with tempfile.TemporaryDirectory() as tmp:
            text = self._write(tmp)
        self.assertNotIn("http://", text)
        self.assertNotIn("https://", text)
        self.assertNotIn("<script src=", text)
        self.assertNotIn("<link ", text)

    def test_embeds_model_plots_circuit_and_selfcheck_functions(self):
        with tempfile.TemporaryDirectory() as tmp:
            text = self._write(tmp)
        for name in (
            "function solveQPoint",
            "function runSelfCheck",
            "function drawTransferGraph",
            "function drawLoadLineGraph",
            "function circuitSvg",
            "function updateResult",
            "function renderParams",
        ):
            self.assertIn(name, text)
        for case_id in [f"EE0{i}" for i in range(1, 10)]:
            self.assertIn(case_id, text)
        for label in (
            "WARNING: model not applicable (device in ohmic region)",
            "WARNING: model not applicable (VDSQ < 0 V)",
            "CUTOFF",
            "VGS ≤ 0",
            "IG ≈ 0",
            "1 MΩ",
        ):
            self.assertIn(label, text)

    def test_selfcheck_data_is_seeded_from_python_model(self):
        with tempfile.TemporaryDirectory() as tmp:
            text = self._write(tmp)
        embedded = self._embedded(text, "SELF_CHECK")
        coverage = {item["id"]: item for item in embedded["coverage"]}
        for case in CASE_SPECS:
            self.assertIn(case["id"], coverage)
            q = solve_case(case["id"])
            self.assertAlmostEqual(coverage[case["id"]]["expected"]["idq_ma"], q["idq_ma"], places=9)
            self.assertAlmostEqual(coverage[case["id"]]["expected"]["vgsq_v"], q["vgsq_v"], places=9)
            self.assertAlmostEqual(coverage[case["id"]]["expected"]["vdsq_v"], q["vdsq_v"], places=9)
            self.assertEqual(coverage[case["id"]]["expected"]["region"], q["region"])
            self.assertEqual(coverage[case["id"]]["expected"]["status"], q["status"])
        limits = {item["id"]: item for item in embedded["limits"]}
        for case in limit_cases():
            self.assertEqual(limits[case["id"]]["expected_error"], case["expected_error"])
            if not case["expected_error"]:
                self.assertEqual(limits[case["id"]]["expected"]["region"], case["expected"]["region"])
        studies = {item["id"]: item for item in embedded["sensitivity"]}
        for study in sensitivity_studies():
            self.assertAlmostEqual(studies[study["id"]]["expected"]["idq_ma"], study["q"]["idq_ma"], places=9)

    def test_outputs_fet_analyzer_page_is_current(self):
        with tempfile.TemporaryDirectory() as tmp:
            generated = self._write(tmp)
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        path = os.path.join(root, "outputs", "fet_analyzer.html")
        with open(path, encoding="utf-8") as handle:
            committed = handle.read()
        self.assertEqual(committed, generated)

    def test_cli_writes_fet_analyzer_page(self):
        with tempfile.TemporaryDirectory() as tmp:
            buffer = io.StringIO()
            with redirect_stdout(buffer):
                code = main(["--outdir", tmp])
            self.assertEqual(code, 0)
            path = os.path.join(tmp, "fet_analyzer.html")
            self.assertTrue(os.path.exists(path))
            with open(path, encoding="utf-8") as handle:
                text = handle.read()
            self.assertIn("FET Bias &amp; Q-Point Analyzer", text)
            self.assertIn("fet_analyzer.html", buffer.getvalue())


if __name__ == "__main__":
    unittest.main()
