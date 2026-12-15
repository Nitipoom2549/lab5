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


def _probe(args) -> int:
    if args.vgs is None or args.vds is None:
        print("ERROR: --vgs and --vds must be used together")
        return 2
    id_ma, region = drain_current(args.idss, args.vp, args.vgs, args.vds)
    print(f"ID = {id_ma:.3f} mA | region = {region}")
    return 0


def _report(q: dict) -> None:
    print(f"IDQ = {q['idq_ma']:.3f} mA")
    print(f"VGSQ = {q['vgsq_v']:.3f} V")
    print(f"VDSQ = {q['vdsq_v']:.3f} V")
    print(f"VDS,sat = {q['vds_sat_v']:.3f} V")
    print(f"Region = {q['region']}")
    print(f"Status = {q['status']}")


def _render(args, q: dict) -> None:
    from src.plots import (
        plot_device_states,
        plot_output_curves,
        plot_transfer,
        write_html_report,
    )

    vgs_neg = args.vp / 2 if args.vgs_neg is None else args.vgs_neg
    vds_max = 2 * abs(args.vp) + 2 if args.vds_max is None else args.vds_max
    modes = {"vgs0": 0.0, "vgsneg": vgs_neg, "cutoff": args.vp}
    if args.mode != "all":
        modes = {args.mode: modes[args.mode]}

    os.makedirs(args.outdir, exist_ok=True)
    artifacts = [
        plot_output_curves(args.idss, args.vp, modes, vds_max, os.path.join(args.outdir, "output_curves.png")),
        plot_transfer(args.idss, args.vp, q, os.path.join(args.outdir, "transfer_curve.png")),
        plot_device_states(args.idss, args.vp, modes, os.path.join(args.outdir, "jfet_states.png")),
    ]
    report = write_html_report(
        args.idss, args.vp, q, modes, artifacts, os.path.join(args.outdir, "report.html")
    )
    print(f"Figures: {', '.join(artifacts)}")
    print(f"Web report: {report}")


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        validate_params(args.idss, args.vp, 0.0)
        if args.vgs is not None or args.vds is not None:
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
