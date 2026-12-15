import unittest

from src.jfet_model import drain_current, output_curve, transfer_current, validate_params


class TestValidate(unittest.TestCase):
    def test_accepts_valid_n_channel(self):
        validate_params(8, -4, -2)  # must not raise

    def test_rejects_positive_vp(self):
        with self.assertRaises(ValueError):
            validate_params(8, 4, -2)

    def test_rejects_positive_vgs(self):
        with self.assertRaises(ValueError):
            validate_params(8, -4, 1)


class TestTransfer(unittest.TestCase):
    def test_at_zero_vgs_equals_idss(self):
        self.assertAlmostEqual(transfer_current(8, -4, 0), 8.0, places=6)

    def test_at_vp_is_zero(self):
        self.assertAlmostEqual(transfer_current(8, -4, -4), 0.0, places=9)

    def test_at_minus_two_is_two_ma(self):
        self.assertAlmostEqual(transfer_current(8, -4, -2), 2.0, places=6)

    def test_below_vp_is_cutoff_zero(self):
        self.assertAlmostEqual(transfer_current(8, -4, -6), 0.0, places=9)

    def test_validate_accepts_vgs_below_vp_as_cutoff(self):
        validate_params(8, -4, -6)  # must not raise


class TestDrainCurrent(unittest.TestCase):
    def test_saturation_at_zero_vgs(self):
        id_ma, region = drain_current(8, -4, 0, 10)
        self.assertAlmostEqual(id_ma, 8.0, places=6)
        self.assertEqual(region, "saturation")

    def test_saturation_at_minus_two(self):
        id_ma, region = drain_current(8, -4, -2, 5)
        self.assertAlmostEqual(id_ma, 2.0, places=6)
        self.assertEqual(region, "saturation")

    def test_ohmic_at_minus_two_and_one_volt(self):
        id_ma, region = drain_current(8, -4, -2, 1)
        self.assertAlmostEqual(id_ma, 1.5, places=6)
        self.assertEqual(region, "ohmic")

    def test_cutoff_at_vp(self):
        id_ma, region = drain_current(8, -4, -4, 10)
        self.assertAlmostEqual(id_ma, 0.0, places=9)
        self.assertEqual(region, "cutoff")

    def test_below_vp_is_cutoff(self):
        id_ma, region = drain_current(8, -4, -6, 10)
        self.assertAlmostEqual(id_ma, 0.0, places=9)
        self.assertEqual(region, "cutoff")

    def test_zero_vds_gives_zero_current(self):
        id_ma, _ = drain_current(8, -4, -2, 0)
        self.assertAlmostEqual(id_ma, 0.0, places=9)

    def test_curve_is_continuous_at_boundary(self):
        boundary = -2 - (-4)
        left, _ = drain_current(8, -4, -2, boundary - 1e-9)
        right, _ = drain_current(8, -4, -2, boundary + 1e-9)
        self.assertAlmostEqual(left, right, places=5)


class TestOutputCurve(unittest.TestCase):
    def test_curve_endpoints_and_length(self):
        vds, id_ma = output_curve(8, -4, 0, 10, points=51)
        self.assertEqual(len(vds), 51)
        self.assertEqual(len(id_ma), 51)
        self.assertAlmostEqual(vds[0], 0.0)
        self.assertAlmostEqual(vds[-1], 10.0)
        self.assertAlmostEqual(id_ma[-1], 8.0, places=6)


if __name__ == "__main__":
    unittest.main()
