import shutil
import unittest
import uuid
from contextlib import contextmanager
from pathlib import Path

from openpyxl import load_workbook

from ma_contabil_automacao.integrations.excel.client_template_exporter import ClientTemplateExporter


class ClientTemplateExporterTests(unittest.TestCase):
    def test_export_client_template_with_expected_headers_and_examples(self):
        with self._temporary_directory() as temp_dir:
            output = Path(temp_dir) / "modelo.xlsx"

            ClientTemplateExporter().export(output)

            workbook = load_workbook(output, read_only=True)
            try:
                sheet = workbook["Clientes"]
                values = list(sheet.values)
            finally:
                workbook.close()

            self.assertEqual(values[0], ("Pasta", "Email", "Ativo"))
            self.assertEqual(values[1][0], "01 - PEDRO MARCELINO")
            self.assertEqual(values[1][2], "Sim")

    @contextmanager
    def _temporary_directory(self):
        base = Path("work") / "test-temp"
        base.mkdir(parents=True, exist_ok=True)
        path = base / f"template-{uuid.uuid4().hex}"
        path.mkdir()
        try:
            yield str(path)
        finally:
            shutil.rmtree(path, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
