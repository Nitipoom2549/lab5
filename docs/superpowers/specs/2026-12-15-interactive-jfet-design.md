# Interactive JFET Lab (Lab 05) — Design

วันที่: 15 ธ.ค. 2026 · สถานะ: รออนุมัติ

## 1. Intent

ต่อยอด Lab 05 (N-channel JFET) ให้ **ปรับค่าพารามิเตอร์เองแล้วเห็นผลทันที** ในหน้าเว็บเดียว
พร้อมภาพวงจรสไตล์เดียวกับใบงาน (Panel A) และกราฟ Transfer (Panel B) โดยไม่ทิ้งงานเดิม:
Python CLI + matplotlib + `outputs/report.html` ยังคงเป็นหลักฐานตาม rubric

## 2. Scope

- N-channel JFET เท่านั้น (ไม่ทำ D-MOSFET / E-MOSFET ในรอบนี้)
- 3 โหมดตามใบงาน พร้อมแสดงเงื่อนไขกำกับ:
  - `VGS = 0` → saturation, `ID = IDSS`
  - `VGS < 0` → `VP < VGS < 0`
  - `VGS = VP` → `VGS <= VP` (cutoff, `ID = 0`)
- ค่าที่ปรับได้: `IDSS`, `VP`, `VDD`, `RD`, `RS`, `VGS<0`, `VDS,max`
- หน้าเว็บ static (HTML + vanilla JS + canvas/SVG) เปิดด้วย `file://` ได้ ไม่มี server, ไม่มี CDN
- Python ยังเป็นแหล่งความจริงของ validation/CLI; หน้าเว็บคำนวณซ้ำใน JS เพื่อให้ slider ตอบสนองทันที

## 3. Non-goals

- ไม่มี Flask/Node/build step/ dependency ใหม่
- ไม่แทนที่กราฟ matplotlib หรือ `report.html` เดิม
- ไม่ทำ MOSFET, AC analysis, การอ่านไฟล์ภายนอก

## 4. ทางเลือกที่พิจารณา

| ทาง | ข้อดี | ข้อเสีย | ผล |
|---|---|---|---|
| A. หน้าเว็บ static + JS | ปรับสด, แชร์ง่าย, เปิดในเบราว์เซอร์ได้ | สมการซ้ำใน JS | **เลือก** |
| B. CLI แล้ว generate ใหม่ | ใช้ Python เดิม, ตรวจย้อนกลับง่าย | ไม่สด ต้องรันใหม่ | ไม่เลือก |
| C. Tkinter GUI | ภาษาเดียว | ดูในเบราว์เซอร์/แชร์ยาก | ไม่เลือก |

## 5. หน้าจอ

```
┌ JFET Analyzer — Interactive Lab 05 ─────────────────────┐
│ IDSS [8 mA]  VP [-4 V]  VDD [15 V]  RD [2 kΩ]  RS [1 kΩ]│
│ VGS<0 [-2 V] VDS max [10 V]              [Reset]         │
├ Q-point: IDQ 2.000 mA · VGSQ -2.000 V · VDSQ 9.000 V     │
│          VDS,sat 2.000 V · saturation · PASS             │
├ Panel A: วงจร Self-Bias (SVG)   ├ Panel B: Transfer + Q  │
├ Panel C: Output curves 3 โหมด (canvas, เรียงข้าง)         │
├ Panel D: Channel state 3 ระดับ                            │
├ Self-check: AC-01 … AC-07 → PASS/FAIL                    │
└──────────────────────────────────────────────────────────┘
```

- ทุก panel มีหัวข้อ + เงื่อนไขของโหมดกำกับ
- Warning banner (ohmic/cutoff/`VDSQ < 0`) แสดงเหนือ Q-point
- ค่า slider แสดงหน่วยชัดเจน; ค่าผิดไม่ได้เพราะ slider จำกัดช่วงแล้ว

## 6. โมเดล (เหมือน Python)

- `ID = IDSS (1 − VGS/VP)²` เมื่อ `VGS > VP`
- Ohmic: `ID = (2·IDSS/VP²)(VGS − VP − VDS/2)·VDS` เมื่อ `0 ≤ VDS < VGS − VP`
- `VGS ≤ VP` → `ID = 0`, cutoff
- Self-bias: bisection บน `[0, min(IDSS, |VP|/RS)]` ของ `ID = IDSS(1 + ID·RS/VP)²`
- `VGSQ = −IDQ·RS`, `VDSQ = VDD − IDQ(RD + RS)`, `VDS,sat = VGSQ − VP`
- Region: `VDSQ < 0` → `invalid`; `VDSQ ≥ VDS,sat` → `saturation`; else `ohmic`

## 7. วงจร (Panel A)

วาด SVG ใหม่ให้ใกล้ภาพใบงาน:

- `+VDD` ด้านบน → `RD` → `D` → JFET `Q1 (N-JFET)` → `S` → `RS` → `GND`
- `G` ต่อลง `GND` ผ่าน `RG` พร้อมหมายเหตุ `1 MΩ (typical)` และ `IG ≈ 0`
- ป้ายค่า `VDD`, `RD`, `RS` อัปเดตตาม slider
- ใช้สี/เส้น/font เดียวกับรายงาน (navy + teal, Tahoma)

## 8. Data flow

```
slider input → JS model → {Q-point, curves, states} → canvas/SVG render
             ↘ self-check cases → PASS/FAIL table
Python CLI → src/interactive.py (template + defaults) → outputs/interactive.html
```

## 9. Acceptance Criteria

| ID | ตรวจ |
|---|---|
| IA-01 | เปิด `outputs/interactive.html` จาก `file://` แล้ว slider ทุกตัวใช้งานได้ |
| IA-02 | ค่าปริยายให้ `IDQ=2.000, VGSQ=-2.000, VDSQ=9.000`, PASS ตรงกับ Python |
| IA-03 | `VDD=6` → WARNING ohmic; `VGS<0` ใกล้ `VP` → cutoff |
| IA-04 | แต่ละโหมดแสดงเงื่อนไข `VP < VGS < 0` / `VGS = 0` / `VGS <= VP` |
| IA-05 | วงจร Panel A มี `+VDD, RD, D, G, S, Q1, RG, RS, GND, IG≈0` ครบ |
| IA-06 | เปลี่ยน slider แล้วกราฟ/ Q-point/ วงจรอัปเดตภายใน 100 ms |
| IA-07 | ไม่มี resource ภายนอก; self-check AC-01…AC-07 ผ่านทั้งหมด |
| IA-08 | `py -m unittest discover -s tests -t .` ยังผ่าน และมี test ของ interactive page |

## 10. ผลกระทบไฟล์

- `src/interactive.py` — template + writer (ค่าเริ่มต้นจาก CLI)
- `src/main.py` — เรียก writer หลังสร้างกราฟ (ไฟล์ `outputs/interactive.html`)
- `tests/test_interactive.py` — ตรวจ controls, defaults, self-check, ไม่มี external URL
- `README.md`, `docs/checklist.md`, `docs/ai-log.md` — อัปเดตหลักฐาน
