import io
import unittest
from contextlib import redirect_stdout

from src.main import main


class TestCli(unittest.TestCase):
    def _run(self, argv):
        buffer = io.StringIO()
        with redirect_stdout(buffer):
            code = main(argv)
        return code, buffer.getvalue()

    def test_probe_prints_id_and_region(self):
        code, out = self._run(
            ["--idss", "8", "--vp", "-4", "--vgs", "-2", "--vds", "1"]
        )
        self.assertEqual(code, 0)
        self.assertIn("1.500", out)
        self.assertIn("ohmic", out)

    def test_invalid_vp_exits_2(self):
        code, out = self._run(
            ["--idss", "8", "--vp", "4", "--vgs", "-2", "--vds", "1"]
        )
        self.assertEqual(code, 2)
        self.assertIn("VP", out)

    def test_warning_case_returns_zero(self):
        code, out = self._run(
            ["--idss", "8", "--vp", "-4", "--vdd", "6", "--rd", "2", "--rs", "1"]
        )
        self.assertEqual(code, 0)
        self.assertIn("WARNING", out)


if __name__ == "__main__":
    unittest.main()
