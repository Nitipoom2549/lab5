"""Write a standalone interactive JFET lab page (HTML + vanilla JS, no server)."""

import os
from string import Template


def _fmt(value: float) -> str:
    return f"{value:g}"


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
          <input type="range" id="idss" min="1" max="20" step="0.5" value="$idss">
          <output id="idss-out" for="idss">$idss</output>
        </div>
      </div>
      <div class="control">
        <label for="vp">VP (V)</label>
        <div class="row">
          <input type="range" id="vp" min="-10" max="-0.5" step="0.5" value="$vp">
          <output id="vp-out" for="vp">$vp</output>
        </div>
      </div>
      <div class="control">
        <label for="vdd">VDD (V)</label>
        <div class="row">
          <input type="range" id="vdd" min="1" max="30" step="1" value="$vdd">
          <output id="vdd-out" for="vdd">$vdd</output>
        </div>
      </div>
      <div class="control">
        <label for="rd">RD (kΩ)</label>
        <div class="row">
          <input type="range" id="rd" min="0" max="10" step="0.5" value="$rd">
          <output id="rd-out" for="rd">$rd</output>
        </div>
      </div>
      <div class="control">
        <label for="rs">RS (kΩ)</label>
        <div class="row">
          <input type="range" id="rs" min="0.1" max="5" step="0.1" value="$rs">
          <output id="rs-out" for="rs">$rs</output>
        </div>
      </div>
      <div class="control">
        <label for="vgsneg">VGS &lt; 0 (V)</label>
        <div class="row">
          <input type="range" id="vgsneg" min="-10" max="0" step="0.1" value="$vgsneg">
          <output id="vgsneg-out" for="vgsneg">$vgsneg</output>
        </div>
      </div>
      <div class="control">
        <label for="vdsmax">VDS,max (V)</label>
        <div class="row">
          <input type="range" id="vdsmax" min="2" max="40" step="1" value="$vdsmax">
          <output id="vdsmax-out" for="vdsmax">$vdsmax</output>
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
          <text x="250" y="20" text-anchor="middle" font-weight="700" id="c-vdd">+VDD 15 V</text>
          <text x="274" y="82" font-weight="700" id="c-rd">RD 2 kΩ</text>
          <text x="274" y="322" font-weight="700" id="c-rs">RS 1 kΩ</text>
          <text x="110" y="322" font-weight="700">RG</text>
          <text x="80" y="338" font-size="11" fill="#486275">1 MΩ (typical)</text>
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

  var DEFAULTS = { idss: 8, vp: -4, vdd: 15, rd: 2, rs: 1, vgsneg: -2, vdsmax: 10 };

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

  function approx(a, b) { return Math.abs(a - b) <= 1e-3; }

  function runSelfCheck() {
    var tbody = document.getElementById("selfcheck");
    if (!tbody) return;
    var rows = [];
    function add(id, expected, actual, ok) {
      rows.push({ id: id, expected: expected, actual: actual, ok: ok });
    }
    var r;
    r = drainCurrent(8, -4, 0, 10);
    add("AC-01", "8.000 mA / saturation", fmt(r.id, 3) + " mA / " + r.region,
        approx(r.id, 8) && r.region === "saturation");
    r = drainCurrent(8, -4, -4, 10);
    add("AC-02", "0.000 mA / cutoff", fmt(r.id, 3) + " mA / " + r.region,
        approx(r.id, 0) && r.region === "cutoff");
    r = drainCurrent(8, -4, -2, 5);
    add("AC-03", "2.000 mA / saturation", fmt(r.id, 3) + " mA / " + r.region,
        approx(r.id, 2) && r.region === "saturation");
    r = drainCurrent(8, -4, -2, 1);
    add("AC-04", "1.500 mA / ohmic", fmt(r.id, 3) + " mA / " + r.region,
        approx(r.id, 1.5) && r.region === "ohmic");
    var q;
    q = solveQPoint(15, 2, 1, 8, -4);
    add("AC-05", "2.000 / -2.000 / 9.000 / saturation",
        fmt(q.idq, 3) + " / " + fmt(q.vgsq, 3) + " / " + fmt(q.vdsq, 3) + " / " + q.region,
        approx(q.idq, 2) && approx(q.vgsq, -2) && approx(q.vdsq, 9) && q.region === "saturation");
    q = solveQPoint(6, 2, 1, 8, -4);
    add("AC-06", "ohmic + WARNING", q.region + " / " + q.status,
        q.region === "ohmic" && q.status.indexOf("WARNING") === 0);
    var err = "";
    try { solveQPoint(15, 2, 1, 8, 4); } catch (e) { err = e.message; }
    add("AC-07", "error (VP >= 0)", err ? "error: " + err : "no error", !!err);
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
    setText("idq", fmt(q.idq, 3) + " mA");
    setText("vgsq", fmt(q.vgsq, 3) + " V");
    setText("vdsq", fmt(q.vdsq, 3) + " V");
    setText("vdssat", fmt(q.vdsSat, 3) + " V");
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
      if (vov < vdsMax) {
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
    for (var m = 0; m < markers.length; m++) {
      var mv = markers[m];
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
      ctx.textAlign = "left";
      ctx.fillText("Q = " + fmt(q.idq, 2) + " mA, " + fmt(q.vgsq, 2) + " V", qx + 8, qy - 10);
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
    if (vgsNeg <= vp) setText("cond1", "VGS = VP = " + fmt(vp) + " V (cutoff)");
    else setText("cond1", "VP = " + fmt(vp) + " V < VGS = " + fmt(vgsNeg) + " V < 0 V");
    setText("cond2", "VGS = VP = " + fmt(vp) + " V (cutoff)");
  }

  function onInput() {
    syncVgsRange();
    renderAll();
  }

  ["idss", "vp", "vdd", "rd", "rs", "vgsneg", "vdsmax"].forEach(function (id) {
    document.getElementById(id).addEventListener("input", onInput);
  });

  document.getElementById("reset").addEventListener("click", function () {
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
    document = _PAGE.substitute(
        idss=_fmt(idss_ma),
        vp=_fmt(vp_v),
        vdd=_fmt(vdd_v),
        rd=_fmt(rd_kohm),
        rs=_fmt(rs_kohm),
        vgsneg=_fmt(vgs_neg_v),
        vdsmax=_fmt(vds_max_v),
    )
    directory = os.path.dirname(os.path.abspath(out_path))
    os.makedirs(directory, exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as handle:
        handle.write(document)
    return out_path
