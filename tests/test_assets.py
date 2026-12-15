import unittest
from pathlib import Path


class TestCircuitAsset(unittest.TestCase):
    def test_svg_exists_with_labels(self):
        text = Path("docs/circuit.svg").read_text(encoding="utf-8")
        for label in ("VDD", "RD", "RS", "RG", "GND", "Q1"):
            self.assertIn(label, text)


if __name__ == "__main__":
    unittest.main()
