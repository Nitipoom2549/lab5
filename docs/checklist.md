# Lab 05 — JFET Project: Checklist การทำงาน

> เอกสารนี้เป็น checklist ของ Lab 05 · สำหรับ Lab 06 (FET Bias & Q-Point Analyzer) ดู [`lab06-design.md`](lab06-design.md), [`lab06-validation.md`](lab06-validation.md) และ [`ai-log.md`](ai-log.md) §9

> อ้างอิงใบงาน: `Lab05_JFET_Project_Design_2-2569.html` (ENG29 2121, ภาค 2/2569)
> งานเดี่ยว · 1 คน = 1 โครงงาน = 1 GitHub Repository · 180 นาที · คะแนน 10
> Scope: N-channel JFET, Shockley transfer characteristic, DC self-bias, Python CLI/Notebook
> **ห้าม** ใช้ repo BJT เดิมส่งงานนี้

---

## 0. สถานะ environment (ตรวจจริงเมื่อ 15 ธ.ค. 2026)

| รายการ | สถานะ | หมายเหตุ |
|---|---|---|
| Git | ✅ 2.56.0 | ใช้ได้ |
| GitHub auth | ✅ | credential manager ผูกกับบัญชี `Nitipoom2549` |
| Remote ของ repo นี้ | ✅ | `origin` → https://github.com/Nitipoom2549/lab5 (branch `main`) |
| Python | ⚠️ ใช้ `py` | `python`/`python3` เป็น Store alias ที่พัง — ต้องเรียก `py` (Python 3.14.2) |
| pip | ✅ 25.3 | `py -m pip` |
| matplotlib | ✅ 3.11.2 (`--user`) | ติดตั้งแล้วและ import ผ่าน |
| gh CLI | ❌ ไม่มี | ไม่จำเป็น ใช้ git push ผ่าน credential manager ได้ |
| Superpowers skills | ✅ ติดตั้งแล้ว | plugin `superpowers@git+https://github.com/obra/superpowers.git` (active, commit 522986d) |

คำสั่งที่ใช้ได้บนเครื่องนี้:
```powershell
py --version
py -m pip install matplotlib
py -c "import matplotlib; print(matplotlib.__version__)"
```

---

## 1. Skills ที่ใบงานต้องใช้ (เรียนรู้ก่อนลงมือ)

| Skill (ID ที่เรียกใช้) | ใช้ตอนไหน | ต้องได้อะไร | สถานะ |
|---|---|---|---|
| **brainstorming** | Step 2 หลังเขียน `Before AI` | AI ถาม–ท้วงช่องว่าง; เราตัดสินใจรับ/ปฏิเสธพร้อมเหตุผล | ✅ พร้อมใช้ |
| **diagram-design** | Step 4 มี requirements แล้ว | Data flow Input → Validate → Transfer/Self-Bias → Result+Plot | ❌ ไม่มีในชุด superpowers → ใช้ Mermaid แทน |
| **writing-plans** | หลังอนุมัติ design | แผนงานย่อย: Transfer ก่อน แล้วค่อย Self-Bias | ✅ พร้อมใช้ |
| **verification-before-completion** | ก่อนบอกว่าเสร็จ | มีผลรันจริง + หลักฐาน PASS/FAIL | ✅ พร้อมใช้ |

> วิธีเรียกใช้: `use skill tool to load brainstorming` (หรือพิมพ์ `@brainstorming`)
> ที่ติดตั้งแล้ว: brainstorming, writing-plans, verification-before-completion, executing-plans,
> test-driven-development, systematic-debugging, requesting-code-review, receiving-code-review,
> dispatching-parallel-agents, subagent-driven-development, finishing-a-development-branch,
> using-git-worktrees, writing-skills, diagnosing-superpowers
> หมายเหตุ: OpenCode โหลด skill จาก plugin โดยตรง ไม่ต้องมีโฟลเดอร์ใน `~/.config/opencode/skills`
> ถ้าต้องการเขียน skill เอง: `~/.config/opencode/skills/<id>/SKILL.md` หรือ `.opencode/skills/<id>/SKILL.md`

---

## 2. Checklist ตาม Step (ทำตามลำดับ)

### Step 0 — เตรียมโปรเจกต์ (0 นาที ก่อนเริ่ม)
- [x] ตัดสินใจชื่อ repo/โปรเจกต์: ใบงานตัวอย่างใช้ `jfet-analyzer`; repo ที่เชื่อมไว้ชื่อ `lab5` (ใช้ได้ ถ้า README ระบุชัดว่าเป็น JFET Analyzer)
- [x] ตรวจ `py --version` และ `git --version` ผ่าน
- [x] ติดตั้ง matplotlib: `py -m pip install matplotlib` แล้ว import ผ่าน
- [x] `git status` ใน `C:\Users\b6809195\Documents\GitHub\lab5` ทำงาน (ไม่ขึ้น "not a git repository")
- **หลักฐาน:** ภาพ/ข้อความผลรันคำสั่ง

### Step 1 — คิดโจทย์เองก่อน AI (0–25 นาที)
- [x] สร้าง `docs/ideas.md` หัวข้อ **Before AI**
- [x] เขียนเองอย่างน้อย 5 ประเด็น: ผู้ใช้, ปัญหา, Inputs, Outputs, ข้อควรระวังทางวิศวกรรม
- [x] ตั้งชื่อโปรเจกต์ + Problem Statement 2–3 ประโยค
- [x] ระบุ Minimum Features ที่จะทำวันนี้
- [x] ระบุ Out-of-Scope + เหตุผล
- **ตรวจผ่าน:** อธิบายไอเดียและ scope ได้โดยไม่ต้องอ่านคำตอบ AI
- ⚠️ ห้ามให้ AI คิดโจทย์หรือเขียนโค้ดในขั้นนี้

### Step 2 — AI Review (25–50 นาที)
- [x] เปิด OpenCode ที่โฟลเดอร์โปรเจกต์
- [x] ส่ง prompt ในใบงาน (brainstorming as reviewer) โดย paste `Before AI`
- [x] ตอบคำถาม AI ทีละข้อ (AI ถาม ไม่ใช่ AI สรุปแทน)
- [x] เติมหัวข้อ **AI Review** ใน `docs/ideas.md` ≥ 2 ข้อ
- [x] ระบุเหตุผลที่ **ยอมรับ/ปฏิเสธ** ข้อเสนอ AI แต่ละข้อ
- **ตรวจผ่าน:** มี AI Review ≥ 2 ข้อ + เหตุผลของเรา
- **ห้าม:** ให้ AI เขียน code ก่อนอนุมัติ design

### Step 3 — Requirements (50–70 นาที)
สร้าง `docs/design.md` ด้วยคำของเราเอง:
- [x] Problem Statement (ผู้ใช้/ปัญหา/ประโยชน์)
- [x] Functional Requirements ≥ 3 ข้อ (ระบุ Input/Output ทุกข้อ)
- [x] Non-functional Requirements ≥ 2 ข้อ (เช่น หน่วยชัด, กันค่าผิด, รันซ้ำได้)
- [x] Acceptance Criteria ≥ 4 กรณี (Input → Expected Behavior)
- [x] Out-of-Scope
- [x] Input/Output Contract ครบ: `IDSS`, `VP`, `VGS`, `VDD`, `RD`, `RS`
- [x] ระบุหน่วยทั้งระบบ: SI (A, Ω, V) **หรือ** (mA, kΩ, V) — ห้ามผสม
- [x] ระบุกรณีที่ให้คำตอบไม่ได้อย่างน่าเชื่อถือ (เช่น VP ≥ 0, VGS > 0, นอก saturation)
- **ตรวจผ่าน:** FR ≥ 3, NFR ≥ 2, AC ≥ 4, หน่วยครบ

### Step 4 — Architecture (70–85 นาที)
- [x] วาด Data Flow Diagram (diagram-design / Mermaid) ครอบ: Input → Validate → Transfer Model → Self-Bias Solver → Result + Plot → Warning
- [x] ฝัง diagram + คำอธิบายหน้าที่แต่ละโมดูล ลง `docs/design.md`
- [x] เขียน `Design reviewed and approved by me` + เหตุผลที่เลือกโครงสร้างนี้
- [x] ระบุได้ว่า function ไหนคำนวณ Transfer/Self-Bias รับอะไร คืนอะไร
- **ตรวจผ่าน:** ชี้ path ของข้อมูลได้ครบทุกช่วง

### Step 5 — Transfer Model (85–130 นาที)
- [x] ให้ AI สร้าง **เฉพาะ** Transfer model ก่อน (ไม่ให้สร้างทุกอย่างพร้อมกัน)
- [x] ใช้ `ID = IDSS·(1 − VGS/VP)²` เฉพาะช่วง `VP ≤ VGS ≤ 0` (VP < 0)
- [x] `VGS ≤ VP` → cutoff (กระแส ≈ 0); `VGS > 0` หรือ VP ≥ 0 → reject/แจ้งนอกขอบเขต
- [x] สร้างชุดข้อมูลด้วย loop/array
- [x] Plot `ID (mA)` vs `VGS (V)` พร้อมชื่อแกน + หน่วย + ชื่อกราฟ
- [x] รันจริงด้วย `IDSS = 8 mA`, `VP = −4 V`
- [x] เปลี่ยน `IDSS` แล้วรันใหม่ → กราฟต้องเปลี่ยนจริง
- **หลักฐาน:** คำสั่งรัน + ผลรัน/ภาพกราฟ `outputs/transfer_curve.png`

### Step 6 — Self-Bias Q-Point (130–160 นาที)
- [x] เพิ่ม Self-Bias Solver: รับ `VDD, RD, RS, IDSS, VP`
- [x] ใช้ `VG ≈ 0`, `VGS = −ID·RS`, IG ≈ 0
- [x] แก้สมการด้วยวิธีที่อธิบายได้ (bisection/iterative)
- [x] **เลือก physical root** `VP ≤ VGS ≤ 0` — ไม่เลือก root จากสมการกำลังสองโดยไม่ตรวจช่วง
- [x] คำนวณ `IDQ, VGSQ, VDSQ` และตรวจ `VDS ≥ VGS − VP`
- [x] ถ้าไม่ผ่านเงื่อนไข → แสดง **WARNING / Model not applicable** (ไม่ใช่ success ปลอม)
- [x] รันด้วย `VDD = 15 V, RD = 2 kΩ, RS = 1 kΩ, IDSS = 8 mA, VP = −4 V` และจดค่าที่ได้
- [x] เปลี่ยน `VDD = 6 V` → ต้องมี warning ที่เหมาะสม
- **ตรวจผ่าน:** ผลเปลี่ยนตาม input และกรณี VDD ต่ำมี warning จริง

### Step 7 — Verification (160–170 นาที)
สร้าง `docs/validation.md` ตาราง `Case | Input | Expected | Observed | PASS/FAIL` อย่างน้อย 4 เคส (แนะนำ J1, J3, J4, J5):
- [x] J1: `IDSS=8 mA, VP=−4 V, VGS=0` → ID = IDSS
- [x] J2: `VGS = VP` → กระแสใกล้ 0 (cutoff)
- [x] J3: `VGS = −2 V` → คำนวณมือด้วย Shockley แล้วเทียบโปรแกรม
- [x] J4: `VDD=15, RD=2k, RS=1k, IDSS=8m, VP=−4` → Q-point + ตรวจ `VGS=−ID·RS`, `VDS`, region
- [x] J5: เปลี่ยน `VDD=6 V` → ตรวจว่า Shockley ใช้ได้ไหม + warning
- [x] J6 (เสริม): `VP ≥ 0` หรือ `VGS > 0` → validation error ที่เหมาะสม
- [x] แสดงการแทนค่าสมการมือ ≥ 1 เคส Transfer + 1 เคส Self-Bias
- [x] อธิบายว่าเลือกราก physical อย่างไร
- [x] ถ้า FAIL → แก้แล้วรันใหม่ (ห้ามใช้กราฟที่ AI วาดแทนผลคำนวณ)
- **ตรวจผ่าน:** ≥ 4 แถว มี Expected/Observed/PASS-FAIL ตามผลจริง

### Step 8 — README + Commit + Push + ส่ง Moodle (170–180 นาที)
- [x] `README.md`: วิธีติดตั้ง, คำสั่งรัน, ตัวอย่าง Input และ Output จริง
- [x] ตรวจโครงสร้างไฟล์ครบ (README, `src/`, `docs/ideas.md`, `docs/design.md`, `docs/validation.md`, `outputs/`)
- [x] `git status` → `git add .` → `git commit -m "lab5: jfet design and verification"`
- [x] `git rev-parse HEAD` เก็บ SHA
- [x] `git remote -v` ตรวจ origin (มีแล้ว: `Nitipoom2549/lab5`)
- [x] `git push -u origin main`
- [x] เปิด URL GitHub ดูว่าไฟล์ครบจริง
- [ ] ส่ง **GitHub URL + Commit SHA** ใน Moodle (ผู้ส่งทำขั้นสุดท้ายนี้เอง)
- **ตรวจผ่าน:** repo เปิดได้ มีเอกสาร/โค้ด/กราฟครบ และส่ง SHA แล้ว

---

## 3. Submission Checklist (คัดจากใบงาน)

- [x] New Git repository + README
- [x] `docs/ideas.md` (Student idea → AI review)
- [x] `docs/design.md` + Architecture Diagram
- [x] Working Transfer Model + Self-Bias PoC
- [x] Transfer Curve มีแกนและหน่วยครบ
- [x] `docs/validation.md` อย่างน้อย 4 Cases
- [ ] GitHub URL + Commit SHA

## 4. ทบทวนตัวเองก่อนส่ง
1. ข้อเสนอใดของโปรเจกต์ที่เราคิดเองก่อนใช้ AI?
2. ฟังก์ชัน Python ใดรับพารามิเตอร์ JFET และคืนผลอะไร?
3. เพราะเหตุใดจึงใช้สมการ Shockley ไม่ได้ในทุกสภาวะ?
4. รู้ได้อย่างไรว่าคำตอบ Self-Bias เป็น Physical Root?
5. Acceptance Criteria ข้อไหนตรวจได้จากหลักฐานใด?

## 5. Rubric (10 คะแนน) → หลักฐานที่ต้องมี

| เกณฑ์ | คะแนน | หลักฐาน |
|---|---|---|
| Individual Brainstorm + Scope/Requirements | 2 | `ideas.md` Before AI + `design.md` FR/NFR/AC |
| Architecture / Data Contract | 2 | diagram + ตารางหน่วย + module จริงตรงกัน |
| Working Python Transfer + Self-Bias | 3 | รันได้ + กราฟ + Q-point + warning |
| Engineering Verification | 2 | `validation.md` ≥ 4 cases + คำนวณมือ + region check |
| GitHub / README / Reproducibility | 1 | repo ใหม่ + README รันซ้ำได้ + SHA |

## 6. ลำดับงานที่แนะนำ (ครั้งถัดไป)
1. ติดตั้ง matplotlib (`py -m pip install matplotlib`)
2. เขียน `docs/ideas.md` ส่วน Before AI **ด้วยตัวเอง** (ห้ามใช้ AI ช่วยคิด)
3. ใช้ AI review → เติม AI Review
4. เขียน `docs/design.md` + diagram + อนุมัติ
5. สร้าง Transfer model → รัน → เก็บกราฟ
6. เพิ่ม Self-Bias → รัน J4/J5
7. ทำ `validation.md` → commit → push → ส่ง Moodle

---

## 7. สถานะล่าสุด (15 ธ.ค. 2026)

| Step | สถานะ | หลักฐาน |
|---|---|---|
| 0 Setup | ✅ | `py` 3.14.2, matplotlib 3.11.2 (ติดตั้งแบบ `--user`), repo `lab5` |
| 1 Before AI | ✅ | `docs/ideas.md` |
| 2 AI Review | ✅ | `docs/ideas.md` (5 ข้อ) + `docs/ai-log.md` |
| 3 Requirements | ✅ | `docs/design.md` (FR 9, NFR 5, AC 7) |
| 4 Architecture | ✅ | Mermaid + module table + อนุมัติแล้ว |
| 5 Transfer Model | ✅ | `src/jfet_model.py` + `outputs/transfer_curve.png` |
| 6 Self-Bias | ✅ | `src/self_bias.py` + warning J5 |
| 7 Verification | ✅ | `docs/validation.md` 9 cases PASS + `outputs/report.html` + `outputs/interactive.html` (self-check 7/7) |
| 8 Commit/Push/Moodle | ✅ / ⬜ | commit + push ขึ้น `origin/main` สำเร็จ (SHA ดูด้วย `git rev-parse HEAD`) · รอส่ง URL/SHA ใน Moodle |

ผลทดสอบ: `py -m unittest discover -s tests -t .` → 46 tests OK (test เขียนไฟล์ลง tempdir ไม่ทับ `outputs/`)
