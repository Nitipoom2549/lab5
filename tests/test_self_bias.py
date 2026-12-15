import unittest

from src.self_bias import solve_q_point


class TestQPoint(unittest.TestCase):
    def test_j4_operating_point(self):
        q = solve_q_point(15, 2, 1, 8, -4)
        self.assertAlmostEqual(q["idq_ma"], 2.0, places=4)
        self.assertAlmostEqual(q["vgsq_v"], -2.0, places=4)
        self.assertAlmostEqual(q["vdsq_v"], 9.0, places=4)
        self.assertEqual(q["region"], "saturation")
        self.assertEqual(q["status"], "PASS")

    def test_j5_warns_when_model_not_applicable(self):
        q = solve_q_point(6, 2, 1, 8, -4)
        self.assertLess(q["vdsq_v"], q["vds_sat_v"])
        self.assertTrue(q["status"].startswith("WARNING"))

    def test_root_is_inside_physical_range(self):
        q = solve_q_point(15, 2, 1, 8, -4)
        self.assertGreaterEqual(q["vgsq_v"], -4)
        self.assertLessEqual(q["vgsq_v"], 0)

    def test_rejects_positive_vp(self):
        with self.assertRaises(ValueError):
            solve_q_point(15, 2, 1, 8, 4)

    def test_negative_vdsq_is_invalid(self):
        q = solve_q_point(1, 2, 1, 8, -4)
        self.assertLess(q["vdsq_v"], 0)
        self.assertEqual(q["region"], "invalid")
        self.assertTrue(q["status"].startswith("WARNING"))

    def test_rejects_zero_rs(self):
        with self.assertRaises(ValueError):
            solve_q_point(15, 2, 0, 8, -4)


if __name__ == "__main__":
    unittest.main()
