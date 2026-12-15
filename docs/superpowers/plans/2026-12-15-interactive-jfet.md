# Interactive JFET Lab — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** เพิ่มหน้าเว็บ interactive (`outputs/interactive.html`) ที่ปรับค่า JFET ด้วยสไลเดอร์แล้วเห็น Q-point, กราฟ, สถานะ channel และวงจรอัปเดตทันที โดยไม่ทิ้ง CLI/matplotlib เดิม

**Architecture:** Python เขียน HTML ไฟล์เดียวจาก template (`src/interactive.py`) โดยฝังค่าเริ่มต้นจาก CLI; โมเดล JFET คำนวณซ้ำใน vanilla JS (bisection แบบเดียวกับ Python) แล้ววาดกราฟด้วย canvas และวงจรด้วย inline SVG — ไม่มี server, dependency หรือ CDN

**Tech Stack:** Python 3.14 (`py`), HTML/CSS/vanilla JS, canvas, SVG, unittest

**Spec:** `docs/superpowers/specs/2026-12-15-interactive-jfet-design.md`

## Global Constraints

- N-channel JFET เท่านั้น; 3 โหมด `vgs0`, `vgsneg`, `cutoff`
- หน่วย mA / kΩ / V; ข้อความไทยผสมสัญลักษณ์อังกฤษ, ฟอนต์ Tahoma → Leelawadee UI → sans-serif
- หน้าเว็บต้องเปิดจาก `file://` ได้, ไม่มี `http://`/`https://`/CDN/`<script src=`
- ไม่เพิ่ม dependency; `py -m unittest discover -s tests -t .` ต้องผ่านทุกตัว
- ค่าปริยาย: IDSS=8, VP=−4, VDD=15, RD=2, RS=1, VGS<0=−2, VDS,max=10
- Graphic colors: navy `#103658`, teal `#07766e`, orange `#a65a2c`, bg `#f3f7fa`

## Review Focus

- เปลี่ยน `VP` แล้ว `VGS<0` เดิมหลุดช่วง `[VP, 0]` → slider ต้อง clamp และกราฟยังถูก
- `VDD` ต่ำมากทำให้ `VDSQ < 0` → ต้องขึ้น `invalid` + WARNING ไม่ใช่ success
- `VDS,max < VDS,sat` → กราฟต้องไม่วาดเส้น/ป้ายตกขอบโดยไม่บอก
- `VGS<0` ใกล้ `VP` → panel ต้องเป็น cutoff (ID≈0) ไม่ใช่เส้น saturation
- slider ลากเร็ว ๆ → ต้องไม่เกิด JS error และทุก panel อัปเดตพร้อมกัน

---

### Task 1: Page writer + controls

**Files:**
- Create: `src/interactive.py`
- Modify: `src/main.py` (เฉพาะ import/เรียกใน Task 5 — Task นี้ยังไม่แตะ)
- Test: `tests/test_interactive.py`

**Interfaces:**
- Produces: `write_interactive_page(idss_ma: float, vp_v: float, vdd_v: float, rd_kohm: float, rs_kohm: float, vgs_neg_v: float, vds_max_v: float, out_path: str) -> str`
- HTML ids: `idss`, `vp`, `vdd`, `rd`, `rs`, `vgsneg`, `vdsmax`, `reset`, `idq`, `vgsq`, `vdsq`, `vdssat`, `region`, `status`, `warning`, `selfcheck`

- [ ] **Step 1: Write the failing test**

```python
# tests/test_interactive.py
import os, tempfile, unittest
from src.interactive import write_interactive_page

class TestInteractivePage(unittest.TestCase):
    def _write(self, tmp, **over):
        args = dict(idss_ma=8, vp_v=-4, vdd_v=15, rd_kohm=2,
                    rs_kohm=1, vgs_neg_v=-2, vds_max_v=10)
        args.update(over)
        path = os.path.join(tmp, "interactive.html")
        self.assertEqual(write_interactive_page(**args, out_path=path), path)
        with open(path, encoding="utf-8") as h:
            return h.read()

    def test_writes_controls_with_defaults(self):
        with tempfile.TemporaryDirectory() as tmp:
            text = self._write(tmp)
        for name in ("idss", "vp", "vdd", "rd", "rs", "vgsneg", "vdsmax"):
            self.assertIn(f'id="{name}"', text)
        self.assertIn('id="reset"', text)
        self.assertIn("8", text)
        self.assertIn("-4", text)

    def test_has_no_external_resources(self):
        with tempfile.TemporaryDirectory() as tmp:
            text = self._write(tmp)
        self.assertNotIn("http://", text)
        self.assertNotIn("https://", text)
        self.assertNotIn("<script src=", text)
```

- [ ] **Step 2: Run test to verify it fails**

Run: `py -m unittest tests.test_interactive -v`
Expected: FAIL `ModuleNotFoundError: No module named 'src.interactive'`

- [ ] **Step 3: Implement `write_interactive_page` + skeleton**

`src/interactive.py` uses `string.Template` (so CSS/JS braces stay literal) with `$idss`, `$vp`, `$vdd`, `$rd`, `$rs`, `$vgsneg`, `$vdsmax`. HTML includes:
- header `JFET Analyzer — Interactive Lab 05`
- controls `<input type="range" id="..." min=... max=... step=... value="$idss">` + numeric `<output>`
- Q-point section with the ids above (empty values)
- canvases `out0`, `out1`, `out2`, `transfer`, state rows `state0..2`
- `<table><tbody id="selfcheck">`
- inline `<style>` matching report palette, `font-family: Tahoma, "Leelawadee UI", sans-serif`
- `write_interactive_page` makes the directory and writes UTF-8

- [ ] **Step 4: Run test to verify it passes**

Run: `py -m unittest tests.test_interactive -v`
Expected: 2 tests PASS

- [ ] **Step 5: Commit**

```bash
git add src/interactive.py tests/test_interactive.py
git commit -m "feat: add interactive page writer skeleton"
```

---

### Task 2: JS model, Q-point and self-check

**Files:**
- Modify: `src/interactive.py` (embed `<script>`)
- Test: `tests/test_interactive.py`

**Interfaces:**
- Produces (JS, global): `drainCurrent(idss, vp, vgs, vds) -> {id, region}`, `transferCurrent(idss, vp, vgs) -> number`, `solveQPoint(vdd, rd, rs, idss, vp) -> {idq, vgsq, vdsq, vdsSat, region, status}`, `runSelfCheck()`
- Self-check cases exactly: AC-01 (8,−4,0,10 → 8, saturation), AC-02 (8,−4,−4,10 → 0, cutoff), AC-03 (8,−4,−2,5 → 2, saturation), AC-04 (8,−4,−2,1 → 1.5, ohmic), AC-05 (15,2,1,8,−4 → 2/−2/9, saturation), AC-06 (6,2,1,8,−4 → ohmic, WARNING), AC-07 (vp=4 → error)

- [ ] **Step 1: Add failing tests**

```python
def test_embeds_model_and_selfcheck(self):
    with tempfile.TemporaryDirectory() as tmp:
        text = self._write(tmp)
    for name in ("function drainCurrent", "function transferCurrent",
                 "function solveQPoint", "function runSelfCheck"):
        self.assertIn(name, text)
    for case in ("AC-01", "AC-02", "AC-03", "AC-04",
                 "AC-05", "AC-06", "AC-07"):
        self.assertIn(case, text)
```

- [ ] **Step 2: Run test to verify it fails**

Run: `py -m unittest tests.test_interactive.TestInteractivePage.test_embeds_model_and_selfcheck -v`
Expected: FAIL (function name not found)

- [ ] **Step 3: Implement JS model**

Embed in template:
- `drainCurrent`: validate IDSS>0, VP<0, VGS≤0, VDS≥0 (throw `Error`); `VGS<=VP` → `{id:0, region:"cutoff"}`; ohmic formula; else Shockley.
- `transferCurrent`: `VGS<=VP` → 0 else Shockley.
- `solveQPoint`: bisection 200 iterations on `[0, min(idss, |vp|/rs)]`; region `invalid` if `vdsq<0`, `saturation` if `vdsq>=vdsSat`, else `ohmic`; status strings identical to Python (`PASS`, `WARNING: model not applicable (device in ohmic region)`, `WARNING: model not applicable (VDSQ < 0 V)`).
- `runSelfCheck`: table rows with case id, expected, actual, PASS/FAIL; tolerance `1e-3`.
- `readInputs()` + `renderQPoint()` wired to `input` events; clamp `vgsneg` into `[vp, 0]` when VP moves; update slider min/max and slider value.

- [ ] **Step 4: Run test + browser check**

Run: `py -m unittest tests.test_interactive -v` → PASS
Open `outputs/interactive.html` (generate a temp copy via a short Python call), confirm:
- Q-point shows `2.000 / -2.000 / 9.000`, `saturation`, `PASS`
- self-check table shows 7 × PASS
- changing VDD to 6 flips status to WARNING ohmic

- [ ] **Step 5: Commit**

```bash
git add src/interactive.py tests/test_interactive.py
git commit -m "feat: embed JFET model and self-check in interactive page"
```

---

### Task 3: Canvas plots + warning/conditions

**Files:**
- Modify: `src/interactive.py`
- Test: `tests/test_interactive.py`

**Interfaces:**
- Canvas ids: `out0`, `out1`, `out2`, `transfer`; labels `cond0`, `cond1`, `cond2`
- Condition text: `VGS = 0 V`, `VP < VGS < 0`, `VGS <= VP`
- `renderAll()` called on every input change

- [ ] **Step 1: Add failing tests**

```python
def test_has_canvases_and_mode_conditions(self):
    with tempfile.TemporaryDirectory() as tmp:
        text = self._write(tmp)
    for name in ("out0", "out1", "out2", "transfer"):
        self.assertIn(f'id="{name}"', text)
    for cond in ("VGS = 0 V", "VP &lt; VGS &lt; 0", "VGS &lt;= VP"):
        self.assertIn(cond, text)
```

- [ ] **Step 2: Run test to verify it fails**

Run: `py -m unittest tests.test_interactive.TestInteractivePage.test_has_canvases_and_mode_conditions -v`
Expected: FAIL (canvas id not found)

- [ ] **Step 3: Implement drawing**

- `drawAxes(ctx, w, h, xLabel, yLabel)` with DPR scaling (`canvas.width = cssWidth * devicePixelRatio`)
- `drawOutput(canvas, idss, vp, vgs, vdsMax)`: green ohmic span, blue saturation span, dashed `VDS,sat`, curve 200 points, condition label under title; if `VDS,sat > vdsMax` show `VDS,sat = X V (เกินช่วงแกน)`
- `drawTransfer(canvas, idss, vp, q)`: Shockley curve, markers at 0 / vgsneg / vp, Q star, dashed guides
- `drawStates()`: 3 rows, width `3.1 * (vgs - vp)/|vp|`, label `channel = N%`; `0%` for cutoff
- `renderWarning(q)`: show `q.status` in orange box unless `PASS`
- `renderAll()` keeps everything in sync; call once at load

- [ ] **Step 4: Run tests + visual check**

Run: `py -m unittest tests.test_interactive -v` → PASS
Browser: default view shows 3 output panels side by side (not overlapping), transfer with Q at −2 V/2 mA, cutoff panel `ID = 0`. Set `VDD=6` → warning box. Set `VGS<0` to `VP` → cutoff panel.

- [ ] **Step 5: Commit**

```bash
git add src/interactive.py tests/test_interactive.py
git commit -m "feat: draw curves, states and warnings on interactive page"
```

---

### Task 4: Circuit panel (worksheet style)

**Files:**
- Modify: `src/interactive.py`
- Test: `tests/test_interactive.py`

**Interfaces:**
- SVG ids: `circuit`, labels `c-vdd`, `c-rd`, `c-rs`
- Structure matches worksheet: `+VDD` → `RD` → `D` → JFET `Q1 (N-JFET)` → `S` → `RS` → `GND`; `G` → `RG` (1 MΩ typical) → `GND`; note `IG ≈ 0`

- [ ] **Step 1: Add failing test**

```python
def test_has_self_bias_circuit(self):
    with tempfile.TemporaryDirectory() as tmp:
        text = self._write(tmp)
    self.assertIn('id="circuit"', text)
    for label in ("+VDD", "RD", "Q1 (N-JFET)", "RG", "1 MΩ (typical)",
                  "RS", "GND", "IG ≈ 0"):
        self.assertIn(label, text)
    for name in ("c-vdd", "c-rd", "c-rs"):
        self.assertIn(f'id="{name}"', text)
```

- [ ] **Step 2: Run test to verify it fails**

Run: `py -m unittest tests.test_interactive.TestInteractivePage.test_has_self_bias_circuit -v`
Expected: FAIL

- [ ] **Step 3: Implement inline SVG**

Reuse `docs/circuit.svg` topology but redraw in a 360×420 viewBox: vertical rail at x=250, `RD` box y=70–130, JFET symbol y=170–260 (gate bar + arrow), `RS` y=300–360, ground at 390; gate rail x=150 joining gate at y=215; `RG` box at y=280–340 on gate rail; text labels as in worksheet. JS updates `c-vdd` (`+VDD 15 V`), `c-rd` (`RD 2 kΩ`), `c-rs` (`RS 1 kΩ`) on input.

- [ ] **Step 4: Run tests + visual check**

Run: `py -m unittest tests.test_interactive -v` → PASS
Screenshot the page and compare layout to the worksheet image: same top-to-bottom order, labels at the right places, no overlapping text.

- [ ] **Step 5: Commit**

```bash
git add src/interactive.py tests/test_interactive.py
git commit -m "feat: add worksheet-style self-bias circuit to interactive page"
```

---

### Task 5: CLI integration, docs and final verification

**Files:**
- Modify: `src/main.py`, `README.md`, `docs/checklist.md`, `docs/ai-log.md`
- Test: `tests/test_cli.py`, `tests/test_interactive.py`

**Interfaces:**
- `main._render` writes `outputs/interactive.html` using the validated args and prints `Interactive page: <path>`
- Existing `--mode` filters only `output_curves.png`; interactive page always shows 3 modes

- [ ] **Step 1: Add failing test**

```python
# tests/test_cli.py (in test_mode_filter_only_affects_output_curves)
self.assertTrue(os.path.exists(os.path.join(tmp, "interactive.html")))
```

- [ ] **Step 2: Run test to verify it fails**

Run: `py -m unittest tests.test_cli -v`
Expected: FAIL (interactive.html missing)

- [ ] **Step 3: Wire main + docs**

- In `_render`, import `write_interactive_page`, call it with `args.idss, args.vp, args.vdd, args.rd, args.rs, vgs_neg, vds_max`, append `interactive = ...`, print path.
- README: add section "Interactive page" with `py src/main.py` then open `outputs/interactive.html`; list what can be adjusted.
- `docs/checklist.md`: Step 7 evidence add interactive page; result counts.
- `docs/ai-log.md`: row 10 (ขอปรับค่าเอง + วงจรสไตล์ใบงาน) and decision.

- [ ] **Step 4: Regenerate + full verification**

```bash
py -m unittest discover -s tests -t .   # all tests PASS
py src/main.py                          # PASS Q-point, writes 5 files
git status --short                       # only intended changes
```

Browser acceptance: open `outputs/interactive.html`; verify IA-01…IA-07 from the spec; take screenshots for evidence.

- [ ] **Step 5: Commit**

```bash
git add src/interactive.py src/main.py tests README.md docs outputs/interactive.html
git commit -m "feat: generate interactive JFET lab page from CLI"
```

---

## Self-Review

- **Spec coverage:** IA-01→Task 5, IA-02→Task 2, IA-03→Task 3, IA-04→Task 3, IA-05→Task 4, IA-06→Task 3+5, IA-07→Task 1+2, IA-08→Task 5
- **Step scan:** ทุก step มี test/คำสั่ง/ค่าที่ตรวจได้; ไม่มี "handle edge cases" ลอย
- **Type consistency:** `write_interactive_page` signature ใช้ชื่อเดียวกันทุก task; ids ตรงกันระหว่าง test และ template
- **Review Focus:** VP/vgsneg clamp→Task 2, VDSQ<0→Task 2, VDS,max ตกขอบ→Task 3, VGS<0 ใกล้ VP→Task 3, slider เร็ว/JS error→Task 3+5
