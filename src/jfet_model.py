"""N-channel JFET model (Shockley transfer + piecewise output)."""

import math


def _require_finite(**values):
    for name, value in values.items():
        if not isinstance(value, (int, float)) or not math.isfinite(value):
            raise ValueError(f"{name} must be a finite number, got {value!r}")


def validate_params(idss_ma: float, vp_v: float, vgs_v: float) -> None:
    """Validate N-channel JFET parameters. Units: mA and V.

    Raises ValueError when the parameter set is outside this lab's model.
    """
    _require_finite(idss_ma=idss_ma, vp_v=vp_v, vgs_v=vgs_v)
    if idss_ma <= 0:
        raise ValueError(f"IDSS must be > 0 mA, got {idss_ma}")
    if vp_v >= 0:
        raise ValueError(f"VP must be < 0 V for an N-channel JFET, got {vp_v}")
    if vgs_v > 0:
        raise ValueError(f"VGS must be <= 0 V (model limit), got {vgs_v}")
    if vgs_v < vp_v:
        raise ValueError(f"VGS must be >= VP ({vp_v} V), got {vgs_v}")


def transfer_current(idss_ma: float, vp_v: float, vgs_v: float) -> float:
    """Shockley transfer current in mA. Cutoff (VGS <= VP) returns 0."""
    validate_params(idss_ma, vp_v, vgs_v)
    if vgs_v <= vp_v:
        return 0.0
    return idss_ma * (1.0 - vgs_v / vp_v) ** 2
