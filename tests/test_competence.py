import unittest

from ma_contabil_automacao.domain.competence import CompetenceError, parse_competence


class CompetenceTests(unittest.TestCase):
    def test_parse_competence_converts_display_to_folder_name(self):
        competence = parse_competence("06/2026")

        self.assertEqual(competence.display, "06/2026")
        self.assertEqual(competence.folder_name, "062026")

    def test_parse_competence_rejects_invalid_formats(self):
        for value in ["6/2026", "13/2026", "00/2026", "062026", "06/26"]:
            with self.subTest(value=value):
                with self.assertRaises(CompetenceError):
                    parse_competence(value)


if __name__ == "__main__":
    unittest.main()
