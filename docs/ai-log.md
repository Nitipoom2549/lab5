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
