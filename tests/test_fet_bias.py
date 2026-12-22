import math
import unittest

from src.fet_bias import (
    CASE_SPECS,
    SUPPORTED_BIASES,
    case_by_id,
    limit_cases,
    sensitivity_studies,
    solve_case,
    solve_q_point,
    valid_biases_for,
)


class TestCoverageCases(unittest.TestCase):
    def test_nine_required_cases_are_defined(self):
        self.assertEqual([case["id"] for case in CASE_SPECS], [f"EE0{i}" for i in range(1, 10)])
        combos = {(case["family"], case["bias"]) for case in CASE_SPECS}
        self.assertEqual(
            combos,
            {
                ("jfet", "fixed"),
                ("jfet", "self"),
                ("jfet", "divider"),
                ("dmosfet", "fixed"),
                ("dmosfet", "self"),
                ("dmosfet", "divider"),
                ("emosfet", "fixed"),
                ("emosfet", "divider"),
                ("emosfet", "feedback"),
            },
        )
        self.assertEqual(SUPPORTED_BIASES["jfet"], ("fixed", "self", "divider"))
        self.assertEqual(SUPPORTED_BIASES["dmosfet"], ("fixed", "self", "divider"))
        self.assertEqual(SUPPORTED_BIASES["emosfet"], ("fixed", "divider", "feedback"))
        self.assertEqual(valid_biases_for("jfet"), ("fixed", "self", "divider"))

    def test_all_reference_cases_pass_and_nodes_are_consistent(self):
        for spec in CASE_SPECS:
            with self.subTest(case=spec["id"]):
                q = solve_case(spec["id"])
                self.assertEqual(q["region"], "saturation")
                self.assertEqual(q["status"], "PASS")
                self.assertGreater(q["idq_ma"], 0)
                self.assertAlmostEqual(q["vgsq_v"], q["vg_v"] - q["vs_v"], places=9)
                self.assertAlmostEqual(q["vdsq_v"], q["vd_v"] - q["vs_v"], places=9)
                self.assertAlmostEqual(q["vgsq_v"], q["vg_v"] - q["vs_v"], places=9)

    def test_hand_calculated_reference_values(self):
        ee03_id = 8 - math.sqrt(15)
        ee06_id = 60 - 5 * math.sqrt(95)
        expected = {
            "EE01": (2.0, -2.0, 11.0, -2.0, 0.0, 11.0),
            "EE02": (2.0, -2.0, 9.0, 0.0, 2.0, 11.0),
            "EE03": (ee03_id, 3 - ee03_id, 15 - 2 * ee03_id, 3.0, ee03_id, 15 - ee03_id),
            "EE04": (12.5, 1.0, 8.75, 1.0, 0.0, 8.75),
            "EE05": (2.0, -2.0, 9.0, 0.0, 2.0, 11.0),
            "EE06": (
                ee06_id,
                3 - 0.2 * ee06_id,
                15 - 0.7 * ee06_id,
                3.0,
                0.2 * ee06_id,
                15 - 0.5 * ee06_id,
            ),
            "EE07": (4.0, 4.0, 7.0, 4.0, 0.0, 7.0),
            "EE08": (2.0, 4.0, 10.0, 5.0, 1.0, 11.0),
            "EE09": (4.0, 4.0, 4.0, 4.0, 0.0, 4.0),
        }
        for case_id, values in expected.items():
            with self.subTest(case=case_id):
                q = solve_case(case_id)
                for key, value in zip(
                    ("idq_ma", "vgsq_v", "vdsq_v", "vg_v", "vs_v", "vd_v"), values
                ):
                    self.assertAlmostEqual(q[key], value, places=6)

    def test_case_by_id_rejects_unknown(self):
        with self.assertRaises(KeyError):
            case_by_id("EE10")


class TestDeviceAndBiasBehavior(unittest.TestCase):
    def test_jfet_divider_selects_lower_physical_root(self):
        q = solve_case("EE03")
        self.assertLess(q["idq_ma"], 8.0)
        self.assertGreater(q["vgsq_v"], -4.0)
        self.assertLessEqual(q["vgsq_v"], 0.0)
        self.assertAlmostEqual(q["vgsq_v"], q["vg_v"] - q["vs_v"], places=9)
        # Alternative quadratic root would put VGS well below VP.
        alt_id = 8 + math.sqrt(15)
        self.assertLess(3 - alt_id, -4.0)

    def test_dmosfet_fixed_accepts_negative_zero_and_positive_vgs(self):
        base = {"vdd": 15.0, "rd": 0.5, "idss": 8.0, "vp": -4.0}
        q_neg = solve_q_point("dmosfet", "fixed", {**base, "vg": -2.0})
        q_zero = solve_q_point("dmosfet", "fixed", {**base, "vg": 0.0})
        q_pos = solve_q_point("dmosfet", "fixed", {**base, "vg": 1.0})
        self.assertAlmostEqual(q_neg["idq_ma"], 2.0, places=9)
        self.assertAlmostEqual(q_zero["idq_ma"], 8.0, places=9)
        self.assertAlmostEqual(q_pos["idq_ma"], 12.5, places=9)
        for q in (q_neg, q_zero, q_pos):
            self.assertEqual(q["status"], "PASS")

    def test_jfet_fixed_rejects_positive_gate_bias(self):
        with self.assertRaises(ValueError) as ctx:
            solve_q_point(
                "jfet",
                "fixed",
                {"vdd": 15.0, "rd": 2.0, "vg": 1.0, "idss": 8.0, "vp": -4.0},
            )
        self.assertIn("JFET", str(ctx.exception))

    def test_jfet_and_dmosfet_fixed_cutoff(self):
        for family in ("jfet", "dmosfet"):
            with self.subTest(family=family):
                q = solve_q_point(
                    family,
                    "fixed",
                    {"vdd": 15.0, "rd": 2.0, "vg": -5.0, "idss": 8.0, "vp": -4.0},
                )
                self.assertEqual(q["idq_ma"], 0.0)
                self.assertEqual(q["region"], "cutoff")
                self.assertEqual(q["status"], "CUTOFF")
                self.assertEqual(q["vgsq_v"], -5.0)
                self.assertEqual(q["vds_sat_v"], 0.0)
                self.assertEqual(q["vdsq_v"], 15.0)
                self.assertEqual(q["vg_v"], -5.0)
                self.assertEqual(q["vs_v"], 0.0)
                self.assertEqual(q["vd_v"], 15.0)

    def test_emosfet_fixed_cutoff_at_or_below_threshold(self):
        for vg in (2.0, 1.5, -1.0):
            with self.subTest(vg=vg):
                q = solve_q_point(
                    "emosfet",
                    "fixed",
                    {"vdd": 15.0, "rd": 2.0, "vg": vg, "vt": 2.0, "k": 1.0},
                )
                self.assertEqual(q["idq_ma"], 0.0)
                self.assertEqual(q["region"], "cutoff")
                self.assertEqual(q["status"], "CUTOFF")
                self.assertEqual(q["vgsq_v"], vg)
                self.assertEqual(q["vds_sat_v"], 0.0)
                self.assertEqual(q["vdsq_v"], 15.0)

    def test_emosfet_square_law_and_ohmic_warning(self):
        sat = solve_q_point(
            "emosfet",
            "fixed",
            {"vdd": 15.0, "rd": 2.0, "vg": 4.0, "vt": 2.0, "k": 1.0},
        )
        self.assertAlmostEqual(sat["idq_ma"], 4.0, places=9)
        ohmic = solve_q_point(
            "emosfet",
            "fixed",
            {"vdd": 9.0, "rd": 2.0, "vg": 4.0, "vt": 2.0, "k": 1.0},
        )
        self.assertAlmostEqual(ohmic["idq_ma"], 4.0, places=9)
        self.assertAlmostEqual(ohmic["vdsq_v"], 1.0, places=9)
        self.assertAlmostEqual(ohmic["vds_sat_v"], 2.0, places=9)
        self.assertEqual(ohmic["region"], "ohmic")
        self.assertEqual(ohmic["status"], "WARNING: model not applicable (device in ohmic region)")

    def test_self_bias_warnings_for_low_vdd(self):
        ohmic = solve_q_point(
            "jfet",
            "self",
            {"vdd": 6.0, "rd": 2.0, "rs": 1.0, "idss": 8.0, "vp": -4.0},
        )
        self.assertEqual(ohmic["region"], "ohmic")
        self.assertAlmostEqual(ohmic["vdsq_v"], 0.0, places=9)
        self.assertAlmostEqual(ohmic["vds_sat_v"], 2.0, places=9)
        self.assertEqual(ohmic["status"], "WARNING: model not applicable (device in ohmic region)")
        invalid = solve_q_point(
            "jfet",
            "self",
            {"vdd": 4.0, "rd": 2.0, "rs": 1.0, "idss": 8.0, "vp": -4.0},
        )
        self.assertAlmostEqual(invalid["vdsq_v"], -2.0, places=9)
        self.assertEqual(invalid["region"], "invalid")
        self.assertEqual(invalid["status"], "WARNING: model not applicable (VDSQ < 0 V)")

    def test_dmosfet_divider_positive_vgs_root(self):
        q = solve_case("EE06")
        self.assertGreater(q["vgsq_v"], 0.0)
        self.assertGreater(q["vgsq_v"], -4.0)
        self.assertAlmostEqual(q["vgsq_v"], q["vg_v"] - q["vs_v"], places=9)

    def test_emosfet_divider_selects_conducting_root(self):
        q = solve_case("EE08")
        self.assertAlmostEqual(q["idq_ma"], 2.0, places=9)
        self.assertGreater(q["vgsq_v"], 2.0)
        self.assertLess(q["vgsq_v"], q["vg_v"])

    def test_feedback_selects_physical_root_and_allows_cutoff(self):
        q = solve_case("EE09")
        self.assertAlmostEqual(q["idq_ma"], 4.0, places=9)
        self.assertAlmostEqual(q["vgsq_v"], 4.0, places=9)
        self.assertAlmostEqual(q["vdsq_v"], 4.0, places=9)
        self.assertEqual(q["vg_v"], q["vd_v"])
        self.assertEqual(q["vs_v"], 0.0)
        cutoff = solve_q_point(
            "emosfet",
            "feedback",
            {"vdd": 2.0, "rd": 2.0, "vt": 2.0, "k": 1.0},
        )
        self.assertEqual(cutoff["idq_ma"], 0.0)
        self.assertEqual(cutoff["region"], "cutoff")
        self.assertEqual(cutoff["status"], "CUTOFF")
        self.assertAlmostEqual(cutoff["vgsq_v"], 2.0, places=9)
        self.assertAlmostEqual(cutoff["vdsq_v"], 2.0, places=9)
        self.assertAlmostEqual(cutoff["vd_v"], 2.0, places=9)


class TestValidation(unittest.TestCase):
    def test_rejects_unsupported_device_bias_combinations(self):
        shockley = {"vdd": 15.0, "rd": 2.0, "idss": 8.0, "vp": -4.0, "vg": -2.0}
        with self.assertRaises(ValueError):
            solve_q_point("jfet", "feedback", shockley)
        with self.assertRaises(ValueError):
            solve_q_point("dmosfet", "feedback", shockley)
        with self.assertRaises(ValueError):
            solve_q_point(
                "emosfet",
                "self",
                {"vdd": 15.0, "rd": 2.0, "rs": 1.0, "vt": 2.0, "k": 1.0},
            )

    def test_requires_positive_self_bias_rs(self):
        with self.assertRaises(ValueError):
            solve_q_point(
                "jfet",
                "self",
                {"vdd": 15.0, "rd": 2.0, "rs": 0.0, "idss": 8.0, "vp": -4.0},
            )

    def test_requires_positive_divider_resistors(self):
        base = {
            "vdd": 15.0,
            "rd": 1.0,
            "rs": 1.0,
            "idss": 8.0,
            "vp": -4.0,
            "r1": 400.0,
            "r2": 100.0,
        }
        for key in ("r1", "r2"):
            with self.subTest(key=key):
                with self.assertRaises(ValueError):
                    solve_q_point("jfet", "divider", {**base, key: 0.0})

    def test_jfet_divider_rejects_no_physical_root(self):
        params = {
            "vdd": 15.0,
            "rd": 1.0,
            "rs": 1.0,
            "idss": 8.0,
            "vp": -4.0,
            "r1": 100.0,
            "r2": 400.0,
        }
        with self.assertRaises(ValueError) as ctx:
            solve_q_point("jfet", "divider", params)
        self.assertIn("No physical", str(ctx.exception))

    def test_feedback_requires_drain_resistor(self):
        with self.assertRaises(ValueError):
            solve_q_point(
                "emosfet",
                "feedback",
                {"vdd": 12.0, "rd": 0.0, "vt": 2.0, "k": 1.0},
            )

    def test_invalid_device_parameters_are_rejected(self):
        invalid = [
            ("jfet", "fixed", {"vdd": 15.0, "rd": 2.0, "vg": -2.0, "idss": 0.0, "vp": -4.0}),
            ("jfet", "fixed", {"vdd": 15.0, "rd": 2.0, "vg": -2.0, "idss": 8.0, "vp": 0.0}),
            ("jfet", "fixed", {"vdd": 15.0, "rd": 2.0, "vg": -2.0, "idss": 8.0, "vp": 4.0}),
            ("emosfet", "fixed", {"vdd": 15.0, "rd": 2.0, "vg": 4.0, "vt": 0.0, "k": 1.0}),
            ("emosfet", "fixed", {"vdd": 15.0, "rd": 2.0, "vg": 4.0, "vt": 2.0, "k": 0.0}),
            ("jfet", "fixed", {"vdd": 0.0, "rd": 2.0, "vg": -2.0, "idss": 8.0, "vp": -4.0}),
            ("jfet", "fixed", {"vdd": 15.0, "rd": -1.0, "vg": -2.0, "idss": 8.0, "vp": -4.0}),
            ("jfet", "fixed", {"vdd": 15.0, "rd": 2.0, "vg": float("nan"), "idss": 8.0, "vp": -4.0}),
        ]
        for family, bias, params in invalid:
            with self.subTest(family=family, bias=bias, params=params):
                with self.assertRaises(ValueError):
                    solve_q_point(family, bias, params)


class TestStudies(unittest.TestCase):
    def test_sensitivity_studies_match_solver_and_expected_direction(self):
        studies = sensitivity_studies()
        self.assertEqual([s["id"] for s in studies], ["S1", "S2", "S3"])
        base = {case["id"]: solve_case(case["id"]) for case in CASE_SPECS}
        for study in studies:
            q = solve_q_point(study["family"], study["bias"], study["params"])
            self.assertAlmostEqual(study["q"]["idq_ma"], q["idq_ma"], places=9)
            if study["id"] == "S1":
                self.assertLess(q["idq_ma"], base["EE02"]["idq_ma"])
                self.assertLess(q["vgsq_v"], base["EE02"]["vgsq_v"])
                self.assertGreater(q["vdsq_v"], base["EE02"]["vdsq_v"])
            elif study["id"] == "S2":
                self.assertLess(q["idq_ma"], base["EE07"]["idq_ma"])
                self.assertLess(q["vgsq_v"], base["EE07"]["vgsq_v"])
                self.assertGreater(q["vdsq_v"], base["EE07"]["vdsq_v"])
            elif study["id"] == "S3":
                self.assertLess(q["idq_ma"], base["EE07"]["idq_ma"])
                self.assertEqual(q["vgsq_v"], base["EE07"]["vgsq_v"])
                self.assertGreater(q["vdsq_v"], base["EE07"]["vdsq_v"])
            self.assertTrue(study["explanation"])
        s1 = next(s for s in studies if s["id"] == "S1")["explanation"]
        self.assertIn("แบนลง", s1)
        self.assertNotIn("ชันขึ้น", s1)
        self.assertIn("6.00 V → 4.88 V", s1)

    def test_limit_cases_cover_ohmic_cutoff_and_invalid_input(self):
        cases = {case["id"]: case for case in limit_cases()}
        self.assertEqual(sorted(cases), ["L1", "L2", "L3"])
        self.assertEqual(cases["L1"]["expected"]["region"], "ohmic")
        self.assertTrue(cases["L1"]["expected"]["status"].startswith("WARNING"))
        self.assertEqual(cases["L2"]["expected"]["region"], "cutoff")
        self.assertEqual(cases["L2"]["expected"]["status"], "CUTOFF")
        self.assertTrue(cases["L3"]["expected_error"])
        with self.assertRaises(ValueError):
            solve_q_point(cases["L3"]["family"], cases["L3"]["bias"], cases["L3"]["params"])


if __name__ == "__main__":
    unittest.main()
