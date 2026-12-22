"""Write the standalone Lab 06 FET Bias & Q-Point Analyzer page."""

import json
import os

from src.fet_bias import CASE_SPECS, limit_cases, sensitivity_studies, solve_case
from src.fet_page_js import PAGE_JS


def _compact_result(q: dict) -> dict:
    keys = (
        "family",
        "bias",
        "device_model",
        "idq_ma",
        "vgsq_v",
        "vdsq_v",
        "vds_sat_v",
        "vg_v",
        "vs_v",
        "vd_v",
        "region",
        "status",
    )
    return {key: q[key] for key in keys}


def self_check_data() -> dict:
    """Build browser self-check expectations from the Python model."""
    coverage = []
    for spec in CASE_SPECS:
        coverage.append(
            {
                "id": spec["id"],
                "family": spec["family"],
                "bias": spec["bias"],
                "title": spec["title"],
                "params": spec["params"],
                "expected": _compact_result(solve_case(spec["id"])),
            }
        )
    limits = []
    for case in limit_cases():
        item = {
            "id": case["id"],
            "label": case["label"],
            "family": case["family"],
            "bias": case["bias"],
            "params": case["params"],
            "expected_error": case["expected_error"],
            "explanation": case["explanation"],
        }
        if not case["expected_error"]:
            item["expected"] = _compact_result(case["expected"])
        limits.append(item)
    sensitivity = []
    for study in sensitivity_studies():
        sensitivity.append(
            {
                "id": study["id"],
                "base": study["base"],
                "change": study["change"],
                "family": study["family"],
                "bias": study["bias"],
                "params": study["params"],
                "expected": _compact_result(study["q"]),
                "explanation": study["explanation"],
            }
        )
    return {"coverage": coverage, "limits": limits, "sensitivity": sensitivity}


def _json_for_script(value) -> str:
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))


_PAGE = r"""<!doctype html>
<html lang="th">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="description" content="Lab 06 — Engineering FET Bias &amp; Q-Point Analyzer: JFET, d-MOSFET, e-MOSFET, EE01–EE09">
<title>FET Bias &amp; Q-Point Analyzer — Lab 06</title>
<style>
  :root {
    --navy: #103658;
    --navy-2: #18486f;
    --teal: #07766e;
    --teal-soft: #e8f6f2;
    --orange: #a65a2c;
    --orange-soft: #fff4ea;
    --blue: #2f6fb0;
    --red: #a33322;
    --red-soft: #fdecea;
    --bg: #f3f7fa;
    --panel: #ffffff;
    --line: #cedde7;
    --ink: #17344b;
    --muted: #486275;
  }
  * { box-sizing: border-box; }
  html { scroll-behavior: smooth; }
  body {
    margin: 0;
    background: var(--bg);
    color: var(--ink);
    font: 14.5px/1.62 "Tahoma", "Leelawadee UI", "Noto Sans Thai", sans-serif;
  }
  .wrap { max-width: 1240px; margin: 0 auto; padding: 0 18px; }
  header {
    background: linear-gradient(118deg, var(--navy) 0%, #0d3152 62%, #145573 100%);
    color: #fff;
    border-bottom: 5px solid #27ac9c;
    padding: 26px 0 24px;
  }
  header .overline {
    color: #aee2dd;
    font-weight: 700;
    font-size: 12px;
    letter-spacing: .08em;
    margin: 0 0 6px;
  }
  header h1 { margin: 0 0 6px; font-size: clamp(1.55rem, 3vw, 2.2rem); line-height: 1.2; }
  header p { margin: 0; color: #d3efec; font-size: 13px; max-width: 980px; }
  main { padding: 16px 18px 40px; }
  .card {
    background: var(--panel);
    border: 1px solid var(--line);
    border-radius: 12px;
    padding: 15px 17px;
    margin: 14px 0;
    box-shadow: 0 1px 2px rgba(16, 54, 88, .04);
  }
  h2 { color: var(--navy); font-size: 17px; margin: 0 0 10px; line-height: 1.35; }
  h3 { color: var(--navy); font-size: 14px; margin: 14px 0 7px; }
  .hint { color: var(--muted); font-size: 12px; margin: 8px 0 0; }
  .selector-grid {
    display: grid;
    grid-template-columns: minmax(220px, 1.25fr) minmax(150px, .8fr) minmax(180px, 1fr) minmax(220px, 1.6fr);
    gap: 12px;
    align-items: start;
  }
  label { display: block; color: var(--muted); font-size: 12px; font-weight: 700; margin-bottom: 5px; }
  select, input[type=number] {
    width: 100%;
    border: 1px solid #b8cad8;
    border-radius: 7px;
    background: #fff;
    color: var(--ink);
    font: inherit;
    padding: 7px 9px;
    min-height: 36px;
  }
  select:focus, input:focus { outline: 2px solid #7cc9c0; outline-offset: 1px; }
  .case-note-box {
    background: #f2f8fc;
    border: 1px solid #d1e2ee;
    border-radius: 8px;
    padding: 8px 11px;
    min-height: 60px;
    font-size: 12.5px;
    color: #244d68;
  }
  .top-grid {
    display: grid;
    grid-template-columns: minmax(320px, .92fr) minmax(360px, 1.08fr);
    gap: 14px;
    align-items: start;
  }
  .left-col { display: flex; flex-direction: column; }
  .left-col .card { margin: 14px 0 0; }
  .left-col .card:first-child { margin-top: 14px; }
  .param-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(235px, 1fr)); gap: 9px 14px; }
  .control .row { display: flex; align-items: center; gap: 7px; }
  .control input[type=range] { flex: 1; min-width: 80px; accent-color: var(--teal); }
  .control input[type=number] { width: 82px; min-width: 64px; padding: 6px 7px; text-align: right; font-variant-numeric: tabular-nums; }
  .control .unit { color: var(--muted); font-size: 11px; white-space: nowrap; }
  .control label .unit { font-weight: 400; color: var(--muted); }
  .actions { margin-top: 12px; display: flex; flex-wrap: wrap; align-items: center; gap: 10px; }
  button {
    background: var(--navy);
    color: #fff;
    border: 0;
    border-radius: 7px;
    padding: 8px 15px;
    font: inherit;
    font-size: 13px;
    font-weight: 700;
    cursor: pointer;
  }
  button:hover { background: var(--navy-2); }
  #circuit { width: 100%; height: auto; display: block; }
  .result-head {
    display: flex;
    justify-content: space-between;
    align-items: flex-start;
    gap: 12px;
    margin-bottom: 9px;
  }
  .result-head + h2 { margin-top: 0; }
  #res-title { margin: 2px 0 0; }
  .eyebrow-small { color: var(--muted); font-size: 11px; font-weight: 700; letter-spacing: .04em; }
  .badge {
    display: inline-block;
    border-radius: 999px;
    padding: 7px 12px;
    font-size: 12px;
    font-weight: 800;
    letter-spacing: .03em;
    white-space: nowrap;
    border: 1px solid transparent;
  }
  .badge.pass { background: #e8f6ef; color: #17604f; border-color: #a9dbc6; }
  .badge.cutoff { background: #fff7df; color: #755a08; border-color: #e8d28d; }
  .badge.warn { background: var(--orange-soft); color: #7a421f; border-color: #efc7a9; }
  .badge.invalid { background: var(--red-soft); color: #8e2519; border-color: #eab5ae; }
  .qgrid { display: grid; grid-template-columns: repeat(3, minmax(100px, 1fr)); gap: 8px; }
  .qcell { background: #f7fafc; border: 1px solid var(--line); border-radius: 8px; padding: 8px 10px; }
  .qcell .k { color: var(--muted); font-size: 11.5px; }
  .qcell .v { font-size: 15.5px; font-weight: 700; font-variant-numeric: tabular-nums; overflow-wrap: anywhere; }
  .qcell.nodes .v { font-size: 14.5px; }
  .warn {
    display: none;
    background: var(--orange-soft);
    border-left: 4px solid var(--orange);
    color: #743f1d;
    padding: 9px 12px;
    border-radius: 5px;
    margin: 10px 0 0;
    font-size: 12.5px;
  }
  .eq-list { display: grid; gap: 7px; margin-top: 8px; }
  .eq-row { background: #f7fafc; border: 1px solid var(--line); border-radius: 8px; padding: 8px 10px; font-size: 12.5px; }
  .eq-row b { color: var(--navy); }
  .graph-grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 16px; }
  .graph-grid h2 { margin-bottom: 4px; }
  .plot { width: 100%; height: auto; display: block; background: #fff; border: 1px solid var(--line); border-radius: 8px; }
  .legend { display: flex; flex-wrap: wrap; gap: 6px 14px; color: var(--muted); font-size: 11.5px; margin: 2px 0 8px; }
  .sw { display: inline-block; width: 22px; height: 0; border-top: 3px solid; vertical-align: middle; margin-right: 5px; }
  .sw.device { border-color: #07766e; }
  .sw.bias { border-color: #a65a2c; }
  .sw.q { border-color: #103658; }
  .sw.load { border-color: #2f6fb0; }
  .summary-ok, .summary-fail {
    border-radius: 7px;
    padding: 9px 12px;
    font-size: 13px;
    font-weight: 700;
    margin: 2px 0 12px;
  }
  .summary-ok { background: #e8f6ef; color: #17604f; border: 1px solid #a9dbc6; }
  .summary-fail { background: var(--red-soft); color: #8e2519; border: 1px solid #eab5ae; }
  .table-wrap { overflow-x: auto; }
  table { border-collapse: collapse; width: 100%; font-size: 12.5px; }
  th, td { border-bottom: 1px solid var(--line); padding: 6px 7px; text-align: left; vertical-align: top; }
  th { background: #eaf2f8; color: var(--navy); font-size: 12px; white-space: nowrap; }
  td:last-child { white-space: nowrap; }
  .pass { color: #17604f; font-weight: 800; }
  .fail { color: #a3251c; font-weight: 800; }
  .study-notes { margin: 8px 0 0; padding-left: 20px; color: #34536a; font-size: 12.5px; }
  .study-notes li { margin: 5px 0; }
  details { border: 1px solid var(--line); border-radius: 8px; padding: 8px 12px; background: #f9fbfd; margin: 7px 0; }
  summary { cursor: pointer; font-weight: 700; color: var(--navy); }
  details p { margin: 6px 0 2px; font-size: 13px; }
  footer { color: var(--muted); font-size: 12px; text-align: center; padding: 0 16px 28px; }
  @media (max-width: 960px) {
    .selector-grid { grid-template-columns: 1fr 1fr; }
    .top-grid, .graph-grid { grid-template-columns: 1fr; }
  }
  @media (max-width: 620px) {
    .selector-grid { grid-template-columns: 1fr; }
    .qgrid { grid-template-columns: repeat(2, minmax(100px, 1fr)); }
    main { padding: 12px 12px 30px; }
  }
</style>
</head>
<body>
<header>
  <div class="wrap">
    <p class="overline">ENG29 2121 · Lab 06 · Engineering Requirements: FET Q-Point Analyzer</p>
    <h1>FET Bias &amp; Q-Point Analyzer</h1>
    <p>N-channel JFET · d-MOSFET · e-MOSFET — Fixed Bias, Self-Bias, Voltage-Divider Bias และ Drain Feedback (EE01–EE09) พร้อมกราฟ Transfer × Bias, Drain Load Line และการตรวจ Operating Region</p>
  </div>
</header>
<main class="wrap">
  <section class="card">
    <div class="selector-grid">
      <div>
        <label for="preset">กรณีใบงาน EE01–EE09</label>
        <select id="preset"></select>
      </div>
      <div>
        <label for="family">ชนิด FET</label>
        <select id="family">
          <option value="jfet">N-channel JFET</option>
          <option value="dmosfet">N-channel d-MOSFET</option>
          <option value="emosfet">N-channel e-MOSFET</option>
        </select>
      </div>
      <div>
        <label for="bias">รูปแบบไบอัส</label>
        <select id="bias"></select>
      </div>
      <div class="case-note-box" id="case-note" aria-live="polite"></div>
    </div>
    <p class="hint">เลือก preset เพื่อโหลดค่าอ้างอิงจากใบงาน (V, kΩ, mA, mA/V²) แล้วแก้ค่าด้วยสไลเดอร์หรือช่องตัวเลขได้ทันที — Q-point วงจร สมการ และกราฟจะอัปเดตพร้อมกัน</p>
  </section>

  <div class="top-grid">
    <div class="left-col">
      <section class="card">
        <h2>ปรับพารามิเตอร์</h2>
        <div id="params" class="param-grid"></div>
        <p class="hint" id="bias-hint"></p>
        <div class="actions"><button type="button" id="reset">คืนค่า preset นี้</button></div>
      </section>
      <section class="card">
        <h2>วงจรไบอัส (สอดคล้องกับสมการ)</h2>
        <svg id="circuit" viewBox="0 0 440 470" role="img" aria-label="วงจร FET bias ตามชนิดและวิธีไบอัสที่เลือก"></svg>
      </section>
    </div>

    <section class="card">
      <div class="result-head">
        <div>
          <div class="eyebrow-small" id="res-device">—</div>
          <h2 id="res-title">Q-point</h2>
        </div>
        <span id="status-badge" class="badge">—</span>
      </div>
      <div class="warn" id="warning"></div>
      <div class="qgrid">
        <div class="qcell"><div class="k">IDQ (mA)</div><div class="v" id="idq">—</div></div>
        <div class="qcell"><div class="k">VGSQ (V)</div><div class="v" id="vgsq">—</div></div>
        <div class="qcell"><div class="k">VDSQ (V)</div><div class="v" id="vdsq">—</div></div>
        <div class="qcell"><div class="k">VDS,sat (V)</div><div class="v" id="vdssat">—</div></div>
        <div class="qcell"><div class="k">Operating Region</div><div class="v" id="region">—</div></div>
        <div class="qcell"><div class="k">Bias / Device</div><div class="v" id="res-device-short" style="font-size:12.5px">—</div></div>
      </div>
      <h3>Node voltages (อ้างอิง GND = 0 V)</h3>
      <div class="qgrid">
        <div class="qcell nodes"><div class="k">VG (Gate)</div><div class="v" id="vg">—</div></div>
        <div class="qcell nodes"><div class="k">VS (Source)</div><div class="v" id="vs">—</div></div>
        <div class="qcell nodes"><div class="k">VD (Drain)</div><div class="v" id="vd">—</div></div>
      </div>
      <h3>สมการและเหตุผลของจุด Q</h3>
      <div class="eq-list">
        <div class="eq-row"><b>Device:</b> <span id="eq-device">—</span></div>
        <div class="eq-row"><b>Bias relation:</b> <span id="eq-bias">—</span></div>
        <div class="eq-row"><b>Node check:</b> <span id="eq-node">—</span></div>
        <div class="eq-row"><b>Region / Status:</b> <span id="eq-check">—</span></div>
      </div>
    </section>
  </div>

  <section class="card">
    <div class="graph-grid">
      <div>
        <h2>กราฟ A · Device Transfer Characteristic × Bias Relation</h2>
        <div class="legend">
          <span><i class="sw device"></i>Device transfer (Shockley / Square-law)</span>
          <span><i class="sw bias"></i>Bias / Feedback line</span>
          <span><i class="sw q"></i>Q-point</span>
        </div>
        <canvas class="plot" id="transfer-plot" width="640" height="420"></canvas>
        <p class="hint" id="transfer-note"></p>
      </div>
      <div>
        <h2>กราฟ B · DC Drain Load Line × Q</h2>
        <div class="legend">
          <span><i class="sw load"></i>Drain Load Line: ID = (VDD − VDS)/(RD + RS)</span>
          <span><i class="sw q"></i>Q-point (VDSQ, IDQ)</span>
        </div>
        <canvas class="plot" id="loadline-plot" width="640" height="420"></canvas>
        <p class="hint" id="loadline-note"></p>
      </div>
    </div>
  </section>

  <section class="card">
    <h2>ตรวจสอบในหน้า (Self-check: Python ↔ JavaScript)</h2>
    <div id="selfcheck-summary" class="summary-ok">กำลังตรวจสอบ…</div>
    <h3>Coverage EE01–EE09</h3>
    <div class="table-wrap">
      <table>
        <thead><tr><th>Case</th><th>Device · Bias</th><th>Expected (Python)</th><th>Actual (JavaScript)</th><th>ผล</th></tr></thead>
        <tbody id="coverage-body"></tbody>
      </table>
    </div>
    <div class="graph-grid" style="margin-top:14px">
      <div>
        <h3>Model limits (Cutoff / Ohmic Warning / Invalid)</h3>
        <div class="table-wrap">
          <table>
            <thead><tr><th>Case</th><th>เงื่อนไข</th><th>Expected</th><th>Actual</th><th>ผล</th></tr></thead>
            <tbody id="limits-body"></tbody>
          </table>
        </div>
      </div>
      <div>
        <h3>Sensitivity (เปลี่ยนพารามิเตอร์แล้ว Q เปลี่ยนตามสมการ)</h3>
        <div class="table-wrap">
          <table>
            <thead><tr><th>Case</th><th>การเปลี่ยน</th><th>Expected</th><th>Actual</th><th>ผล</th></tr></thead>
            <tbody id="sensitivity-body"></tbody>
          </table>
        </div>
        <ul id="sensitivity-notes" class="study-notes"></ul>
      </div>
    </div>
    <p class="hint">Expected ถูกฝังจาก Python model ตอน generate หน้าเว็บ; Actual คำนวณใหม่ด้วย JavaScript ทุกครั้งที่โหลด — ตัวเลขต้องตรงกันภายใน 0.001 และ region/status ต้องตรงกันทุกตัวอักษร</p>
  </section>

  <section class="card">
    <h2>คำถามสรุปการเรียนรู้ (Lab 06)</h2>
    <details open>
      <summary>1. จุดตัด Transfer Characteristic กับ Bias Line ให้ผลทางวิศวกรรมอะไร?</summary>
      <p>เป็นจุด (VGSQ, IDQ) ที่อุปกรณ์และวงจรไบอัสยอมรับร่วมกันพร้อมกัน — เป็นคำตอบ DC Q-point ที่ใช้ตรวจต่อว่า VDSQ อยู่ใน Saturation (VDSQ ≥ VDS,sat) หรือไม่</p>
    </details>
    <details>
      <summary>2. เหตุใด e-MOSFET ต้องพิจารณา VT และวงจร Gate Bias ต่างจาก JFET?</summary>
      <p>e-MOSFET เป็น normally-off: ต้องมี VGS &gt; VT จึงเกิด channel และใช้ ID = K(VGS − VT)²; JFET/d-MOSFET ใช้ Shockley ที่ VGS = 0 มี IDSS และ JFET ต้องระวังไม่ให้ VGS &gt; 0 (forward-biased gate)</p>
    </details>
    <details>
      <summary>3. การเปลี่ยน RS ส่งผลต่อเส้น Bias และ Q อย่างไร?</summary>
      <p>RS มากขึ้นทำให้เส้น Bias VGS = VG − ID·RS (หรือ VGS = −ID·RS ใน Self-Bias) แบนลง เพราะความชัน −1/RS ลดขนาดลง จุดตัดเลื่อนไปทาง ID ต่ำลงและ VGS ลบมากขึ้น; VDSQ = VDD − ID(RD+RS) เพิ่มขึ้นในกรณี S1 เพราะ ID ลดลงมากพอจนแรงดันตกคร่อม RD+RS สุทธิลดลง (6.00 V → 4.88 V)</p>
    </details>
    <details>
      <summary>4. Feedback Bias และ Self-Bias ต่างกันอย่างไรในการกำหนด VGS?</summary>
      <p>Self-Bias: Gate อ้างกราวด์ (VG ≈ 0) แล้ว VGS = −ID·RS จาก Source resistor; Drain Feedback: Gate ต่อ Drain ผ่าน RG (IG ≈ 0) ทำให้ VG ≈ VD = VDD − ID·RD และเมื่อ Source grounded จะได้ VGS = VDS = VDD − ID·RD</p>
    </details>
    <details>
      <summary>5. เพราะเหตุใดผล Q จากสมการเดียวอาจไม่ใช่ Q ที่ใช้งานได้จริง?</summary>
      <p>สมการ Shockley/Square-law ที่ใช้เป็นแบบจำลอง Saturation; ต้องตรวจ Operating Region (VDSQ ≥ VDS,sat) และขอบเขตอินพุต (เช่น JFET VGS ≤ 0, d-MOSFET VGS บวกได้, e-MOSFET VGS &gt; VT) หากไม่ผ่านต้องรายงาน Cutoff/Warning/Invalid ไม่ใช่ยืนยัน PASS</p>
    </details>
  </section>
</main>
<footer>Lab 06 · FET Bias &amp; Q-Point Analyzer — สร้างจาก Python model + vanilla JavaScript · เปิดจาก file:// ได้โดยไม่ต้องมี server</footer>
<script>
__JS__
</script>
</body>
</html>
"""


def write_fet_analyzer_page(out_path: str) -> str:
    """Write the standalone Lab 06 page and return its path."""
    presets = [
        {
            "id": spec["id"],
            "family": spec["family"],
            "bias": spec["bias"],
            "title": spec["title"],
            "params": spec["params"],
            "note": spec["note"],
        }
        for spec in CASE_SPECS
    ]
    js = (
        PAGE_JS.replace("__PRESETS__", _json_for_script(presets))
        .replace("__SELF_CHECK__", _json_for_script(self_check_data()))
    )
    document = _PAGE.replace("__JS__", js)
    directory = os.path.dirname(os.path.abspath(out_path))
    os.makedirs(directory, exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as handle:
        handle.write(document)
    return out_path
