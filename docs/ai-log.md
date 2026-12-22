# Process Log — วิธีคิดและคำสั่งที่ใช้กับ AI

> ไฟล์นี้เป็น **หลักฐานกระบวนการทำงาน** ตาม rubric ข้อ *Individual Brainstorm + Scope/Requirements*
> ใช้คู่กับ `docs/ideas.md` (Before AI / AI Review) และ `docs/design.md` (ข้อกำหนด + diagram)

## 1. หลักการที่ใช้ตลอดโปรเจกต์

1. **คิดและตัดสินใจเองก่อน** แล้วใช้ AI เป็นผู้ท้วง/ผู้ช่วยสร้าง ไม่ใช่เจ้าของโปรเจกต์
2. ทุกข้อเสนอของ AI ต้องมีเหตุผลว่า **รับหรือปฏิเสธ** และบันทึกไว้
3. ตัวเลข/สมการที่ AI ให้ ต้องตรวจด้วยมือหรือเครื่องคิดเลขก่อนถือว่าถูก
4. ถ้าผลไม่ตรง ให้บันทึก FAIL แล้วแก้ ไม่แก้ตัวเลขให้ดูผ่าน

## 2. ลำดับเหตุการณ์และคำสั่งที่ใช้จริง

| # | สิ่งที่ฉันคิด/ต้องการเอง | คำสั่งที่ส่งให้ AI (สรุปคำจริง) | AI ทำอะไร | ฉันตัดสินใจอย่างไร |
|---|---|---|---|---|
| 1 | ต้องการผูกงานกับ GitHub | "เชื่อมต่อกับ github และเชื่อมต่อกับ repo ที่ชื่อ lab 5" | ตรวจ git/credential, พบ repo `lab5` ว่าง แล้วผูก remote + push | ยอมรับ (ตรวจ `git remote -v` เองแล้ว) |
| 2 | ต้องการเข้าใจใบงานและรู้ว่าต้องทำอะไร | "อ่านใบงานนี้แหละทำการเรียนรู้สกิลและทำ check list ว่าต้องทำอะไรบ้าง" | อ่านใบงาน Lab05, ตรวจ environment, สร้าง `docs/checklist.md` | ยอมรับ checklist และใช้เป็นแผนทำงาน |
| 3 | ต้องการใช้ Superpowers ให้เป็น | "เรียนรู้สกิล" + แนบ `README.opencode.md` | ติดตั้ง plugin `superpowers`, ตรวจว่า active, โหลด `brainstorming` | ยอมรับ และเลือกใช้ `brainstorming` เป็น reviewer |
| 4 | เคยคิดทำ diode application (แอนิเมชัน electron ใน PN junction, forward/reverse/depletion, Vt, กราฟ, วงจรอนุกรม/ขนาน) | "เราอยากทำเรื่อง diode application ..." | ชี้ว่าไม่ตรง scope ใบงาน (JFET) และชี้ว่า `Vt` ต่างจาก `Vγ` | **ยกเลิกไอเดีย diode** เพราะอ่านใบงานไม่ครบ ("งั้นล้มเลิกโปรเจคนี้ เราอ่านไม่ครบ") |
| 5 | ต้องการโปรเจกต์ JFET: 3 โหมด, กราฟ ID–VDS, สลับโหมด, warning | "FET ใช้สนามไฟฟ้าจากแรงดัน Vgs เพื่อควบคุม channel ... 3 สถานะ ... สร้างกราฟข้างกันโดยไม่ทับซ้อนกัน" | เสนอใช้แบบจำลอง piecewise (ohmic + saturation) แทนการเอา Shockley ไป plot กับ VDS ตรง ๆ | เลือก **"ตามแบบจำลอง"** |
| 6 | ต้องการให้เสร็จในคาบและตรง rubric | "a" (เลือกทางเลือก A) | สรุปทางเลือก A/B/C | เลือก **A: Python CLI + matplotlib** |
| 7 | ต้องการให้อาจารย์เห็นว่าคิดเองและสั่ง AI อย่างไร | "ช่วยเสริมสิ่งที่คิดลงในไฟล์ที่จะตรวจให้คะแนน ... ว่าคิดแบบไหน สั่งอะไรไป" | สร้าง `docs/ai-log.md` นี้และเชื่อมกับ ideas/design | ยอมรับ |
| 8 | อยากเห็นผลลัพธ์เป็นหน้าเว็บด้วย | "แสดงหน้าเว็บให้ดูด้วย" | เพิ่ม `outputs/report.html` (static) รวมกราฟ + Q-point + warning และเปิดในเบราว์เซอร์ | ยอมรับ (ไม่ใช้ web server ตามข้อจำกัดใบงาน) |
| 9 | ต้องการตรวจงานรอบสุดท้ายก่อนส่ง | "review code" (dispatch reviewer subagent ตามสกิล `requesting-code-review`) | reviewer พบ 7 Important: test ทับ `outputs/`, `--mode` กรองภาพสถานะ, `--vgs-neg` ไม่ถูกส่งเข้า transfer/ไม่ validate, probe ไม่เตือน cutoff, HTML report ไม่มี test, spec `VGS < VP` ขัดกัน | รับทั้ง 7 ข้อ: ทำ test เป็น hermetic (tempdir), แยก `curve_modes` ออกจาก `modes`, validate ก่อนพิมพ์ผล, เพิ่ม warning/escape/test, ปรับ `design.md` ให้ `VGS ≤ VP` = cutoff; test เพิ่มจาก 26 → 37 |
| 10 | อยากปรับค่าเองแล้วเห็นผลสด และอยากได้วงจรหน้าตาเหมือนใบงาน | "ทำใบงานเดิมและทำแบบวงจรแบบนี้" + ภาพวงจร Self-Bias | เสนอ 3 ทาง (เว็บ interactive / CLI / GUI) แล้วทำ `outputs/interactive.html` ด้วย vanilla JS + canvas/SVG; วงจรวาดใหม่ตามภาพใบงาน; Python CLI เป็นตัว generate ค่าเริ่มต้น | เลือกเว็บ interactive (ข้อ 1) และคงขอบเขต JFET ตามใบงาน (ไม่ทำ MOSFET) |

## 3. สิ่งที่ฉันคิดเองก่อน AI (สรุป)

- อยากเห็น **ความเชื่อมโยงระหว่างสนามไฟฟ้า V<sub>GS</sub> กับความกว้าง channel** ไม่ใช่แค่สูตร
- อยากเห็น **3 สถานะ** (`VGS=0`, `VGS<0`, `VGS=VP`) **พร้อมกัน** และสลับดูได้
- อยากให้กราฟ **ID–VDS** วาง **ข้างกัน ไม่ทับซ้อน**
- กังวลเรื่อง **ช่วงที่ทำงาน/ไม่ทำงาน** จึงต้องการ warning
- กังวลเรื่อง **หน่วย** (mA กับ kΩ)

## 4. ข้อเสนอของ AI ที่ฉันรับ / ปฏิเสธ

| ข้อเสนอ | ผล | เหตุผลของฉัน |
|---|---|---|
| ใช้ piecewise model (ohmic + saturation) + เส้น `VDS,sat` | **รับ** | กราฟจะถูกต้องและเห็นเขตการทำงานจริง |
| เตือนเมื่อ `VGS = VP` (cutoff) | **รับ** | ตรงกับข้อกังวลเรื่องช่วงที่ไม่ทำงาน |
| ต้องมีกราฟ ID–VGS + Q-point เพิ่มจาก ID–VDS | **รับ** | ใบงานให้คะแนนส่วน Transfer + Self-Bias โดยตรง |
| ทำเว็บแอนิเมชัน electron ก่อน | **ปฏิเสธ** | ไม่ใช่ Python, เกินเวลา, ไม่ตรง scope JFET |
| ทำโปรเจกต์ diode แทน | **ปฏิเสธ** | ใบงานกำหนด N-channel JFET และ rubric ผูกกับ JFET |

## 5. เหตุผลการออกแบบ (Design Rationale)

| การตัดสินใจ | ทางเลือกอื่น | ทำไมเลือกแบบนี้ |
|---|---|---|
| Python CLI + matplotlib | Jupyter+widgets, เว็บ | ตรงข้อกำหนด "Python program" ของใบงาน, รันซ้ำได้ด้วยคำสั่งเดียว, ไม่ต้องติดตั้งเพิ่ม |
| แยก `jfet_model.py` / `self_bias.py` / `plots.py` | ไฟล์เดียว | ตรวจสมการทีละส่วนและเขียน validation ได้ตรงจุด |
| Bisection บน `[0, min(IDSS, |VP|/RS)]` | แก้สมการกำลังสอง | กำลังสองมีสองราก; bracket นี้บังคับให้รากอยู่ใน `VP ≤ VGS ≤ 0` |
| ใช้ mA, kΩ, V | SI | ตัวเลขอ่านง่ายและลดโอกาสแปลงหน่วยผิด; ระบุหน่วยทุก output |

## 6. คำสั่งที่จะใช้กับ AI ในขั้นถัดไป (บันทึกไว้ล่วงหน้า)

```text
Read my approved docs/design.md and implement ONLY the JFET transfer part first.
Use ID = IDSS * (1 - VGS/VP)^2 in the valid range VP <= VGS <= 0,
with VP < 0 for an N-channel JFET. Treat VGS <= VP as cutoff and reject
invalid parameters. Generate data using a loop or array and plot
ID (mA) vs VGS (V) with clearly labeled units.
Show the exact command to run the Python code and the actual output.
Keep the code small and explain each function's inputs and outputs.
```

```text
Continue my NEW JFET project. Add N-channel JFET self-bias analysis.
Input: VDD, RD, RS, IDSS and VP (negative).
Gate is grounded, IG is approximately zero. Use VGS = -ID*RS.
Solve for the physically valid root: VP <= VGS <= 0.
Compute IDQ, VGSQ, VDSQ, and check VDS >= VGS - VP.
If saturation-model assumptions fail, show WARNING (not false success).
Explain units and show the exact run command. Do not add a web app.
```

## 7. หมายเหตุความซื่อสัตย์

- `Before AI` ใน `docs/ideas.md` มาจากคำอธิบายของฉันเองในบทสนทนาก่อน AI เสนอแบบจำลอง
- ตัวเลขใน Acceptance Criteria เป็นค่าที่ **ฉันจะต้องคำนวณมือตรวจซ้ำ** ใน `docs/validation.md`
- ไม่มีการคัดลอกโค้ดจาก repository BJT เดิม

---

## 8. สรุปภาพรวมการออกแบบและการตรวจสอบ (เชื่อมโยงทุกไฟล์ใน `docs/`)

| เอกสาร | สิ่งที่กำหนด / ผลที่สรุปได้ | สถานะ |
|---|---|---|
| [`docs/ideas.md`](ideas.md) | แยก `Before AI` (JFET 3 สถานะ, กราฟข้างกัน, warning, หน่วย, ยกเลิก diode) กับ `AI Review` 5 ข้อ | ครบถ้วน |
| [`docs/design.md`](design.md) | อนุมัติแล้ว (`APPROVED 15 ธ.ค. 2026`): หน่วย `mA, kΩ, V`, `FR-01`–`FR-09`, `NFR-01`–`NFR-05`, `AC-01`–`AC-07`, Mermaid Data Flow, แยก 4 โมดูล (`jfet_model`, `self_bias`, `plots`, `main`), ใช้ Bisection บน `[0, min(IDSS, |VP|/RS)]`, เพิ่ม probe mode และ static `outputs/report.html` | ครบถ้วน |
| [`docs/validation.md`](validation.md) | รัน `py -m unittest discover -s tests -t .` ผ่าน **37 tests** และตรวจเทียบคำนวณมือ **9 กรณี (`J1`–`J9`)** ผ่านทั้งหมด (`PASS`) ทั้ง saturation, cutoff, ohmic, self-bias ปกติ/ohmic warning และ input error (`exit code 2`) | ครบถ้วน |
| [`docs/checklist.md`](checklist.md) | Step 0–8 ครบ: commit `lab5: jfet design and verification` + push ขึ้น `origin/main` แล้ว เหลือส่ง GitHub URL และ Commit SHA ใน Moodle | รอส่ง URL/SHA ใน Moodle |

---

## 9. Lab 06 — FET Bias & Q-Point Analyzer (ต่อยอดจาก Lab 05)

### 9.1 ลำดับเหตุการณ์และคำสั่งที่ใช้จริง

| # | สิ่งที่ผู้ใช้ต้องการ/คิดเอง | คำสั่ง/โจทย์ที่ส่งให้ AI (สรุป) | AI ทำอะไร | ผล/การตัดสินใจ |
|---|---|---|---|---|
| 11 | ต้องการต่อยอด repo `lab5` เป็น Analyzer ครบ 3 ตระกูล FET ตามใบงาน Lab 06 (EE01–EE09, กราฟ, warning, validation, README, AI log) | แนบใบงาน `Lab06_FET_AI_Development_2-2569.html` + repo `https://github.com/Nitipoom2549/lab5` และระบุ requirement ครบ (UI static HTML+vanilla JS เปิด `file://` ได้, self-check, หลักฐาน 5 ด้าน ฯลฯ) | เปิด repo, อ่านใบงาน, แปลงเป็น `.superpowers/lab06.txt`, ตรวจโครงสร้าง/แบบทดสอบ Lab 05 เดิม, วางแผนแยกหน้าใหม่ไม่กระทบ Lab 05 | รับแผน: สร้าง `src/fet_bias.py`, `src/fet_page.py`, `outputs/fet_analyzer.html`; คง Lab 05 เดิมไว้ทั้งหมด |
| 12 | ต้องการความถูกต้องทางวิศวกรรมก่อนทำ UI | (ตามแผนงาน) "เขียน tests ก่อน implementation" | สร้าง `tests/test_fet_bias.py` (22 tests) และ `tests/test_fet_page.py` (6 tests) ก่อน แล้วรันให้ FAIL (`ModuleNotFoundError`) | ยืนยัน TDD: tests แดงก่อน, ค่อยสร้างโค้ดให้เขียว |
| 13 | ต้องการให้สมการ/การเลือกราก/สถานะตรงใบงาน | (ตาม tests) "สร้าง model `src/fet_bias.py`" | ทำ Shockley (`IDSS, VP`) สำหรับ JFET/d-MOSFET, Square-law (`K, VT`) สำหรับ e-MOSFET, 4 bias relations, bisection ในช่วง physical root, node voltages, region/status, sensitivity, limits | ผ่าน 22 tests; แก้ค่า test d-MOSFET ให้ใช้ `RD=0.5` ตามใบงาน; แก้ error print เป็น ASCII กัน console cp874 พัง |
| 14 | ต้องการ web UI ที่เปิดจาก `file://` ได้จริงและไม่หลอกผล | (ตาม requirement) "สร้างหน้าเว็บ + self-check จาก Python" | สร้าง `src/fet_page_js.py` (solver JS คู่ขนาน, UI, SVG circuit, canvas 2 กราฟ, self-check), `src/fet_page.py` (HTML/CSS template + ฝัง `PRESETS`/`SELF_CHECK` จาก Python), เชื่อม `src/main.py` | ผ่าน 6 tests; `outputs/fet_analyzer.html` ถูก generate และตรวจว่าไม่มี external resource |
| 15 | ต้องการเห็นการทำงานจริงในเบราว์เซอร์ | "ตรวจในเบราว์เซอร์ทุก EE01–EE09, warning/cutoff/invalid, sensitivity, console error" | เปิด `outputs/fet_analyzer.html` ด้วย Chromium ผ่าน browser tool; วน preset EE01–EE09, เปลี่ยนชนิด/ไบอัส, slider/number, reset, ป้อน invalid; ตรวจ self-check และ console | พบว่าได้ `9/9 + 3/3 + 3/3 PASS`, Q ตรงทุกกรณี, `console error = 0`; ปรับ `VDS,sat` ใน Cutoff เป็น 0 V และล้าง stale labels ตอน invalid แล้วตรวจซ้ำ |
| 16 | ต้องการหลักฐานครบ 5 ด้านตามใบงาน | "บันทึก validation, README, AI log, ภาพหลักฐาน" | เขียน `docs/lab06-design.md`, `docs/lab06-validation.md` (Coverage, Equation Consistency 4 ตัวอย่าง, Graphical Q-point, Sensitivity, Model Limits), อัปเดต `README.md`, `docs/ai-log.md`, เก็บภาพ `docs/evidence/*.png` | เอกสารและหลักฐานตรงกับผลรันจริง; `py -m unittest discover -s tests -t .` → **74 tests OK** |
| 17 | ต้องการให้ตรวจและตัดคะแนนตาม Rubric ใบงานก่อนส่ง | "ตรวจแล้วตัดคะแนนจากเกณฑ์ที่ส่งให้" | ตรวจตาม Rubric 10 คะแนน + code review พบ 3 ประเด็นหลัก: (1) กราฟ Transfer หาย Q/Bias line เมื่อ Shockley cutoff `VGSQ < VP`; (2) คำอธิบาย S1/Q&A บอก RS ทำให้เส้น "ชันขึ้น" และบอกสาเหตุ VDS เพิ่มผิด; (3) เอกสารอ้างว่าไม่แสดง PASS เมื่อ self-check FAIL แต่ยังไม่ implement | ประเมินได้ 8.8/10; แก้ `xMin` ให้รวม `VGSQ − 0.25`, แก้คำอธิบายเป็น "แบนลง" + `ID(RD+RS)` 6.00→4.88 V, implement PASS gate ด้วย `lastSelfCheck.allPass`, คง bias เมื่อเปลี่ยนชนิด FET, แก้ลูกศร body MOSFET, เพิ่ม headless-browser test (Chrome/Edge) และอัปเดตเอกสาร/ภาพหลักฐาน; `75 tests OK` |

### 9.2 การตัดสินใจออกแบบสำคัญของ Lab 06

| การตัดสินใจ | ทางเลือกอื่น | เหตุผลที่เลือก |
|---|---|---|
| ใช้ bisection บน bracket ทางฟิสิกส์แทนการแก้ quadratic ด้วยสูตร | แก้ quadratic โดยตรง | กันการเลือกรากผิด (เช่น EE03/EE06/EE08/EE09 มีรากที่หลุดช่วง `VGS` หรือไม่ conducting) และใช้โค้ดเดียวกันได้ทุก topology |
| JFET จำกัด `VGS ≤ 0`, d-MOSFET อนุญาต `VGS > 0`, e-MOSFET ใช้ `VGS > VT` | ใช้ Shockley กับทุกตัว | ตรงใบงาน EE04/EE07 และไม่ประกาศ PASS ผิดเมื่อ JFET ถูกไบอัส VGS บวก |
| แยกกราฟ Transfer×Bias (แกน VGS–ID) และ Drain Load Line (แกน VDS–ID) | วาด Shockley กับ Drain Load Line บนแกนเดียวกัน | เป็นคนละตัวแปร/คนละแกน ตาม ER-04 และตัวอย่างในใบงาน |
| ฝัง Expected จาก Python ไว้ในหน้าเว็บ แล้วให้ JS คำนวณ Actual ใหม่ | ใช้ค่า static ในตาราง | เป็น self-check ข้าม implementation จริง และทดสอบ artifact consistency ได้ |
| คง Lab 05 เดิมไว้และเพิ่ม `fet_analyzer.html` แยก | แก้ `interactive.html` เดิมเป็น Lab 06 | ไม่ทำให้งาน Lab 05 และ tests เดิมพัง; ผู้ใช้เปิดดูได้ทั้งสอง lab |
| Cutoff แสดง `VDS,sat = 0 V` และอธิบายว่าไม่มี channel | แสดงค่าติดลบจาก `VGSQ − VT` | ค่าติดลบทำให้สับสนและไม่มีความหมายทางวิศวกรรมใน Cutoff |
| Invalid ล้างผล Q-point เดิมเป็น `—` และปิดกราฟ | คงค่าเดิมไว้ | ตรง ER-02: ห้ามแสดงค่าเดิมหรือประกาศ PASS ผิด |

### 9.3 ผลการตรวจ Lab 06

- `py -m unittest discover -s tests -t . -v` → **75 tests OK** (Lab 05 เดิม 46 + Lab 06 29) รวม headless-browser test ที่รัน JavaScript จริง
- `py src/main.py` → สร้าง output เดิมครบ + `outputs/fet_analyzer.html` (output เดิมของ Lab 05 ไม่เปลี่ยน)
- เบราว์เซอร์ (`file://`): self-check `Coverage EE01–EE09: 9/9 PASS · Model limits: 3/3 PASS · Sensitivity: 3/3 PASS`; `console error = 0`
- หลักฐานภาพ: `docs/evidence/lab06-ee03-overview.png`, `lab06-ee06-graphs.png`, `lab06-ee09-graphs.png`, `lab06-ee01-cutoff-graphs.png`
- รายละเอียดสมการ/ตารางตรวจทั้งหมดอยู่ใน [`docs/lab06-validation.md`](lab06-validation.md) และ [`docs/lab06-design.md`](lab06-design.md)

### 9.4 หมายเหตุความซื่อสัตย์

- ค่าตัวเลขทั้งหมดในเอกสาร Lab 06 มาจากการรัน `src/fet_bias.py`/`src/fet_page.py` และการทดสอบในเบราว์เซอร์จริง ไม่ได้คัดลอกจากตัวอย่างในใบงานโดยไม่ตรวจ
- ค่าที่ใบงานไม่ได้กำหนด (EE01, EE05) ถูกเลือกและอธิบายเหตุผลไว้ใน README และ `docs/lab06-design.md` §7
- ข้อจำกัด (DC อุดมคติ, ไม่คำนวณ Q ใหม่แบบ piecewise ใน Ohmic, Feedback Source grounded) ถูกระบุไว้ใน README และ validation แทนการซ่อน
- การแก้ไขหลัง self-review (แถว 17): ระบุชัดว่าจุดที่พบก่อนแก้คือกราฟ Shockley cutoff หลุดขอบ, คำอธิบายทิศทาง RS ผิด และ PASS gate ยังไม่ implement; หลังแก้ได้ตรวจซ้ำในเบราว์เซอร์และ headless test แล้ว (ดู `docs/lab06-validation.md` §4, §5, §7)
