"""CLI entry point for the JFET analyzer."""

import argparse
import os
import sys

if __package__ in (None, ""):
    # Allow `py src/main.py` from the repository root.
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.jfet_model import drain_current, validate_params
from src.self_bias import solve_q_point

_MODE_CHOICES = ("vgs0", "vgsneg", "cutoff", "all")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="N-channel JFET analyzer: transfer curve, output curves and self-bias Q-point."
    )
    parser.add_argument("--idss", type=float, default=8.0, help="IDSS (mA)")
    parser.add_argument("--vp", type=float, default=-4.0, help="VP (V), must be negative")
    parser.add_argument("--vdd", type=float, default=15.0, help="VDD (V)")
    parser.add_argument("--rd", type=float, default=2.0, help="RD (kOhm)")
    parser.add_argument("--rs", type=float, default=1.0, help="RS (kOhm)")
    parser.add_argument(
        "--vgs-neg",
        type=float,
        default=None,
        help="VGS for the 'vgsneg' mode (default VP/2)",
    )
    parser.add_argument(
        "--vds-max",
        type=float,
        default=None,
        help="upper VDS for plots (default 2*|VP| + 2)",
    )
    parser.add_argument("--mode", choices=_MODE_CHOICES, default="all")
    parser.add_argument("--vgs", type=float, default=None, help="probe VGS (V)")
    parser.add_argument("--vds", type=float, default=None, help="probe VDS (V)")
    parser.add_argument("--outdir", default="outputs", help="output directory for figures")
    return parser


def _validate_cli(args) -> None:
    """Validate every CLI input before printing or writing anything."""
    validate_params(args.idss, args.vp, 0.0)
    vgs_neg = args.vp / 2 if args.vgs_neg is None else args.vgs_neg
    if not (args.vp <= vgs_neg <= 0):
        raise ValueError(
            f"--vgs-neg must be between VP ({args.vp:g} V) and 0 V, got {vgs_neg:g} V"
        )
    if args.vds_max is not None and args.vds_max <= 0:
        raise ValueError(f"--vds-max must be > 0 V, got {args.vds_max}")
    if (args.vgs is None) != (args.vds is None):
        raise ValueError("--vgs and --vds must be used together")


def _probe(args) -> int:
    id_ma, region = drain_current(args.idss, args.vp, args.vgs, args.vds)
    print(f"ID = {id_ma:.3f} mA | region = {region}")
    if region == "cutoff":
        print("WARNING: device is in cutoff (no drain current)")
    return 0


def _report(q: dict) -> None:
    print(f"IDQ = {q['idq_ma']:.3f} mA")
    print(f"VGSQ = {q['vgsq_v']:.3f} V")
    print(f"VDSQ = {q['vdsq_v']:.3f} V")
    print(f"VDS,sat = {q['vds_sat_v']:.3f} V")
    print(f"Region = {q['region']}")
    print(f"Status = {q['status']}")


def _render(args, q: dict) -> None:
    from src.fet_page import write_fet_analyzer_page
    from src.interactive import write_interactive_page
    from src.plots import (
        plot_device_states,
        plot_output_curves,
        plot_transfer,
        write_html_report,
    )

    vgs_neg = args.vp / 2 if args.vgs_neg is None else args.vgs_neg
    vds_max = 2 * abs(args.vp) + 2 if args.vds_max is None else args.vds_max
    modes = {"vgs0": 0.0, "vgsneg": vgs_neg, "cutoff": args.vp}
    curve_modes = modes if args.mode == "all" else {args.mode: modes[args.mode]}

    os.makedirs(args.outdir, exist_ok=True)
    artifacts = [
        plot_output_curves(
            args.idss, args.vp, curve_modes, vds_max, os.path.join(args.outdir, "output_curves.png")
        ),
        plot_transfer(
            args.idss,
            args.vp,
            q,
            os.path.join(args.outdir, "transfer_curve.png"),
            vgs_neg_v=vgs_neg,
        ),
        plot_device_states(
            args.idss, args.vp, modes, os.path.join(args.outdir, "jfet_states.png")
        ),
    ]
    report = write_html_report(
        args.idss,
        args.vp,
        q,
        modes,
        artifacts,
        os.path.join(args.outdir, "report.html"),
        vdd_v=args.vdd,
        rd_kohm=args.rd,
        rs_kohm=args.rs,
        vds_max_v=vds_max,
    )
    interactive = write_interactive_page(
        args.idss,
        args.vp,
        args.vdd,
        args.rd,
        args.rs,
        vgs_neg,
        vds_max,
        os.path.join(args.outdir, "interactive.html"),
    )
    fet_analyzer = write_fet_analyzer_page(
        os.path.join(args.outdir, "fet_analyzer.html")
    )
    print(f"Figures: {', '.join(artifacts)}")
    print(f"Web report: {report}")
    print(f"Interactive page: {interactive}")
    print(f"FET analyzer: {fet_analyzer}")


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        _validate_cli(args)
        if args.vgs is not None:
            return _probe(args)
        q = solve_q_point(args.vdd, args.rd, args.rs, args.idss, args.vp)
        _report(q)
        _render(args, q)
        return 0
    except ValueError as exc:
        print(f"ERROR: {exc}")
        return 2


if __name__ == "__main__":
    sys.exit(main())
