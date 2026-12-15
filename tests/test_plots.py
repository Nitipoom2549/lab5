import os
import tempfile
import unittest

from src.plots import (
    configure_font,
    plot_device_states,
    plot_output_curves,
    plot_transfer,
)


class TestPlots(unittest.TestCase):
    def test_output_curves_writes_nonempty_png(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "out.png")
            result = plot_output_curves(
                8, -4, {"vgs0": 0.0, "vgsneg": -2.0, "cutoff": -4.0}, 10, path
            )
            self.assertEqual(result, path)
            self.assertGreater(os.path.getsize(path), 10_000)

    def test_transfer_plot_writes_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "transfer.png")
            q = {
                "idq_ma": 2.0,
                "vgsq_v": -2.0,
                "vdsq_v": 9.0,
                "vds_sat_v": 2.0,
                "region": "saturation",
                "status": "PASS",
            }
            self.assertEqual(plot_transfer(8, -4, q, path), path)
            self.assertGreater(os.path.getsize(path), 5_000)

    def test_device_states_writes_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "states.png")
            result = plot_device_states(
                8, -4, {"vgs0": 0.0, "vgsneg": -2.0, "cutoff": -4.0}, path
            )
            self.assertEqual(result, path)
            self.assertGreater(os.path.getsize(path), 5_000)

    def test_font_config_does_not_crash(self):
        configure_font()


if __name__ == "__main__":
    unittest.main()
