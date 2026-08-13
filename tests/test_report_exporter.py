import shutil
import unittest
import uuid
from contextlib import contextmanager
from pathlib import Path

from openpyxl import load_workbook

from ma_contabil_automacao.domain.models import SendResult
from ma_contabil_automacao.integrations.excel.report_exporter import SendReportExporter


class SendReportExporterTests(unittest.TestCase):
    def test_export_send_results_to_excel(self):
        with self._temporary_directory() as temp_dir:
            output = Path(temp_dir) / "relatorio.xlsx"
            results = [
                SendResult("01 - CLIENTE", True, "10:30:00", "Enviado"),
                SendResult("02 - CLIENTE", False, "10:31:00", "Falha"),
            ]

            SendReportExporter().export(results, output)

            workbook = load_workbook(output, read_only=True)
            try:
                sheet = workbook["Relatorio"]
                values = list(sheet.values)
            finally:
                workbook.close()

            self.assertEqual(values[0], ("Cliente", "Resultado", "Hora", "Observacao"))
            self.assertEqual(values[1], ("01 - CLIENTE", "Sucesso", "10:30:00", "Enviado"))
            self.assertEqual(values[2], ("02 - CLIENTE", "Erro", "10:31:00", "Falha"))

    @contextmanager
    def _temporary_directory(self):
        base = Path("work") / "test-temp"
        base.mkdir(parents=True, exist_ok=True)
        path = base / f"report-{uuid.uuid4().hex}"
        path.mkdir()
        try:
            yield str(path)
        finally:
            shutil.rmtree(path, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
