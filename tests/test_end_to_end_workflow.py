import shutil
import unittest
import uuid
from contextlib import contextmanager
from pathlib import Path

from openpyxl import Workbook, load_workbook

from ma_contabil_automacao.domain.enums import ClientRowStatus, DocumentKind
from ma_contabil_automacao.integrations.excel.excel_client_repository import ExcelClientRepository
from ma_contabil_automacao.integrations.excel.report_exporter import SendReportExporter
from ma_contabil_automacao.integrations.folders.filesystem_document_locator import FilesystemDocumentLocator
from ma_contabil_automacao.integrations.gmail.mock_email_sender import MockEmailSender
from ma_contabil_automacao.integrations.history.jsonl_send_history_repository import JsonlSendHistoryRepository
from ma_contabil_automacao.modules.guias_fgts_inss.controller import GuiasController


class EndToEndWorkflowTests(unittest.TestCase):
    def test_full_safe_workflow_from_excel_and_folders_to_report_and_history(self):
        with self._temporary_directory() as temp_dir:
            base = Path(temp_dir)
            root = base / "clientes"
            excel_path = base / "clientes.xlsx"
            history_path = base / "history.jsonl"
            report_path = base / "relatorio.xlsx"

            self._write_client_workbook(excel_path)
            self._write_pdf(root, "01 - PRONTO", "INSS", "062026", "GuiaPagamento_062026.pdf")
            self._write_pdf(root, "01 - PRONTO", "FGTS", "062026", "FGTS A.pdf")
            self._write_pdf(root, "01 - PRONTO", "FGTS", "062026", "FGTS B.pdf")
            self._write_das(root, "01 - PRONTO", "062026", "M A CONTABIL DAS-062026.pdf")
            self._write_das(root, "01 - PRONTO", "062026", "SIMPLES NACIONAL 062026.pdf")
            self._write_pdf(root, "02 - INATIVO", "INSS", "062026", "GuiaPagamento_062026.pdf")
            self._write_pdf(root, "02 - INATIVO", "FGTS", "062026", "FGTS.pdf")
            self._write_das(root, "02 - INATIVO", "062026", "DAS.pdf")

            controller = GuiasController(
                client_repository=ExcelClientRepository(excel_path),
                document_locator=FilesystemDocumentLocator(root),
                email_sender=MockEmailSender(),
                history_repository=JsonlSendHistoryRepository(history_path),
            )

            rows = controller.locate_documents("06/2026")
            self.assertEqual([row.client.folder_name for row in rows], ["01 - PRONTO"])
            row = rows[0]
            self.assertEqual(row.status, ClientRowStatus.NEEDS_CHOICE)

            controller.choose_document(row, DocumentKind.DAS, row.das.candidates[0])
            self.assertEqual(row.status, ClientRowStatus.READY)

            preview = controller.create_preview(row, test_mode=True, test_recipient="teste@example.com")
            result = controller.send_preview(preview)
            SendReportExporter().export([result], report_path)

            history = JsonlSendHistoryRepository(history_path).list_all()
            self.assertEqual(len(history), 1)
            self.assertEqual(history[0].recipient, "teste@example.com")
            self.assertTrue(history[0].test_mode)
            self.assertTrue(report_path.exists())

            workbook = load_workbook(report_path, read_only=True)
            try:
                self.assertEqual(workbook["Relatorio"]["A2"].value, "01 - PRONTO")
            finally:
                workbook.close()

    def _write_client_workbook(self, path: Path) -> None:
        workbook = Workbook()
        sheet = workbook.active
        sheet.append(["Pasta", "Email", "Ativo"])
        sheet.append(["01 - PRONTO", "cliente@example.com", "Sim"])
        sheet.append(["02 - INATIVO", "inativo@example.com", "Nao"])
        workbook.save(path)
        workbook.close()

    def _write_pdf(self, root: Path, client_name: str, kind: str, competence: str, file_name: str) -> None:
        folder = root / client_name / "Departamento Pessoal" / kind / competence
        folder.mkdir(parents=True, exist_ok=True)
        (folder / file_name).write_bytes(b"%PDF-1.4\n%simulado")

    def _write_das(self, root: Path, client_name: str, competence: str, file_name: str) -> None:
        folder = root / client_name / "Documentos" / "SIMPLES NACIONAL" / competence
        folder.mkdir(parents=True, exist_ok=True)
        (folder / file_name).write_bytes(b"%PDF-1.4\n%simulado")

    @contextmanager
    def _temporary_directory(self):
        base = Path("work") / "test-temp"
        base.mkdir(parents=True, exist_ok=True)
        path = base / f"e2e-{uuid.uuid4().hex}"
        path.mkdir()
        try:
            yield str(path)
        finally:
            shutil.rmtree(path, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
