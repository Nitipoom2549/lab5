"""Write a standalone interactive JFET lab page (HTML + vanilla JS, no server)."""

import json
import os
from string import Template

from src.jfet_model import drain_current
from src.self_bias import solve_q_point


def _fmt(value: float) -> str:
    return f"{value:g}"


def _js_number(value: float):
    value = float(value)
    return int(value) if value.is_integer() else value


def _slider_specs(
    idss_ma: float,
    vp_v: float,
    vdd_v: float,
    rd_kohm: float,
    rs_kohm: float,
    vgs_neg_v: float,
    vds_max_v: float,
) -> tuple[dict, dict]:
    """Return slider defaults and bounds that always include the CLI default."""
    defaults = {
        "idss": idss_ma,
        "vp": vp_v,
        "vdd": vdd_v,
        "rd": rd_kohm,
        "rs": rs_kohm,
        "vgsneg": vgs_neg_v,
        "vdsmax": vds_max_v,
    }
    nominal = {
        "idss": (1.0, 20.0, 0.5),
        "vp": (-10.0, -0.5, 0.5),
        "vdd": (1.0, 30.0, 1.0),
        "rd": (0.0, 10.0, 0.5),
        "rs": (0.1, 5.0, 0.1),
        "vgsneg": (-10.0, 0.0, 0.1),
        "vdsmax": (2.0, 40.0, 1.0),
    }
    ranges = {}
    for key, (lo, hi, step) in nominal.items():
        value = float(defaults[key])
        if key == "vgsneg":
            lo = min(lo, float(vp_v), value)
            hi = max(hi, value)
        else:
            lo = min(lo, value)
            hi = max(hi, value)
        steps = (value - lo) / step
        aligned = abs(steps - round(steps)) < 1e-9
        ranges[key] = {
            "min": _js_number(lo),
            "max": _js_number(hi),
            "step": _js_number(step) if aligned else "any",
        }
    js_defaults = {key: _js_number(value) for key, value in defaults.items()}
    return js_defaults, ranges


def self_check_cases() -> list[dict]:
    """Build AC-01..AC-07 expectations from the Python model for the page self-check."""
    cases = []
    for case_id, args in (
        ("AC-01", (8.0, -4.0, 0.0, 10.0)),
        ("AC-02", (8.0, -4.0, -4.0, 10.0)),
        ("AC-03", (8.0, -4.0, -2.0, 5.0)),
        ("AC-04", (8.0, -4.0, -2.0, 1.0)),
    ):
        id_ma, region = drain_current(*args)
        cases.append(
            {
                "id": case_id,
                "kind": "drain",
                "args": list(args),
                "expected_id": id_ma,
                "expected_region": region,
            }
        )
    q5 = solve_q_point(15.0, 2.0, 1.0, 8.0, -4.0)
    cases.append(
        {
            "id": "AC-05",
            "kind": "qpoint",
            "args": [15.0, 2.0, 1.0, 8.0, -4.0],
            "expected": {
                "idq": q5["idq_ma"],
                "vgsq": q5["vgsq_v"],
                "vdsq": q5["vdsq_v"],
                "region": q5["region"],
            },
        }
    )
    q6 = solve_q_point(6.0, 2.0, 1.0, 8.0, -4.0)
    cases.append(
        {
            "id": "AC-06",
            "kind": "qpoint",
            "args": [6.0, 2.0, 1.0, 8.0, -4.0],
            "expected": {"region": q6["region"], "status": q6["status"]},
        }
    )
    try:
        solve_q_point(15.0, 2.0, 1.0, 8.0, 4.0)
        raised = False
    except ValueError:
        raised = True
    cases.append(
        {
            "id": "AC-07",
            "kind": "error",
            "args": [15.0, 2.0, 1.0, 8.0, 4.0],
            "expected_error": raised,
        }
    )
    return cases


_PAGE = Template(
    """<!doctype html>
<html lang="th">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>JFET Analyzer — Interactive Lab 05</title>
<style>
  :root {
    --navy: #103658;
    --teal: #07766e;
    --orange: #a65a2c;
    --bg: #f3f7fa;
    --line: #cedde7;
  }
  * { box-sizing: border-box; }
  body { margin: 0; background: var(--bg); color: #17344b;
         font: 15px/1.6 "Tahoma", "Leelawadee UI", sans-serif; }
  header { background: var(--navy); color: #fff; padding: 18px 24px; }
  header h1 { margin: 0; font-size: 22px; }
  header p { margin: 4px 0 0; color: #cfe0ec; font-size: 13px; }
  main { max-width: 1200px; margin: 0 auto; padding: 18px 16px 44px; }
  section { background: #fff; border: 1px solid var(--line); border-radius: 10px;
            padding: 16px 18px; margin: 14px 0; }
  h2 { color: var(--navy); font-size: 17px; margin: 0 0 10px; }
  h3 { color: var(--navy); font-size: 14px; margin: 0 0 6px; }
  .controls { display: grid; grid-template-columns: repeat(auto-fit, minmax(240px, 1fr));
              gap: 10px 18px; }
  .control label { display: block; font-size: 12px; color: #486275; }
  .control .row { display: flex; align-items: center; gap: 8px; }
  .control input[type=range] { flex: 1; accent-color: var(--teal); }
  .control output { min-width: 62px; text-align: right; font-weight: 700;
                    font-variant-numeric: tabular-nums; }
  .actions { margin-top: 10px; }
  button { background: var(--navy); color: #fff; border: 0; border-radius: 6px;
           padding: 7px 14px; font: inherit; font-size: 13px; cursor: pointer; }
  .qgrid { display: grid; grid-template-columns: repeat(auto-fit, minmax(130px, 1fr));
           gap: 8px; }
  .qcell { background: #f7fafc; border: 1px solid var(--line); border-radius: 8px;
           padding: 8px 10px; }
  .qcell .k { font-size: 12px; color: #486275; }
  .qcell .v { font-size: 16px; font-weight: 700; font-variant-numeric: tabular-nums; }
  .warn { background: #fff4ea; border-left: 4px solid var(--orange); color: #74421e;
          padding: 9px 12px; border-radius: 4px; margin: 10px 0 0; display: none; }
  .ok { background: #e8f6ef; border-left: 4px solid var(--teal); color: #1d5d51;
        padding: 9px 12px; border-radius: 4px; margin: 10px 0 0; }
  .grid2 { display: grid; grid-template-columns: minmax(280px, 0.9fr) 1.1fr;
           gap: 14px; align-items: start; }
  .grid3 { display: grid; grid-template-columns: repeat(3, 1fr); gap: 10px; }
  .plot { width: 100%; height: auto; display: block; background: #fff; }
  #circuit { width: 100%; height: auto; max-height: 440px; display: block; }
  .cond { font-size: 12px; color: #486275; margin: 2px 0 6px; }
  .state-row { display: grid; grid-template-columns: 110px 1fr 130px; gap: 10px;
               align-items: center; margin: 6px 0; }
  .bar { position: relative; height: 22px; background: #e6ecf2;
         border: 1px solid var(--line); border-radius: 4px; overflow: hidden; }
  .bar span { display: block; height: 100%; background: #3b78c3; }
  table { border-collapse: collapse; width: 100%; font-size: 13px; }
  th, td { border-bottom: 1px solid var(--line); padding: 6px 8px; text-align: left; }
  th { background: #eaf2f8; }
  .pass { color: #1d5d51; font-weight: 700; }
  .fail { color: #a3251c; font-weight: 700; }
  .hint { font-size: 12px; color: #486275; margin-top: 8px; }
  @media (max-width: 760px) {
    .grid2, .grid3 { grid-template-columns: 1fr; }
  }
</style>
</head>
<body>
<header>
  <h1>JFET Analyzer — Interactive Lab 05</h1>
  <p>N-channel JFET · ปรับค่าแล้วดู Q-point, กราฟ, สถานะ channel และวงจรพร้อมกัน</p>
</header>
<main>
  <section>
    <h2>ปรับพารามิเตอร์</h2>
    <div class="controls">
      <div class="control">
        <label for="idss">IDSS (mA)</label>
        <div class="row">
          <input type="range" id="idss" min="$idss_min" max="$idss_max" step="$idss_step" value="$idss">
          <output id="idss-out" for="idss">$idss mA</output>
        </div>
      </div>
      <div class="control">
        <label for="vp">VP (V)</label>
        <div class="row">
          <input type="range" id="vp" min="$vp_min" max="$vp_max" step="$vp_step" value="$vp">
          <output id="vp-out" for="vp">$vp V</output>
        </div>
      </div>
      <div class="control">
        <label for="vdd">VDD (V)</label>
        <div class="row">
          <input type="range" id="vdd" min="$vdd_min" max="$vdd_max" step="$vdd_step" value="$vdd">
          <output id="vdd-out" for="vdd">$vdd V</output>
        </div>
      </div>
      <div class="control">
        <label for="rd">RD (kΩ)</label>
        <div class="row">
          <input type="range" id="rd" min="$rd_min" max="$rd_max" step="$rd_step" value="$rd">
          <output id="rd-out" for="rd">$rd kΩ</output>
        </div>
      </div>
      <div class="control">
        <label for="rs">RS (kΩ)</label>
        <div class="row">
          <input type="range" id="rs" min="$rs_min" max="$rs_max" step="$rs_step" value="$rs">
          <output id="rs-out" for="rs">$rs kΩ</output>
        </div>
      </div>
      <div class="control">
        <label for="vgsneg">VGS &lt; 0 (V)</label>
        <div class="row">
          <input type="range" id="vgsneg" min="$vgsneg_min" max="$vgsneg_max" step="$vgsneg_step" value="$vgsneg">
          <output id="vgsneg-out" for="vgsneg">$vgsneg V</output>
        </div>
      </div>
      <div class="control">
        <label for="vdsmax">VDS,max (V)</label>
        <div class="row">
          <input type="range" id="vdsmax" min="$vdsmax_min" max="$vdsmax_max" step="$vdsmax_step" value="$vdsmax">
          <output id="vdsmax-out" for="vdsmax">$vdsmax V</output>
        </div>
      </div>
    </div>
    <div class="actions"><button type="button" id="reset">คืนค่าเริ่มต้น</button></div>
    <p class="hint">สไลเดอร์จำกัดช่วงที่แบบจำลองใช้ได้: IDSS &gt; 0, VP &lt; 0, VDS,max &gt; 0; VGS &lt; 0 ถูกบังคับให้อยู่ในช่วง VP…0</p>
  </section>

  <section>
    <h2>Q-point (Self-Bias)</h2>
    <div class="qgrid">
      <div class="qcell"><div class="k">IDQ</div><div class="v" id="idq">—</div></div>
      <div class="qcell"><div class="k">VGSQ</div><div class="v" id="vgsq">—</div></div>
      <div class="qcell"><div class="k">VDSQ</div><div class="v" id="vdsq">—</div></div>
      <div class="qcell"><div class="k">VDS,sat</div><div class="v" id="vdssat">—</div></div>
      <div class="qcell"><div class="k">Region</div><div class="v" id="region">—</div></div>
      <div class="qcell"><div class="k">Status</div><div class="v" id="status">—</div></div>
    </div>
    <div class="warn" id="warning"></div>
  </section>

  <div class="grid2">
    <section>
      <h2>Panel A · วงจร Self-Bias</h2>
      <svg id="circuit" viewBox="0 0 360 440" role="img" aria-label="วงจร Self-Bias ของ N-channel JFET">
        <defs>
          <marker id="jarrow" markerWidth="8" markerHeight="8" refX="7" refY="4" orient="auto">
            <path d="M0 0 L8 4 L0 8 Z" fill="#395f75"/>
          </marker>
        </defs>
        <rect width="360" height="440" fill="#f7fafc" rx="10"/>
        <g stroke="#395f75" stroke-width="2.5" fill="none" stroke-linecap="round">
          <path d="M250 30 V50"/>
          <rect x="238" y="50" width="24" height="56" fill="#ffffff"/>
          <path d="M250 106 V150"/>
          <path d="M250 150 V240" stroke-width="5"/>
          <path d="M250 165 H282"/>
          <path d="M250 225 H282"/>
          <path d="M250 240 V290"/>
          <rect x="238" y="290" width="24" height="56" fill="#ffffff"/>
          <path d="M250 346 V380"/>
          <path d="M150 195 H232"/>
          <path d="M232 165 V225"/>
          <path d="M232 195 H246" marker-end="url(#jarrow)"/>
          <path d="M150 195 V290"/>
          <rect x="138" y="290" width="24" height="56" fill="#ffffff"/>
          <path d="M150 346 V380"/>
          <path d="M150 380 H250"/>
          <path d="M200 380 V388"/>
          <path d="M184 388 H216"/>
          <path d="M190 395 H210"/>
          <path d="M196 402 H204"/>
        </g>
        <g fill="#395f75">
          <circle cx="250" cy="30" r="4"/>
          <circle cx="150" cy="195" r="4"/>
        </g>
        <g fill="#17344b" font-family="Tahoma, sans-serif" font-size="13">
          <text x="250" y="20" text-anchor="middle" font-weight="700" id="c-vdd">+VDD $vdd V</text>
          <text x="274" y="82" font-weight="700" id="c-rd">RD $rd kΩ</text>
          <text x="274" y="322" font-weight="700" id="c-rs">RS $rs kΩ</text>
          <text x="110" y="322" font-weight="700">RG</text>
          <text x="130" y="338" text-anchor="end" font-size="11" fill="#486275">1 MΩ (typical)</text>
          <text x="290" y="169" font-weight="700">D</text>
          <text x="290" y="229" font-weight="700">S</text>
          <text x="136" y="190" font-weight="700">G</text>
          <text x="290" y="200" font-size="12">Q1 (N-JFET)</text>
          <text x="200" y="424" text-anchor="middle" font-weight="700">GND</text>
          <text x="24" y="170" font-size="12" fill="#486275">Gate current</text>
          <text x="24" y="188" font-size="12" fill="#486275">IG ≈ 0</text>
        </g>
      </svg>
    </section>
    <section>
      <h2>Panel B · Transfer Characteristic</h2>
      <canvas class="plot" id="transfer" width="640" height="420"></canvas>
    </section>
  </div>

  <section>
    <h2>Panel C · Output Characteristic ID–VDS</h2>
    <div class="grid3">
      <div>
        <h3>VGS = 0 V</h3>
        <p class="cond" id="cond0">VGS = 0 V</p>
        <canvas class="plot" id="out0" width="380" height="300"></canvas>
      </div>
      <div>
        <h3>VGS &lt; 0</h3>
        <p class="cond" id="cond1">VP &lt; VGS &lt; 0</p>
        <canvas class="plot" id="out1" width="380" height="300"></canvas>
      </div>
      <div>
        <h3>VGS = VP</h3>
        <p class="cond" id="cond2">VGS &lt;= VP (cutoff)</p>
        <canvas class="plot" id="out2" width="380" height="300"></canvas>
      </div>
    </div>
  </section>

  <section>
    <h2>Panel D · Channel state</h2>
    <div id="states"></div>
  </section>

  <section>
    <h2>Self-check (Acceptance Criteria)</h2>
    <table>
      <thead><tr><th>Case</th><th>Expected</th><th>Actual</th><th>ผล</th></tr></thead>
      <tbody id="selfcheck"></tbody>
    </table>
  </section>
</main>
<script>
(function () {
  "use strict";

  var DEFAULTS = $defaults;
  var RANGES = $ranges;
  var CASES = $cases;

  function validate(idss, vp) {
    if (!isFinite(idss) || idss <= 0) throw new Error("IDSS must be > 0 mA");
    if (!isFinite(vp) || vp >= 0) throw new Error("VP must be < 0 V for an N-channel JFET");
  }

  function transferCurrent(idss, vp, vgs) {
    validate(idss, vp);
    if (vgs > 0) throw new Error("VGS must be <= 0 V (model limit)");
    if (vgs <= vp) return 0;
    var r = 1 - vgs / vp;
    return idss * r * r;
  }

  function drainCurrent(idss, vp, vgs, vds) {
    validate(idss, vp);
    if (vgs > 0) throw new Error("VGS must be <= 0 V (model limit)");
    if (!isFinite(vds) || vds < 0) throw new Error("VDS must be >= 0 V");
    if (vgs <= vp) return { id: 0, region: "cutoff" };
    var vov = vgs - vp;
    if (vds < vov) {
      var id = (2 * idss / (vp * vp)) * (vgs - vp - vds / 2) * vds;
      return { id: id, region: "ohmic" };
    }
    return { id: transferCurrent(idss, vp, vgs), region: "saturation" };
  }

  function solveQPoint(vdd, rd, rs, idss, vp) {
    validate(idss, vp);
    if (!isFinite(vdd) || vdd <= 0) throw new Error("VDD must be > 0 V");
    if (!isFinite(rd) || rd < 0) throw new Error("RD must be >= 0 kOhm");
    if (!isFinite(rs) || rs <= 0) throw new Error("RS must be > 0 kOhm");
    function residual(id) { return id - idss * Math.pow(1 + id * rs / vp, 2); }
    var a = 0;
    var b = Math.min(idss, Math.abs(vp) / rs);
    var fa = residual(a);
    var fb = residual(b);
    if (fa !== 0 && fb !== 0) {
      if (fa * fb > 0) throw new Error("no root bracketed in the physical range");
      for (var i = 0; i < 200; i++) {
        var mid = (a + b) / 2;
        var fm = residual(mid);
        if (fm === 0 || (b - a) < 1e-12) { a = mid; b = mid; break; }
        if (fa * fm < 0) { b = mid; } else { a = mid; fa = fm; }
      }
    }
    var idq = (a + b) / 2;
    var vgsq = -idq * rs;
    var vdsq = vdd - idq * (rd + rs);
    var vdsSat = vgsq - vp;
    var region;
    if (vdsq < 0) region = "invalid";
    else if (vdsq >= vdsSat) region = "saturation";
    else region = "ohmic";
    var status;
    if (region === "saturation") status = "PASS";
    else if (region === "invalid") status = "WARNING: model not applicable (VDSQ < 0 V)";
    else status = "WARNING: model not applicable (device in ohmic region)";
    return { idq: idq, vgsq: vgsq, vdsq: vdsq, vdsSat: vdsSat, region: region, status: status };
  }

  function fmt(value, digits) {
    var d = (digits === undefined) ? 2 : digits;
    return Number(value.toFixed(d)).toString();
  }

  function fmtFixed(value, digits) {
    return Number(value).toFixed(digits);
  }

  function approx(a, b) { return Math.abs(a - b) <= 1e-3; }

  function runSelfCheck() {
    var tbody = document.getElementById("selfcheck");
    if (!tbody) return;
    var rows = [];
    function add(id, expected, actual, ok) {
      rows.push({ id: id, expected: expected, actual: actual, ok: ok });
    }
    CASES.forEach(function (item) {
      if (item.kind === "drain") {
        var r = drainCurrent(item.args[0], item.args[1], item.args[2], item.args[3]);
        var expected = fmtFixed(item.expected_id, 3) + " mA / " + item.expected_region;
        var actual = fmtFixed(r.id, 3) + " mA / " + r.region;
        add(item.id, expected, actual,
            approx(r.id, item.expected_id) && r.region === item.expected_region);
      } else if (item.kind === "qpoint") {
        var q = solveQPoint(item.args[0], item.args[1], item.args[2], item.args[3], item.args[4]);
        if (item.expected.status !== undefined) {
          var expectedQ = item.expected.region + " / " + item.expected.status;
          var actualQ = q.region + " / " + q.status;
          add(item.id, expectedQ, actualQ,
              q.region === item.expected.region && q.status === item.expected.status);
        } else {
          var expectedPoint = fmtFixed(item.expected.idq, 3) + " / " +
            fmtFixed(item.expected.vgsq, 3) + " / " + fmtFixed(item.expected.vdsq, 3) +
            " / " + item.expected.region;
          var actualPoint = fmtFixed(q.idq, 3) + " / " + fmtFixed(q.vgsq, 3) + " / " +
            fmtFixed(q.vdsq, 3) + " / " + q.region;
          add(item.id, expectedPoint, actualPoint,
              approx(q.idq, item.expected.idq) && approx(q.vgsq, item.expected.vgsq) &&
              approx(q.vdsq, item.expected.vdsq) && q.region === item.expected.region);
        }
      } else {
        var err = "";
        try { solveQPoint(item.args[0], item.args[1], item.args[2], item.args[3], item.args[4]); }
        catch (e) { err = e.message; }
        var expectedErr = item.expected_error ? "error (VP >= 0)" : "no error";
        var actualErr = err ? "error: " + err : "no error";
        add(item.id, expectedErr, actualErr, item.expected_error ? !!err : !err);
      }
    });
    tbody.innerHTML = rows.map(function (row) {
      return "<tr><td>" + row.id + "</td><td>" + row.expected + "</td><td>" +
        row.actual + "</td><td class='" + (row.ok ? "pass" : "fail") + "'>" +
        (row.ok ? "PASS" : "FAIL") + "</td></tr>";
    }).join("");
  }

  function readNum(id) { return parseFloat(document.getElementById(id).value); }
  function setText(id, value) {
    var el = document.getElementById(id);
    if (el) el.textContent = value;
  }

  function syncOutputs() {
    setText("idss-out", fmt(readNum("idss")) + " mA");
    setText("vp-out", fmt(readNum("vp")) + " V");
    setText("vdd-out", fmt(readNum("vdd")) + " V");
    setText("rd-out", fmt(readNum("rd")) + " kΩ");
    setText("rs-out", fmt(readNum("rs")) + " kΩ");
    setText("vgsneg-out", fmt(readNum("vgsneg")) + " V");
    setText("vdsmax-out", fmt(readNum("vdsmax")) + " V");
  }

  function syncVgsRange() {
    var vp = readNum("vp");
    var vgs = document.getElementById("vgsneg");
    vgs.min = vp;
    vgs.max = 0;
    if (parseFloat(vgs.value) < vp) vgs.value = vp;
    if (parseFloat(vgs.value) > 0) vgs.value = 0;
  }

  function renderQPoint() {
    syncOutputs();
    var idss = readNum("idss"), vp = readNum("vp"), vdd = readNum("vdd");
    var rd = readNum("rd"), rs = readNum("rs");
    var q = solveQPoint(vdd, rd, rs, idss, vp);
    setText("idq", fmtFixed(q.idq, 3) + " mA");
    setText("vgsq", fmtFixed(q.vgsq, 3) + " V");
    setText("vdsq", fmtFixed(q.vdsq, 3) + " V");
    setText("vdssat", fmtFixed(q.vdsSat, 3) + " V");
    setText("region", q.region);
    setText("status", q.status === "PASS" ? "PASS" : "WARNING");
    var warning = document.getElementById("warning");
    if (q.status === "PASS") {
      warning.style.display = "none";
      warning.textContent = "";
    } else {
      warning.style.display = "block";
      warning.textContent = q.status;
    }
    window.__jfet = {
      q: q, idss: idss, vp: vp, vdd: vdd, rd: rd, rs: rs,
      vgsneg: readNum("vgsneg"), vdsmax: readNum("vdsmax")
    };
    return q;
  }

  var PLOT_SIZE = { out0: [380, 300], out1: [380, 300], out2: [380, 300], transfer: [640, 420] };

  function prepare(id) {
    var canvas = document.getElementById(id);
    var size = PLOT_SIZE[id] || [380, 300];
    var dpr = window.devicePixelRatio || 1;
    canvas.width = size[0] * dpr;
    canvas.height = size[1] * dpr;
    var ctx = canvas.getContext("2d");
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.fillStyle = "#ffffff";
    ctx.fillRect(0, 0, size[0], size[1]);
    return { ctx: ctx, w: size[0], h: size[1] };
  }

  function frame(env, xMin, xMax, yMax, xLabel, yLabel) {
    var ctx = env.ctx;
    var p = { x0: 48, x1: env.w - 12, y0: 26, y1: env.h - 36 };
    ctx.strokeStyle = "#395f75";
    ctx.lineWidth = 1;
    ctx.beginPath();
    ctx.moveTo(p.x0, p.y0);
    ctx.lineTo(p.x0, p.y1);
    ctx.lineTo(p.x1, p.y1);
    ctx.stroke();
    ctx.font = "11px Tahoma, sans-serif";
    ctx.fillStyle = "#486275";
    ctx.textAlign = "center";
    for (var i = 0; i <= 4; i++) {
      var x = p.x0 + (p.x1 - p.x0) * i / 4;
      var xv = xMin + (xMax - xMin) * i / 4;
      ctx.fillText(fmt(xv), x, p.y1 + 14);
      ctx.strokeStyle = "#e3eaf0";
      ctx.beginPath(); ctx.moveTo(x, p.y0); ctx.lineTo(x, p.y1); ctx.stroke();
    }
    ctx.textAlign = "right";
    for (var j = 0; j <= 4; j++) {
      var y = p.y1 - (p.y1 - p.y0) * j / 4;
      ctx.fillText(fmt(yMax * j / 4), p.x0 - 6, y + 4);
      ctx.strokeStyle = "#e3eaf0";
      ctx.beginPath(); ctx.moveTo(p.x0, y); ctx.lineTo(p.x1, y); ctx.stroke();
    }
    ctx.fillStyle = "#486275";
    ctx.textAlign = "center";
    ctx.fillText(xLabel, (p.x0 + p.x1) / 2, env.h - 6);
    ctx.save();
    ctx.translate(13, (p.y0 + p.y1) / 2);
    ctx.rotate(-Math.PI / 2);
    ctx.fillText(yLabel, 0, 0);
    ctx.restore();
    return p;
  }

  function px(v, xMin, xMax, p) {
    return p.x0 + (v - xMin) / (xMax - xMin) * (p.x1 - p.x0);
  }

  function py(v, yMax, p) {
    return p.y1 - (v / yMax) * (p.y1 - p.y0);
  }

  function drawOutput(id, idss, vp, vgs, vdsMax) {
    var env = prepare(id);
    var ctx = env.ctx;
    var yMax = idss * 1.15;
    var p = frame(env, 0, vdsMax, yMax, "VDS (V)", "ID (mA)");
    var vov = vgs - vp;

    if (vov > 0) {
      var xb = px(Math.min(vov, vdsMax), 0, vdsMax, p);
      ctx.fillStyle = "#e3f2ec";
      ctx.fillRect(p.x0, p.y0, xb - p.x0, p.y1 - p.y0);
      if (vov <= vdsMax) {
        ctx.fillStyle = "#eef3fb";
        ctx.fillRect(xb, p.y0, p.x1 - xb, p.y1 - p.y0);
        ctx.strokeStyle = "#a65a2c";
        ctx.setLineDash([4, 4]);
        ctx.beginPath(); ctx.moveTo(xb, p.y0); ctx.lineTo(xb, p.y1); ctx.stroke();
        ctx.setLineDash([]);
        ctx.fillStyle = "#815025";
        ctx.font = "10px Tahoma, sans-serif";
        ctx.textAlign = "left";
        ctx.fillText("VDS,sat = " + fmt(vov, 2) + " V", Math.min(xb + 4, p.x1 - 84), p.y0 + 12);
      } else {
        ctx.fillStyle = "#815025";
        ctx.font = "10px Tahoma, sans-serif";
        ctx.textAlign = "center";
        ctx.fillText("VDS,sat = " + fmt(vov, 2) + " V (เกินช่วงแกน)", (p.x0 + p.x1) / 2, p.y0 + 12);
      }
    }

    ctx.strokeStyle = "#07766e";
    ctx.lineWidth = 2.2;
    ctx.beginPath();
    for (var i = 0; i <= 200; i++) {
      var vds = vdsMax * i / 200;
      var r = drainCurrent(idss, vp, vgs, vds);
      var x = px(vds, 0, vdsMax, p);
      var y = py(r.id, yMax, p);
      if (i === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
    }
    ctx.stroke();

    ctx.fillStyle = "#17344b";
    ctx.font = "bold 11px Tahoma, sans-serif";
    ctx.textAlign = "center";
    if (vgs === 0) ctx.fillText("VGS = 0 V", (p.x0 + p.x1) / 2, 16);
    else if (vgs <= vp) ctx.fillText("VGS = VP (" + fmt(vp) + " V)", (p.x0 + p.x1) / 2, 16);
    else ctx.fillText("VGS = " + fmt(vgs) + " V", (p.x0 + p.x1) / 2, 16);

    if (vgs <= vp) {
      ctx.fillStyle = "#a65a2c";
      ctx.font = "bold 11px Tahoma, sans-serif";
      ctx.fillText("Cutoff — ID = 0", (p.x0 + p.x1) / 2, (p.y0 + p.y1) / 2);
    }
  }

  function drawTransfer(idss, vp, q, vgsNeg) {
    var env = prepare("transfer");
    var ctx = env.ctx;
    var yMax = idss * 1.1;
    var p = frame(env, vp, 0, yMax, "VGS (V)", "ID (mA)");

    ctx.strokeStyle = "#07766e";
    ctx.lineWidth = 2.4;
    ctx.beginPath();
    for (var i = 0; i <= 200; i++) {
      var vgs = vp + (0 - vp) * i / 200;
      var x = px(vgs, vp, 0, p);
      var y = py(transferCurrent(idss, vp, vgs), yMax, p);
      if (i === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
    }
    ctx.stroke();

    var markers = [0, vgsNeg, vp];
    var seen = [];
    for (var m = 0; m < markers.length; m++) {
      var mv = markers[m];
      if (seen.indexOf(mv) !== -1) continue;
      seen.push(mv);
      ctx.fillStyle = "#2f6fb0";
      ctx.beginPath();
      ctx.arc(px(mv, vp, 0, p), py(transferCurrent(idss, vp, mv), yMax, p), 4, 0, Math.PI * 2);
      ctx.fill();
    }

    if (q) {
      var qx = px(q.vgsq, vp, 0, p);
      var qy = py(q.idq, yMax, p);
      ctx.strokeStyle = "#a65a2c";
      ctx.setLineDash([3, 3]);
      ctx.beginPath(); ctx.moveTo(p.x0, qy); ctx.lineTo(qx, qy); ctx.lineTo(qx, p.y1); ctx.stroke();
      ctx.setLineDash([]);
      ctx.fillStyle = "#a65a2c";
      ctx.font = "bold 22px Tahoma, sans-serif";
      ctx.textAlign = "center";
      ctx.fillText("★", qx, qy + 8);
      ctx.font = "10px Tahoma, sans-serif";
      var rightSide = qx > (p.x0 + p.x1) / 2;
      ctx.textAlign = rightSide ? "right" : "left";
      ctx.fillText("Q = " + fmt(q.idq, 2) + " mA, " + fmt(q.vgsq, 2) + " V",
                   qx + (rightSide ? -8 : 8), qy - 10);
    }

    ctx.fillStyle = "#486275";
    ctx.font = "10px Tahoma, sans-serif";
    ctx.textAlign = "left";
    ctx.fillText("IDSS = " + fmt(idss) + " mA", p.x0 + 6, p.y0 + 12);
    ctx.fillText("VP = " + fmt(vp) + " V", p.x0 + 6, p.y1 - 6);
  }

  function drawStates(vp, vgsNeg) {
    var host = document.getElementById("states");
    var modes = [
      { label: "VGS = 0 V", vgs: 0 },
      { label: "VGS = " + fmt(vgsNeg) + " V", vgs: vgsNeg },
      { label: "VGS = VP (" + fmt(vp) + " V)", vgs: vp }
    ];
    host.innerHTML = modes.map(function (mode) {
      var ratio = Math.max(0, Math.min(1, (mode.vgs - vp) / Math.abs(vp)));
      var pct = Math.round(ratio * 100);
      var note = pct === 0 ? "channel = 0% · Pinch-off" : "channel = " + pct + "%";
      return "<div class='state-row'><div>" + mode.label + "</div>" +
        "<div class='bar'><span style='width:" + pct + "%'></span></div>" +
        "<div>" + note + "</div></div>";
    }).join("");
  }

  function updateCircuit() {
    setText("c-vdd", "+VDD " + fmt(readNum("vdd")) + " V");
    setText("c-rd", "RD " + fmt(readNum("rd")) + " kΩ");
    setText("c-rs", "RS " + fmt(readNum("rs")) + " kΩ");
  }

  function renderAll() {
    var q = renderQPoint();
    var idss = readNum("idss"), vp = readNum("vp");
    var vgsNeg = readNum("vgsneg"), vdsMax = readNum("vdsmax");
    drawOutput("out0", idss, vp, 0, vdsMax);
    drawOutput("out1", idss, vp, vgsNeg, vdsMax);
    drawOutput("out2", idss, vp, vp, vdsMax);
    drawTransfer(idss, vp, q, vgsNeg);
    drawStates(vp, vgsNeg);
    updateCircuit();
    setText("cond0", "VGS = 0 V (saturation, ID = IDSS)");
    if (vgsNeg <= vp) {
      setText("cond1", "VGS <= VP (VGS = " + fmt(vp) + " V → cutoff)");
    } else if (vgsNeg === 0) {
      setText("cond1", "VGS = 0 V (ขอบบนของโหมด VGS < 0; ดูโหมด VGS = 0)");
    } else {
      setText("cond1", "VP = " + fmt(vp) + " V < VGS = " + fmt(vgsNeg) + " V < 0 V");
    }
    setText("cond2", "VGS <= VP (VGS = " + fmt(vp) + " V → cutoff)");
  }

  function onInput() {
    syncVgsRange();
    renderAll();
  }

  ["idss", "vp", "vdd", "rd", "rs", "vgsneg", "vdsmax"].forEach(function (id) {
    document.getElementById(id).addEventListener("input", onInput);
  });

  document.getElementById("reset").addEventListener("click", function () {
    Object.keys(RANGES).forEach(function (key) {
      var el = document.getElementById(key);
      el.min = RANGES[key].min;
      el.max = RANGES[key].max;
      el.step = RANGES[key].step;
    });
    Object.keys(DEFAULTS).forEach(function (key) {
      document.getElementById(key).value = DEFAULTS[key];
    });
    onInput();
  });

  syncVgsRange();
  renderAll();
  runSelfCheck();
})();
</script>
</body>
</html>
"""
)


def write_interactive_page(
    idss_ma: float,
    vp_v: float,
    vdd_v: float,
    rd_kohm: float,
    rs_kohm: float,
    vgs_neg_v: float,
    vds_max_v: float,
    out_path: str,
) -> str:
    """Write the standalone interactive page with the given defaults."""
    defaults, ranges = _slider_specs(
        idss_ma, vp_v, vdd_v, rd_kohm, rs_kohm, vgs_neg_v, vds_max_v
    )
    values = {
        "idss": _fmt(idss_ma),
        "vp": _fmt(vp_v),
        "vdd": _fmt(vdd_v),
        "rd": _fmt(rd_kohm),
        "rs": _fmt(rs_kohm),
        "vgsneg": _fmt(vgs_neg_v),
        "vdsmax": _fmt(vds_max_v),
    }
    attrs = {}
    for key, spec in ranges.items():
        attrs[f"{key}_min"] = _fmt(spec["min"])
        attrs[f"{key}_max"] = _fmt(spec["max"])
        step = spec["step"]
        attrs[f"{key}_step"] = step if step == "any" else _fmt(step)
    document = _PAGE.substitute(
        **values,
        **attrs,
        defaults=json.dumps(defaults, ensure_ascii=False),
        ranges=json.dumps(ranges, ensure_ascii=False),
        cases=json.dumps(self_check_cases(), ensure_ascii=False),
    )
    directory = os.path.dirname(os.path.abspath(out_path))
    os.makedirs(directory, exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as handle:
        handle.write(document)
    return out_path
