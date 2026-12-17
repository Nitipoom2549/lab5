"""Matplotlib figures for the JFET analyzer (Thai labels + EN symbols)."""

import json
import os
from html import escape

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
from matplotlib import font_manager, rcParams
from matplotlib.patches import FancyArrowPatch, Rectangle

from src.jfet_model import output_curve, transfer_current

_FONT_CANDIDATES = ("Tahoma", "Leelawadee UI", "DejaVu Sans")
_MODE_ORDER = ("vgs0", "vgsneg", "cutoff")


def configure_font() -> None:
    """Pick the first installed Thai-capable font and fix the minus sign."""
    available = {font.name for font in font_manager.fontManager.ttflist}
    chosen = _FONT_CANDIDATES[-1]
    for name in _FONT_CANDIDATES:
        if name in available:
            chosen = name
            break
    rcParams["font.family"] = chosen
    rcParams["axes.unicode_minus"] = False
    if chosen == "DejaVu Sans":
        print("WARNING: no Thai-capable font found; Thai labels may render as boxes")


def _mode_title(mode: str, vgs_v: float) -> str:
    if mode == "vgs0":
        return "โหมด VGS = 0 V"
    if mode == "vgsneg":
        return f"โหมด VGS = {vgs_v:g} V (< 0)"
    if mode == "cutoff":
        return f"โหมด VGS = VP ({vgs_v:g} V)"
    return f"โหมด VGS = {vgs_v:g} V"


def plot_output_curves(
    idss_ma: float,
    vp_v: float,
    modes: dict[str, float],
    vds_max_v: float,
    out_path: str,
) -> str:
    """Draw ID-VDS curves side by side (one subplot per mode)."""
    configure_font()
    selected = [(mode, modes[mode]) for mode in _MODE_ORDER if mode in modes]
    if not selected:
        selected = [(mode, vgs) for mode, vgs in modes.items()]

    count = len(selected)
    fig, axes = plt.subplots(
        1, count, figsize=(5.0 * count, 4.8), sharey=True, squeeze=False
    )
    axes = axes[0]

    for ax, (mode, vgs_v) in zip(axes, selected):
        vds_values, id_values = output_curve(idss_ma, vp_v, vgs_v, vds_max_v)
        vov = vgs_v - vp_v

        if vov > 0:
            ax.axvspan(0, min(vov, vds_max_v), color="#e3f2ec", label="เขต Ohmic")
            if vov < vds_max_v:
                ax.axvspan(vov, vds_max_v, color="#eef3fb", label="เขต Saturation")
                ax.axvline(vov, color="#a65a2c", linestyle="--", linewidth=1.2)
                ax.annotate(
                    f"VDS,sat = {vov:.2f} V",
                    xy=(vov, idss_ma * 0.15),
                    xytext=(vov + 0.35, idss_ma * 0.3),
                    fontsize=8,
                    color="#815025",
                )
            else:
                ax.text(
                    0.5,
                    0.72,
                    f"VDS,sat = {vov:.2f} V (เกินช่วงแกน VDS,max)",
                    transform=ax.transAxes,
                    ha="center",
                    fontsize=8,
                    color="#815025",
                )

        ax.plot(vds_values, id_values, color="#07766e", linewidth=2.2, label="ID")
        ax.set_title(_mode_title(mode, vgs_v), fontsize=11)
        ax.set_xlabel("VDS (V)")
        ax.set_xlim(0, vds_max_v)
        ax.set_ylim(0, idss_ma * 1.15)
        ax.grid(True, alpha=0.3)

        if mode == "cutoff" or vgs_v <= vp_v:
            ax.text(
                0.5,
                0.55,
                "Cutoff — ไม่มีกระแส\nใช้ขยายสัญญาณไม่ได้",
                transform=ax.transAxes,
                ha="center",
                va="center",
                fontsize=10,
                color="#a65a2c",
                bbox={"boxstyle": "round", "facecolor": "#fff4ea", "edgecolor": "#a65a2c"},
            )
        else:
            ax.legend(fontsize=7.5, loc="lower right")

    axes[0].set_ylabel("ID (mA)")
    fig.suptitle(
        f"คุณลักษณะขาออก ID–VDS ของ N-channel JFET (IDSS = {idss_ma:g} mA, VP = {vp_v:g} V)",
        fontsize=12,
    )
    fig.tight_layout()
    _save(fig, out_path)
    return out_path


def plot_transfer(
    idss_ma: float,
    vp_v: float,
    q: dict | None,
    out_path: str,
    vgs_neg_v: float | None = None,
) -> str:
    """Draw the Shockley transfer curve ID-VGS with mode and Q markers."""
    configure_font()
    samples = 240
    vgs_values = [vp_v + (0.0 - vp_v) * i / (samples - 1) for i in range(samples)]
    id_values = [transfer_current(idss_ma, vp_v, vgs) for vgs in vgs_values]

    fig, ax = plt.subplots(figsize=(6.4, 4.8))
    ax.plot(vgs_values, id_values, color="#07766e", linewidth=2.4, label="Shockley")
    ax.axhline(idss_ma, color="#94b7c8", linestyle=":", linewidth=1)
    ax.axvline(vp_v, color="#94b7c8", linestyle=":", linewidth=1)
    ax.text(vp_v + 0.25, idss_ma * 1.02, f"IDSS = {idss_ma:g} mA", fontsize=8, color="#486275")
    ax.text(vp_v + 0.05, idss_ma * 0.45, f"VP = {vp_v:g} V", fontsize=8, color="#486275")

    vgs_neg = vp_v / 2 if vgs_neg_v is None else vgs_neg_v
    markers = [("VGS = 0", 0.0), ("VGS < 0", vgs_neg), ("VGS = VP", vp_v)]
    for label, vgs in markers:
        ax.plot(
            [vgs],
            [transfer_current(idss_ma, vp_v, vgs)],
            "o",
            markersize=6,
            markeredgecolor="white",
            zorder=4,
            label=label,
        )

    if q is not None:
        ax.plot([q["vgsq_v"]], [q["idq_ma"]], "*", markersize=14, color="#a65a2c", zorder=3, label="Q-point")
        ax.annotate(
            f"Q: {q['idq_ma']:.2f} mA, {q['vgsq_v']:.2f} V",
            xy=(q["vgsq_v"], q["idq_ma"]),
            xytext=(q["vgsq_v"] + 0.25, q["idq_ma"] + idss_ma * 0.08),
            fontsize=8,
            color="#815025",
        )

    ax.set_xlabel("VGS (V)")
    ax.set_ylabel("ID (mA)")
    ax.set_title("Transfer Characteristic ID–VGS (Shockley)")
    ax.set_xlim(vp_v - 0.3, 0.3)
    ax.set_ylim(0, idss_ma * 1.1)
    ax.grid(True, alpha=0.3)
    ax.legend(fontsize=8, loc="lower right")
    fig.tight_layout()
    _save(fig, out_path)
    return out_path


def plot_device_states(
    idss_ma: float,
    vp_v: float,
    modes: dict[str, float],
    out_path: str,
) -> str:
    """Sketch the channel/depletion width for the three bias modes."""
    configure_font()
    selected = [(mode, modes[mode]) for mode in _MODE_ORDER if mode in modes]

    fig, axes = plt.subplots(1, len(selected), figsize=(4.4 * len(selected), 4.6))
    if len(selected) == 1:
        axes = [axes]

    for ax, (mode, vgs_v) in zip(axes, selected):
        ratio = max(0.0, min(1.0, (vgs_v - vp_v) / abs(vp_v)))
        channel_width = 3.1 * ratio

        ax.set_xlim(0, 10)
        ax.set_ylim(0, 10)
        ax.axis("off")

        ax.add_patch(Rectangle((3.4, 1.2), 3.2, 7.6, facecolor="#e6ecf2", edgecolor="#9ab6c5"))
        if channel_width > 0:
            ax.add_patch(
                Rectangle(
                    (5 - channel_width / 2, 1.2),
                    channel_width,
                    7.6,
                    facecolor="#3b78c3",
                    edgecolor="#2b5c96",
                )
            )
        else:
            ax.plot([5, 5], [1.2, 8.8], color="#9ab6c5", linestyle=":", linewidth=1)

        ax.text(5, 9.35, _mode_title(mode, vgs_v), ha="center", fontsize=11)
        if ratio <= 0.0:
            ax.text(
                5,
                8.95,
                "channel = 0% · Pinch-off (channel ปิด)",
                ha="center",
                fontsize=8.5,
                color="#a65a2c",
            )
        else:
            ax.text(5, 8.95, f"channel = {ratio * 100:.0f}%", ha="center", fontsize=8.5, color="#486275")

        ax.text(5.6, 9.9, "Drain", ha="left", fontsize=8, color="#486275")
        ax.text(5.6, 0.5, "Source", ha="left", fontsize=8, color="#486275")
        ax.text(1.0, 5.0, "Gate", ha="left", fontsize=8, color="#486275")
        ax.add_patch(FancyArrowPatch((2.6, 5.0), (3.9, 5.0), arrowstyle="-|>", mutation_scale=12, color="#444"))

        if ratio > 0.0:
            ax.annotate(
                "Depletion layer",
                xy=(5 + channel_width / 2 + 0.35, 5.2),
                xytext=(7.2, 7.2),
                fontsize=8,
                color="#486275",
                arrowprops={"arrowstyle": "-", "color": "#486275"},
            )

    fig.suptitle("การควบคุมความกว้าง channel ด้วย VGS (N-channel JFET)", fontsize=12)
    fig.tight_layout()
    _save(fig, out_path)
    return out_path


_INTERACTIVE_TEMPLATE = """<!doctype html>
<html lang="th">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>JFET Analyzer — Lab 05</title>
<style>
  body { margin: 0; background: #f3f7fa; color: #17344b;
         font: 15px/1.7 "Tahoma", "Leelawadee UI", sans-serif; }
  header { background: #103658; color: #fff; padding: 24px; }
  header h1 { margin: 0 0 6px; font-size: 24px; }
  header p { margin: 0; }
  main { max-width: 1100px; margin: 0 auto; padding: 20px 20px 40px; }
  section { background: #fff; border: 1px solid #cedde7; border-radius: 10px;
            padding: 18px 20px; margin: 16px 0; }
  h2 { color: #103658; font-size: 18px; margin: 0 0 10px; }
  h3 { color: #486275; font-size: 14px; margin: 12px 0 6px; }
  table { border-collapse: collapse; width: 100%; }
  th, td { border-bottom: 1px solid #cedde7; padding: 7px 10px; text-align: left; }
  th { background: #eaf2f8; }
  .warn { background: #fff4ea; border-left: 4px solid #a65a2c; color: #74421e;
          padding: 10px 14px; border-radius: 4px; }
  .hint { color: #486275; font-size: 13px; }
  .controls { display: grid; grid-template-columns: repeat(auto-fit, minmax(230px, 1fr));
              gap: 8px 22px; }
  .control label { display: flex; justify-content: space-between; gap: 8px;
                   font-weight: 600; font-size: 14px; }
  .control input[type="range"] { width: 100%; accent-color: #07766e; }
  .control input[type="number"] { width: 92px; padding: 3px 6px; border: 1px solid #9ab6c5;
                                  border-radius: 5px; font: inherit; font-size: 14px; }
  .grid3 { display: grid; grid-template-columns: repeat(auto-fit, minmax(270px, 1fr));
           gap: 12px; }
  canvas { display: block; width: 100%; border: 1px solid #cedde7;
           border-radius: 8px; background: #fff; }
  figure { margin: 0 0 14px; }
  figcaption { color: #486275; font-size: 13px; padding-top: 4px; }
  [hidden] { display: none !important; }
</style>
</head>
<body>
<header>
  <h1>JFET Analyzer — N-channel</h1>
  <p id="summary">@@SUMMARY@@</p>
</header>
<main>
  <section>
    <h2>ปรับพารามิเตอร์ (real-time)</h2>
    <div class="controls">
      <div class="control"><label for="n-idss">IDSS (mA) <input id="n-idss" type="number" min="0.1" max="100" step="0.1"></label><input id="r-idss" type="range" min="0.1" max="20" step="0.1"></div>
      <div class="control"><label for="n-vp">VP (V) <input id="n-vp" type="number" min="-100" max="-0.1" step="0.1"></label><input id="r-vp" type="range" min="-20" max="-0.1" step="0.1"></div>
      <div class="control"><label for="n-vdd">VDD (V) <input id="n-vdd" type="number" min="0.1" max="100" step="0.5"></label><input id="r-vdd" type="range" min="0" max="30" step="0.5"></div>
      <div class="control"><label for="n-rd">RD (kΩ) <input id="n-rd" type="number" min="0" max="100" step="0.1"></label><input id="r-rd" type="range" min="0" max="10" step="0.1"></div>
      <div class="control"><label for="n-rs">RS (kΩ) <input id="n-rs" type="number" min="0.1" max="100" step="0.1"></label><input id="r-rs" type="range" min="0.1" max="10" step="0.1"></div>
      <div class="control"><label for="n-vdsMax">VDS,max (V) <input id="n-vdsMax" type="number" min="0.1" max="200" step="0.5"></label><input id="r-vdsMax" type="range" min="1" max="40" step="0.5"></div>
    </div>
    <p class="hint">เลื่อนแถบหรือพิมพ์ตัวเลข กราฟและ Q-point จะคำนวณใหม่ทันที · หน่วย mA / kΩ / V</p>
    <p class="warn" id="error" hidden></p>
  </section>
  <section>
    <h2>Shockley — Transfer Characteristic ID–VGS</h2>
    <p class="hint">กราฟนี้จะเปลี่ยนทันทีเมื่อปรับค่าด้านบน</p>
    <figure><canvas id="c-transfer"></canvas><figcaption id="scale-transfer">Shockley + จุด Q</figcaption></figure>
  </section>
  <section>
    <h2>กราฟ ID–VDS (อัปเดตอัตโนมัติ)</h2>
    <div class="grid3">
      <figure><canvas id="c-out-vgs0"></canvas><figcaption id="scale-out-vgs0">VGS = 0 V</figcaption></figure>
      <figure><canvas id="c-out-vgsneg"></canvas><figcaption id="scale-out-vgsneg">VGS &lt; 0 V</figcaption></figure>
      <figure><canvas id="c-out-cutoff"></canvas><figcaption id="scale-out-cutoff">VGS = VP</figcaption></figure>
    </div>
    <h2>สถานะ channel / depletion</h2>
    <div class="grid3">
      <figure><canvas id="c-state-vgs0"></canvas><figcaption id="scale-state-vgs0">VGS = 0 V</figcaption></figure>
      <figure><canvas id="c-state-vgsneg"></canvas><figcaption id="scale-state-vgsneg">VGS &lt; 0 V</figcaption></figure>
      <figure><canvas id="c-state-cutoff"></canvas><figcaption id="scale-state-cutoff">VGS = VP</figcaption></figure>
    </div>
  </section>
  <section>
    <h2>Q-point (Self-Bias)</h2>
    <p class="warn" id="q-warn"@@WARN_HIDDEN@@>@@WARN_TEXT@@</p>
    <table>
      <tr><th>ปริมาณ</th><th>ค่า</th></tr>
      <tr><td>IDQ</td><td id="q-idq">@@Q_IDQ@@</td></tr>
      <tr><td>VGSQ</td><td id="q-vgsq">@@Q_VGSQ@@</td></tr>
      <tr><td>VDSQ</td><td id="q-vdsq">@@Q_VDSQ@@</td></tr>
      <tr><td>VDS,sat</td><td id="q-vdssat">@@Q_VDSSAT@@</td></tr>
      <tr><td>Region</td><td id="q-region">@@Q_REGION@@</td></tr>
      <tr><td>Status</td><td id="q-status">@@Q_STATUS@@</td></tr>
    </table>
  </section>
  <section>
    <h2>โหมดที่แสดง</h2>
    <table>
      <tr><th>โหมด</th><th>VGS</th></tr>
      @@MODE_ROWS@@
    </table>
  </section>
  <noscript>@@FIGURES@@</noscript>
</main>
<script>
(function () {
  "use strict";
  var initial = @@PAYLOAD@@;
  var keys = ["idss", "vp", "vdd", "rd", "rs", "vdsMax"];
  var $ = function (id) { return document.getElementById(id); };
  var font = '12px Tahoma, "Leelawadee UI", sans-serif';
  var bold = 'bold 13px Tahoma, "Leelawadee UI", sans-serif';

  function clamp(v, lo, hi) { return Math.max(lo, Math.min(hi, v)); }
  function fmt(v) { return String(Number(v.toFixed(2))); }

  function transfer(idss, vp, vgs) {
    if (vgs <= vp) { return 0; }
    return idss * Math.pow(1 - vgs / vp, 2);
  }

  function drain(idss, vp, vgs, vds) {
    if (vgs <= vp) { return 0; }
    var vov = vgs - vp;
    if (vds < vov) {
      return (2 * idss / (vp * vp)) * (vgs - vp - vds / 2) * vds;
    }
    return transfer(idss, vp, vgs);
  }

  function solveQ(p) {
    var idMax = Math.min(p.idss, Math.abs(p.vp) / p.rs);
    function f(id) { return id - p.idss * Math.pow(1 + id * p.rs / p.vp, 2); }
    var lo = 0, hi = idMax, flo = f(lo), fhi = f(hi);
    if (flo === 0) { hi = lo; } else if (fhi === 0) { lo = hi; }
    else if (flo * fhi > 0) { throw new Error("no root bracketed in the physical range"); }
    else {
      for (var i = 0; i < 200; i++) {
        var mid = (lo + hi) / 2, fmid = f(mid);
        if (fmid === 0 || hi - lo < 1e-12) { lo = mid; hi = mid; break; }
        if (flo * fmid < 0) { hi = mid; fhi = fmid; }
        else { lo = mid; flo = fmid; }
      }
    }
    var idq = (lo + hi) / 2;
    var vgsq = -idq * p.rs;
    var vdsq = p.vdd - idq * (p.rd + p.rs);
    var vdsSat = vgsq - p.vp;
    var region = vdsq < 0 ? "invalid" : (vdsq >= vdsSat ? "saturation" : "ohmic");
    var status = region === "saturation" ? "PASS" :
      (region === "invalid" ? "WARNING: model not applicable (VDSQ < 0 V)" :
        "WARNING: model not applicable (device in ohmic region)");
    return { idq_ma: idq, vgsq_v: vgsq, vdsq_v: vdsq,
             vds_sat_v: vdsSat, region: region, status: status };
  }

  function validate(p) {
    if (keys.some(function (k) { return !isFinite(p[k]); })) { return "กรอกตัวเลขให้ครบทุกช่อง"; }
    if (p.idss <= 0) { return "IDSS ต้องมากกว่า 0 mA"; }
    if (p.vp >= 0) { return "VP ต้องน้อยกว่า 0 V สำหรับ N-channel JFET"; }
    if (p.vdd <= 0) { return "VDD ต้องมากกว่า 0 V"; }
    if (p.rd < 0) { return "RD ต้องไม่ติดลบ"; }
    if (p.rs <= 0) { return "RS ต้องมากกว่า 0 kΩ"; }
    if (p.vdsMax <= 0) { return "VDS,max ต้องมากกว่า 0 V"; }
    return "";
  }

  function canvas(id, height) {
    var c = $(id), w = Math.max(280, c.clientWidth || 320);
    var dpr = window.devicePixelRatio || 1;
    var pw = Math.round(w * dpr), ph = Math.round(height * dpr);
    if (c.width !== pw || c.height !== ph) { c.width = pw; c.height = ph; }
    var ctx = c.getContext("2d");
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.clearRect(0, 0, w, height);
    ctx.fillStyle = "#fff"; ctx.fillRect(0, 0, w, height);
    ctx.font = font; ctx.lineWidth = 1;
    return { ctx: ctx, w: w, h: height };
  }

  function frame(ctx, w, h, xmax, ymax, xlabel, ylabel, title) {
    var L = 54, R = 18, T = 44, B = 46;
    var pw = w - L - R, ph = h - T - B;
    var X = function (v) { return L + (v / xmax) * pw; };
    var Y = function (v) { return T + ph - (v / ymax) * ph; };
    ctx.strokeStyle = "#17344b";
    ctx.strokeRect(L, T, pw, ph);
    ctx.strokeStyle = "#dbe6ee";
    for (var i = 1; i < 5; i++) {
      ctx.beginPath(); ctx.moveTo(X(xmax * i / 5), T); ctx.lineTo(X(xmax * i / 5), T + ph); ctx.stroke();
      ctx.beginPath(); ctx.moveTo(L, Y(ymax * i / 5)); ctx.lineTo(L + pw, Y(ymax * i / 5)); ctx.stroke();
    }
    ctx.fillStyle = "#486275"; ctx.font = font;
    for (i = 0; i <= 5; i++) {
      ctx.textAlign = "center"; ctx.fillText(fmt(xmax * i / 5), X(xmax * i / 5), T + ph + 16);
      ctx.textAlign = "right"; ctx.fillText(fmt(ymax * i / 5), L - 6, Y(ymax * i / 5) + 4);
    }
    ctx.textAlign = "center";
    ctx.fillText(xlabel, L + pw / 2, h - 12);
    ctx.save(); ctx.translate(14, T + ph / 2); ctx.rotate(-Math.PI / 2);
    ctx.fillText(ylabel, 0, 0); ctx.restore();
    ctx.font = bold; ctx.fillStyle = "#103658";
    ctx.fillText(title, w / 2, 20);
    ctx.font = font;
    return { L: L, T: T, pw: pw, ph: ph, X: X, Y: Y };
  }

  function drawCurve(ctx, f, xs, ys) {
    ctx.strokeStyle = "#07766e"; ctx.lineWidth = 2.2; ctx.beginPath();
    for (var i = 0; i < xs.length; i++) {
      var px = f.X(xs[i]), py = f.Y(ys[i]);
      if (i === 0) { ctx.moveTo(px, py); } else { ctx.lineTo(px, py); }
    }
    ctx.stroke(); ctx.lineWidth = 1;
  }

  function drawOutput(id, vgs, p, q, title) {
    var c = canvas(id, 360), ctx = c.ctx;
    var ymax = Math.max(p.idss * 1.15, 0.5);
    var f = frame(ctx, c.w, c.h, p.vdsMax, ymax, "VDS (V)", "ID (mA)", title);
    $("scale-" + id.slice(2)).textContent = "VGS " + fmt(vgs) + " V · สเกล VDS 0–" +
      fmt(p.vdsMax) + " V · ID 0–" + fmt(ymax) + " mA";
    var vov = vgs - p.vp;
    if (vov > 0) {
      var xEnd = Math.min(vov, p.vdsMax);
      ctx.fillStyle = "#e3f2ec"; ctx.fillRect(f.L, f.T, f.X(xEnd) - f.L, f.ph);
      if (vov < p.vdsMax) {
        ctx.fillStyle = "#eef3fb";
        ctx.fillRect(f.X(vov), f.T, f.X(p.vdsMax) - f.X(vov), f.ph);
      }
      ctx.strokeStyle = "#a65a2c"; ctx.setLineDash([5, 4]);
      ctx.beginPath(); ctx.moveTo(f.X(vov), f.T); ctx.lineTo(f.X(vov), f.T + f.ph); ctx.stroke();
      ctx.setLineDash([]);
      ctx.fillStyle = "#815025"; ctx.textAlign = "left";
      if (vov < p.vdsMax) { ctx.fillText("VDS,sat = " + vov.toFixed(2) + " V", f.X(vov) + 5, f.T + 16); }
      else { ctx.fillText("VDS,sat = " + vov.toFixed(2) + " V (เกินแกน)", f.L + 6, f.T + 16); }
    }
    var xs = [], ys = [];
    for (var i = 0; i <= 200; i++) {
      var vds = p.vdsMax * i / 200;
      xs.push(vds); ys.push(drain(p.idss, p.vp, vgs, vds));
    }
    drawCurve(ctx, f, xs, ys);
    if (vgs <= p.vp) {
      ctx.textAlign = "center"; ctx.fillStyle = "#a65a2c";
      ctx.fillText("Cutoff — ไม่มีกระแส", f.L + f.pw / 2, f.T + f.ph / 2 - 6);
      ctx.fillText("ใช้ขยายสัญญาณไม่ได้", f.L + f.pw / 2, f.T + f.ph / 2 + 12);
    }
    if (q.vdsq_v >= 0 && q.vdsq_v <= p.vdsMax) {
      ctx.fillStyle = "#a65a2c"; ctx.beginPath();
      ctx.arc(f.X(q.vdsq_v), f.Y(q.idq_ma), 4, 0, 2 * Math.PI); ctx.fill();
    }
  }

  function drawTransfer(p, q) {
    var c = canvas("c-transfer", 450), ctx = c.ctx;
    var xmin = p.vp - 0.3, xmax = 0.3, ymax = Math.max(p.idss * 1.1, 0.5);
    var L = 54, R = 18, T = 44, B = 46, pw = c.w - L - R, ph = c.h - T - B;
    var X = function (v) { return L + (v - xmin) / (xmax - xmin) * pw; };
    var Y = function (v) { return T + ph - (v / ymax) * ph; };
    ctx.strokeStyle = "#17344b"; ctx.strokeRect(L, T, pw, ph);
    ctx.strokeStyle = "#dbe6ee";
    for (var i = 1; i < 5; i++) {
      var xv = xmin + (xmax - xmin) * i / 5;
      ctx.beginPath(); ctx.moveTo(X(xv), T); ctx.lineTo(X(xv), T + ph); ctx.stroke();
      ctx.beginPath(); ctx.moveTo(L, Y(ymax * i / 5)); ctx.lineTo(L + pw, Y(ymax * i / 5)); ctx.stroke();
    }
    ctx.fillStyle = "#486275"; ctx.font = font;
    for (i = 0; i <= 5; i++) {
      var tickX = xmin + (xmax - xmin) * i / 5;
      ctx.textAlign = "center"; ctx.fillText(fmt(tickX), X(tickX), T + ph + 16);
      ctx.textAlign = "right"; ctx.fillText(fmt(ymax * i / 5), L - 6, Y(ymax * i / 5) + 4);
    }
    ctx.textAlign = "center";
    $("scale-transfer").textContent = "สเกล: VGS " + fmt(xmin) + "–" + fmt(xmax) +
      " V · ID 0–" + fmt(ymax) + " mA";
    ctx.font = bold; ctx.fillStyle = "#103658"; ctx.textAlign = "center";
    ctx.fillText("Transfer Characteristic ID–VGS (Shockley)", c.w / 2, 20);
    ctx.font = font; ctx.fillStyle = "#486275";
    ctx.fillText("VGS (V)", L + pw / 2, c.h - 12);
    ctx.save(); ctx.translate(14, T + ph / 2); ctx.rotate(-Math.PI / 2);
    ctx.fillText("ID (mA)", 0, 0); ctx.restore();
    var xs = [], ys = [];
    for (var j = 0; j <= 240; j++) {
      var vgs = p.vp + (0 - p.vp) * j / 240;
      xs.push(vgs); ys.push(transfer(p.idss, p.vp, vgs));
    }
    drawCurve(ctx, { X: X, Y: Y }, xs, ys);
    var marks = [[0, "VGS = 0"], [p.vp / 2, "VGS < 0"], [p.vp, "VGS = VP"]];
    marks.forEach(function (m) {
      ctx.fillStyle = "#07766e"; ctx.beginPath();
      ctx.arc(X(m[0]), Y(transfer(p.idss, p.vp, m[0])), 4, 0, 2 * Math.PI); ctx.fill();
      ctx.fillStyle = "#486275"; ctx.textAlign = "left"; ctx.fillText(m[1], X(m[0]) + 6, Y(0) - 8);
    });
    ctx.save();
    ctx.strokeStyle = "#a65a2c"; ctx.lineWidth = 1.4; ctx.setLineDash([5, 4]);
    ctx.beginPath();
    ctx.moveTo(X(q.vgsq_v), Y(0)); ctx.lineTo(X(q.vgsq_v), Y(q.idq_ma));
    ctx.moveTo(L, Y(q.idq_ma)); ctx.lineTo(X(q.vgsq_v), Y(q.idq_ma));
    ctx.stroke();
    ctx.restore();
    ctx.fillStyle = "#a65a2c"; ctx.font = font;
    ctx.textAlign = "center";
    ctx.fillText("VGSQ " + q.vgsq_v.toFixed(2) + " V", X(q.vgsq_v), T + ph - 8);
    ctx.textAlign = "left";
    ctx.fillText("IDQ " + q.idq_ma.toFixed(2) + " mA", L + 6, Y(q.idq_ma) - 6);
    ctx.font = bold;
    ctx.fillText("Q", X(q.vgsq_v) + 7, Y(q.idq_ma) - 7);
    ctx.beginPath(); ctx.arc(X(q.vgsq_v), Y(q.idq_ma), 5, 0, 2 * Math.PI); ctx.fill();
    ctx.font = font;
  }

  function drawState(id, vgs, p, title) {
    var c = canvas(id, 300), ctx = c.ctx;
    var L = 16, T = 40, pw = c.w - 32, ph = c.h - 70;
    ctx.font = bold; ctx.fillStyle = "#103658"; ctx.textAlign = "center";
    ctx.fillText(title, c.w / 2, 20); ctx.font = font;
    var ratio = clamp((vgs - p.vp) / Math.abs(p.vp), 0, 1);
    $("scale-" + id.slice(2)).textContent = "VGS " + fmt(vgs) + " V · สเกล channel 0–100%";
    ctx.fillStyle = "#e6ecf2"; ctx.strokeStyle = "#9ab6c5";
    ctx.fillRect(L + pw * 0.34, T, pw * 0.32, ph);
    ctx.strokeRect(L + pw * 0.34, T, pw * 0.32, ph);
    if (ratio > 0) {
      var cw = pw * 0.32 * ratio;
      ctx.fillStyle = "#3b78c3"; ctx.strokeStyle = "#2b5c96";
      ctx.fillRect(L + pw * 0.5 - cw / 2, T, cw, ph);
      ctx.strokeRect(L + pw * 0.5 - cw / 2, T, cw, ph);
    } else {
      ctx.strokeStyle = "#9ab6c5"; ctx.setLineDash([5, 4]);
      ctx.beginPath(); ctx.moveTo(L + pw * 0.5, T); ctx.lineTo(L + pw * 0.5, T + ph); ctx.stroke();
      ctx.setLineDash([]);
    }
    ctx.fillStyle = "#486275"; ctx.textAlign = "center";
    ctx.fillText(ratio <= 0 ? "channel = 0% · Pinch-off" : "channel = " + Math.round(ratio * 100) + "%",
                 L + pw / 2, T + ph + 18);
    ctx.textAlign = "left";
    ctx.fillText("Gate", L + pw * 0.10, T + ph / 2);
    ctx.fillText("Drain", L + pw * 0.68, T + 14);
    ctx.fillText("Source", L + pw * 0.68, T + ph - 6);
  }

  function updateText(p, q) {
    $("summary").textContent = "IDSS = " + p.idss + " mA · VP = " + p.vp +
      " V · VDD = " + p.vdd + " V · RD = " + p.rd + " kΩ · RS = " + p.rs + " kΩ";
    $("q-idq").textContent = q.idq_ma.toFixed(3) + " mA";
    $("q-vgsq").textContent = q.vgsq_v.toFixed(3) + " V";
    $("q-vdsq").textContent = q.vdsq_v.toFixed(3) + " V";
    $("q-vdssat").textContent = q.vds_sat_v.toFixed(3) + " V";
    $("q-region").textContent = q.region;
    $("q-status").textContent = q.status;
    $("q-warn").textContent = q.status;
    $("q-warn").hidden = q.status === "PASS";
    $("mode-vgs0").textContent = "0 V";
    $("mode-vgsneg").textContent = (p.vp / 2).toFixed(2) + " V";
    $("mode-cutoff").textContent = p.vp.toFixed(2) + " V";
  }

  function redraw() {
    var p = {}, i;
    for (i = 0; i < keys.length; i++) { p[keys[i]] = parseFloat($( "n-" + keys[i]).value); }
    var err = validate(p);
    if (err) { $("error").textContent = "ERROR: " + err; $("error").hidden = false; return; }
    $("error").hidden = true;
    var q;
    try { q = solveQ(p); }
    catch (e) { $("error").textContent = "ERROR: " + e.message; $("error").hidden = false; return; }
    updateText(p, q);
    var modes = [["vgs0", 0], ["vgsneg", p.vp / 2], ["cutoff", p.vp]];
    var titles = { vgs0: "โหมด VGS = 0 V", vgsneg: "โหมด VGS = " + (p.vp / 2).toFixed(2) + " V (< 0)",
                   cutoff: "โหมด VGS = VP (" + p.vp.toFixed(2) + " V)" };
    for (i = 0; i < modes.length; i++) {
      drawOutput("c-out-" + modes[i][0], modes[i][1], p, q, titles[modes[i][0]]);
      drawState("c-state-" + modes[i][0], modes[i][1], p, titles[modes[i][0]]);
    }
    drawTransfer(p, q);
  }

  function bind(k) {
    var r = $("r-" + k), n = $("n-" + k);
    n.value = initial[k];
    r.value = clamp(initial[k], parseFloat(r.min), parseFloat(r.max));
    r.addEventListener("input", function () { n.value = r.value; redraw(); });
    n.addEventListener("input", function () {
      var v = parseFloat(n.value);
      if (isFinite(v)) { r.value = clamp(v, parseFloat(r.min), parseFloat(r.max)); }
      redraw();
    });
  }

  keys.forEach(bind);
  window.addEventListener("resize", redraw);
  redraw();
})();
</script>
</body>
</html>
"""


def write_html_report(
    idss_ma: float,
    vp_v: float,
    q: dict,
    modes: dict[str, float],
    image_paths: list[str],
    out_path: str,
    vdd_v: float = 15.0,
    rd_kohm: float = 2.0,
    rs_kohm: float = 1.0,
    vds_max_v: float | None = None,
) -> str:
    """Write a self-contained HTML report with live parameter controls.

    The six model inputs are editable in the page; JavaScript redraws all
    figures and the Q-point with the same equations as the Python model,
    so no server or Python re-run is needed. Static PNGs stay as a
    ``<noscript>`` fallback.
    """
    figures = "".join(
        '<figure><img src="{name}" alt="{name}"><figcaption>{name}</figcaption></figure>'.format(
            name=escape(os.path.basename(path))
        )
        for path in image_paths
    )
    mode_rows = "".join(
        f'<tr><td>{escape(key)}</td><td id="mode-{escape(key)}">{value:g} V</td></tr>'
        for key, value in modes.items()
    )
    status = escape(q["status"])
    warn_text = status
    warn_hidden = " hidden" if q["status"] == "PASS" else ""

    values = {
        "idss": idss_ma,
        "vp": vp_v,
        "vdd": vdd_v,
        "rd": rd_kohm,
        "rs": rs_kohm,
        "vdsMax": 2 * abs(vp_v) + 2 if vds_max_v is None else vds_max_v,
        "q": q,
        "modes": modes,
    }
    payload = json.dumps(values, ensure_ascii=False)
    payload = payload.replace("&", "\\u0026").replace("<", "\\u003c").replace(">", "\\u003e")

    replacements = {
        "@@SUMMARY@@": f"IDSS = {idss_ma:g} mA · VP = {vp_v:g} V · หน่วย mA / kΩ / V",
        "@@WARN_HIDDEN@@": warn_hidden,
        "@@WARN_TEXT@@": warn_text,
        "@@Q_IDQ@@": f"{q['idq_ma']:.3f} mA",
        "@@Q_VGSQ@@": f"{q['vgsq_v']:.3f} V",
        "@@Q_VDSQ@@": f"{q['vdsq_v']:.3f} V",
        "@@Q_VDSSAT@@": f"{q['vds_sat_v']:.3f} V",
        "@@Q_REGION@@": escape(q["region"]),
        "@@Q_STATUS@@": status,
        "@@MODE_ROWS@@": mode_rows,
        "@@FIGURES@@": figures,
        "@@PAYLOAD@@": payload,
    }
    html = _INTERACTIVE_TEMPLATE
    for token, value in replacements.items():
        html = html.replace(token, value)

    directory = os.path.dirname(os.path.abspath(out_path))
    os.makedirs(directory, exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as handle:
        handle.write(html)
    return out_path


def _save(fig, out_path: str) -> None:
    directory = os.path.dirname(os.path.abspath(out_path))
    os.makedirs(directory, exist_ok=True)
    fig.savefig(out_path, dpi=130, bbox_inches="tight")
    plt.close(fig)
