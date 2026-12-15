import unittest

from src.jfet_model import transfer_current, validate_params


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


if __name__ == "__main__":
    unittest.main()
