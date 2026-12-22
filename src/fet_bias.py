"""Lab 06 — N-channel FET DC bias and Q-point solver.

Covers the nine Engineering Electronics device/bias combinations (EE01–EE09):
JFET/d-MOSFET with Shockley transfer, e-MOSFET with square-law, and the
Fixed, Self-Bias, Voltage-Divider and Drain-Feedback bias relations.

Units throughout: current mA, resistance kOhm, voltage V, K in mA/V².
"""

import math

SUPPORTED_BIASES = {
    "jfet": ("fixed", "self", "divider"),
    "dmosfet": ("fixed", "self", "divider"),
    "emosfet": ("fixed", "divider", "feedback"),
}

FAMILY_LABELS = {
    "jfet": "N-channel JFET",
    "dmosfet": "N-channel d-MOSFET",
    "emosfet": "N-channel e-MOSFET",
}

BIAS_LABELS = {
    "fixed": "Fixed Bias",
    "self": "Self-Bias",
    "divider": "Voltage-Divider Bias",
    "feedback": "Drain Feedback Bias",
}

CASE_SPECS = [
    {
        "id": "EE01",
        "family": "jfet",
        "bias": "fixed",
        "title": "JFET · Fixed Bias",
        "params": {"vdd": 15.0, "rd": 2.0, "vg": -2.0, "idss": 8.0, "vp": -4.0},
        "note": "เลือก VG = -2 V (reverse bias) ให้คำนวณได้ง่าย: ID = 8(1 - (-2)/(-4))² = 2 mA",
    },
    {
        "id": "EE02",
        "family": "jfet",
        "bias": "self",
        "title": "JFET · Self-Bias",
        "params": {"vdd": 15.0, "rd": 2.0, "rs": 1.0, "idss": 8.0, "vp": -4.0},
        "note": "ค่าอ้างอิงใบงาน: VGS = -ID·RS ตัดกับ Shockley ที่ IDQ = 2 mA, VGSQ = -2 V, VDSQ = 9 V",
    },
    {
        "id": "EE03",
        "family": "jfet",
        "bias": "divider",
        "title": "JFET · Voltage-Divider Bias",
        "params": {
            "vdd": 15.0,
            "rd": 1.0,
            "rs": 1.0,
            "idss": 8.0,
            "vp": -4.0,
            "r1": 400.0,
            "r2": 100.0,
        },
        "note": "VG = 3 V ไม่เท่ากับ VGSQ; เลือกราก physical ที่ VP < VGS ≤ 0 (IDQ ≈ 4.127 mA)",
    },
    {
        "id": "EE04",
        "family": "dmosfet",
        "bias": "fixed",
        "title": "d-MOSFET · Fixed Bias",
        "params": {"vdd": 15.0, "rd": 0.5, "vg": 1.0, "idss": 8.0, "vp": -4.0},
        "note": "d-MOSFET ทำงานที่ VGS = +1 V (enhancement mode) ได้ภายใต้แบบจำลอง Shockley",
    },
    {
        "id": "EE05",
        "family": "dmosfet",
        "bias": "self",
        "title": "d-MOSFET · Self-Bias",
        "params": {"vdd": 15.0, "rd": 2.0, "rs": 1.0, "idss": 8.0, "vp": -4.0},
        "note": "ใช้ค่าเดียวกับ EE02 ตามที่ใบงานอนุญาต; d-MOSFET ทำงานโหมด depletion ที่ VGS = -2 V",
    },
    {
        "id": "EE06",
        "family": "dmosfet",
        "bias": "divider",
        "title": "d-MOSFET · Voltage-Divider Bias",
        "params": {
            "vdd": 15.0,
            "rd": 0.5,
            "rs": 0.2,
            "idss": 8.0,
            "vp": -4.0,
            "r1": 400.0,
            "r2": 100.0,
        },
        "note": "VG = 3 V และ VS = ID·RS ทำให้ VGSQ เป็นบวกได้ (IDQ ≈ 11.266 mA)",
    },
    {
        "id": "EE07",
        "family": "emosfet",
        "bias": "fixed",
        "title": "e-MOSFET · Fixed Bias",
        "params": {"vdd": 15.0, "rd": 2.0, "vg": 4.0, "vt": 2.0, "k": 1.0},
        "note": "Square-law: ID = K(VGS - VT)² = 1(4 - 2)² = 4 mA; ลด VG ≤ VT แล้วเป็น cutoff",
    },
    {
        "id": "EE08",
        "family": "emosfet",
        "bias": "divider",
        "title": "e-MOSFET · Voltage-Divider Bias",
        "params": {
            "vdd": 15.0,
            "rd": 2.0,
            "rs": 0.5,
            "vt": 2.0,
            "k": 0.5,
            "r1": 200.0,
            "r2": 100.0,
        },
        "note": "VG = 5 V; เลือกรากที่นำกระแส (VGSQ = 4 V > VT = 2 V) ไม่ใช่รากที่ VGS ≤ VT",
    },
    {
        "id": "EE09",
        "family": "emosfet",
        "bias": "feedback",
        "title": "e-MOSFET · Drain Feedback Bias",
        "params": {"vdd": 12.0, "rd": 2.0, "vt": 2.0, "k": 1.0},
        "note": "Gate ต่อ Drain ผ่าน RG (IG ≈ 0): VG ≈ VD = VDS = VGS; Q อยู่ที่ IDQ = 4 mA, VGSQ = 4 V",
    },
]


def valid_biases_for(family: str) -> tuple[str, ...]:
    if family not in SUPPORTED_BIASES:
        raise ValueError(f"unsupported FET family: {family!r}")
    return SUPPORTED_BIASES[family]


def case_by_id(case_id: str) -> dict:
    for case in CASE_SPECS:
        if case["id"] == case_id:
            return case
    raise KeyError(case_id)


def _get(params: dict, key: str, *, positive: bool = False, nonnegative: bool = False) -> float:
    if key not in params:
        raise ValueError(f"missing parameter: {key}")
    value = params[key]
    if (
        isinstance(value, bool)
        or not isinstance(value, (int, float))
        or not math.isfinite(value)
    ):
        raise ValueError(f"{key} must be a finite number, got {value!r}")
    value = float(value)
    if positive and value <= 0:
        raise ValueError(f"{key} must be > 0, got {value:g}")
    if nonnegative and value < 0:
        raise ValueError(f"{key} must be >= 0, got {value:g}")
    return value


def _shockley(idss_ma: float, vp_v: float, vgs_v: float) -> float:
    if vgs_v <= vp_v:
        return 0.0
    return idss_ma * (1.0 - vgs_v / vp_v) ** 2


def _square_law(k_ma_per_v2: float, vt_v: float, vgs_v: float) -> float:
    if vgs_v <= vt_v:
        return 0.0
    return k_ma_per_v2 * (vgs_v - vt_v) ** 2


def _bisect(fn, lo: float, hi: float, iterations: int = 200) -> float:
    f_lo = fn(lo)
    f_hi = fn(hi)
    if f_lo == 0:
        return lo
    if f_hi == 0:
        return hi
    if f_lo * f_hi > 0:
        raise ValueError("no root bracketed in the physical range")
    for _ in range(iterations):
        mid = (lo + hi) / 2.0
        f_mid = fn(mid)
        if f_mid == 0 or (hi - lo) < 1e-12:
            return mid
        if f_lo * f_mid < 0:
            hi, f_hi = mid, f_mid
        else:
            lo, f_lo = mid, f_mid
    return (lo + hi) / 2.0


def _finalize(
    *,
    family: str,
    bias: str,
    vdd: float,
    rd: float,
    rs: float,
    vg: float,
    idq_ma: float,
    vp: float | None = None,
    vt: float | None = None,
    cutoff: bool = False,
) -> dict:
    idq = 0.0 if cutoff else float(idq_ma)
    vs = idq * rs
    vd = vdd - idq * rd
    vgsq = vg - vs
    vdsq = vd - vs
    if vp is not None:
        vds_sat = 0.0 if cutoff else vgsq - vp
        device_model = "Shockley"
    else:
        assert vt is not None
        vds_sat = 0.0 if cutoff else vgsq - vt
        device_model = "Square-law"

    if cutoff:
        region = "cutoff"
        status = "CUTOFF"
    elif vdsq < 0:
        region = "invalid"
        status = "WARNING: model not applicable (VDSQ < 0 V)"
    elif vdsq < vds_sat:
        region = "ohmic"
        status = "WARNING: model not applicable (device in ohmic region)"
    else:
        region = "saturation"
        status = "PASS"

    return {
        "family": family,
        "bias": bias,
        "device_model": device_model,
        "idq_ma": idq,
        "vgsq_v": vgsq,
        "vdsq_v": vdsq,
        "vds_sat_v": vds_sat,
        "vg_v": vg,
        "vs_v": vs,
        "vd_v": vd,
        "region": region,
        "status": status,
    }


def _validate_family_bias(family: str, bias: str) -> None:
    if family not in SUPPORTED_BIASES:
        raise ValueError(f"unsupported FET family: {family!r}")
    if bias not in SUPPORTED_BIASES[family]:
        raise ValueError(
            f"{bias!r} bias is not supported for {family}; "
            f"choose one of {', '.join(SUPPORTED_BIASES[family])}"
        )


def solve_q_point(family: str, bias: str, params: dict) -> dict:
    """Solve one N-channel FET DC Q-point.

    Raises ValueError for invalid inputs, unsupported device/bias combinations
    and JFET gate-bias conditions with no physical root that satisfies the
    reverse-biased-gate model (VGS <= 0).
    """
    _validate_family_bias(family, bias)
    vdd = _get(params, "vdd", positive=True)
    rd = _get(params, "rd", nonnegative=True)

    if family in ("jfet", "dmosfet"):
        idss = _get(params, "idss", positive=True)
        vp = _get(params, "vp")
        if vp >= 0:
            raise ValueError(f"VP must be < 0 V for an N-channel {family}, got {vp:g} V")
    else:
        vt = _get(params, "vt", positive=True)
        k = _get(params, "k", positive=True)

    if bias == "fixed":
        vg = _get(params, "vg")
        rs = 0.0
        if family in ("jfet", "dmosfet"):
            if family == "jfet" and vg > 0:
                raise ValueError(
                    "VGS > 0 V is outside the N-channel JFET reverse-biased gate model"
                )
            if vg <= vp:
                return _finalize(
                    family=family, bias=bias, vdd=vdd, rd=rd, rs=rs,
                    vg=vg, idq_ma=0.0, vp=vp, cutoff=True,
                )
            idq = _shockley(idss, vp, vg)
            return _finalize(
                family=family, bias=bias, vdd=vdd, rd=rd, rs=rs,
                vg=vg, idq_ma=idq, vp=vp,
            )
        if vg <= vt:
            return _finalize(
                family=family, bias=bias, vdd=vdd, rd=rd, rs=rs,
                vg=vg, idq_ma=0.0, vt=vt, cutoff=True,
            )
        idq = _square_law(k, vt, vg)
        return _finalize(
            family=family, bias=bias, vdd=vdd, rd=rd, rs=rs,
            vg=vg, idq_ma=idq, vt=vt,
        )

    if bias == "self":
        rs = _get(params, "rs", positive=True)
        upper = min(idss, abs(vp) / rs)
        idq = _bisect(lambda i: _shockley(idss, vp, -i * rs) - i, 0.0, upper)
        return _finalize(
            family=family, bias=bias, vdd=vdd, rd=rd, rs=rs,
            vg=0.0, idq_ma=idq, vp=vp,
        )

    if bias == "divider":
        rs = _get(params, "rs", nonnegative=True)
        r1 = _get(params, "r1", positive=True)
        r2 = _get(params, "r2", positive=True)
        vg = vdd * r2 / (r1 + r2)

        if family in ("jfet", "dmosfet"):
            if vg <= vp:
                return _finalize(
                    family=family, bias=bias, vdd=vdd, rd=rd, rs=rs,
                    vg=vg, idq_ma=0.0, vp=vp, cutoff=True,
                )
            if rs == 0:
                if family == "jfet" and vg > 0:
                    raise ValueError(
                        "VGS > 0 V is outside the N-channel JFET reverse-biased gate model"
                    )
                idq = _shockley(idss, vp, vg)
                return _finalize(
                    family=family, bias=bias, vdd=vdd, rd=rd, rs=rs,
                    vg=vg, idq_ma=idq, vp=vp,
                )
            upper = (vg - vp) / rs
            if family == "jfet":
                lower = max(0.0, vg / rs)
                h_lo = _shockley(idss, vp, vg - lower * rs) - lower
                if h_lo < -1e-9:
                    raise ValueError(
                        "No physical JFET root with VGS <= 0 V: "
                        "gate bias VG is too high for the selected RS"
                    )
                if h_lo <= 0:
                    idq = lower
                else:
                    idq = _bisect(
                        lambda i: _shockley(idss, vp, vg - i * rs) - i,
                        lower,
                        upper,
                    )
            else:
                idq = _bisect(
                    lambda i: _shockley(idss, vp, vg - i * rs) - i,
                    0.0,
                    upper,
                )
            return _finalize(
                family=family, bias=bias, vdd=vdd, rd=rd, rs=rs,
                vg=vg, idq_ma=idq, vp=vp,
            )

        if vg <= vt:
            return _finalize(
                family=family, bias=bias, vdd=vdd, rd=rd, rs=rs,
                vg=vg, idq_ma=0.0, vt=vt, cutoff=True,
            )
        if rs == 0:
            idq = _square_law(k, vt, vg)
        else:
            upper = (vg - vt) / rs
            idq = _bisect(
                lambda i: _square_law(k, vt, vg - i * rs) - i,
                0.0,
                upper,
            )
        return _finalize(
            family=family, bias=bias, vdd=vdd, rd=rd, rs=rs,
            vg=vg, idq_ma=idq, vt=vt,
        )

    # Drain-to-gate feedback (e-MOSFET, source grounded, RS = 0).
    rd = _get(params, "rd", positive=True)
    if vdd <= vt:
        return _finalize(
            family=family, bias=bias, vdd=vdd, rd=rd, rs=0.0,
            vg=vdd, idq_ma=0.0, vt=vt, cutoff=True,
        )
    upper = (vdd - vt) / rd
    idq = _bisect(lambda i: _square_law(k, vt, vdd - i * rd) - i, 0.0, upper)
    vg = vdd - idq * rd
    return _finalize(
        family=family, bias=bias, vdd=vdd, rd=rd, rs=0.0,
        vg=vg, idq_ma=idq, vt=vt,
    )


def solve_case(case_id: str) -> dict:
    spec = case_by_id(case_id)
    return solve_q_point(spec["family"], spec["bias"], dict(spec["params"]))


def sensitivity_studies() -> list[dict]:
    """Three worked parameter-change studies for the validation section."""
    studies = []
    base_ee02 = dict(case_by_id("EE02")["params"])
    params_s1 = {**base_ee02, "rs": 2.0}
    studies.append(
        {
            "id": "S1",
            "base": "EE02",
            "change": "RS: 1 → 2 kΩ",
            "family": "jfet",
            "bias": "self",
            "params": params_s1,
            "q": solve_q_point("jfet", "self", params_s1),
            "explanation": (
                "เพิ่ม RS ทำให้เส้น Bias VGS = -ID·RS แบนลง (ความชัน -1/RS ลดขนาดลง) "
                "จุดตัดเลื่อนไปทาง ID ต่ำลง และ VGS ลบมากขึ้น; VDSQ เพิ่มขึ้นเพราะ ID ลดลงมากพอ "
                "จนแรงดันตกคร่อม RD+RS สุทธิลดลง (6.00 V → 4.88 V)"
            ),
        }
    )
    base_ee07 = dict(case_by_id("EE07")["params"])
    params_s2 = {**base_ee07, "vg": 3.0}
    studies.append(
        {
            "id": "S2",
            "base": "EE07",
            "change": "VG: 4 → 3 V (ยัง > VT)",
            "family": "emosfet",
            "bias": "fixed",
            "params": params_s2,
            "q": solve_q_point("emosfet", "fixed", params_s2),
            "explanation": (
                "ลด VG ทำให้ overdrive (VGS - VT) ลดจาก 2 V เหลือ 1 V; "
                "IDQ ลดลงแบบ square-law จาก 4 mA เหลือ 1 mA และ VDSQ เพิ่มขึ้น"
            ),
        }
    )
    params_s3 = {**base_ee07, "vt": 3.0}
    studies.append(
        {
            "id": "S3",
            "base": "EE07",
            "change": "VT: 2 → 3 V (VG คงที่ 4 V)",
            "family": "emosfet",
            "bias": "fixed",
            "params": params_s3,
            "q": solve_q_point("emosfet", "fixed", params_s3),
            "explanation": (
                "เพิ่ม VT ทำให้ overdrive (VGS - VT) ลดลงเหลือ 1 V; "
                "IDQ ลดลงจาก 4 mA เหลือ 1 mA และ VDSQ เพิ่มขึ้น"
            ),
        }
    )
    return studies


def limit_cases() -> list[dict]:
    """Model-limit demonstrations: ohmic warning, cutoff and invalid input."""
    params_l1 = {**case_by_id("EE02")["params"], "vdd": 6.0}
    q_l1 = solve_q_point("jfet", "self", params_l1)
    params_l2 = {**case_by_id("EE07")["params"], "vg": 1.0}
    q_l2 = solve_q_point("emosfet", "fixed", params_l2)
    params_l3 = {**case_by_id("EE01")["params"], "vg": 1.0}
    return [
        {
            "id": "L1",
            "label": "EE02 ลด VDD = 6 V → VDSQ < VDS,sat (ohmic warning)",
            "family": "jfet",
            "bias": "self",
            "params": params_l1,
            "expected": q_l1,
            "expected_error": False,
            "explanation": (
                "VDSQ = 0 V ต่ำกว่า VDS,sat = 2 V แบบจำลอง saturation ใช้ยืนยัน Q-point ไม่ได้"
            ),
        },
        {
            "id": "L2",
            "label": "EE07 ลด VG = 1 V < VT = 2 V → cutoff",
            "family": "emosfet",
            "bias": "fixed",
            "params": params_l2,
            "expected": q_l2,
            "expected_error": False,
            "explanation": (
                "VGS ≤ VT ทำให้ไม่มี channel: IDQ = 0, VDSQ = VDD และไม่ใช้ Shockley ของ JFET"
            ),
        },
        {
            "id": "L3",
            "label": "EE01 ตั้ง VG = +1 V → invalid สำหรับ N-JFET",
            "family": "jfet",
            "bias": "fixed",
            "params": params_l3,
            "expected_error": True,
            "explanation": (
                "N-channel JFET แบบ reverse-biased gate รับได้เฉพาะ VGS ≤ 0 V; "
                "โปรแกรมต้องรายงาน invalid ไม่คำนวณคำตอบปลอม"
            ),
        },
    ]


if __name__ == "__main__":
    for _case in CASE_SPECS:
        _q = solve_case(_case["id"])
        print(
            f"{_case['id']} ({_case['family']}/{_case['bias']}): "
            f"IDQ={_q['idq_ma']:.3f} mA, VGSQ={_q['vgsq_v']:.3f} V, "
            f"VDSQ={_q['vdsq_v']:.3f} V, region={_q['region']}, status={_q['status']}"
        )
