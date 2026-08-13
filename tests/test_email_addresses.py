import unittest

from ma_contabil_automacao.domain.email_addresses import invalid_email_addresses, split_email_addresses


class EmailAddressTests(unittest.TestCase):
    def test_split_accepts_commas_and_semicolons(self):
        self.assertEqual(
            split_email_addresses("a@example.com; b@example.com, c@example.com"),
            ["a@example.com", "b@example.com", "c@example.com"],
        )

    def test_split_removes_empty_parts_and_duplicates(self):
        self.assertEqual(
            split_email_addresses("a@example.com; ; A@example.com, b@example.com"),
            ["a@example.com", "b@example.com"],
        )

    def test_invalid_email_addresses_reports_each_invalid_address(self):
        self.assertEqual(
            invalid_email_addresses("ok@example.com; errado; outro@"),
            ["errado", "outro@"],
        )


if __name__ == "__main__":
    unittest.main()
