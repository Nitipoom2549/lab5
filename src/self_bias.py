"""DC self-bias Q-point solver for an N-channel JFET."""

from src.jfet_model import _require_finite, validate_params

_EPS = 1e-9


def _bisect(f, lo: float, hi: float, iterations: int = 200) -> float:
    f_lo = f(lo)
    f_hi = f(hi)
    if f_lo == 0:
        return lo
    if f_hi == 0:
        return hi
    if f_lo * f_hi > 0:
        raise ValueError("no root bracketed in the physical range")
    for _ in range(iterations):
        mid = (lo + hi) / 2.0
        f_mid = f(mid)
        if f_mid == 0 or (hi - lo) < 1e-12:
            return mid
        if f_lo * f_mid < 0:
            hi, f_hi = mid, f_mid
        else:
            lo, f_lo = mid, f_mid
    return (lo + hi) / 2.0


def solve_q_point(
    vdd_v: float,
    rd_kohm: float,
    rs_kohm: float,
    idss_ma: float,
    vp_v: float,
) -> dict:
    """Solve the self-bias operating point and check the saturation region.

    Units: V, kOhm, mA. The bisection is bracketed to
    ``[0, min(IDSS, |VP|/RS)]`` so only a root with VP <= VGS <= 0 can be
    returned; the closed-form quadratic's second root (VGS < VP) is excluded.
    """
    validate_params(idss_ma, vp_v, 0.0)
    _require_finite(vdd_v=vdd_v, rd_kohm=rd_kohm, rs_kohm=rs_kohm)
    if vdd_v <= 0:
        raise ValueError(f"VDD must be > 0 V, got {vdd_v}")
    if rd_kohm < 0:
        raise ValueError(f"RD must be >= 0 kOhm, got {rd_kohm}")
    if rs_kohm <= 0:
        raise ValueError(f"RS must be > 0 kOhm, got {rs_kohm}")

    id_max = min(idss_ma, abs(vp_v) / rs_kohm)

    def residual(id_ma: float) -> float:
        return id_ma - idss_ma * (1.0 + id_ma * rs_kohm / vp_v) ** 2

    idq_ma = _bisect(residual, 0.0, id_max)
    vgsq_v = -idq_ma * rs_kohm
    vdsq_v = vdd_v - idq_ma * (rd_kohm + rs_kohm)
    vds_sat_v = vgsq_v - vp_v

    if abs(idq_ma) < _EPS:
        region = "cutoff"
    elif vdsq_v >= 0 and vdsq_v >= vds_sat_v:
        region = "saturation"
    else:
        region = "ohmic"

    if region == "saturation":
        status = "PASS"
    elif region == "cutoff":
        status = "WARNING: device is in cutoff (no drain current)"
    else:
        status = "WARNING: model not applicable (device in ohmic region)"

    return {
        "idq_ma": idq_ma,
        "vgsq_v": vgsq_v,
        "vdsq_v": vdsq_v,
        "vds_sat_v": vds_sat_v,
        "region": region,
        "status": status,
    }
