import unittest

from tools.log_serial import parse


class ParseTests(unittest.TestCase):
    def test_valid(self):
        self.assertEqual(parse("2000,5.000,0.5000,2.5000,0.000000,ok")[-1], "ok")
        self.assertEqual(parse("2000,,,,,i2c_error")[-1], "i2c_error")
        self.assertEqual(parse("3000,12.200,0.500,6.100,0.01,range_or_conversion")[-1], "range_or_conversion")

    def test_rejects_malformed_data(self):
        for line in ["boot message", "2000,", "-1,5,0,0,0,ok", "2000,nan,0,0,0,ok",
                     "2000,5,0,0,0,bad", "2000,5,0,0,0,i2c_error"]:
            self.assertIsNone(parse(line), line)


if __name__ == "__main__":
    unittest.main()
