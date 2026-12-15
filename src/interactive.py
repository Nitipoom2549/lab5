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
  .controls { display: grid; grid-template-columns: repeat(auto-fit, minmax(170px, 1fr));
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
      <div id="circuit-slot"></div>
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
