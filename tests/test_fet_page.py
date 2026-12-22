import html
import io
import json
import os
import pathlib
import re
import subprocess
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


def _find_headless_browser():
    """Locate Chrome/Edge for an optional end-to-end JavaScript test."""
    env = os.environ.get("FET_TEST_BROWSER")
    candidates = [env] if env else []
    candidates += [
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    ]
    for path in candidates:
        if path and os.path.exists(path):
            return path
    return None


class TestFetAnalyzerBrowser(unittest.TestCase):
    @unittest.skipUnless(_find_headless_browser(), "Chrome/Edge not available for headless JS execution")
    def test_embedded_js_cutoff_graph_invalid_state_and_family_switch(self):
        probe = r"""
<script>
window.addEventListener("load", function () {
  function setPreset(id) {
    var ps = document.getElementById("preset");
    ps.value = id;
    ps.dispatchEvent(new Event("change", {bubbles: true}));
  }
  function setNum(key, value) {
    var el = document.getElementById("p-" + key + "-num");
    el.value = String(value);
    el.dispatchEvent(new Event("input", {bubbles: true}));
  }
  function qPixels() {
    var cv = document.getElementById("transfer-plot");
    var d = cv.getContext("2d").getImageData(0, 0, cv.width, cv.height).data;
    var n = 0;
    for (var i = 0; i < d.length; i += 4) {
      if (Math.abs(d[i] - 122) < 12 && Math.abs(d[i + 1] - 91) < 12 && d[i + 2] < 16) n++;
    }
    return n;
  }
  var out = {};
  out.initialSelfCheck = window.__fet.selfCheck;
  setPreset("EE01");
  setNum("vg", -6);
  out.cutoff = {
    region: window.__fet.q.region,
    vgsq: window.__fet.q.vgsq_v,
    idq: window.__fet.q.idq_ma,
    badge: document.getElementById("status-badge").textContent,
    qPixels: qPixels()
  };
  setNum("vg", 1);
  out.invalid = {
    error: window.__fet.error,
    idqText: document.getElementById("idq").textContent,
    badge: document.getElementById("status-badge").textContent
  };
  setPreset("EE03");
  var fam = document.getElementById("family");
  fam.value = "emosfet";
  fam.dispatchEvent(new Event("change", {bubbles: true}));
  out.familySwitch = {
    preset: document.getElementById("preset").value,
    bias: document.getElementById("bias").value
  };
  var pre = document.createElement("pre");
  pre.id = "fet-test-output";
  pre.textContent = JSON.stringify(out);
  document.body.appendChild(pre);
});
</script>
"""
        browser = _find_headless_browser()
        with tempfile.TemporaryDirectory() as tmp:
            page_path = os.path.join(tmp, "fet_analyzer.html")
            write_fet_analyzer_page(page_path)
            with open(page_path, encoding="utf-8") as handle:
                text = handle.read()
            probe_path = os.path.join(tmp, "fet_analyzer_probe.html")
            with open(probe_path, "w", encoding="utf-8") as handle:
                handle.write(text.replace("</body>", probe + "</body>"))
            cmd = [
                browser,
                "--headless=new",
                "--disable-gpu",
                "--no-first-run",
                "--no-default-browser-check",
                "--disable-extensions",
                "--user-data-dir=" + os.path.join(tmp, "profile"),
                "--virtual-time-budget=3000",
                "--dump-dom",
                pathlib.Path(probe_path).as_uri(),
            ]
            result = subprocess.run(cmd, capture_output=True, timeout=60)
            dom = result.stdout.decode("utf-8", errors="replace")
            match = re.search(r'<pre id="fet-test-output">(.*?)</pre>', dom, re.S)
            self.assertIsNotNone(match, "headless browser did not run the page probe")
            data = json.loads(html.unescape(match.group(1)))

            # Corrupt one embedded expectation: the page must refuse to show PASS.
            seed = re.search(r"var SELF_CHECK = (.*?);\n", text)
            self.assertIsNotNone(seed)
            self_check = json.loads(seed.group(1))
            self_check["coverage"][0]["expected"]["idq_ma"] += 100.0
            bad_text = text[:seed.start(1)] + json.dumps(self_check, ensure_ascii=False) + text[seed.end(1):]
            fail_probe = r"""
<script>
window.addEventListener("load", function () {
  var warning = document.getElementById("warning");
  var out = {
    badge: document.getElementById("status-badge").textContent,
    warningShown: warning.style.display,
    warningText: warning.textContent,
    selfCheck: window.__fet.selfCheck
  };
  var pre = document.createElement("pre");
  pre.id = "fet-fail-output";
  pre.textContent = JSON.stringify(out);
  document.body.appendChild(pre);
});
</script>
"""
            fail_path = os.path.join(tmp, "fet_analyzer_fail_probe.html")
            with open(fail_path, "w", encoding="utf-8") as handle:
                handle.write(bad_text.replace("</body>", fail_probe + "</body>"))
            fail_cmd = [
                browser,
                "--headless=new",
                "--disable-gpu",
                "--no-first-run",
                "--no-default-browser-check",
                "--disable-extensions",
                "--user-data-dir=" + os.path.join(tmp, "profile2"),
                "--virtual-time-budget=3000",
                "--dump-dom",
                pathlib.Path(fail_path).as_uri(),
            ]
            fail_result = subprocess.run(fail_cmd, capture_output=True, timeout=60)
        fail_dom = fail_result.stdout.decode("utf-8", errors="replace")
        fail_match = re.search(r'<pre id="fet-fail-output">(.*?)</pre>', fail_dom, re.S)
        self.assertIsNotNone(fail_match, "headless browser did not run the self-check fail probe")
        fail_data = json.loads(html.unescape(fail_match.group(1)))

        self.assertTrue(data["initialSelfCheck"]["allPass"])
        self.assertEqual(data["initialSelfCheck"]["coveragePass"], 9)
        self.assertEqual(data["initialSelfCheck"]["limitsPass"], 3)
        self.assertEqual(data["initialSelfCheck"]["sensitivityPass"], 3)
        self.assertEqual(data["cutoff"]["region"], "cutoff")
        self.assertAlmostEqual(data["cutoff"]["vgsq"], -6.0, places=9)
        self.assertAlmostEqual(data["cutoff"]["idq"], 0.0, places=9)
        self.assertEqual(data["cutoff"]["badge"], "CUTOFF")
        self.assertGreater(data["cutoff"]["qPixels"], 30)
        self.assertIn("VGS > 0 V", data["invalid"]["error"])
        self.assertEqual(data["invalid"]["idqText"], "—")
        self.assertEqual(data["invalid"]["badge"], "INVALID")
        self.assertEqual(data["familySwitch"], {"preset": "EE08", "bias": "divider"})
        self.assertFalse(fail_data["selfCheck"]["allPass"])
        self.assertEqual(fail_data["badge"], "WARNING")
        self.assertEqual(fail_data["warningShown"], "block")
        self.assertIn("SELF-CHECK FAIL", fail_data["warningText"])


if __name__ == "__main__":
    unittest.main()
