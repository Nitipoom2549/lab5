# JFET Analyzer — Lab 05 (N-channel JFET)

โปรแกรม Python สำหรับวิเคราะห์ **N-channel JFET** ตามแบบจำลอง Shockley และ Self-Bias:
- **กราฟ Shockley ID–VGS** อยู่ใต้ช่องปรับค่าเลย — มีเส้นประจากจุด Q พร้อมข้อความ `VGSQ` / `IDQ` และแสดงสเกลแกน
- กราฟ **ID–VDS** 3 โหมด (`VGS = 0`, `VGS < 0`, `VGS = VP`) วางข้างกันแบบ 1×3 พร้อมสเกลแกน
- ค่า **Self-Bias Q-point** + การตรวจ Operating Region + WARNING
- **หน้าเว็บ report แบบโต้ตอบ** (`outputs/report.html`) ปรับ `IDSS, VP, VDD, RD, RS, VDS,max` ได้แล้วกราฟ + Q-point อัปเดตทันทีในเบราว์เซอร์ (ไม่ต้องรัน Python ใหม่) — วาดด้วย canvas ทั้งหมด **ไม่มี section channel/depletion และไม่แสดงรูป PNG ในหน้าเว็บ**
- **หน้าเว็บ interactive Lab 05** (`outputs/interactive.html`) มีสไลเดอร์ 7 ตัว, วงจร Self-Bias สไตล์ใบงาน, Transfer/Output curves, Channel state และ Self-check AC-01…AC-07

> เอกสารประกอบ: [`docs/design.md`](docs/design.md) · [`docs/validation.md`](docs/validation.md) · [`docs/ideas.md`](docs/ideas.md) · [`docs/ai-log.md`](docs/ai-log.md)

## ความต้องการของระบบ

- Python 3.10 ขึ้นไป (ทดสอบด้วย Python 3.14)
- `matplotlib`
- ไม่ต้องใช้ Flask/Django/SciPy/Pandas

## ติดตั้ง

```powershell
py -m pip install --user matplotlib
```

(บนเครื่องนี้ `python` เป็น Store alias ที่ใช้ไม่ได้ ให้ใช้ `py`)

## วิธีรัน

รันทั้งหมด (3 โหมด) ด้วยค่าอ้างอิงของใบงาน:

```powershell
py src/main.py --idss 8 --vp=-4 --vdd 15 --rd 2 --rs 1 --mode all
```

หรือใช้ค่าเริ่มต้นทั้งหมด (เท่ากับค่าอ้างอิงด้านบน):

```powershell
py src/main.py
```

## ตัวอย่าง Input และ Output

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

```
IDQ = 2.000 mA
VGSQ = -2.000 V
VDSQ = 9.000 V
VDS,sat = 2.000 V
Region = saturation
Status = PASS
Figures: outputs\output_curves.png, outputs\transfer_curve.png, outputs\jfet_states.png
Web report: outputs\report.html
Interactive page: outputs\interactive.html
```

ค่า Q-point นี้ได้จาก Self-Bias `VGS = −ID·RS` และ Transfer `ID = IDSS(1 − VGS/VP)²`
ซึ่งตรงกับ `IDQ = 2.000 mA`, `VGSQ = −2.000 V`, `VDSQ = 9.000 V` ใน `docs/validation.md` (J4)

## หน้าเว็บ interactive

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

## ไฟล์ผลลัพธ์

| ไฟล์ | เนื้อหา |
|---|---|
| `outputs/report.html` | **รายงานแบบโต้ตอบ** — ปรับค่า real time, กราฟ Shockley + ID–VDS, Q-point, สเกลแกน (ไม่แสดง PNG) |
| `outputs/interactive.html` | หน้าเว็บ interactive Lab 05 (สไลเดอร์ + วงจร + กราฟ + self-check) |
| `outputs/output_curves.png` | artifact จาก Python: ID–VDS 3 โหมด + เขต Ohmic/Saturation |
| `outputs/transfer_curve.png` | artifact จาก Python: ID–VGS + จุด Q |
| `outputs/jfet_states.png` | artifact เดิมจาก Python (channel/depletion) — **ไม่ได้แสดงใน report** |
| `docs/circuit.svg` | วงจร Self-Bias (VDD, RD, JFET, RS, RG, GND) |

> **ดูหน้าเว็บที่เรนเดอร์จริงได้ที่ GitHub Pages:** https://nitipoom2549.github.io/lab5/outputs/report.html
> และหน้า interactive Lab 05: https://nitipoom2549.github.io/lab5/outputs/interactive.html
>
> **หมายเหตุเรื่อง GitHub:** หน้า `github.com` แสดง `report.html` เป็น **source code** ไม่ใช่หน้าเว็บที่เรนเดอร์แล้ว — เปิดไฟล์ `outputs/report.html` ในเครื่องหรือลิงก์ GitHub Pages ด้านบนเพื่อดูหน้าเว็บแบบโต้ตอบ (ไม่ต้องใช้ server)

## โครงสร้างโปรเจกต์

```
lab5/
├── README.md
├── src/
│   ├── jfet_model.py   # validation + Shockley + piecewise ID(VGS,VDS)
│   ├── self_bias.py     # bisection + physical root + region check
│   ├── plots.py         # กราฟ canvas + HTML report แบบโต้ตอบ (outputs/report.html)
│   ├── interactive.py   # หน้าเว็บ interactive Lab 05 (template + defaults จาก CLI)
│   └── main.py          # CLI, probe mode, report, interactive page
├── tests/               # unittest (TDD)
├── docs/
│   ├── ideas.md
│   ├── design.md
│   ├── ai-log.md
│   ├── validation.md
│   ├── checklist.md
│   └── circuit.svg
└── outputs/             # ภาพและ report ที่สร้างจากการรัน
```

## หน่วยและแบบจำลอง

- หน่วย: กระแส **mA**, ความต้านทาน **kΩ**, แรงดัน **V**
- Transfer: `ID = IDSS (1 − VGS/VP)²` เมื่อ `VP ≤ VGS ≤ 0`; `VGS ≤ VP` = cutoff
- Output: piecewise — ohmic เมื่อ `VDS < VGS − VP`, saturation เมื่อ `VDS ≥ VGS − VP`
- Self-Bias: `VGS = −ID·RS`, `VDS = VDD − ID(RD + RS)`
- เลือกรากด้วย bisection บน `[0, min(IDSS, |VP|/RS)]` เพื่อไม่ให้หลุดช่วง `VP ≤ VGS ≤ 0`

**ข้อจำกัด:** เป็นแบบจำลอง DC อุดมคติ ไม่รวมอุณหภูมิ, breakdown, gate current, capacitance และไม่รองรับ `VGS > 0` หรือ `VP ≥ 0` (โปรแกรมจะแจ้ง error)

## ทดสอบ

```powershell
py -m unittest discover -s tests -t . -v
```

ผลที่คาดหวัง: `OK` (46 tests)
