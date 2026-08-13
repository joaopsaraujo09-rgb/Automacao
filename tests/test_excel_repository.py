import shutil
import unittest
import uuid
from contextlib import contextmanager
from pathlib import Path

from openpyxl import Workbook

from ma_contabil_automacao.domain.enums import ClientRowStatus
from ma_contabil_automacao.integrations.excel.excel_client_repository import ExcelClientRepository
from ma_contabil_automacao.integrations.folders.filesystem_document_locator import FilesystemDocumentLocator
from ma_contabil_automacao.integrations.gmail.mock_email_sender import MockEmailSender
from ma_contabil_automacao.modules.guias_fgts_inss.controller import GuiasController


class ExcelClientRepositoryTests(unittest.TestCase):
    def test_excel_repository_reads_only_active_clients(self):
        with self._temporary_directory() as temp_dir:
            workbook_path = Path(temp_dir) / "clientes.xlsx"
            self._write_workbook(
                workbook_path,
                [
                    ["Pasta", "Email", "Ativo"],
                    ["01 - PEDRO MARCELINO", "pedro@example.com", "Sim"],
                    ["02 - LUCIANO TARCHICHE", "luciano@example.com", "Nao"],
                    ["03 - CLAUDIA LUZIA", "", "Sim"],
                ],
            )

            clients = ExcelClientRepository(workbook_path).list_active_clients()

            self.assertEqual([client.folder_name for client in clients], ["01 - PEDRO MARCELINO", "03 - CLAUDIA LUZIA"])
            self.assertEqual([client.email for client in clients], ["pedro@example.com", ""])

    def test_excel_repository_accepts_header_aliases_and_boolean_active_values(self):
        with self._temporary_directory() as temp_dir:
            workbook_path = Path(temp_dir) / "clientes.xlsx"
            self._write_workbook(
                workbook_path,
                [
                    ["Cliente", "E-mail", "Status"],
                    ["01 - ATIVO", "ativo@example.com", True],
                    ["02 - INATIVO", "inativo@example.com", False],
                ],
            )

            clients = ExcelClientRepository(workbook_path).list_active_clients()

            self.assertEqual(len(clients), 1)
            self.assertEqual(clients[0].folder_name, "01 - ATIVO")
            self.assertEqual(clients[0].email, "ativo@example.com")

    def test_excel_repository_requires_expected_headers(self):
        with self._temporary_directory() as temp_dir:
            workbook_path = Path(temp_dir) / "clientes.xlsx"
            self._write_workbook(workbook_path, [["Empresa", "Email"], ["01 - TESTE", "teste@example.com"]])

            with self.assertRaises(ValueError):
                ExcelClientRepository(workbook_path).list_active_clients()

    def test_controller_uses_excel_registry_with_real_folders(self):
        with self._temporary_directory() as temp_dir:
            root = Path(temp_dir) / "clientes"
            workbook_path = Path(temp_dir) / "clientes.xlsx"
            self._write_documents(root, "01 - PRONTO")
            self._write_documents(root, "02 - INATIVO")
            self._write_documents(root, "03 - SEM EMAIL")
            self._write_workbook(
                workbook_path,
                [
                    ["Pasta", "Email", "Ativo"],
                    ["01 - PRONTO", "pronto@example.com", "Sim"],
                    ["02 - INATIVO", "inativo@example.com", "Nao"],
                    ["03 - SEM EMAIL", "", "Sim"],
                ],
            )

            controller = GuiasController(
                client_repository=ExcelClientRepository(workbook_path),
                document_locator=FilesystemDocumentLocator(root),
                email_sender=MockEmailSender(),
            )

            rows = controller.locate_documents("06/2026")

            self.assertEqual([row.client.folder_name for row in rows], ["01 - PRONTO", "03 - SEM EMAIL"])
            statuses = {row.client.folder_name: row.status for row in rows}
            self.assertEqual(statuses["01 - PRONTO"], ClientRowStatus.READY)
            self.assertEqual(statuses["03 - SEM EMAIL"], ClientRowStatus.NO_EMAIL)

    def _write_workbook(self, path: Path, rows: list[list[object]]) -> None:
        workbook = Workbook()
        sheet = workbook.active
        for row in rows:
            sheet.append(row)
        workbook.save(path)
        workbook.close()

    def _write_documents(self, root: Path, client_name: str) -> None:
        for kind in ["INSS", "FGTS"]:
            folder = root / client_name / "Departamento Pessoal" / kind / "062026"
            folder.mkdir(parents=True, exist_ok=True)
            file_name = "GuiaPagamento.pdf" if kind == "INSS" else "FGTS.pdf"
            (folder / file_name).write_text("conteudo simulado", encoding="utf-8")
        das_folder = root / client_name / "Documentos" / "SIMPLES NACIONAL" / "062026"
        das_folder.mkdir(parents=True, exist_ok=True)
        (das_folder / "DAS.pdf").write_text("conteudo simulado", encoding="utf-8")

    @contextmanager
    def _temporary_directory(self):
        base = Path("work") / "test-temp"
        base.mkdir(parents=True, exist_ok=True)
        path = base / f"excel-{uuid.uuid4().hex}"
        path.mkdir()
        try:
            yield str(path)
        finally:
            shutil.rmtree(path, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
