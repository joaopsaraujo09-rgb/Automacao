import unittest
from pathlib import Path

from ma_contabil_automacao.core.diagnostics import DiagnosticLevel, format_diagnostics, has_errors, run_diagnostics
from ma_contabil_automacao.core.settings import AppSettings, DEFAULT_GMAIL_CREDENTIALS_PATH, _resolve_gmail_credentials_path


class DiagnosticsTests(unittest.TestCase):
    def test_diagnostics_report_missing_required_openpyxl_as_error_or_ok(self):
        items = run_diagnostics(AppSettings())
        openpyxl_item = next(item for item in items if item.name == "openpyxl")

        self.assertIn(openpyxl_item.level, {DiagnosticLevel.OK, DiagnosticLevel.ERROR})
        self.assertIn("openpyxl", format_diagnostics(items))

    def test_diagnostics_flags_enabled_gmail_without_credentials(self):
        items = run_diagnostics(AppSettings(use_gmail_api=True, gmail_credentials_path=Path("work") / "missing-google-credentials.json"))
        gmail_item = next(item for item in items if item.name == "Gmail")

        self.assertEqual(gmail_item.level, DiagnosticLevel.ERROR)
        self.assertTrue(has_errors(items))

    def test_diagnostics_accepts_existing_paths(self):
        current_file = Path(__file__)
        current_dir = current_file.parent
        items = run_diagnostics(
            AppSettings(
                root_clients_path=current_dir,
                excel_clients_path=current_file,
                use_gmail_api=False,
            )
        )

        path_items = {item.name: item.level for item in items}
        self.assertEqual(path_items["Pasta raiz"], DiagnosticLevel.OK)
        self.assertEqual(path_items["Cadastro Excel"], DiagnosticLevel.OK)

    def test_legacy_credentials_filename_migrates_to_default_config_path(self):
        self.assertEqual(_resolve_gmail_credentials_path("credentials.json"), DEFAULT_GMAIL_CREDENTIALS_PATH)


if __name__ == "__main__":
    unittest.main()
