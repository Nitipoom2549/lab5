# Lab 06 — Design: FET Bias & Q-Point Analyzer

วันที่ออกแบบ: 22 ธ.ค. 2026 · ต่อยอดจาก Lab 05 (`outputs/interactive.html`, `src/jfet_model.py`, `src/self_bias.py`)

## 1. เป้าหมาย

สร้างหน้าเว็บ **FET Bias & Q-Point Analyzer** ที่ช่วยผู้เรียน:

1. เลือกชนิด N-channel FET (JFET, d-MOSFET, e-MOSFET) และวงจรไบอัสที่รองรับ
2. ปรับพารามิเตอร์จริง (`VDD, RD, RS, R1, R2, VG, IDSS, VP, VT, K`) แล้วเห็น Q-point, Node voltages, วงจร, สมการ และกราฟเปลี่ยนทันที
3. เห็นจุดตัด **Device Transfer × Bias Relation** และ **Drain DC Load Line × Q** ในกราฟคนละระบบพิกัด
4. ตรวจ Operating Region และรายงาน `PASS`, `CUTOFF`, `WARNING` หรือ `INVALID` ตามเงื่อนไขแบบจำลอง ไม่แสดงค่าเดิมหรือประกาศ PASS ผิด

ข้อกำหนดอ้างอิง: ใบงาน ENG29 2121 Lab 06 (EE01–EE09, ER-01…ER-06)

## 2. สถาปัตยกรรม

| ไฟล์ | หน้าที่ |
|---|---|
| `src/fet_bias.py` | Python model: presets EE01–EE09, validation, Shockley/Square-law, bias relations, physical root ด้วย bisection, node voltages, operating region/status, sensitivity studies, limit cases |
| `src/fet_page_js.py` | Vanilla JavaScript ที่ฝังในหน้าเว็บ: solver คู่ขนานกับ Python (`solveQPoint`), UI, วงจร SVG, กราฟ canvas, self-check |
| `src/fet_page.py` | HTML/CSS template + ฝัง `PRESETS` และ `SELF_CHECK` ที่คำนวณจาก Python ตอน generate; เขียน `outputs/fet_analyzer.html` |
| `src/main.py` | CLI เดิมของ Lab 05 + สั่ง generate `outputs/fet_analyzer.html` ทุกครั้งที่รัน |
| `outputs/fet_analyzer.html` | หน้าเว็บ static ไฟล์เดียว เปิดจาก `file://` ได้ ไม่มี server/CDN/external resource |
| `tests/test_fet_bias.py` | TDD tests ของ model (coverage, hand calculations, root selection, validation, studies) |
| `tests/test_fet_page.py` | TDD tests ของหน้าเว็บ (structure, no external resource, embedded self-check data, artifact ตรงกับ generator, CLI) |

**Data flow**

```text
EE01–EE09 presets (fet_bias.py)
        │
        ├── solve_case() ──► expected Q-point, sensitivity, limits
        │                          │
        │                          ▼
        │              fet_page.self_check_data() ──► JSON ฝังในหน้าเว็บ
        │                          │
        ▼                          ▼
fet_page.write_fet_analyzer_page() ──► outputs/fet_analyzer.html
                                              │ เปิดจาก file://
                                              ▼
                                 JS solveQPoint() + runSelfCheck()
                                 (คำนวณสด + เทียบค่าคาดหมายภายใน 0.001)
```

Lab 05 เดิมไม่ถูกแก้พฤติกรรม: `src/jfet_model.py`, `src/self_bias.py`, `src/plots.py`, `src/interactive.py` คงเดิม และ `py src/main.py` ยังสร้าง output เดิมครบ (diff ของ output เดิมว่าง)

## 3. แบบจำลองอุปกรณ์และหน่วย

หน่วย: แรงดัน **V**, กระแส **mA**, ความต้านทาน **kΩ**, พารามิเตอร์ conduction **mA/V²**; แรงดันทุก node อ้างอิง GND = 0 V และ `IG ≈ 0` (อุดมคติ DC; RG = 1 MΩ ใช้กำหนด DC potential ที่ Gate โดยไม่ดึงกระแส)

| กลุ่ม | สมการ | เงื่อนไข |
|---|---|---|
| JFET / d-MOSFET | `ID = IDSS (1 − VGS/VP)²` | `IDSS > 0`, `VP < 0`; นำกระแสเมื่อ `VGS > VP`; `VGS ≤ VP` → `ID = 0` (Cutoff) |
| N-channel JFET | เหมือน Shockley | เพิ่มข้อจำกัด reverse-biased gate: ต้องมี `VGS ≤ 0`; ถ้า Fixed/Divider ให้ `VGS > 0` → `INVALID` |
| d-MOSFET | เหมือน Shockley | ยอมให้ `VGS` ลบ, ศูนย์ หรือบวกได้ (depletion/enhancement ใต้ Shockley) |
| e-MOSFET | `ID = K (VGS − VT)²` | `K > 0`, `VT > 0`; นำกระแสเมื่อ `VGS > VT`; `VGS ≤ VT` → `ID = 0` (Cutoff) |

## 4. ความสัมพันธ์ไบอัสและ node voltages

| วิธีไบอัส | กรณีที่รองรับ | สมการ Bias Relation | เงื่อนไข/invariant |
|---|---|---|---|
| Fixed Bias | JFET, d-MOSFET, e-MOSFET | `VGS = VG` (Source grounded, `RS = 0`) | JFET ต้อง `VG ≤ 0`; d-MOSFET ใช้ `VG` บวกได้ |
| Self-Bias | JFET, d-MOSFET | `VG = 0`, `VGS = −ID·RS` | ต้อง `RS > 0` |
| Voltage-Divider | JFET, d-MOSFET, e-MOSFET | `VG = VDD·R2/(R1+R2)`, `VGS = VG − ID·RS` | `R1 > 0, R2 > 0, RS ≥ 0` |
| Drain Feedback | e-MOSFET | `IG ≈ 0` → `VG ≈ VD = VDD − ID·RD`; Source grounded → `VGS = VDS = VG` | `RD > 0` |

Node voltages ทุกกรณี:

```text
VS  = IDQ · RS
VD  = VDD − IDQ · RD
VG  = ค่าที่กำหนดโดยวิธีไบอัส (Fixed: VG, Self: 0, Divider: VDD·R2/(R1+R2), Feedback: VD)
VGS = VG − VS
VDS = VD − VS = VDD − IDQ(RD + RS)
```

`VDS,sat`:

- นำกระแส: Shockley → `VDS,sat = VGSQ − VP`; Square-law → `VDS,sat = VGSQ − VT`
- Cutoff: ไม่มี channel จึงไม่คำนวณ saturation voltage (กำหนด `0 V` และแจ้งในคำอธิบาย)

## 5. การเลือกรากทางฟิสิกส์ (Physical Root)

- ใช้ **bisection** กับฟังก์ชัน `ID_device(VGS(ID)) − ID` ในช่วง bracket ที่รับประกันรากทางฟิสิกส์
- **JFET Self-Bias**: `ID ∈ [0, min(IDSS, |VP|/RS)]` → ได้ `VGS ≤ 0` เท่านั้น
- **JFET Voltage-Divider**: ต้องได้ `VGS ≤ 0` → `ID ≥ VG/RS`; ตรวจว่า ณ lower bound สมการอุปกรณ์ยังให้กระแสไม่น้อยกว่า lower bound ไม่เช่นนั้นแจ้ง `No physical JFET root with VGS <= 0 V` (INVALID)
- **d-MOSFET Divider**: `ID ∈ [0, (VG − VP)/RS]` (หรือ `VGS = VG` เมื่อ `RS = 0`) → เลือกรากที่นำกระแส; รากที่ทำให้ `VGS ≤ VP` ถูกตัดทิ้ง
- **e-MOSFET Divider**: `ID ∈ [0, (VG − VT)/RS]` → เลือกราก conducting root (`VGS > VT`)
- **e-MOSFET Feedback**: `ID ∈ [0, (VDD − VT)/RD]` → เลือกรากที่สอดคล้อง square-law; ถ้า `VDD ≤ VT` → Cutoff
- ทุกช่วงเป็น monotone bracket ที่ปลายมีเครื่องหมายตรงข้าม จึงมีรากเดียวในช่วงฟิสิกส์

## 6. Operating Region และ Status (ER-02)

| เงื่อนไข | Region | Status ที่แสดง |
|---|---|---|
| Cutoff (`VGSQ ≤ VP` สำหรับ Shockley หรือ `VGSQ ≤ VT` สำหรับ e-MOSFET) | `cutoff` | `CUTOFF` |
| นำกระแส และ `VDSQ < 0` | `invalid` | `WARNING: model not applicable (VDSQ < 0 V)` |
| นำกระแส และ `VDSQ < VDS,sat` | `ohmic` | `WARNING: model not applicable (device in ohmic region)` |
| นำกระแส และ `VDSQ ≥ VDS,sat` | `saturation` | `PASS` |

- Input ไม่ผ่าน validation (ค่าไม่ใช่ตัวเลข, ค่าติดลบ/ศูนย์ที่ห้าม, ไม่มี physical root, combination ที่ไม่รองรับ, JFET `VGS > 0`) → หน้าเว็บแสดง `INVALID` พร้อมเหตุผล และล้างผล Q-point เดิมเป็น `—` ทั้งหมด
- Cutoff: ยังแสดง Q-point ทาง DC (`IDQ = 0`, `VDSQ = VDD`, `VG`/`VS`/`VD`) และป้าย `CUTOFF` ไม่ใช่ `PASS`

## 7. ความหมายเชิงวิศวกรรมของแต่ละกรณี EE01–EE09

| Case | Device · Bias | Preset ที่เลือก | เหตุผลการเลือก/สิ่งที่แสดง |
|---|---|---|---|
| EE01 | JFET · Fixed | `VDD=15, RD=2, VG=−2, IDSS=8, VP=−4` | เลือก `VG = −2 V` (reverse bias) ให้เห็นจุดตัด Shockley กับเส้น `VGS = VG` ที่ `IDQ=2 mA` |
| EE02 | JFET · Self | `VDD=15, RD=2, RS=1, IDSS=8, VP=−4` | ค่าอ้างอิงใบงาน: Shockley ตัด `VGS=−ID·RS` ที่ `(VGSQ=−2 V, IDQ=2 mA)` |
| EE03 | JFET · Divider | `VDD=15, RD=1, RS=1, IDSS=8, VP=−4, R1=400, R2=100` | ค่าอ้างอิงใบงาน: `VG=3 V ≠ VGSQ=−1.127 V`; เลือกราก physical ไม่ใช่รากที่ `VGS < VP` |
| EE04 | d-MOSFET · Fixed | `VDD=15, RD=0.5, VG=+1, IDSS=8, VP=−4` | ค่าอ้างอิงใบงาน: ศึกษา `VGS` บวกได้; ผู้ใช้ปรับ `VG` ลงและขึ้นเพื่อดู `VGS` ลบ/ศูนย์/บวก |
| EE05 | d-MOSFET · Self | `VDD=15, RD=2, RS=1, IDSS=8, VP=−4` | ใช้ค่าที่เหมาะสมจาก EE02 ตามใบงาน; d-MOSFET ทำงาน depletion ที่ `VGSQ=−2 V` |
| EE06 | d-MOSFET · Divider | `VDD=15, RD=0.5, RS=0.2, IDSS=8, VP=−4, R1=400, R2=100` | ค่าอ้างอิงใบงาน: `VG=3 V`, `VS=ID·RS` ทำให้ `VGSQ=+0.747 V` |
| EE07 | e-MOSFET · Fixed | `VDD=15, RD=2, VG=4, VT=2, K=1` | ค่าอ้างอิงใบงาน: Square-law `(VGS−VT)`; ลด `VG ≤ VT` → Cutoff |
| EE08 | e-MOSFET · Divider | `VDD=15, RD=2, RS=0.5, VT=2, K=0.5, R1=200, R2=100` | ค่าอ้างอิงใบงาน: `VG=5 V`; เลือกราก conducting (`VGSQ=4 V`) ไม่ใช่รากที่ `VGS ≤ VT` |
| EE09 | e-MOSFET · Feedback | `VDD=12, RD=2, VT=2, K=1` | ค่าอ้างอิงใบงาน: `VG≈VD` ผ่าน RG (IG≈0); Source grounded → `VGS=VDS`, Q ที่ `(4 V, 4 mA)` |

## 8. Web UI ที่ออกแบบเอง

- **แถบเลือกกรณี/ชนิด/ไบอัส**: preset EE01–EE09, dropdown ชนิด FET และวิธีไบอัส; เมื่อเปลี่ยนชนิด FET ตัวเลือกไบอัสจะเหลือเฉพาะที่รองรับ (`jfet/dmosfet`: fixed, self, divider; `emosfet`: fixed, divider, feedback) และคงไบอัสเดิมไว้ถ้ารองรับ (เช่น EE03 Divider → e-MOSFET → EE08 Divider) แล้วโหลด preset ที่ตรงกัน
- **พารามิเตอร์**: แสดงเฉพาะที่ใช้จริงกับชนิด/ไบอัสที่เลือก พร้อมหน่วย `V`, `kΩ`, `mA`, `mA/V²`; แต่ละตัวมี slider + number input ซิงก์กัน; ปุ่มคืนค่า preset; การแก้ค่าใด ๆ เปลี่ยน preset เป็น "กำหนดเอง" และคำนวณใหม่ทันที (ER-01)
- **วงจร SVG**: เปลี่ยนตามชนิด FET (สัญลักษณ์ JFET/d-MOSFET/e-MOSFET ต่างกัน) และ topology (Fixed/Self/Divider/Feedback) แสดง `RD`, `RS` (ถ้ามี), `R1/R2` (ถ้ามี), `RG = 1 MΩ` พร้อม `IG ≈ 0`, `VG`, `+VDD`, `GND` และข้อความเตือนเมื่อไม่ PASS
- **ผลลัพธ์**: ป้ายสถานะ, `IDQ, VGSQ, VDSQ, VDS,sat, Operating Region, Device/Bias`, node voltages `VG, VS, VD` และสมการ Device/Bias/Node/Region
- **กราฟ A (canvas)**: Device Transfer (Shockley หรือ Square-law) + Bias Relation ในแกน `VGS (V) – ID (mA)` เดียวกัน; Fixed = เส้นตั้ง, Self/Divider/Feedback = เส้นเอียงตามความสัมพันธ์ของวงจร; มี Q และเส้นประไปยังแกน; แรเงาบริเวณ Cutoff/นอกแบบจำลอง; ช่วงแกน x ครอบคลุม `VGSQ` เสมอ รวมถึง Shockley cutoff ที่ `VGSQ < VP` (เช่น EE01 `VG=−6 V`)
- **กราฟ B (canvas)**: Drain DC Load Line `ID = (VDD − VDS)/(RD + RS)` ในแกน `VDS (V) – ID (mA)` พร้อม Q `(VDSQ, IDQ)`; ไม่นำ Shockley มาวาดบนแกนนี้
- **Self-check**: ตาราง Coverage EE01–EE09, Model limits, Sensitivity ที่มี Expected ฝังจาก Python และ Actual คำนวณด้วย JS ตอนโหลด; แสดง `FAIL` หากผลไม่ตรง และถ้า `lastSelfCheck.allPass === false` ป้ายสถานะจะเปลี่ยนจาก `PASS` เป็น `WARNING` พร้อมข้อความ `SELF-CHECK FAIL` แทนการยืนยัน PASS (ทดสอบด้วย headless browser ที่ทำให้ expected ผิด)
- **คำถามสรุปการเรียนรู้ 5 ข้อ** ในหน้าเว็บแบบ `<details>`
- Responsive ด้วย CSS grid; ไม่มี external resource; ใช้ `font-family` ในเครื่องเท่านั้น

## 9. ข้อจำกัดของแบบจำลอง (Model Limits)

- DC อุดมคติ ไม่รวมอุณหภูมิ, breakdown, gate current, capacitance, channel-length modulation
- Shockley ใช้กับ JFET/d-MOSFET ตามที่กำหนด; ไม่ใช้ Shockley กับ e-MOSFET
- สมการ Transfer ที่ใช้เป็น **Saturation model**; หาก Q อยู่ใน Ohmic หรือ `VDSQ < 0` ระบบรายงาน WARNING ว่าแบบจำลองไม่ครอบคลุม
- JFET ถูกจำกัดให้ `VGS ≤ 0`; ไม่รองรับ forward-biased gate
- `VP` ต้อง `< 0`; e-MOSFET ต้อง `VT > 0, K > 0`; แรงดัน/ความต้านทานต้องผ่าน validation
- Feedback Bias กำหนดให้ Source grounded (`RS = 0`) ตามสมการในใบงาน
