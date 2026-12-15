"""N-channel JFET model (Shockley transfer + piecewise output)."""

import math


def require_finite(**values):
    for name, value in values.items():
        if not isinstance(value, (int, float)) or not math.isfinite(value):
            raise ValueError(f"{name} must be a finite number, got {value!r}")


def validate_params(idss_ma: float, vp_v: float, vgs_v: float) -> None:
    """Validate N-channel JFET parameters. Units: mA and V.

    Raises ValueError when the parameter set is outside this lab's model.
    ``VGS <= VP`` is accepted as cutoff (``ID = 0``) rather than an error,
    so the cutoff mode can be evaluated and plotted.
    """
    require_finite(idss_ma=idss_ma, vp_v=vp_v, vgs_v=vgs_v)
    if idss_ma <= 0:
        raise ValueError(f"IDSS must be > 0 mA, got {idss_ma}")
    if vp_v >= 0:
        raise ValueError(f"VP must be < 0 V for an N-channel JFET, got {vp_v}")
    if vgs_v > 0:
        raise ValueError(f"VGS must be <= 0 V (model limit), got {vgs_v}")


def transfer_current(idss_ma: float, vp_v: float, vgs_v: float) -> float:
    """Shockley transfer current in mA. Cutoff (VGS <= VP) returns 0."""
    validate_params(idss_ma, vp_v, vgs_v)
    if vgs_v <= vp_v:
        return 0.0
    return idss_ma * (1.0 - vgs_v / vp_v) ** 2


def drain_current(
    idss_ma: float, vp_v: float, vgs_v: float, vds_v: float
) -> tuple[float, str]:
    """Piecewise N-channel JFET drain current.

    Returns (ID in mA, region) where region is "cutoff", "ohmic" or
    "saturation". VGS <= VP is treated as cutoff here so whole output
    curves can be drawn for the cutoff mode.
    """
    require_finite(idss_ma=idss_ma, vp_v=vp_v, vgs_v=vgs_v, vds_v=vds_v)
    if idss_ma <= 0:
        raise ValueError(f"IDSS must be > 0 mA, got {idss_ma}")
    if vp_v >= 0:
        raise ValueError(f"VP must be < 0 V for an N-channel JFET, got {vp_v}")
    if vgs_v > 0:
        raise ValueError(f"VGS must be <= 0 V (model limit), got {vgs_v}")
    if vds_v < 0:
        raise ValueError(f"VDS must be >= 0 V, got {vds_v}")
    if vgs_v <= vp_v:
        return 0.0, "cutoff"

    vov = vgs_v - vp_v
    if vds_v < vov:
        id_ma = (2.0 * idss_ma / vp_v**2) * (vgs_v - vp_v - vds_v / 2.0) * vds_v
        return id_ma, "ohmic"
    return transfer_current(idss_ma, vp_v, vgs_v), "saturation"


def output_curve(
    idss_ma: float,
    vp_v: float,
    vgs_v: float,
    vds_max_v: float,
    points: int = 200,
) -> tuple[list[float], list[float]]:
    """Sample an ID-VDS curve for plotting. Returns (vds_list, id_list)."""
    if points < 2:
        raise ValueError(f"points must be >= 2, got {points}")
    if vds_max_v <= 0:
        raise ValueError(f"vds_max_v must be > 0, got {vds_max_v}")
    step = vds_max_v / (points - 1)
    vds_values = [i * step for i in range(points)]
    id_values = [drain_current(idss_ma, vp_v, vgs_v, vds)[0] for vds in vds_values]
    return vds_values, id_values
