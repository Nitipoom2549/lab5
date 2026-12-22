# Lab 06 — Validation: FET Bias & Q-Point Analyzer

วันที่ตรวจ: 22 ธ.ค. 2026 · Windows, Python 3.14.2 (`py`) · เบราว์เซอร์ Chromium (OpenCode in-app browser) เปิดไฟล์จาก `file://`

## 1. สรุปผลการทดสอบ

```powershell
py -m unittest discover -s tests -t . -v
```

- ผล: **75 tests OK** (Lab 05 เดิม 46 + Lab 06 ใหม่ 29: `tests/test_fet_bias.py` 22, `tests/test_fet_page.py` 7)
- `tests/test_fet_bias.py`: coverage EE01–EE09, hand-calculated reference values, JFET/d-MOSFET/e-MOSFET behavior, physical root selection, cutoff, ohmic warning, invalid values, sensitivity (รวมทิศทาง RS ที่ถูกต้อง), model limits
- `tests/test_fet_page.py`: structure/UI ids, no external resources, embedded solver/graph/circuit functions, self-check data seeded from Python, `outputs/fet_analyzer.html` ตรงกับ generator, CLI เขียนหน้าเว็บ และ headless-browser test ที่รัน JavaScript จริง (Chrome/Edge; ข้ามอัตโนมัติถ้าเครื่องไม่มีเบราว์เซอร์) ตรวจ self-check, Shockley cutoff graph, invalid state และการคง bias เมื่อเปลี่ยนชนิด FET

หน้าเว็บที่ตรวจ: `outputs/fet_analyzer.html` · self-check ในหน้าเว็บ (โหลดจาก `file://`):

```text
Coverage EE01–EE09: 9/9 PASS · Model limits: 3/3 PASS · Sensitivity: 3/3 PASS
```

- ไม่มี `console error` ระหว่างเปิดหน้า เปลี่ยน preset ทั้ง 9 กรณี เปลี่ยนชนิด/ไบอัส แก้ slider/number และป้อนค่าที่ทำให้ Invalid
- ไม่มี `FAIL` ในตาราง self-check ทั้งสามตาราง

## 2. Coverage EE01–EE09 (Expected จาก Python vs Actual ในหน้าเว็บ)

Expected ฝังจาก `src/fet_bias.py`; Actual คำนวณด้วย JavaScript (`solveQPoint`) ในเบราว์เซอร์ทั้งหมด และตรงกันภายใน 0.001

| Case | Device · Bias | ค่า Input หลัก (V, kΩ, mA, mA/V²) | IDQ (mA) | VGSQ (V) | VDSQ (V) | VDS,sat (V) | Region / Status |
|---|---|---|---:|---:|---:|---:|---|
| EE01 | JFET · Fixed | VDD=15, RD=2, VG=−2, IDSS=8, VP=−4 | 2.000 | −2.000 | 11.000 | 2.000 | saturation / PASS |
| EE02 | JFET · Self | VDD=15, RD=2, RS=1, IDSS=8, VP=−4 | 2.000 | −2.000 | 9.000 | 2.000 | saturation / PASS |
| EE03 | JFET · Divider | VDD=15, RD=1, RS=1, IDSS=8, VP=−4, R1=400, R2=100 | 4.127 | −1.127 | 6.746 | 2.873 | saturation / PASS |
| EE04 | d-MOSFET · Fixed | VDD=15, RD=0.5, VG=+1, IDSS=8, VP=−4 | 12.500 | 1.000 | 8.750 | 5.000 | saturation / PASS |
| EE05 | d-MOSFET · Self | VDD=15, RD=2, RS=1, IDSS=8, VP=−4 | 2.000 | −2.000 | 9.000 | 2.000 | saturation / PASS |
| EE06 | d-MOSFET · Divider | VDD=15, RD=0.5, RS=0.2, IDSS=8, VP=−4, R1=400, R2=100 | 11.266 | 0.747 | 7.114 | 4.747 | saturation / PASS |
| EE07 | e-MOSFET · Fixed | VDD=15, RD=2, VG=4, VT=2, K=1 | 4.000 | 4.000 | 7.000 | 2.000 | saturation / PASS |
| EE08 | e-MOSFET · Divider | VDD=15, RD=2, RS=0.5, VT=2, K=0.5, R1=200, R2=100 | 2.000 | 4.000 | 10.000 | 2.000 | saturation / PASS |
| EE09 | e-MOSFET · Feedback | VDD=12, RD=2, VT=2, K=1 | 4.000 | 4.000 | 4.000 | 2.000 | saturation / PASS |

ค่า node voltages ที่หน้าเว็บแสดง (ตรวจแล้วตรงกับ `VG − VS = VGSQ`, `VD − VS = VDSQ`):

| Case | VG (V) | VS (V) | VD (V) |
|---|---:|---:|---:|
| EE01 | −2.000 | 0.000 | 11.000 |
| EE02 | 0.000 | 2.000 | 11.000 |
| EE03 | 3.000 | 4.127 | 10.873 |
| EE04 | 1.000 | 0.000 | 8.750 |
| EE05 | 0.000 | 2.000 | 11.000 |
| EE06 | 3.000 | 2.253 | 9.367 |
| EE07 | 4.000 | 0.000 | 7.000 |
| EE08 | 5.000 | 1.000 | 11.000 |
| EE09 | 4.000 | 0.000 | 4.000 |

> หมายเหตุ EE09: `VG = VD = 4.000 V` เนื่องจาก Gate ต่อ Drain ผ่าน RG โดย `IG ≈ 0`; Source grounded จึงได้ `VGS = VDS = VG`

## 3. Equation Consistency — อย่างน้อย 3 ตัวอย่างข้ามตระกูล

### 3.1 JFET Voltage-Divider — EE03

```text
VG = VDD · R2/(R1+R2) = 15 × 100/(400+100) = 3.000 V
Bias relation: VGS = VG − ID·RS = 3 − ID·1
Device (Shockley): ID = 8 (1 − VGS/(−4))²

แทน VGS: 8 (1 + (3 − ID)/4)² = ID
       → 0.5 (7 − ID)² = ID
       → ID² − 16 ID + 49 = 0
       → ID = 8 ± √15 = 4.127017 หรือ 11.872983 mA
```

ตรวจราก: `ID = 11.872983` → `VGS = 3 − 11.872983 = −8.872983 V < VP = −4 V` อยู่นอกช่วง Shockley จึงตัดทิ้ง; ราก physical คือ `IDQ = 8 − √15 = 4.127017 mA`

```text
VGSQ = 3 − 4.127017(1) = −1.127017 V
VS   = 4.127017 × 1 = 4.127017 V
VD   = 15 − 4.127017 × 1 = 10.872983 V
VDSQ = 10.872983 − 4.127017 = 6.745967 V
VDS,sat = VGSQ − VP = −1.127017 − (−4) = 2.872983 V
6.745967 ≥ 2.872983 → saturation → PASS
```

จุดสำคัญเชิงวิศวกรรม: `VG = 3 V` ไม่เท่ากับ `VGSQ = −1.127 V` เพราะมี `VS = ID·RS`; ใบงานเน้นการเลือกราก physical

### 3.2 d-MOSFET Voltage-Divider — EE06

```text
VG = 15 × 100/(400+100) = 3.000 V
VGS = 3 − ID × 0.2
ID = 8 (1 − (3 − 0.2 ID)/(−4))²
   → 0.5 (7 − 0.2 ID)² = ID
   → 0.02 ID² − 2.4 ID + 24.5 = 0
   → ID² − 120 ID + 1225 = 0
   → ID = 60 ± 5√95 = 11.266028 หรือ 108.733972 mA
```

ตรวจราก: `ID = 108.733972` → `VGS = 3 − 21.746794 = −18.746794 V < VP` อยู่นอกช่วง; ราก physical คือ `IDQ = 60 − 5√95 = 11.266028 mA`

```text
VGSQ = 3 − 0.2(11.266028) = +0.746794 V   (d-MOSFET ทำงาน enhancement mode ได้)
VS   = 0.2 × 11.266028 = 2.253206 V
VD   = 15 − 0.5 × 11.266028 = 9.366986 V
VDSQ = 9.366986 − 2.253206 = 7.113780 V
VDS,sat = VGSQ − VP = 0.746794 − (−4) = 4.746794 V
7.113780 ≥ 4.746794 → saturation → PASS
```

### 3.3 e-MOSFET Voltage-Divider — EE08

e-MOSFET ใช้ **Square-law** `ID = K(VGS − VT)²` ไม่ใช้ Shockley

```text
VG = 15 × 100/(200+100) = 5.000 V
VGS = 5 − 0.5 ID
ID = 0.5 (5 − 0.5 ID − 2)² = 0.5 (3 − 0.5 ID)²
   → 0.125 ID² − 2.5 ID + 4.5 = 0
   → ID² − 20 ID + 36 = 0
   → ID = (20 ± √256)/2 = 18 หรือ 2 mA
```

ตรวจราก: `ID = 18` → `VGS = 5 − 9 = −4 V ≤ VT = 2 V` และ Square-law ให้ `ID = 0` ไม่ตรงสมการ → ตัดทิ้ง; ราก conducting คือ `IDQ = 2.000 mA` (ตรวจ: `0.5(4−2)² = 2` ✓)

```text
VGSQ = 5 − 0.5(2) = 4.000 V > VT = 2 V
VS   = 0.5 × 2 = 1.000 V
VD   = 15 − 2 × 2 = 11.000 V
VDSQ = 11.000 − 1.000 = 10.000 V
VDS,sat = VGSQ − VT = 4 − 2 = 2.000 V
10.000 ≥ 2.000 → saturation → PASS
```

### 3.4 e-MOSFET Drain Feedback — EE09

```text
IG ≈ 0 → VG ≈ VD = VDD − ID·RD = 12 − 2 ID
Source grounded → VGS = VG, VDS = VG = 12 − 2 ID
Square-law: ID = 1 × (VGS − 2)²

ให้ x = VGS:  x = 12 − 2(x − 2)²
              → 2x² − 7x − 4 = 0
              → x = (7 ± 9)/4 = 4 หรือ −0.5 V
```

ตรวจราก: `x = −0.5 V ≤ VT` ไม่ conducting (Square-law ให้ `ID = 0` แต่ Feedback line ให้ `ID = 6.25 mA` ไม่สอดคล้อง) → ตัดทิ้ง; ราก conducting `VGSQ = VDSQ = 4.000 V`

```text
IDQ = (4 − 2)² = 4.000 mA
VD  = 12 − 2(4) = 4.000 V = VG
VS  = 0 V (Source grounded)
VDSQ = 4.000 − 0 = 4.000 V
VDS,sat = VGSQ − VT = 4 − 2 = 2.000 V
4.000 ≥ 2.000 → saturation → PASS
```

### 3.5 ตรวจความสอดคล้องเพิ่มเติมด้วยสมการในหน้าเว็บ

หน้าเว็บแสดงสมการ Device, Bias relation, Node check และ Region/Status ตามค่าปัจจุบันทุกครั้งที่เปลี่ยน Input (ตรวจในเบราว์เซอร์แล้วสำหรับ EE01–EE09) ตัวเลข Expected/Actual ในตาราง Coverage เป็นการยืนยันว่า Python และ JavaScript แก้สมการเดียวกันได้ผลตรงกัน

## 4. Graphical Q-point

หลักการ: กราฟ A ใช้แกน `VGS (V) – ID (mA)` แสดง **Device Transfer × Bias Relation** และกราฟ B ใช้แกน `VDS (V) – ID (mA)` แสดง **Drain DC Load Line × Q** (ไม่นำ Shockley ไปตัดกับ Drain Load Line บนแกนเดียวกัน)

| หลักฐาน | สิ่งที่เห็นในกราฟ | ตรวจสอบเชิงตัวเลข |
|---|---|---|
| EE03 (JFET Divider) — [`lab06-ee03-overview.png`](evidence/lab06-ee03-overview.png) | เส้น Shockley (teal) ตัดเส้น Bias เอียง (orange) ที่ Q; จุด Q อยู่บน Drain Load Line (blue) พร้อมเส้นประไปแกน | Q = `(−1.127 V, 4.127 mA)`; Bias line `ID = (3 − VGS)/1` ที่ `VGS=−1.127` → `4.127 mA` ✓; Load line `ID = (15 − VDS)/(1+1)` ที่ `VDS=6.746` → `4.127 mA` ✓ |
| EE06 (d-MOSFET Divider) — [`lab06-ee06-graphs.png`](evidence/lab06-ee06-graphs.png) | เส้น Shockley ตัด Bias line ที่ Q ในโหมด VGS บวก; Q อยู่บน Load line | Q = `(0.747 V, 11.266 mA)`; Bias line `ID = (3 − VGS)/0.2` → `11.266 mA` ✓; Load line `ID = (15 − VDS)/0.7` ที่ `VDS=7.114` → `11.266 mA` ✓ |
| EE09 (e-MOSFET Feedback) — [`lab06-ee09-graphs.png`](evidence/lab06-ee09-graphs.png) | เส้น Square-law ตัด Feedback line ที่ Q (โซน VGS > VT); Q อยู่บน Load line | Q = `(4.000 V, 4.000 mA)`; Feedback line `ID = (12 − VGS)/2` → `4.000 mA` ✓; Load line `ID = (12 − VDS)/2` ที่ `VDS=4` → `4.000 mA` ✓ |
| EE01 Shockley Cutoff `VG = −6 V < VP` — [`lab06-ee01-cutoff-graphs.png`](evidence/lab06-ee01-cutoff-graphs.png) | กราฟ A แสดงเส้น Bias ตั้งที่ `VGS = −6 V` และ Q `(−6.00 V, 0.00 mA)` ที่ขอบล่างของแกน (หลังแก้ x-domain ให้รวม `VGSQ`); กราฟ B แสดง Q `(15.00 V, 0.00 mA)` ปลายล่างของ Load line | Q = `(−6.000 V, 0 mA)` → `VDSQ = VDD = 15 V`; `VDS,sat = 0 V` (cutoff) ✓; headless-browser test ตรวจ pixel สี Q บนกราฟ A (263 px) |

- Self-check ทั้ง 9 preset ผ่าน และภาพรวมหน้าเว็บ EE03 แสดงค่า Q ตรงกับกราฟทั้งสอง
- เมื่อแก้พารามิเตอร์ กราฟ วาด Q และเส้นใหม่ทุกครั้ง (`renderAll` เรียก `drawTransferGraph` และ `drawLoadLineGraph`); สังเกตได้จาก Sensitivity S1–S3 และการทดสอบในเบราว์เซอร์
- เมื่อ Region เป็น ohmic/cutoff กราฟยังแสดง Q ตามผลคำนวณจริงและมี Warning/Cutoff ชัดเจน ไม่ประกาศ PASS
- หมายเหตุการแก้ไข: เดิม `drawTransferGraph` ใช้ `xMin = VP × 1.12` ทำให้ Shockley cutoff ที่ `VGSQ < VP` (เช่น EE01 `VG = −6 V`) มี Q และ Bias line หลุดออกนอกกราฟ; แก้เป็น `xMin = min(VP × 1.12, VGSQ − 0.25)` และเพิ่ม headless-browser regression test

## 5. Sensitivity — เปลี่ยนค่าแล้ว Q เปลี่ยนตามสมการ

| ID | ฐาน → การเปลี่ยน | IDQ (mA) | VGSQ (V) | VDSQ (V) | VDS,sat (V) | Region / Status | คำอธิบายทิศทาง |
|---|---|---:|---:|---:|---:|---|---|
| S1 | EE02: `RS 1 → 2 kΩ` | 1.219224 | −2.438447 | 10.123106 | 1.561553 | saturation / PASS | เส้น `VGS = −ID·RS` **แบนลง** (ความชัน `−1/RS` ลดขนาดจาก −1 เป็น −0.5) → จุดตัดเลื่อนไปทาง ID ต่ำลง, VGS ลบมากขึ้น; `ID(RD+RS)` ลดจาก 6.00 V → 4.88 V ทำให้ `VDS = VDD − ID(RD+RS)` เพิ่มขึ้น |
| S2 | EE07: `VG 4 → 3 V` (ยัง > VT) | 1.000 | 3.000 | 13.000 | 1.000 | saturation / PASS | overdrive `VGS − VT` ลดจาก 2 V → 1 V; Square-law ทำให้ ID ลดจาก 4 → 1 mA (∝ overdrive²); VDS เพิ่มขึ้น |
| S3 | EE07: `VT 2 → 3 V` (VG คงที่ 4 V) | 1.000 | 4.000 | 13.000 | 1.000 | saturation / PASS | overdrive ลดจาก 2 V → 1 V เช่นกัน; VGSQ/VG ไม่เปลี่ยน แต่ IDQ ลดและ VDSQ เพิ่มขึ้น |

ตรวจเพิ่มเติมในเบราว์เซอร์ (EE04 d-MOSFET Fixed — ศึกษา VGS ลบ/ศูนย์/บวก ตามใบงาน):

| VG (V) | VGSQ (V) | IDQ (mA) | VDSQ (V) | VDS,sat (V) | Status |
|---:|---:|---:|---:|---:|---|
| −2 | −2.000 | 2.000 | 14.000 | 2.000 | PASS (depletion mode) |
| 0 | 0.000 | 8.000 | 11.000 | 4.000 | PASS (`ID = IDSS`) |
| +1 | 1.000 | 12.500 | 8.750 | 5.000 | PASS (enhancement mode; preset EE04) |

> ข้อสังเกต S1: เมื่อ `RS` เพิ่มขึ้น `RD+RS` เพิ่มจาก 3 → 4 kΩ แต่ ID ลดลงจาก 2 → 1.219 mA มากพอ ทำให้แรงดันตกคร่อม `ID(RD+RS)` ลดจาก 6.00 → 4.88 V และ VDSQ สุทธิเพิ่มขึ้นจาก 9 → 10.123 V (ไม่ใช่เพราะแรงดันตกคร่อมเพิ่มขึ้น)

## 6. Model Limits — Cutoff / Warning / Invalid

| ID | เงื่อนไข | Expected (Python) | Actual (JS + หน้าเว็บ) | ผล |
|---|---|---|---|---|
| L1 | EE02 `VDD = 6 V` (ค่าอื่นเดิม) | `IDQ=2.000 mA, VGSQ=−2.000, VDSQ=0.000 < VDS,sat=2.000` → region `ohmic`, `WARNING: model not applicable (device in ohmic region)` | Badge `WARNING`; warning box แสดงข้อความเต็ม; region `ohmic`; กราฟแสดง Q ที่ `(0, 2)` และข้อความ warning; circuit แสดงสถานะ WARNING | **PASS** |
| L2 | EE07 `VG = 1 V < VT = 2 V` | `IDQ=0, VGSQ=1, VDSQ=15`, region `cutoff`, status `CUTOFF`; VDS,sat แสดง 0 V (ไม่มี channel) | Badge `CUTOFF`; `IDQ=0.000 mA`, `VDSQ=15.000 V`; warning อธิบาย `VGSQ ≤ VT`; กราฟยังแสดง Q ที่ `(1 V, 0 mA)` | **PASS** |
| L3 | EE01 `VG = +1 V` (N-JFET) | ValueError: `VGS > 0 V is outside the N-channel JFET reverse-biased gate model` | Badge `INVALID`; `IDQ, VGSQ, VDSQ, VDS,sat, region, VG, VS, VD = —`; สมการทั้ง 4 แถว = `—`; warning box แสดง `INVALID: VGS > 0 V is outside the N-channel JFET reverse-biased gate model`; canvas แสดง INVALID | **PASS** |

การทดสอบ Invalid เพิ่มเติมในเบราว์เซอร์ (ยืนยันว่าไม่แสดงค่าเดิมค้าง):

- EE03 ตั้ง `R2 = 0` → `INVALID: r2 must be > 0, got 0`, ค่า Q ทั้งหมดเป็น `—`
- EE09 ตั้ง `RD = 0` → `INVALID: rd must be > 0, got 0`, ค่า Q ทั้งหมดเป็น `—`
- EE01 ตั้ง `VDD` เป็นช่องว่าง → `INVALID: vdd must be a finite number`, ค่า Q ทั้งหมดเป็น `—`
- ใน unit tests: EE02 `VDD = 4` → `VDSQ = −2 V`, region `invalid`, `WARNING: model not applicable (VDSQ < 0 V)`; JFET divider ที่ไม่มี physical root → ValueError `No physical JFET root...`

**เหตุผลที่ต้องเตือน:** สมการ Shockley/Square-law ที่ใช้เป็นสมการ Saturation; หาก Q ที่แก้ได้มี `VDSQ < VDS,sat` อุปกรณ์อยู่ใน Ohmic จริง (หรือ `VDSQ < 0` ผิดกฎ KVL) จึงใช้สมการ saturation ยืนยัน Q-point นั้นไม่ได้ ระบบต้องรายงาน WARNING/INVALID แทน PASS (ER-02, ER-04, ER-06)

## 7. การตรวจ Web UI และพารามิเตอร์ที่แสดง

| รายการตรวจ | ผล | หลักฐาน |
|---|---|---|
| เปิดจาก `file://` ได้ ไม่มี server/CDN | PASS | เปิด `outputs/fet_analyzer.html` ใน Chromium; test `has_no_external_resources` ผ่าน (ไม่มี `http://`, `https://`, `<script src=`, `<link`) |
| เลือก preset EE01–EE09 ได้ | PASS | วนทั้ง 9 preset ในเบราว์เซอร์: badge PASS, ค่าตรงตาราง Coverage, วงจร SVG เปลี่ยนตามชนิด/ไบอัส |
| ชนิด FET ↔ ไบอัสที่รองรับ | PASS | เปลี่ยนเป็น `e-MOSFET` → ตัวเลือก `fixed, divider, feedback`; ถ้าไบอัสเดิมรองรับจะคงไว้ (เช่น EE03 Divider → e-MOSFET → EE08 Divider); ถ้าไม่รองรับจึงตกไปตัวแรก (headless test ตรวจ EE03 → e-MOSFET = EE08/divider) |
| แสดงเฉพาะพารามิเตอร์ที่ใช้ | PASS | EE01: `vdd,rd,vg,idss,vp`; EE02: `vdd,rd,rs,idss,vp`; EE03: +`r1,r2`; EE07: `vdd,rd,vg,vt,k`; EE08: +`rs,r1,r2`; EE09: `vdd,rd,vt,k` |
| หน่วยครบ | PASS | control labels: `V`, `kΩ`, `mA`, `mA/V²`; ผลลัพธ์: `mA`, `V`; node voltages ระบุอ้างอิง `GND = 0 V` |
| slider + number input + reset | PASS | เลื่อน `RD` slider → number เปลี่ยนและ preset เป็น "กำหนดเอง"; กด reset → กลับเป็นค่า preset เดิมและ Q กลับมา |
| วงจรสอดคล้องกับ topology | PASS | `circuitSvg`: JFET/d-MOSFET/e-MOSFET ใช้สัญลักษณ์ต่างกัน; Self มี `RG 1 MΩ`, `RS`; Divider มี `R1,R2,RS,IG≈0`; Feedback มี `RG 1 MΩ` ต่อ Drain–Gate, `RS=0`; Fixed มี `VG` source grounded |
| กราฟ A/B และ Q | PASS | ภาพหลักฐาน EE03/EE06/EE09/EE01-cutoff; Q ตรงผลคำนวณและอยู่บนเส้นทั้งสอง (รวม Shockley cutoff `VGSQ < VP`) |
| Warning/Cutoff/Invalid | PASS | L1–L3 และการทดสอบ Invalid เพิ่มเติมข้างต้น; กราฟ A ยังแสดง Q/Bias line ขณะ Shockley cutoff |
| คำอธิบาย Sensitivity/Q&A | PASS | ตรวจข้อความ: ใช้คำว่า "แบนลง" (ไม่ใช่ "ชันขึ้น") และอธิบาย `ID(RD+RS)` 6.00→4.88 V ถูกต้อง |
| Self-check FAIL gating | PASS | `updateResult` ตรวจ `lastSelfCheck.allPass`; ถ้า FAIL จะเปลี่ยน badge เป็น `WARNING` และแสดงข้อความ SELF-CHECK FAIL แทน PASS (implemented; ไม่มี FAIL ในการทดสอบปกติ) |
| ไม่มี console error | PASS | เก็บ console ระหว่างทุก interaction ที่ทดสอบ: 0 error |
| Self-check ในหน้าเว็บ | PASS | `Coverage EE01–EE09: 9/9 PASS · Model limits: 3/3 PASS · Sensitivity: 3/3 PASS` |
| `outputs/fet_analyzer.html` เป็นเวอร์ชันล่าสุด | PASS | test `test_outputs_fet_analyzer_page_is_current` เปรียบเทียบไฟล์กับ generator |

## 8. ไฟล์หลักฐานใน repository

- `outputs/fet_analyzer.html` — หน้าเว็บที่ต้องเปิด (static ไฟล์เดียว)
- `docs/evidence/lab06-ee03-overview.png` — ภาพรวมหน้าเว็บ EE03 (ผล Q, วงจร, สมการ, กราฟทั้งสอง, self-check)
- `docs/evidence/lab06-ee06-graphs.png` — กราฟ EE06 (d-MOSFET Divider; Q อยู่โซน VGS บวก)
- `docs/evidence/lab06-ee09-graphs.png` — กราฟ EE09 (e-MOSFET Feedback; Square-law × Feedback line)
- `docs/evidence/lab06-ee01-cutoff-graphs.png` — กราฟ EE01 Shockley Cutoff `VG = −6 V` (Q/Bias line ยังอยู่บนกราฟ A หลังแก้ x-domain)
- `tests/test_fet_bias.py`, `tests/test_fet_page.py` — automated tests (รวม headless-browser JS execution test)

## 9. ข้อจำกัดที่ยังเหลือ (โดยเจตนา)

- เป็นแบบจำลอง DC อุดมคติ ไม่จำลองอุณหภูมิ, breakdown, gate leakage, capacitance, transient/AC
- โหมด Ohmic ไม่มีสูตร piecewise ใน Lab 06 นี้ (ต่างจาก `src/jfet_model.py` ของ Lab 05 ที่ใช้ตรวจ probe): หาก Q หลุด Saturation ระบบจะรายงาน WARNING ตามข้อกำหนด ER-02/ER-04 แทนการคำนวณ Q ใหม่ในโหมด Ohmic
- Feedback Bias กำหนด Source grounded (`RS = 0`) ตามสมการ Drain-to-Gate Feedback ในใบงาน; ไม่มี `RS` ในกรณี EE09
- ไม่มี persistence/export; หน้าเว็บคำนวณสดในเบราว์เซอร์และสร้างจาก Python model ทุกครั้งที่รัน `py src/main.py`
