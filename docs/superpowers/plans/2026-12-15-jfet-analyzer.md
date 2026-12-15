# JFET Analyzer Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** สร้างโปรแกรม Python ที่คำนวณและพลอตคุณสมบัติ N-channel JFET 3 โหมด (VGS=0, VGS<0, VGS=VP) พร้อม Self-Bias Q-point และ warning ตามแบบจำลองใน `docs/design.md`

**Architecture:** แยกชั้น `jfet_model` (validation + สมการ piecewise), `self_bias` (bisection + physical root), `plots` (matplotlib 1×3 subplot + transfer + device states), และ `main` (CLI/probe/report) โดยส่งข้อมูลระหว่างชั้นด้วย float/dict ที่มีหน่วยในชื่อคีย์

**Tech Stack:** Python 3.14 (`py`), matplotlib, `unittest` (stdlib) — ไม่ใช้ dependency อื่น

**Spec:** `docs/design.md`

## Global Constraints

- หน่วยทั้งระบบ: กระแส mA, ความต้านทาน kΩ, แรงดัน V — ห้ามผสมหน่วยโดยไม่แปลง
- `VP < 0` และ `0 < VGS ≤ 0` ตามขอบเขต; `VGS ≤ VP` = cutoff, `VGS > 0` = error
- อินพุตผิด → exit code `2` และไม่สร้างไฟล์ผลลัพธ์; WARNING จากแบบจำลอง → exit code `0`
- ข้อความบนกราฟ/console: ไทยผสมสัญลักษณ์อังกฤษ (`ID`, `VGS`, `mA`, `V`); ฟอนต์ `Tahoma` → `Leelawadee UI` → `DejaVu Sans`, `axes.unicode_minus = False`
- ห้ามเพิ่ม web framework, SciPy, Pandas, ngspice
- ต้องรันได้ด้วย `py src/main.py ...` จาก root ของ repo และสร้างภาพใน `outputs/`

## Review Focus

- `VP ≥ 0` หรือ `VGS > 0`: ต้องหยุดด้วย error ชัดเจน ไม่คำนวณต่อเงียบ ๆ
- `VDS = 0`: ต้องได้ `ID = 0` ไม่เกิด division by zero หรือค่าติดลบ
- `VGS = VP` พอดี: ต้องเป็น cutoff (0) ไม่ใช่ค่าติดลบจิ๋วจากการปัดเศษ
- Self-bias ที่ `IDSS > |VP|/RS`: ต้องเลือกรากที่ให้ `VP ≤ VGS ≤ 0` ไม่ใช่รากที่ `VGS < VP`
- ฟอนต์ไทยไม่มีในเครื่อง: ต้อง fallback โดยไม่ crash และเครื่องหมายลบไม่กลายเป็นกล่อง
- จำนวนจุด plot มากเกิน: ต้องไม่ค้าง (จำกัด `points` และ `VDS` ตามที่รับ)

---

### Task 1: Project skeleton + validation + transfer model

**Files:**
- Create: `.gitignore`, `src/__init__.py`, `src/jfet_model.py`, `tests/__init__.py`, `tests/test_jfet_model.py`

**Interfaces:**
- Produces: `validate_params(idss_ma: float, vp_v: float, vgs_v: float) -> None` (raise `ValueError`), `transfer_current(idss_ma: float, vp_v: float, vgs_v: float) -> float` (mA)

- [ ] **Step 1: ติดตั้ง dependency และเตรียม repo**

Run: `py -m pip install matplotlib`
Expected: `Successfully installed ...` หรือ `Requirement already satisfied`

สร้าง `.gitignore` ที่มี `__pycache__/`, `*.pyc`, `.venv/`, `*.tmp`

- [ ] **Step 2: เขียน failing test**

```python
import unittest
from src.jfet_model import validate_params, transfer_current

class TestValidate(unittest.TestCase):
    def test_accepts_valid_n_channel(self):
        validate_params(8, -4, -2)  # must not raise

    def test_rejects_positive_vp(self):
        with self.assertRaises(ValueError):
            validate_params(8, 4, -2)

    def test_rejects_positive_vgs(self):
        with self.assertRaises(ValueError):
            validate_params(8, -4, 1)

class TestTransfer(unittest.TestCase):
    def test_at_zero_vgs_equals_idss(self):
        self.assertAlmostEqual(transfer_current(8, -4, 0), 8.0, places=6)

    def test_at_vp_is_zero(self):
        self.assertAlmostEqual(transfer_current(8, -4, -4), 0.0, places=9)

    def test_at_minus_two_is_two_ma(self):
        self.assertAlmostEqual(transfer_current(8, -4, -2), 2.0, places=6)

if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 3: Run test ให้เห็นว่า fail**

Run: `py -m unittest tests.test_jfet_model -v`
Expected: FAIL (ModuleNotFoundError / ImportError)

- [ ] **Step 4: Implement `src/jfet_model.py`**

สมการ: `transfer_current = idss * (1 - vgs/vp) ** 2` เมื่อ `vgs > vp`; คืน `0.0` เมื่อ `vgs <= vp`; validation ตรวจ `idss_ma > 0`, `vp_v < 0`, `vp_v <= vgs_v <= 0` และค่าต้องเป็น finite number

- [ ] **Step 5: Run test ให้ผ่าน**

Run: `py -m unittest tests.test_jfet_model -v`
Expected: PASS ทั้ง 6 tests

- [ ] **Step 6: Commit**

```bash
git add .gitignore src/__init__.py src/jfet_model.py tests/__init__.py tests/test_jfet_model.py
git commit -m "feat: add jfet validation and transfer model"
```

---

### Task 2: Piecewise drain current + output curve sampling

**Files:**
- Modify: `src/jfet_model.py`
- Modify: `tests/test_jfet_model.py`

**Interfaces:**
- Produces: `drain_current(idss_ma: float, vp_v: float, vgs_v: float, vds_v: float) -> tuple[float, str]` โดย region เป็น `"cutoff" | "ohmic" | "saturation"`
- Produces: `output_curve(idss_ma: float, vp_v: float, vgs_v: float, vds_max_v: float, points: int = 200) -> tuple[list[float], list[float]]`

- [ ] **Step 1: เขียน failing test**

```python
from src.jfet_model import drain_current, output_curve

class TestDrainCurrent(unittest.TestCase):
    def test_saturation_at_zero_vgs(self):
        id_ma, region = drain_current(8, -4, 0, 10)
        self.assertAlmostEqual(id_ma, 8.0, places=6)
        self.assertEqual(region, "saturation")

    def test_saturation_at_minus_two(self):
        id_ma, region = drain_current(8, -4, -2, 5)
        self.assertAlmostEqual(id_ma, 2.0, places=6)
        self.assertEqual(region, "saturation")

    def test_ohmic_at_minus_two_and_one_volt(self):
        id_ma, region = drain_current(8, -4, -2, 1)
        self.assertAlmostEqual(id_ma, 1.5, places=6)
        self.assertEqual(region, "ohmic")

    def test_cutoff_at_vp(self):
        id_ma, region = drain_current(8, -4, -4, 10)
        self.assertAlmostEqual(id_ma, 0.0, places=9)
        self.assertEqual(region, "cutoff")

    def test_zero_vds_gives_zero_current(self):
        id_ma, _ = drain_current(8, -4, -2, 0)
        self.assertAlmostEqual(id_ma, 0.0, places=9)

    def test_curve_is_continuous_at_boundary(self):
        vov = -2 - (-4)   # 2 V
        left, _ = drain_current(8, -4, -2, vov - 1e-9)
        right, _ = drain_current(8, -4, -2, vov + 1e-9)
        self.assertAlmostEqual(left, right, places=5)

class TestOutputCurve(unittest.TestCase):
    def test_curve_endpoints_and_length(self):
        vds, id_ma = output_curve(8, -4, 0, 10, points=51)
        self.assertEqual(len(vds), 51)
        self.assertEqual(len(id_ma), 51)
        self.assertAlmostEqual(vds[0], 0.0)
        self.assertAlmostEqual(vds[-1], 10.0)
        self.assertAlmostEqual(id_ma[-1], 8.0, places=6)
```

- [ ] **Step 2: Run test ให้เห็นว่า fail**

Run: `py -m unittest tests.test_jfet_model -v`
Expected: FAIL `ImportError: cannot import name 'drain_current'`

- [ ] **Step 3: Implement `drain_current` และ `output_curve`**

`Vov = vgs - vp`; ถ้า `vgs <= vp` → `0.0, "cutoff"`; ถ้า `vds < Vov` → `(2*idss/vp**2) * (vgs - vp - vds/2) * vds, "ohmic"`; อย่างอื่น → ค่า transfer, `"saturation"`; `output_curve` ใช้ `[i * vds_max/(points-1) for i in range(points)]` (บังคับ `points >= 2`)

- [ ] **Step 4: Run test ให้ผ่าน**

Run: `py -m unittest tests.test_jfet_model -v`
Expected: PASS ทั้งหมด

- [ ] **Step 5: Commit**

```bash
git add src/jfet_model.py tests/test_jfet_model.py
git commit -m "feat: add piecewise drain current and curve sampling"
```

---

### Task 3: Self-bias solver with physical root selection

**Files:**
- Create: `src/self_bias.py`, `tests/test_self_bias.py`

**Interfaces:**
- Produces: `solve_q_point(vdd_v: float, rd_kohm: float, rs_kohm: float, idss_ma: float, vp_v: float) -> dict` คีย์ `idq_ma`, `vgsq_v`, `vdsq_v`, `vds_sat_v`, `region`, `status`
- Consumes: `validate_params` จาก Task 1

- [ ] **Step 1: เขียน failing test**

```python
import unittest
from src.self_bias import solve_q_point

class TestQPoint(unittest.TestCase):
    def test_j4_operating_point(self):
        q = solve_q_point(15, 2, 1, 8, -4)
        self.assertAlmostEqual(q["idq_ma"], 2.0, places=4)
        self.assertAlmostEqual(q["vgsq_v"], -2.0, places=4)
        self.assertAlmostEqual(q["vdsq_v"], 9.0, places=4)
        self.assertEqual(q["region"], "saturation")
        self.assertEqual(q["status"], "PASS")

    def test_j5_warns_when_model_not_applicable(self):
        q = solve_q_point(6, 2, 1, 8, -4)
        self.assertLess(q["vdsq_v"], q["vds_sat_v"])
        self.assertTrue(q["status"].startswith("WARNING"))

    def test_root_is_inside_physical_range(self):
        q = solve_q_point(15, 2, 1, 8, -4)
        self.assertGreaterEqual(q["vgsq_v"], -4)
        self.assertLessEqual(q["vgsq_v"], 0)

    def test_rejects_positive_vp(self):
        with self.assertRaises(ValueError):
            solve_q_point(15, 2, 1, 8, 4)

    def test_rejects_zero_rs(self):
        with self.assertRaises(ValueError):
            solve_q_point(15, 2, 0, 8, -4)
```

- [ ] **Step 2: Run test ให้เห็นว่า fail**

Run: `py -m unittest tests.test_self_bias -v`
Expected: FAIL `ModuleNotFoundError: No module named 'src.self_bias'`

- [ ] **Step 3: Implement `solve_q_point`**

Bisection 200 รอบบน `[0, id_max]` โดย `id_max = min(idss, abs(vp)/rs)` แก้ `f(x) = x - idss*(1 + x*rs/vp)**2` (VP ลบ); คำนวณ `vgsq`, `vdsq = vdd - idq*(rd+rs)`, `vds_sat = vgsq - vp`; region = `saturation` ถ้า `vdsq >= vds_sat` และ `vdsq >= 0`; `cutoff` ถ้า `idq` ~ 0; อย่างอื่น `ohmic`; `status = "PASS"` หรือ `"WARNING: model not applicable (device in ohmic region)"`; input ไม่ผ่าน → `ValueError`

- [ ] **Step 4: Run test ให้ผ่าน**

Run: `py -m unittest tests.test_self_bias -v`
Expected: PASS ทั้ง 5 tests

- [ ] **Step 5: Commit**

```bash
git add src/self_bias.py tests/test_self_bias.py
git commit -m "feat: add self-bias q-point solver"
```

---

### Task 4: CLI, probe mode, report, exit codes

**Files:**
- Create: `src/main.py`, `tests/test_cli.py`

**Interfaces:**
- Consumes: `drain_current`, `output_curve`, `solve_q_point`
- Produces: `main(argv: list[str] | None = None) -> int`, `build_parser() -> argparse.ArgumentParser`

- [ ] **Step 1: เขียน failing test**

```python
import io, unittest
from contextlib import redirect_stdout
from src.main import main

class TestCli(unittest.TestCase):
    def _run(self, argv):
        buf = io.StringIO()
        with redirect_stdout(buf):
            code = main(argv)
        return code, buf.getvalue()

    def test_probe_prints_id_and_region(self):
        code, out = self._run(["--idss", "8", "--vp", "-4", "--vgs", "-2", "--vds", "1"])
        self.assertEqual(code, 0)
        self.assertIn("1.500", out)
        self.assertIn("ohmic", out)

    def test_invalid_vp_exits_2(self):
        code, out = self._run(["--idss", "8", "--vp", "4", "--vgs", "-2", "--vds", "1"])
        self.assertEqual(code, 2)
        self.assertIn("VP", out)

    def test_warning_case_returns_zero(self):
        code, out = self._run(["--idss", "8", "--vp", "-4", "--vdd", "6", "--rd", "2", "--rs", "1"])
        self.assertEqual(code, 0)
        self.assertIn("WARNING", out)
```

- [ ] **Step 2: Run test ให้เห็นว่า fail**

Run: `py -m unittest tests.test_cli -v`
Expected: FAIL (ไม่มี `src.main`)

- [ ] **Step 3: Implement `src/main.py`**

`argparse` ตามตารางใน `docs/design.md` §8 (default `--mode all`, `--vds-max = 2*abs(vp)+2`, `--outdir outputs`); ถ้ามีทั้ง `--vgs` และ `--vds` → probe: พิมพ์ `ID = X.XXX mA | region = ...` แล้วคืน `0`; ถ้าไม่มี → คำนวณ Q-point พิมพ์รายงาน, เรียก plotting functions (Task 5), คืน `0`; จับ `ValueError` พิมพ์ `ERROR: <message>` คืน `2`; `SystemExit` จาก argparse ต้องไม่ถูกแปลงเป็น traceback

- [ ] **Step 4: Run test ให้ผ่าน**

Run: `py -m unittest tests.test_cli -v`
Expected: PASS ทั้ง 3 tests

- [ ] **Step 5: Commit**

```bash
git add src/main.py tests/test_cli.py
git commit -m "feat: add cli with probe mode and exit codes"
```

---

### Task 5: Plotting (output curves 1×3, transfer curve, device states)

**Files:**
- Create: `src/plots.py`, `tests/test_plots.py`
- Modify: `src/main.py`

**Interfaces:**
- Produces: `configure_font() -> None`, `plot_output_curves(idss_ma, vp_v, modes: dict[str, float], vds_max_v, out_path) -> str`, `plot_transfer(idss_ma, vp_v, q: dict | None, out_path) -> str`, `plot_device_states(idss_ma, vp_v, modes, out_path) -> str`

- [ ] **Step 1: เขียน failing test**

```python
import os, tempfile, unittest
from src.plots import configure_font, plot_output_curves, plot_transfer, plot_device_states

class TestPlots(unittest.TestCase):
    def test_output_curves_writes_nonempty_png(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "out.png")
            result = plot_output_curves(8, -4, {"vgs0": 0.0, "vgsneg": -2.0, "cutoff": -4.0}, 10, path)
            self.assertEqual(result, path)
            self.assertGreater(os.path.getsize(path), 10_000)

    def test_transfer_and_states_write_files(self):
        with tempfile.TemporaryDirectory() as d:
            for fn in (plot_transfer, plot_device_states):
                path = os.path.join(d, fn.__name__ + ".png")
                self.assertTrue(fn(8, -4, None, path) if fn is plot_transfer else fn(8, -4, {"vgs0": 0.0, "vgsneg": -2.0, "cutoff": -4.0}, path))

    def test_font_config_does_not_crash(self):
        configure_font()
```

- [ ] **Step 2: Run test ให้เห็นว่า fail**

Run: `py -m unittest tests.test_plots -v`
Expected: FAIL (ไม่มี `src.plots`)

- [ ] **Step 3: Implement `src/plots.py`**

- `configure_font`: เลือกฟอนต์แรกที่มีใน `matplotlib.font_manager.fontManager.ttflist` จาก `("Tahoma", "Leelawadee UI", "DejaVu Sans")`; ตั้ง `rcParams["axes.unicode_minus"] = False`
- `plot_output_curves`: `fig, axes = plt.subplots(1, 3, figsize=(15, 4.8), sharey=True)`; panel ตามลำดับ `vgs0`, `vgsneg`, `cutoff` (หรือเฉพาะโหมดที่ขอ); แต่ละ panel พลอต `output_curve`, ระบายสีเขต ohmic/saturation ด้วย `axvspan`, เส้นประที่ `VDS,sat`, ชื่อเรื่อง `"VGS = {vgs} V"`, แกน `"VDS (V)"` / `"ID (mA)"`, warning สีแดงเมื่อ cutoff; `fig.tight_layout()` แล้ว `savefig(path, dpi=130)`; ปิด figure
- `plot_transfer`: plot `VGS` จาก `VP` ถึง 0, จุด marker 3 โหมด, marker Q ถ้ามี, แกนมีหน่วย
- `plot_device_states`: 3 panel วาด channel เป็นแท่งสีน้ำเงินและ depletion เป็นพื้นเทารอบข้าง โดยความกว้าง channel แปรผันตาม `(vgs - vp)/abs(vp)` (0 ถึง 1), ติด label `"VGS = 0 V (channel กว้างสุด)"`, `"VGS = -2 V (channel แคบลง)"`, `"VGS = VP (pinch-off)"`

- [ ] **Step 4: Run test ให้ผ่าน**

Run: `py -m unittest tests.test_plots -v`
Expected: PASS ทั้ง 3 tests

- [ ] **Step 5: Commit**

```bash
git add src/plots.py src/main.py tests/test_plots.py
git commit -m "feat: add output, transfer and device-state plots"
```

---

### Task 6: Circuit schematic asset

**Files:**
- Create: `docs/circuit.svg`, `tests/test_assets.py`

**Interfaces:**
- Produces: ไฟล์ `docs/circuit.svg` ที่มี label `VDD`, `RD`, `RS`, `RG`, `GND`, `Q1`

- [ ] **Step 1: เขียน failing test**

```python
import unittest
from pathlib import Path

class TestCircuitAsset(unittest.TestCase):
    def test_svg_exists_with_labels(self):
        text = Path("docs/circuit.svg").read_text(encoding="utf-8")
        for label in ("VDD", "RD", "RS", "RG", "GND", "Q1"):
            self.assertIn(label, text)
```

- [ ] **Step 2: Run test ให้เห็นว่า fail**

Run: `py -m unittest tests.test_assets -v`
Expected: FAIL `FileNotFoundError`

- [ ] **Step 3: สร้าง `docs/circuit.svg`**

วาดวงจร Self-Bias: `VDD` ด้านบน → `RD` → drain; source → `RS` → `GND`; gate → `RG = 1 MΩ (typical)` → `GND`; ตัว JFET ระบุ `Q1 (N-JFET)` และลูกศร gate ชี้เข้า channel; ใช้ `viewBox`, ไม่มี external font requirement

- [ ] **Step 4: Run test ให้ผ่าน**

Run: `py -m unittest tests.test_assets -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add docs/circuit.svg tests/test_assets.py
git commit -m "docs: add self-bias circuit schematic"
```

---

### Task 7: README, validation evidence, end-to-end run

**Files:**
- Create: `README.md`, `docs/validation.md`
- Modify: `outputs/` (generated)

**Interfaces:**
- Consumes: CLI จาก Task 4, plots จาก Task 5

- [ ] **Step 1: รัน end-to-end ด้วยค่าอ้างอิง**

Run:
```
py src/main.py --idss 8 --vp=-4 --vdd 15 --rd 2 --rs 1 --mode all
py src/main.py --idss 8 --vp=-4 --vdd 6 --rd 2 --rs 1 --mode all
py src/main.py --idss 8 --vp=-4 --vgs -2 --vds 1
py src/main.py --idss 8 --vp=-4 --vgs -2 --vds 5
```
Expected: ภาพ 3 ไฟล์ใน `outputs/`; probe พิมพ์ `1.500 mA | ohmic` และ `2.000 mA | saturation`; รอบ VDD=6 มี `WARNING`

- [ ] **Step 2: เขียน `docs/validation.md`**

ตาราง `Case | Input | Expected (คำนวณมือ) | Observed (จากโปรแกรม) | PASS/FAIL` อย่างน้อย 6 แถว (J1–J6) โดย J1–J3 = transfer/output, J4–J5 = self-bias (15 V ผ่าน, 6 V warning), J6 = `VP=4` error exit 2; ใส่สมการแทนค่ามืออย่างน้อย 1 กรณี transfer และ 1 กรณี self-bias พร้อมอธิบายการเลือกราก

- [ ] **Step 3: เขียน `README.md`**

ประกอบด้วย: ชื่อโปรเจกต์, ต้องมี Python 3.10+ และ matplotlib, คำสั่งติดตั้ง, คำสั่งรัน 4 แบบข้างต้น, ตัวอย่าง output (console + ชื่อไฟล์ภาพ), โครงสร้างไฟล์, หน่วย, ข้อจำกัดของแบบจำลอง, ลิงก์ `docs/design.md` และ `docs/validation.md`

- [ ] **Step 4: รัน test ทั้งหมดและตรวจผลลัพธ์จริง**

Run: `py -m unittest discover -s tests -t . -v`
Expected: PASS ทุก test

Run: `py src/main.py --idss 8 --vp=-4 --vdd 15 --rd 2 --rs 1 --mode all`
Expected: exit 0 และมี `IDQ = 2.000 mA`, `VGSQ = -2.000 V`, `VDSQ = 9.000 V`

- [ ] **Step 5: Commit**

```bash
git add README.md docs/validation.md outputs tests
git commit -m "lab5: jfet design and verification"
```

---

## Self-Review

- **Spec coverage:** FR-01→Task 4, FR-02→Task 2, FR-03→Task 5, FR-04→Task 5, FR-05→Task 3, FR-06→Task 4, FR-07→Task 5, FR-08→Task 4, FR-09→Task 5; AC-01/03/04→Task 2+4, AC-02→Task 2+5, AC-05/06→Task 3, AC-07→Task 4; NFR-01→Global Constraints, NFR-02→Task 4, NFR-03/04→Global Constraints, NFR-05→Task 2 `points` cap
- **Step scan:** ทุก step มีคำสั่งหรือผลลัพธ์ที่ตรวจได้; ไม่มีขั้น "handle edge cases" ลอย ๆ — edge cases ผูกกับ test ใน Task 1–4
- **Type consistency:** `drain_current` คืน `tuple[float, str]`, `solve_q_point` คืน dict ที่มีคีย์ `idq_ma/vgsq_v/vdsq_v/vds_sat_v/region/status`, plotting รับ `modes: dict[str, float]` เหมือนกันทุก task
- **Review Focus:** VP ผิด→Task 4, VDS=0→Task 2, VGS=VP→Task 2, root ผิด→Task 3, ฟอนต์→Task 5, จำนวนจุด→Task 2
