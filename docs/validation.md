# Validation — JFET Analyzer (Lab 05)

> เอกสารนี้ตรวจ Lab 05 (N-channel JFET) · สำหรับ Lab 06 (FET Bias & Q-Point Analyzer, EE01–EE09) ดู [`lab06-validation.md`](lab06-validation.md)

วันที่รัน: 15 ธ.ค. 2026 · เครื่อง: Windows, Python 3.14.2 (`py`), matplotlib 3.11.2
คำสั่งทดสอบทั้งหมด: `py -m unittest discover -s tests -t .` → **46 tests OK**

## 1. ตารางผลตรวจ (Expected คำนวณมือ vs Observed จากโปรแกรม)

| Case | Input / เงื่อนไข | Expected (คำนวณมือ) | Observed (โปรแกรมจริง) | ผล |
|---|---|---|---|---|
| J1 | `IDSS=8 mA, VP=−4 V, VGS=0, VDS=10 V` | `ID = 8.000 mA`, saturation | `ID = 8.000 mA`, saturation | **PASS** |
| J2 | `VGS=VP=−4 V, VDS=10 V` | `ID = 0`, cutoff + warning | `ID = 0.000 mA`, cutoff, `WARNING: device is in cutoff` | **PASS** |
| J3 | `VGS=−2 V, VDS=5 V` | `ID = 2.000 mA`, saturation | `ID = 2.000 mA`, saturation | **PASS** |
| J4 | `VDD=15, RD=2, RS=1, IDSS=8, VP=−4` | `IDQ=2.000 mA, VGSQ=−2.000 V, VDSQ=9.000 V`, saturation | `IDQ=2.000, VGSQ=−2.000, VDSQ=9.000`, saturation | **PASS** |
| J5 | เปลี่ยน `VDD=6 V` (ค่าอื่นเดิม) | `VDSQ=0.000 V < VDS,sat=2.000 V` → WARNING | `VDSQ=0.000, VDS,sat=2.000`, `WARNING: model not applicable` | **PASS** |
| J6 | `VP=+4 V` หรือ `VGS=+1 V` | error, exit code 2, ไม่สร้างผลลัพธ์ | `ERROR: VP must be < 0 V ...` / `ERROR: VGS must be <= 0 V ...`, exit 2 | **PASS** |
| J7 | `VGS=−2 V, VDS=1 V` | `ID = 1.500 mA`, ohmic | `ID = 1.500 mA`, ohmic | **PASS** |
| J8 | `--vgs-neg 1` (VP=−4 V) | error ชัดเจน, exit 2, ไม่พิมพ์ Q-point | `ERROR: --vgs-neg must be between VP (-4 V) and 0 V, got 1 V`, exit 2 | **PASS** |
| J9 | `--vds-max 0` | error ชัดเจน, exit 2 | `ERROR: --vds-max must be > 0 V, got 0.0`, exit 2 | **PASS** |

คำสั่งที่ใช้ (คัดลอกจาก terminal จริง):

```powershell
py src/main.py --idss 8 --vp=-4 --vgs=0 --vds 10
# ID = 8.000 mA | region = saturation

py src/main.py --idss 8 --vp=-4 --vgs=-4 --vds 10
# ID = 0.000 mA | region = cutoff
# WARNING: device is in cutoff (no drain current)

py src/main.py --idss 8 --vp=-4 --vgs -2 --vds 5
# ID = 2.000 mA | region = saturation

py src/main.py --idss 8 --vp=-4 --vgs -2 --vds 1
# ID = 1.500 mA | region = ohmic

py src/main.py --idss 8 --vp=-4 --vdd 15 --rd 2 --rs 1 --mode all
# IDQ = 2.000 mA
# VGSQ = -2.000 V
# VDSQ = 9.000 V
# VDS,sat = 2.000 V
# Region = saturation
# Status = PASS

py src/main.py --idss 8 --vp=-4 --vdd 6 --rd 2 --rs 1
# VDSQ = 0.000 V, VDS,sat = 2.000 V
# Status = WARNING: model not applicable (device in ohmic region)

py src/main.py --idss 8 --vp=4 --vgs -2 --vds 1
# ERROR: VP must be < 0 V for an N-channel JFET, got 4.0

py src/main.py --idss 8 --vp=-4 --vgs 1 --vds 5
# ERROR: VGS must be <= 0 V (model limit), got 1.0
```

การจับคู่กับใบงาน: **J1–J3** ตรวจ Transfer Model, **J4–J5** ตรวจ Self-Bias และ Operating Region, **J6–J9** ตรวจ Input Validation / Model Limit และ Error Message; ทุกแถวเป็น Input → Expected (คำนวณมือ) → Observed (รันจริง) → PASS/FAIL

## 2. การคำนวณอ้างอิง (แสดงการแทนค่า)

### 2.1 Transfer — J1/J2/J3 (`IDSS = 8 mA`, `VP = −4 V`)

J1 (`VGS = 0 V`):

```
ID = IDSS (1 − 0/VP)² = 8 (1 − 0)² = 8.000 mA   (= IDSS)
VDS = 10 V ≥ VDS,sat = 0 − (−4) = 4 V  →  saturation
```

J2 (`VGS = VP = −4 V`):

```
ID = 8 (1 − (−4)/(−4))² = 8 (1 − 1)² = 0.000 mA  →  cutoff
```

J3 (`VGS = −2 V`):

```
ID = IDSS (1 − VGS/VP)²
   = 8 (1 − (−2)/(−4))²
   = 8 (1 − 0.5)²
   = 8 × 0.25
   = 2.000 mA
```

### 2.2 Ohmic region — J7 (`VDS = 1 V`, `VGS = −2 V`)

```
Vov = VGS − VP = −2 − (−4) = 2 V   → VDS (1 V) < 2 V จึงอยู่ใน ohmic

ID = (2·IDSS/VP²)(VGS − VP − VDS/2)·VDS
   = (2×8/16)(−2 + 4 − 0.5)(1)
   = 1 × 1.5 × 1
   = 1.500 mA
```

ตรวจความต่อเนื่องที่ `VDS = Vov = 2 V`: `ID = 1 × (2 − 1) × 2 = 2.000 mA` เท่ากับ Shockley → กราฟไม่ขาด

### 2.3 Self-Bias — J4 (`VDD=15, RD=2 kΩ, RS=1 kΩ`)

สมการที่ต้องแก้:

```
VGS = −ID·RS = −ID
ID  = 8 (1 − VGS/(−4))² = 8 (1 − ID/4)²
```

ลอง `ID = 2 mA`:

```
RHS = 8 (1 − 2/4)² = 8 × 0.25 = 2.000 mA = LHS ✓
VGSQ = −2 mA × 1 kΩ = −2.000 V
VDSQ = 15 − 2(2 + 1) = 9.000 V
VDS,sat = VGSQ − VP = −2 + 4 = 2.000 V
9.000 ≥ 2.000  →  saturation
```

**การเลือกราก:** สมการกำลังสองมีอีกรากที่ `ID = 8 mA` ซึ่งให้ `VGS = −8 V < VP` จึงอยู่นอกขอบเขตฟิสิกส์และถูกตัดทิ้ง
โปรแกรมใช้ bisection บน `[0, min(IDSS, |VP|/RS)] = [0, 4]` จึงคืนเฉพาะราก `ID = 2 mA`

### 2.4 J5 (`VDD = 6 V`)

Self-bias ไม่ขึ้นกับ `VDD` ในช่วง saturation จึงยังได้ `IDQ = 2 mA` แต่

```
VDSQ = 6 − 2(2 + 1) = 0.000 V
VDS,sat = 2.000 V
0 < 2  →  ไม่อยู่ใน saturation
```

โปรแกรมจึงรายงาน `WARNING: model not applicable (device in ohmic region)` แทนการบอกว่าเป็น Q-point ที่ใช้ได้ — ตรงตาม Acceptance Criteria AC-06

## 3. ข้อสังเกตจากการตรวจ

- กราฟทั้ง 3 โหมดแยก panel ไม่ทับกัน และมีหน่วย `VDS (V)` / `ID (mA)` ครบ
- โหมด `VGS = VP` เป็นเส้นที่ `ID = 0` พร้อมข้อความ Cutoff
- ตัวเลขจากโปรแกรมตรงกับการคำนวณมือทั้ง 9 กรณี (J1–J9) ไม่มีการปรับค่าให้ดูผ่าน

## 4. Interactive page (`outputs/interactive.html`)

ตรวจด้วยเบราว์เซอร์ (เปิดจาก `file://`) เทียบกับ spec `docs/superpowers/specs/2026-12-15-interactive-jfet-design.md`:

| ID | ผล | หลักฐาน |
|---|---|---|
| IA-01 | PASS | slider ทั้ง 7 ตัวใช้งานได้, ไม่มี console error |
| IA-02 | PASS | ค่าปริยาย: `IDQ=2, VGSQ=-2, VDSQ=9`, saturation, PASS |
| IA-03 | PASS | `VDD=6` → WARNING ohmic; `VGS<0 = VP` → cutoff |
| IA-04 | PASS | แสดง `VGS = 0`, `VP < VGS < 0`, `VGS <= VP (... cutoff)`; ตรวจในเบราว์เซอร์แล้ว |
| IA-05 | PASS | วงจรมี `+VDD, RD, D, G, S, Q1, RG, R(1 MΩ), RS, GND, IG≈0` |
| IA-06 | PASS | เปลี่ยนค่าแล้ว Q-point/กราฟ/วงจรอัปเดตพร้อมกัน (event `input`) |
| IA-07 | PASS | ไม่มี external resource; self-check AC-01…AC-07 = 7/7 PASS |
| IA-08 | PASS | `py -m unittest discover -s tests -t .` → 46 tests OK |

หมายเหตุ: ค่าที่แสดงในหน้าเว็บคำนวณด้วย JS ชุดเดียวกับ Python (bisection + piecewise เดียวกัน) และมี self-check ในหน้าตรวจทุกครั้งที่โหลด; กรณี `VDS,max` น้อยกว่า `VDS,sat` จะแสดงข้อความ "เกินช่วงแกน" แทนการวาดเส้นตกขอบ
