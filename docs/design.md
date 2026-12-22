# Design — JFET Analyzer (Lab 05)

> เอกสารนี้ออกแบบ Lab 05 (N-channel JFET) · สำหรับ Lab 06 (FET Bias & Q-Point Analyzer) ดู [`lab06-design.md`](lab06-design.md) และ [`lab06-validation.md`](lab06-validation.md)

| รายการ | ค่า |
|---|---|
| โปรเจกต์ | JFET Analyzer (N-channel) |
| ผู้จัดทำ | Nitipoom2549 |
| วันที่ | 15 ธ.ค. 2026 |
| สถานะ | **APPROVED — อนุมัติโดยเจ้าของโปรเจกต์ (15 ธ.ค. 2026)** |
| ขอบเขต | N-channel JFET, DC transfer + DC self-bias + output characteristic (ตามแบบจำลอง) |
| หน่วยทั้งระบบ | กระแส mA · ความต้านทาน kΩ · แรงดัน V |

---

## 1. Problem Statement

นักศึกษาไฟฟ้าต้องเข้าใจว่าแรงดัน `VGS` ควบคุมความกว้าง channel และกระแส `ID` อย่างไร แต่สมการ Shockley, กราฟในตำรา และภาพอุปกรณ์ถูกแยกออกจากกัน ทำให้ยากที่จะเห็นว่าค่า `VGS` หนึ่งค่าสอดคล้องกับกราฟ I–V ช่วงไหน และจุดทำงาน Self-Bias อยู่บริเวณใด

โปรแกรมนี้จึงรับพารามิเตอร์ JFET และวงจร แล้วสร้าง (1) กราฟ output characteristic `ID–VDS` สามโหมดพร้อมกัน (2) กราฟ transfer `ID–VGS` (3) ภาพสถานะ channel 3 ระดับ และ (4) ค่า Q-point พร้อมคำเตือนเมื่อแบบจำลองใช้ไม่ได้ เพื่อให้ผลคำนวณตรวจสอบย้อนกลับได้

## 2. Goals / Non-goals / Anti-goals

**Goals**
- เห็นผลของ `VGS = 0`, `VGS < 0`, `VGS = VP` ต่อกราฟ `ID–VDS` ในภาพเดียว (ไม่ทับซ้อน)
- แยกเขต ohmic / saturation / cutoff ได้ถูกต้องตามแบบจำลอง
- คำนวณ Self-Bias Q-point และตรวจ physical region
- แสดงข้อผิดพลาด/คำเตือนแทนการรายงานผลลัพธ์ปลอม

**Non-goals**
- ไม่จำลองอุปกรณ์จริง (temperature, breakdown, gate current, capacitance)
- ไม่ทำ AC/small-signal analysis, MOSFET, SPICE, เว็บแอป, แอนิเมชัน

**Anti-goals (ถือว่าล้มเหลวถ้าเกิด)**
- แสดงกราฟที่ใช้ Shockley ผิดช่วงโดยไม่เตือน
- เลือกราก Self-Bias ที่อยู่นอก `VP ≤ VGS ≤ 0`
- แสดงหน่วยปนกันหรือไม่มีหน่วย

## 3. Functional Requirements

| ID | Requirement | Input | Output |
|---|---|---|---|
| FR-01 | รับและตรวจพารามิเตอร์ JFET/วงจร | `IDSS`, `VP`, `VGS`, `VDS,max`, `VDD`, `RD`, `RS` | ค่าที่ผ่าน validation หรือ error |
| FR-02 | คำนวณกระแส `ID(VGS, VDS)` ตามแบบจำลอง piecewise | `VGS`, `VDS`, `IDSS`, `VP` | `ID` (mA) + region (ohmic/saturation/cutoff) |
| FR-03 | สร้างกราฟ `ID–VDS` 3 โหมดข้างกัน | โหมด `vgs0`, `vgsneg`, `cutoff` | `outputs/output_curves.png` (1×3 subplot) |
| FR-04 | สร้างกราฟ transfer `ID–VGS` | `IDSS`, `VP` | `outputs/transfer_curve.png` |
| FR-05 | คำนวณ Self-Bias Q-point | `VDD`, `RD`, `RS`, `IDSS`, `VP` | `IDQ`, `VGSQ`, `VDSQ`, region, status |
| FR-06 | แจ้ง warning/error ตามเงื่อนไขแบบจำลอง | ผลคำนวณ/ค่าอินพุต | ข้อความบนกราฟ + console + exit code |
| FR-07 | วาดภาพสถานะ channel 3 ระดับ | `VGS` 3 ค่า | `outputs/jfet_states.png` |
| FR-08 | เลือกโหมดที่แสดงผ่าน CLI | `--mode` | แสดงเฉพาะโหมดหรือทั้ง 3 โหมด |
| FR-09 | สร้างหน้าเว็บ static report รวมกราฟและ Q-point | ผลคำนวณ + ไฟล์ภาพ | `outputs/report.html` (เปิดในเบราว์เซอร์ได้ ไม่มี server) |
| FR-10 | หน้าเว็บ interactive ปรับค่าได้และอัปเดต Q-point/กราฟ/สถานะ/วงจรทันที | `IDSS`, `VP`, `VDD`, `RD`, `RS`, `VGS<0`, `VDS,max` | `outputs/interactive.html` + self-check AC-01…AC-07 |

## 4. Non-functional Requirements

| ID | Requirement |
|---|---|
| NFR-01 | หน่วยชัดเจนทุกฟังก์ชันและทุกแกนกราฟ (mA, V) และแปลงหน่วยก่อนคำนวณ |
| NFR-02 | ถ้าอินพุตผิดในช่วง/ชนิด ให้หยุดด้วย error ที่อ่านเข้าใจได้ (exit code 2) และไม่สร้างไฟล์ผลลัพธ์ |
| NFR-03 | รันซ้ำได้ด้วยคำสั่งเดียวจาก README และผลเหมือนเดิม (deterministic, ไม่มี random) |
| NFR-04 | ใช้เฉพาะ Python standard library + `matplotlib`; ไม่ต้องใช้ SciPy/Pandas/Flask |
| NFR-05 | รันจบภายใน 5 วินาทีบนเครื่องนักเรียน (VDS ≤ 500 จุด/กราฟ) |

## 5. Input / Output Contract

### 5.1 Inputs

| ชื่อ | หน่วย | ช่วงที่ยอมรับ | ตรวจอย่างไร |
|---|---|---|---|
| `IDSS` | mA | `> 0` | finite, มากกว่าศูนย์ |
| `VP` | V | `< 0` | ต้องเป็นลบ (N-channel) |
| `VGS` | V | `≤ 0` | `VGS > 0` → error; `VGS ≤ VP` ถือเป็น cutoff (`ID = 0`) และแจ้ง warning ว่าแรงดันอยู่นอกช่วง Shockley |
| `VDS` | V | `≥ 0` | ลบ → error |
| `VDD` | V | `> 0` | มากกว่าศูนย์ |
| `RD` | kΩ | `≥ 0` | ไม่ติดลบ |
| `RS` | kΩ | `> 0` | ต้องมีเพื่อให้เกิด self-bias |

### 5.2 Outputs

| ชื่อ | หน่วย | ความหมาย |
|---|---|---|
| `ID` | mA | กระแส drain จากแบบจำลอง |
| `VGSQ` | V | `−IDQ·RS` |
| `VDSQ` | V | `VDD − IDQ·(RD + RS)` |
| `VDS,sat` | V | `VGSQ − VP` (ขอบเขต ohmic/saturation) |
| `region` | — | `ohmic` / `saturation` / `cutoff` / `invalid` (`invalid` = Q-point มี `VDSQ < 0`) |
| `status` | — | `PASS` หรือ `WARNING: ...` |

## 6. Physical Model

### 6.1 Transfer (Shockley)

```
ID = IDSS · (1 − VGS/VP)²      เมื่อ VP ≤ VGS ≤ 0   (saturation)
ID = 0                          เมื่อ VGS ≤ VP        (cutoff)
```

### 6.2 Output characteristic (piecewise, ใช้ในกราฟ ID–VDS)

กำหนด `Vov = VGS − VP` (มากกว่าศูนย์เมื่อนำกระแส)

```
ถ้า VGS ≤ VP:                       ID = 0                        (cutoff)
ถ้า 0 ≤ VDS < Vov:                  ID = (2·IDSS/VP²)·(VGS − VP − VDS/2)·VDS   (ohmic)
ถ้า VDS ≥ Vov:                      ID = IDSS·(1 − VGS/VP)²       (saturation)
เส้นแบ่งเขต:                        VDS,sat = VGS − VP
```

ตรวจความต่อเนื่องที่ `VDS = Vov`: สมการ ohmic ให้ค่าเท่ากับสมการ saturation เสมอ (ใช้เป็น check ใน validation)

### 6.3 Self-Bias

Gate ต่อกราวด์ผ่าน `RG` → `VG ≈ 0`, `IG ≈ 0`

```
VGS = −ID·RS
ID  = IDSS·(1 + ID·RS/VP)²
VDS = VDD − ID·(RD + RS)
```

**การเลือกรากที่ถูกต้อง (physical root):** ใช้ bisection บนช่วง `ID ∈ [0, IDmax]` โดย

```
IDmax = min( IDSS , |VP|/RS )
```

เพราะ `VGS = −ID·RS` ต้องไม่ต่ำกว่า `VP` มิฉะนั้นจะอยู่นอกช่วงที่ Shockley ใช้ได้ (การ bracket ช่วงนี้ตัดรากปลอมที่ `ID = IDSS` ซึ่งให้ `VGS < VP` ทิ้ง)

**เงื่อนไข Saturation ของ Q-point:** `VDSQ ≥ VDS,sat = VGSQ − VP` และ `VDSQ ≥ 0`
ถ้าไม่ผ่าน → `WARNING: model not applicable (device in ohmic region)` ไม่รายงานเป็น Q-point ที่ใช้ได้

## 7. Architecture / Data Flow

```mermaid
flowchart LR
    IN["Inputs (CLI)<br/>IDSS, VP, VGS, VDD, RD, RS"] --> VAL["Validate<br/>units + ranges"]
    VAL -- invalid --> ERR["Error message<br/>exit 2 · no output files"]
    VAL --> TR["Transfer model<br/>ID(VGS) · Shockley"]
    VAL --> OUT["Output model<br/>ID(VGS, VDS) piecewise"]
    VAL --> SB["Self-bias solver<br/>bisection + physical root"]
    SB -- model invalid --> WARN["WARNING<br/>model not applicable"]
    TR --> FIG1["transfer_curve.png<br/>+ Q-point marker"]
    SB --> FIG1
    OUT --> FIG2["output_curves.png<br/>1×3 subplots"]
    VAL --> DEV["Device-state drawing<br/>3 channel widths"]
    DEV --> FIG3["jfet_states.png"]
    SB --> CON["Console report<br/>IDQ, VGSQ, VDSQ, region"]
```

### 7.1 Module responsibilities

| ไฟล์ | หน้าที่ | รับ | คืน |
|---|---|---|---|
| `src/jfet_model.py` | validation, `drain_current()`, `transfer_current()`, `output_curve()` | พารามิเตอร์ JFET + `VGS/VDS` | `ID` (mA), region, warning |
| `src/self_bias.py` | bisection, Q-point, region check | `VDD, RD, RS, IDSS, VP` | dict: `IDQ`, `VGSQ`, `VDSQ`, `VDS_sat`, `region`, `status` |
| `src/plots.py` | กราฟ 3 แบบ + annotation/warning | ผลจาก model | ไฟล์ PNG ใน `outputs/` |
| `src/main.py` | CLI, ประกอบผล, พิมพ์รายงาน | args | ไฟล์ผลลัพธ์ + exit code |
| `docs/circuit.svg` | ภาพวงจร Self-Bias (static) | — | ใช้ใน README/design |

## 8. CLI

```powershell
py src/main.py --idss 8 --vp -4 --vdd 15 --rd 2 --rs 1 --mode all
py src/main.py --idss 8 --vp -4 --vdd 15 --rd 2 --rs 1 --mode vgs0
```

| Option | ค่าเริ่มต้น | ความหมาย |
|---|---|---|
| `--idss` | 8 | IDSS (mA) |
| `--vp` | −4 | VP (V, ต้องเป็นลบ) |
| `--vdd` | 15 | VDD (V) |
| `--rd` | 2 | RD (kΩ) |
| `--rs` | 1 | RS (kΩ) |
| `--vgs-neg` | `VP/2` | ค่า VGS สำหรับโหมด `vgsneg` (ต้องอยู่ระหว่าง `VP` ถึง `0`) |
| `--vds-max` | `2·|VP| + 2` | เพดานแกน VDS (V, ต้อง `> 0`) |
| `--mode` | `all` | `vgs0` / `vgsneg` / `cutoff` / `all` (ควบคุม panel ของ `output_curves.png` เท่านั้น) |
| `--vgs` | — | (probe) ตรวจจุดเดียว: ต้องมาคู่กับ `--vds` |
| `--vds` | — | (probe) ตรวจจุดเดียว: ต้องมาคู่กับ `--vgs` |
| `--outdir` | `outputs` | โฟลเดอร์เก็บภาพ |

**Exit codes:** `0` = สำเร็จ (รวมกรณีมี WARNING จากแบบจำลอง เช่น AC-06) · `2` = input ไม่ผ่าน validation (AC-07) และไม่สร้างไฟล์ใหม่
**Probe mode:** ถ้าให้ทั้ง `--vgs` และ `--vds` → พิมพ์ `ID`, region และ warning แล้วจบ (ไม่สร้างกราฟ) ใช้สร้างค่า Observed ใน `validation.md` ได้ด้วยคำสั่งเดียว; ถ้า region เป็น `cutoff` จะพิมพ์ `WARNING` ทาง console ด้วย
**`--mode`:** เปลี่ยนเฉพาะจำนวน panel ใน `output_curves.png`; `transfer_curve.png` และ `jfet_states.png` ถูกสร้างทุกครั้ง

## 9. Output Artifacts

| ไฟล์ | เนื้อหา |
|---|---|
| `outputs/output_curves.png` | 3 กราฟ ID–VDS วางข้างกัน (1×3), พื้นที่ ohmic/saturation, เส้น `VDS,sat`, คำเตือน cutoff |
| `outputs/transfer_curve.png` | ID–VGS พร้อมจุด 3 โหมด + จุด Q |
| `outputs/jfet_states.png` | ภาพ channel/depletion 3 สถานะ (qualitative) |
| `docs/circuit.svg` | วงจร Self-Bias (VDD, RD, JFET, RS, RG, GND) |
| `outputs/report.html` | หน้าเว็บ static: Q-point, โหมด, รูปกราฟทั้งหมด |
| `outputs/interactive.html` | หน้าเว็บ interactive: สไลเดอร์ปรับค่า, วงจร, กราฟ, self-check (vanilla JS, ไม่มี server) |

หมายเหตุ: `jfet_states.png` เป็นภาพเชิงคุณภาพเพื่อการสอน (ไม่ใช้สเกลจริง) แสดงความกว้าง channel และ depletion; `docs/circuit.svg` เป็นภาพ schematic อย่างง่าย ระบุ `RG = 1 MΩ (typical)` เพราะ `RG` ไม่ใช่ input ของโปรแกรม

## 10. Acceptance Criteria

| ID | Input | Expected | ตรวจจาก |
|---|---|---|---|
| AC-01 | `IDSS=8 mA, VP=−4 V, VGS=0, VDS=10 V` | `ID = 8.000 mA`, region = saturation | output model / กราฟ |
| AC-02 | `VGS = VP = −4 V, VDS=10 V` | `ID = 0`, region = cutoff, มี warning | console + กราฟ |
| AC-03 | `VGS=−2 V, VDS=5 V` | `ID = 2.000 mA` (Shockley) | คำนวณมือ + โปรแกรม |
| AC-04 | `VGS=−2 V, VDS=1 V` | `ID = 1.500 mA` (ohmic) | คำนวณมือ + โปรแกรม |
| AC-05 | `VDD=15, RD=2, RS=1, IDSS=8, VP=−4` | `IDQ=2.000 mA, VGSQ=−2.000 V, VDSQ=9.000 V`, saturation | `self_bias` + validation.md |
| AC-06 | เปลี่ยน `VDD=6 V` (ค่าอื่นเดิม) | `VDSQ=0.000 V < VDS,sat=2.000 V` → WARNING, exit 0 | console + validation.md |
| AC-07 | `VP=+4` หรือ `VGS=+1` | error ชัดเจน, exit 2, ไม่มีไฟล์ใหม่ | CLI test |

## 11. Out of Scope

- AC/small-signal, frequency response, capacitance
- MOSFET, diode, BJT
- อุณหภูมิ, breakdown, gate leakage, device mismatch
- Web server/UI framework (อนุญาตเฉพาะ static HTML report), animation, SPICE/ngspice, Flask, database
- Unit-test framework (ใช้ตาราง validation แบบ manual ตามใบงาน)

## 12. Design Decisions

| # | ทางเลือก | ข้อดี | ข้อเสีย | สรุป |
|---|---|---|---|---|
| A | Python CLI + matplotlib | ตรงใบงาน, รันซ้ำได้, เสร็จในเวลา | ไม่ interactive ระดับคลิก | **เลือก** |
| B | Jupyter + ipywidgets | ปรับ VGS สดได้ | dependency เพิ่ม, รันซ้ำยาก | ไม่เลือก (ส่วนขยาย) |
| C | Web HTML/JS | แอนิเมชันสวย | ไม่ใช่ Python, เสี่ยง rubric | ไม่เลือก |

**Design reviewed and approved by me:** ✅ อนุมัติ 15 ธ.ค. 2026
**เหตุผลที่เลือกโครงสร้างนี้:** แยก model / solver / plotting ออกจากกัน ทำให้ตรวจสอบสมการและเขียน validation ได้ทีละส่วน ตรงกับข้อกำหนดใบงานที่ให้สร้าง Transfer ก่อนแล้วจึงเพิ่ม Self-Bias

## 13. Process & AI Usage (หลักฐานวิธีคิด)

รายละเอียดคำสั่งและเหตุผลทุกขั้นอยู่ที่ [`docs/ai-log.md`](ai-log.md)

| ส่วน | ฉันคิด/ตัดสินใจเอง | AI ช่วยอะไร | ฉันตรวจอะไร |
|---|---|---|---|
| โจทย์ & ขอบเขต | เลือก 3 โหมด, ต้องการกราฟข้างกัน, warning, หน่วย | ชี้ว่า diode ไม่ตรง scope และ Shockley ใช้กับ VDS ไม่ได้ตรง ๆ | เทียบกับใบงานทีละข้อ |
| แบบจำลอง | เลือก "ตามแบบจำลอง" (piecewise) | เสนอสมการ ohmic/saturation และเงื่อนไข `VDS,sat` | แทนค่า VGS=−2, VDS=1 และ 5 ด้วยมือ |
| สถาปัตยกรรม | เลือกแยกโมดูล model/solver/plot | ร่าง data flow และ CLI | ตรวจว่า input → output ครบทุกเส้น |
| แพลตฟอร์ม | เลือก A (Python + matplotlib) | เปรียบเทียบ A/B/C | ตรวจว่าไม่ฝืนข้อกำหนดใบงาน |
| Verification | กำหนด 7 acceptance cases | ช่วยร่างตาราง | รันจริงและจด Observed เองใน `validation.md` |

> หลักฐานว่าผลไม่ใช่คำตอบของ AI: ตัวเลข Q-point และกราฟสร้างจากโค้ดที่รันบนเครื่องฉัน แล้วนำไปเทียบกับการคำนวณมือใน `docs/validation.md`

### 13.1 ข้อตัดสินใจหลัง reviewer ตรวจ

| คำถามของ reviewer | การตัดสินใจ |
|---|---|
| จะตรวจ AC แบบจุดเดียวได้อย่างไร เพราะ CLI ไม่มี `--vds` | เพิ่ม **probe mode** `--vgs` + `--vds` พิมพ์ `ID`/region แล้วจบ ใช้สร้าง Observed ได้ด้วยคำสั่งเดียว |
| กรณี WARNING ควร exit code อะไร | `0` (คำนวณสำเร็จแต่แบบจำลองไม่ครอบคลุม) ส่วน input ผิดยังเป็น `2` |
| `--mode` กรองอะไร | กรองเฉพาะ panel ของ `output_curves.png`; transfer curve และ jfet_states สร้างทุกครั้ง |
| ภาพ qualitative ต้องละเอียดแค่ไหน | ภาพ sketch เพื่อการสอน มี label ครบ; `circuit.svg` ระบุ `RG = 1 MΩ (typical)` |
| ภาษาและฟอนต์ของข้อความบนกราฟ | **ไทยผสมสัญลักษณ์อังกฤษ** (หัวข้อ/คำอธิบายไทย, `ID`/`VGS`/`mA`/`V` คงเป็นอังกฤษ) ใช้ฟอนต์ `Tahoma` → fallback `Leelawadee UI` → `DejaVu Sans`; ตั้ง `axes.unicode_minus = False` |
| ลำดับ task 4/5 ตอน implement | ทำ plots ก่อน CLI เพราะ test ของ CLI เรียก plotting path เต็มรูปแบบ |
| รันด้วย `py src/main.py` | เพิ่ม sys.path bootstrap ที่ต้น `main.py` ให้รันจาก root ได้ ทั้ง `py src/main.py` และ `py -m src.main` |
| ติดตั้ง matplotlib บน Windows | ใช้ `py -m pip install --user matplotlib` เพราะ site-packages ระบบต้องสิทธิ์ admin |
