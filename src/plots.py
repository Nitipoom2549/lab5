"""Matplotlib figures for the JFET analyzer (Thai labels + EN symbols)."""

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


def write_html_report(
    idss_ma: float,
    vp_v: float,
    q: dict,
    modes: dict[str, float],
    image_paths: list[str],
    out_path: str,
) -> str:
    """Write a static HTML report with the generated figures (no server)."""
    figures = "".join(
        '<figure><img src="{name}" alt="{name}"><figcaption>{name}</figcaption></figure>'.format(
            name=escape(os.path.basename(path))
        )
        for path in image_paths
    )
    mode_rows = "".join(
        f"<tr><td>{escape(key)}</td><td>{value:g} V</td></tr>"
        for key, value in modes.items()
    )
    status = escape(q["status"])
    warning = (
        ""
        if q["status"] == "PASS"
        else f'<p class="warn">{status}</p>'
    )
    html = f"""<!doctype html>
<html lang="th">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>JFET Analyzer — Lab 05</title>
<style>
  body {{ margin: 0; background: #f3f7fa; color: #17344b;
         font: 15px/1.7 "Tahoma", "Leelawadee UI", sans-serif; }}
  header {{ background: #103658; color: #fff; padding: 26px 24px; }}
  header h1 {{ margin: 0 0 6px; font-size: 24px; }}
  main {{ max-width: 1100px; margin: 0 auto; padding: 22px 20px 40px; }}
  section {{ background: #fff; border: 1px solid #cedde7; border-radius: 10px;
             padding: 18px 20px; margin: 16px 0; }}
  h2 {{ color: #103658; font-size: 18px; margin: 0 0 10px; }}
  table {{ border-collapse: collapse; width: 100%; }}
  th, td {{ border-bottom: 1px solid #cedde7; padding: 7px 10px; text-align: left; }}
  th {{ background: #eaf2f8; }}
  .warn {{ background: #fff4ea; border-left: 4px solid #a65a2c; color: #74421e;
           padding: 10px 14px; border-radius: 4px; }}
  figure {{ margin: 0 0 18px; }}
  img {{ max-width: 100%; border: 1px solid #cedde7; border-radius: 8px; }}
  figcaption {{ color: #486275; font-size: 13px; padding-top: 4px; }}
</style>
</head>
<body>
<header>
  <h1>JFET Analyzer — N-channel</h1>
  <p>IDSS = {idss_ma:g} mA · VP = {vp_v:g} V · หน่วย mA / kΩ / V</p>
</header>
<main>
  <section>
    <h2>Q-point (Self-Bias)</h2>
    {warning}
    <table>
      <tr><th>ปริมาณ</th><th>ค่า</th></tr>
      <tr><td>IDQ</td><td>{q['idq_ma']:.3f} mA</td></tr>
      <tr><td>VGSQ</td><td>{q['vgsq_v']:.3f} V</td></tr>
      <tr><td>VDSQ</td><td>{q['vdsq_v']:.3f} V</td></tr>
      <tr><td>VDS,sat</td><td>{q['vds_sat_v']:.3f} V</td></tr>
      <tr><td>Region</td><td>{escape(q['region'])}</td></tr>
      <tr><td>Status</td><td>{status}</td></tr>
    </table>
  </section>
  <section>
    <h2>โหมดที่แสดง</h2>
    <table>
      <tr><th>โหมด</th><th>VGS</th></tr>
      {mode_rows}
    </table>
  </section>
  <section>
    <h2>กราฟ</h2>
    {figures}
  </section>
</main>
</body>
</html>
"""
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
