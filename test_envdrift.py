import unittest

from envdrift import check, parse, used_in_code


class EnvDriftTest(unittest.TestCase):
    def test_parse_quotes_export_comment(self):
        self.assertEqual(parse('export A="x y"\n# B=1\nC=2'), {"A": "x y", "C": "2"})

    def test_missing_and_shared_secret(self):
        found = check({"dev": {"API_KEY": "k", "A": "1"}, "prod": {"API_KEY": "k"}})
        self.assertIn(("missing", "A", "prod"), found)
        self.assertIn(("shared secret", "API_KEY", "dev, prod"), found)

    def test_values_never_reported(self):
        found = check({"dev": {"TOKEN": "s3cr3t"}, "prod": {"TOKEN": "s3cr3t"}})
        self.assertNotIn("s3cr3t", str(found))

    def test_same_plain_setting_is_fine(self):
        self.assertEqual(check({"dev": {"PORT": "80"}, "prod": {"PORT": "80"}}), [])

    def test_code_references(self):
        used = used_in_code(['os.getenv("A")', "process.env.B"])
        self.assertEqual(used, {"A", "B"})
        self.assertIn(("unused", "C", "no reference in code"), check({"dev": {"C": "1"}}, used))


if __name__ == "__main__":
    unittest.main()
