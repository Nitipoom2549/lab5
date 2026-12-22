# FET Bias & Q-Point Analyzer — Lab 06 (ต่อยอดจาก Lab 05)

โปรเจกต์นี้เริ่มจาก **Lab 05** (N-channel JFET Self-Bias) และต่อยอดเป็น **Lab 06 — FET Bias & Q-Point Analyzer** สำหรับวิเคราะห์วงจรไบอัส FET ครบ 3 ตระกูล (JFET, d-MOSFET, e-MOSFET) ครอบคลุม EE01–EE09 พร้อมกราฟ Transfer × Bias, Drain Load Line, Warning/Cutoff/Invalid และ Self-check ในหน้าเว็บ

> เอกสาร Lab 06: [`docs/lab06-design.md`](docs/lab06-design.md) · [`docs/lab06-validation.md`](docs/lab06-validation.md) · [`docs/ai-log.md`](docs/ai-log.md)
> เอกสาร Lab 05 เดิม: [`docs/design.md`](docs/design.md) · [`docs/validation.md`](docs/validation.md) · [`docs/ideas.md`](docs/ideas.md) · [`docs/checklist.md`](docs/checklist.md)

## Lab 06 — หน้าเว็บ FET Bias & Q-Point Analyzer

**ไฟล์ที่ต้องเปิด:** [`outputs/fet_analyzer.html`](outputs/fet_analyzer.html) (static HTML + vanilla JS + canvas + inline SVG ไฟล์เดียว เปิดจาก `file://` ได้ ไม่ต้องมี server/CDN)

- เปิดจากเครื่อง: ดับเบิลคลิก `outputs/fet_analyzer.html` หรือเปิดไฟล์ในเบราว์เซอร์
- เปิดผ่าน GitHub Pages (หลัง push): https://nitipoom2549.github.io/lab5/outputs/fet_analyzer.html

### วิธีรัน / สร้างหน้าเว็บใหม่

```powershell
py src/main.py
```

คำสั่งนี้สร้าง output เดิมของ Lab 05 ครบ และเพิ่มบรรทัด:

```text
FET analyzer: outputs\fet_analyzer.html
```

หากต้องการสร้างเฉพาะหน้า Lab 06:

```powershell
py -c "from src.fet_page import write_fet_analyzer_page; write_fet_analyzer_page('outputs/fet_analyzer.html')"
```

> `src/main.py` ยังใช้ argument เดิมของ Lab 05 ได้ตามปกติ; หน้า `fet_analyzer.html` ใช้ preset EE01–EE09 จาก `src/fet_bias.py` โดยตรง (ไม่ขึ้นกับค่า CLI ของ Lab 05)

### สิ่งที่ระบบทำได้

- **เลือกได้ครบ EE01–EE09** (3 ตระกูล FET × 4 วิธีไบอัสตามความเหมาะสม):
  - JFET: Fixed, Self, Voltage-Divider
  - d-MOSFET: Fixed, Self, Voltage-Divider
  - e-MOSFET: Fixed, Voltage-Divider, Drain Feedback
- **ปรับพารามิเตอร์ได้จริง**: `VDD, RD, RS, R1, R2, VG, IDSS, VP, VT, K` แสดงเฉพาะตัวที่ใช้กับชนิด/ไบอัสที่เลือก (หน่วย `V`, `kΩ`, `mA`, `mA/V²`) แต่ละตัวมี slider + number input; แก้ค่าแล้ว Q-point, Node voltages, วงจร, สมการ และกราฟอัปเดตทันที; ปุ่มคืนค่า preset
- **ผลลัพธ์ครบ**: `IDQ, VGSQ, VDSQ, VDS,sat, VG, VS, VD`, Device & Bias Method, Operating Region, Status/Warning, สมการ Device/Bias/Node/Region พร้อมการแทนค่า
- **วงจร SVG เปลี่ยนตาม topology และชนิด FET**: สัญลักษณ์ JFET/d-MOSFET/e-MOSFET ต่างกัน, `RD`, `RS`, `R1/R2`, `RG = 1 MΩ`, `IG ≈ 0`, `+VDD`, `GND`
- **กราฟ A**: Device Transfer Characteristic (Shockley หรือ Square-law) + Bias Relation ในแกน `VGS (V) – ID (mA)` เดียวกัน พร้อม Q และเส้นประ
- **กราฟ B**: DC Drain Load Line `ID = (VDD − VDS)/(RD + RS)` ในแกน `VDS (V) – ID (mA)` พร้อม Q `(VDSQ, IDQ)`
- **สถานะไม่หลอก**: `PASS` เฉพาะ Saturation; `CUTOFF`; `WARNING: model not applicable (device in ohmic region)`; `WARNING: model not applicable (VDSQ < 0 V)`; `INVALID` พร้อมเหตุผลและล้างค่า Q เดิมเป็น `—` เมื่อ input ไม่ผ่าน (เช่น JFET `VGS > 0`, `R2 = 0`, ไม่มี physical root)
- **Self-check ภายในหน้า**: Expected ฝังจาก Python ตอน generate, Actual คำนวณใหม่ด้วย JavaScript (`solveQPoint`) ทุกครั้งที่โหลด; ตรวจ Coverage, Model limits, Sensitivity
- **คำถามสรุปการเรียนรู้ 5 ข้อ** อยู่ในหน้าเว็บ

### Coverage EE01–EE09 (preset และผลที่ตรวจแล้ว)

| Case | Device · Bias | Preset (V, kΩ, mA, mA/V²) | IDQ (mA) | VGSQ (V) | VDSQ (V) | Status |
|---|---|---|---:|---:|---:|---|
| EE01 | JFET · Fixed | VDD=15, RD=2, VG=−2, IDSS=8, VP=−4 | 2.000 | −2.000 | 11.000 | PASS |
| EE02 | JFET · Self | VDD=15, RD=2, RS=1, IDSS=8, VP=−4 | 2.000 | −2.000 | 9.000 | PASS |
| EE03 | JFET · Divider | VDD=15, RD=1, RS=1, IDSS=8, VP=−4, R1=400, R2=100 | 4.127 | −1.127 | 6.746 | PASS |
| EE04 | d-MOSFET · Fixed | VDD=15, RD=0.5, VG=+1, IDSS=8, VP=−4 | 12.500 | 1.000 | 8.750 | PASS |
| EE05 | d-MOSFET · Self | VDD=15, RD=2, RS=1, IDSS=8, VP=−4 | 2.000 | −2.000 | 9.000 | PASS |
| EE06 | d-MOSFET · Divider | VDD=15, RD=0.5, RS=0.2, IDSS=8, VP=−4, R1=400, R2=100 | 11.266 | 0.747 | 7.114 | PASS |
| EE07 | e-MOSFET · Fixed | VDD=15, RD=2, VG=4, VT=2, K=1 | 4.000 | 4.000 | 7.000 | PASS |
| EE08 | e-MOSFET · Divider | VDD=15, RD=2, RS=0.5, VT=2, K=0.5, R1=200, R2=100 | 2.000 | 4.000 | 10.000 | PASS |
| EE09 | e-MOSFET · Feedback | VDD=12, RD=2, VT=2, K=1 | 4.000 | 4.000 | 4.000 | PASS |

การเลือกค่า EE01 และ EE05 (ตามที่ใบงานอนุญาต):

- **EE01**: เลือก `VG = −2 V` (reverse bias) กับ `VDD=15, RD=2, IDSS=8, VP=−4` ให้ Shockley ตัดเส้น `VGS = VG` ที่ `IDQ = 2 mA, VGSQ = −2 V, VDSQ = 11 V` (ค่าเดียวกับจุด Self-Bias ของ EE02 แต่คนละวงจร)
- **EE05**: ใช้ชุดค่าที่เหมาะสมจาก EE02 (`VDD=15, RD=2, RS=1, IDSS=8, VP=−4`) ตามใบงาน; d-MOSFET ทำงานโหมด depletion ที่ `VGSQ = −2 V, IDQ = 2 mA, VDSQ = 9 V`

### หลักฐาน Validation (Lab 06)

รายละเอียดทั้งหมดพร้อมการแทนสมการอยู่ใน [`docs/lab06-validation.md`](docs/lab06-validation.md)

| หัวข้อหลักฐาน | สรุป | หลักฐานใน repo |
|---|---|---|
| **Coverage EE01–EE09** | ครบ 9 กรณี 3 ตระกูล · 4 วิธีไบอัส; ในหน้าเว็บ self-check `9/9 PASS` | ตารางด้านบน + `tests/test_fet_bias.py` + `outputs/fet_analyzer.html` |
| **Equation Consistency** | ตรวจ 4 ตัวอย่างข้ามตระกูล: JFET EE03, d-MOSFET EE06, e-MOSFET EE08, e-MOSFET Feedback EE09; แก้สมการกำลังสองและเลือกราก physical พร้อมแทนค่า `IDQ, VGSQ, VDSQ, VG, VS, VD` | [`docs/lab06-validation.md` §3](docs/lab06-validation.md) |
| **Graphical Q-point** | EE03 Q `(−1.127 V, 4.127 mA)` อยู่ที่จุดตัด Transfer × Bias และบน Drain Load Line; EE06 Q `(0.747 V, 11.266 mA)`; EE09 Q `(4 V, 4 mA)`; Shockley cutoff EE01 `VG=−6 V` Q `(−6 V, 0 mA)` ยังแสดงบนกราฟ A/B | [`docs/evidence/lab06-ee03-overview.png`](docs/evidence/lab06-ee03-overview.png) · [`docs/evidence/lab06-ee06-graphs.png`](docs/evidence/lab06-ee06-graphs.png) · [`docs/evidence/lab06-ee09-graphs.png`](docs/evidence/lab06-ee09-graphs.png) · [`docs/evidence/lab06-ee01-cutoff-graphs.png`](docs/evidence/lab06-ee01-cutoff-graphs.png) |
| **Sensitivity** | S1 EE02 `RS 1→2 kΩ`: ID `2 → 1.219 mA`, VGS `−2 → −2.438 V`, VDS `9 → 10.123 V`; S2 EE07 `VG 4→3 V`: ID `4 → 1 mA`; S3 EE07 `VT 2→3 V`: ID `4 → 1 mA`; EE04 ปรับ `VG = −2/0/+1 V` → ID `2/8/12.5 mA` | `sensitivity_studies()` + ตารางในหน้าเว็บ self-check `3/3 PASS` |
| **Model Limits** | L1 EE02 `VDD=6` → `VDSQ=0 < VDS,sat=2` → `WARNING: ... ohmic region`; L2 EE07 `VG=1 < VT` → `CUTOFF`, `IDQ=0`; L3 EE01 `VG=+1` → `INVALID` (JFET VGS > 0) | `limit_cases()` + self-check `3/3 PASS` + การทดสอบในเบราว์เซอร์ |
| **Automated tests** | `75 tests OK` (Lab 05 เดิม 46 + Lab 06 ใหม่ 29) รวม artifact `outputs/fet_analyzer.html` ตรงกับ generator, ไม่มี external resource และ headless-browser test ที่รัน JavaScript จริง (self-check, Shockley cutoff graph, invalid state, self-check FAIL gate; ข้ามถ้าเครื่องไม่มี Chrome/Edge) | `py -m unittest discover -s tests -t . -v` |
| **Browser check** | เปิด `outputs/fet_analyzer.html` จาก `file://` ใน Chromium; เปลี่ยน preset ทั้ง 9, ชนิด/ไบอัส, slider/number, invalid cases; `console error = 0` | `docs/lab06-validation.md` §7 |

### แบบจำลองและข้อจำกัด

- หน่วย: **V, kΩ, mA, mA/V²**; แรงดันทุก node อ้างอิง **GND = 0 V**; `IG ≈ 0` (RG = 1 MΩ ในอุดมคติ DC)
- JFET / d-MOSFET: `ID = IDSS (1 − VGS/VP)²` โดย `IDSS > 0, VP < 0`; `VGS ≤ VP` → Cutoff; d-MOSFET ยอมให้ `VGS` บวกได้; JFET ต้อง `VGS ≤ 0` (ถ้า Fixed/Divider ให้ `VGS > 0` → INVALID)
- e-MOSFET: `ID = K(VGS − VT)²` โดย `K > 0, VT > 0`; `VGS ≤ VT` → Cutoff (ไม่ใช้ Shockley แทน)
- Bias: Fixed `VGS = VG`; Self `VG = 0, VGS = −ID·RS`; Divider `VG = VDD·R2/(R1+R2), VGS = VG − ID·RS`; Feedback `VGS = VG = VD = VDD − ID·RD` (Source grounded)
- Node: `VS = IDQ·RS`, `VD = VDD − IDQ·RD`, `VG` ตามวิธีไบอัส, `VGS = VG − VS`, `VDS = VD − VS`
- Region: `PASS` เมื่อ `VDSQ ≥ VDS,sat` (`VGSQ − VP` หรือ `VGSQ − VT`); `WARNING` เมื่อ Ohmic หรือ `VDSQ < 0`; Cutoff แสดง `IDQ = 0` และ `VDS,sat = 0 V` (ไม่มี channel)
- เลือกรากด้วย bisection บนช่วง physical root (ดู [`docs/lab06-design.md`](docs/lab06-design.md) §5); ไม่มี physical root → INVALID
- **ข้อจำกัด:** แบบจำลอง DC อุดมคติ ไม่รวมอุณหภูมิ, breakdown, gate current, capacitance, transient/AC; ไม่คำนวณ Q ใหม่แบบ piecewise ในโหมด Ohmic (รายงาน WARNING ตาม ER-02/ER-04); Feedback กำหนด Source grounded ตามใบงาน

### ไฟล์ใหม่ของ Lab 06

| ไฟล์ | เนื้อหา |
|---|---|
| `src/fet_bias.py` | Model: presets EE01–EE09, validation, solver, node voltages, region/status, sensitivity, limits |
| `src/fet_page_js.py` | JavaScript ที่ฝังในหน้าเว็บ (solver, UI, SVG circuit, canvas graphs, self-check) |
| `src/fet_page.py` | HTML/CSS template + generator ของ `outputs/fet_analyzer.html` |
| `outputs/fet_analyzer.html` | หน้าเว็บ static ที่ต้องเปิด (เปิดจาก `file://` ได้) |
| `tests/test_fet_bias.py`, `tests/test_fet_page.py` | TDD tests 28 รายการ |
| `docs/lab06-design.md`, `docs/lab06-validation.md` | เอกสารออกแบบและหลักฐาน validation Lab 06 |
| `docs/evidence/lab06-*.png` | ภาพหลักฐานกราฟ/หน้าเว็บจากเบราว์เซอร์ |

---

## Lab 05 — JFET Analyzer (งานเดิม)

โปรแกรม Python สำหรับวิเคราะห์ **N-channel JFET** ตามแบบจำลอง Shockley และ Self-Bias:

- **กราฟ Shockley ID–VGS** อยู่ใต้ช่องปรับค่าเลย — มีเส้นประจากจุด Q พร้อมข้อความ `VGSQ` / `IDQ` และแสดงสเกลแกน
- กราฟ **ID–VDS** 3 โหมด (`VGS = 0`, `VGS < 0`, `VGS = VP`) วางข้างกันแบบ 1×3 พร้อมสเกลแกน
- ค่า **Self-Bias Q-point** + การตรวจ Operating Region + WARNING
- **หน้าเว็บ report แบบโต้ตอบ** (`outputs/report.html`) ปรับ `IDSS, VP, VDD, RD, RS, VDS,max` ได้แล้วกราฟ + Q-point อัปเดตทันทีในเบราว์เซอร์ (ไม่ต้องรัน Python ใหม่) — วาดด้วย canvas ทั้งหมด **ไม่มี section channel/depletion และไม่แสดงรูป PNG ในหน้าเว็บ**
- **หน้าเว็บ interactive Lab 05** (`outputs/interactive.html`) มีสไลเดอร์ 7 ตัว, วงจร Self-Bias สไตล์ใบงาน, Transfer/Output curves, Channel state และ Self-check AC-01…AC-07

### ความต้องการของระบบ

- Python 3.10 ขึ้นไป (ทดสอบด้วย Python 3.14)
- `matplotlib` (สำหรับ output PNG ของ Lab 05)
- ไม่ต้องใช้ Flask/Django/SciPy/Pandas สำหรับ Lab 06

### ติดตั้ง

```powershell
py -m pip install --user matplotlib
```

(บนเครื่องนี้ `python` เป็น Store alias ที่ใช้ไม่ได้ ให้ใช้ `py`)

### วิธีรัน (Lab 05)

รันทั้งหมด (3 โหมด) ด้วยค่าอ้างอิงของใบงาน:

```powershell
py src/main.py --idss 8 --vp=-4 --vdd 15 --rd 2 --rs 1 --mode all
```

หรือใช้ค่าเริ่มต้นทั้งหมด (เท่ากับค่าอ้างอิงด้านบน):

```powershell
py src/main.py
```

### ตัวอย่าง Input และ Output (Lab 05)

**Input (ค่าอ้างอิงใบงาน):**

| พารามิเตอร์ | ค่า | หน่วย |
|---|---:|---|
| `IDSS` | 8 | mA |
| `VP` | −4 | V |
| `VDD` | 15 | V |
| `RD` | 2 | kΩ |
| `RS` | 1 | kΩ |
| `--mode` | `all` | 3 โหมด |

**Output จากคำสั่งจริง:**

```text
IDQ = 2.000 mA
VGSQ = -2.000 V
VDSQ = 9.000 V
VDS,sat = 2.000 V
Region = saturation
Status = PASS
Figures: outputs\output_curves.png, outputs\transfer_curve.png, outputs\jfet_states.png
Web report: outputs\report.html
Interactive page: outputs\interactive.html
FET analyzer: outputs\fet_analyzer.html
```

ค่า Q-point นี้ได้จาก Self-Bias `VGS = −ID·RS` และ Transfer `ID = IDSS(1 − VGS/VP)²`
ซึ่งตรงกับ `IDQ = 2.000 mA`, `VGSQ = −2.000 V`, `VDSQ = 9.000 V` ใน `docs/validation.md` (J4)

### หน้าเว็บ interactive (Lab 05)

หลังรันคำสั่งข้างบน เปิด `outputs/interactive.html` ในเบราว์เซอร์ (ดับเบิลคลิกได้ ไม่ต้องมี server):

- สไลเดอร์ `IDSS`, `VP`, `VDD`, `RD`, `RS`, `VGS < 0`, `VDS,max`
- Q-point + WARNING อัปเดตทันที; เงื่อนไขแต่ละโหมดแสดงกำกับ (`VGS = 0`, `VP < VGS < 0`, `VGS <= VP`)
- ภาพวงจร Self-Bias, Transfer curve, Output 3 โหมด, Channel state
- ตาราง Self-check AC-01…AC-07 ตรวจกับค่าคาดหมายที่คำนวณจาก Python (ฝังไว้ในหน้า) ทุกครั้งที่โหลด

เลือกโหมดเดียว:

```powershell
py src/main.py --idss 8 --vp=-4 --vdd 15 --rd 2 --rs 1 --mode cutoff
```

ตรวจจุดเดียว (probe) สำหรับ validation:

```powershell
py src/main.py --idss 8 --vp=-4 --vgs -2 --vds 1
# ID = 1.500 mA | region = ohmic

py src/main.py --idss 8 --vp=-4 --vgs -2 --vds 5
# ID = 2.000 mA | region = saturation
```

กรณีแบบจำลองใช้ไม่ได้ (VDD ต่ำไป):

```powershell
py src/main.py --idss 8 --vp=-4 --vdd 6 --rd 2 --rs 1
# VDSQ = 0.000 V < VDS,sat = 2.000 V
# Status = WARNING: model not applicable (device in ohmic region)
```

### ไฟล์ผลลัพธ์

| ไฟล์ | เนื้อหา |
|---|---|
| `outputs/fet_analyzer.html` | **หน้าเว็บ Lab 06** — FET Bias & Q-Point Analyzer (EE01–EE09, 3 ตระกูล, 4 วิธีไบอัส, กราฟ 2 ระบบ, self-check) |
| `outputs/report.html` | **รายงานแบบโต้ตอบ Lab 05** — ปรับค่า real time, กราฟ Shockley + ID–VDS, Q-point, สเกลแกน (ไม่แสดง PNG) |
| `outputs/interactive.html` | หน้าเว็บ interactive Lab 05 (สไลเดอร์ + วงจร + กราฟ + self-check) |
| `outputs/output_curves.png` | artifact จาก Python: ID–VDS 3 โหมด + เขต Ohmic/Saturation |
| `outputs/transfer_curve.png` | artifact จาก Python: ID–VGS + จุด Q |
| `outputs/jfet_states.png` | artifact เดิมจาก Python (channel/depletion) — **ไม่ได้แสดงใน report** |
| `docs/circuit.svg` | วงจร Self-Bias (VDD, RD, JFET, RS, RG, GND) |

> **ดูหน้าเว็บที่เรนเดอร์จริงได้ที่ GitHub Pages:** https://nitipoom2549.github.io/lab5/outputs/fet_analyzer.html (Lab 06)
> Lab 05: https://nitipoom2549.github.io/lab5/outputs/report.html และ https://nitipoom2549.github.io/lab5/outputs/interactive.html
>
> **หมายเหตุเรื่อง GitHub:** หน้า `github.com` แสดง `.html` เป็น **source code** ไม่ใช่หน้าเว็บที่เรนเดอร์แล้ว — เปิดไฟล์ในเครื่องหรือลิงก์ GitHub Pages ด้านบนเพื่อดูหน้าเว็บแบบโต้ตอบ (ไม่ต้องใช้ server)

### โครงสร้างโปรเจกต์

```
lab5/
├── README.md
├── src/
│   ├── fet_bias.py       # Lab 06: presets EE01–EE09 + FET solver + validation + studies
│   ├── fet_page_js.py    # Lab 06: vanilla JS (solver, UI, SVG circuit, canvas graphs, self-check)
│   ├── fet_page.py       # Lab 06: HTML template + generator outputs/fet_analyzer.html
│   ├── jfet_model.py     # Lab 05: validation + Shockley + piecewise ID(VGS,VDS)
│   ├── self_bias.py      # Lab 05: bisection + physical root + region check
│   ├── plots.py          # Lab 05: กราฟ canvas + HTML report แบบโต้ตอบ (outputs/report.html)
│   ├── interactive.py    # Lab 05: หน้าเว็บ interactive (template + defaults จาก CLI)
│   └── main.py           # CLI, probe mode, report, interactive page, FET analyzer
├── tests/                # unittest (TDD) — Lab 05 + Lab 06
├── docs/
│   ├── ideas.md
│   ├── design.md
│   ├── lab06-design.md
│   ├── validation.md
│   ├── lab06-validation.md
│   ├── ai-log.md
│   ├── checklist.md
│   ├── circuit.svg
│   └── evidence/         # ภาพหลักฐานกราฟ/หน้าเว็บ Lab 06
└── outputs/              # ภาพและหน้าเว็บที่สร้างจากการรัน
```

### หน่วยและแบบจำลอง (Lab 05)

- หน่วย: กระแส **mA**, ความต้านทาน **kΩ**, แรงดัน **V**
- Transfer: `ID = IDSS (1 − VGS/VP)²` เมื่อ `VP ≤ VGS ≤ 0`; `VGS ≤ VP` = cutoff
- Output: piecewise — ohmic เมื่อ `VDS < VGS − VP`, saturation เมื่อ `VDS ≥ VGS − VP`
- Self-Bias: `VGS = −ID·RS`, `VDS = VDD − ID(RD + RS)`
- เลือกรากด้วย bisection บน `[0, min(IDSS, |VP|/RS)]` เพื่อไม่ให้หลุดช่วง `VP ≤ VGS ≤ 0`

**ข้อจำกัด (Lab 05):** เป็นแบบจำลอง DC อุดมคติ ไม่รวมอุณหภูมิ, breakdown, gate current, capacitance และไม่รองรับ `VGS > 0` หรือ `VP ≥ 0` (โปรแกรมจะแจ้ง error)

### ทดสอบ

```powershell
py -m unittest discover -s tests -t . -v
```

ผลที่คาดหวัง: `OK` (**75 tests** — Lab 05 เดิม 46 + Lab 06 ใหม่ 29; headless-browser test จะถูก skip ถ้าเครื่องไม่มี Chrome/Edge)
