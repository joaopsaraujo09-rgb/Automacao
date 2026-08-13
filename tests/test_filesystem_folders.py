import shutil
import unittest
import uuid
from contextlib import contextmanager
from pathlib import Path

from ma_contabil_automacao.domain.competence import parse_competence
from ma_contabil_automacao.domain.enums import ClientRowStatus
from ma_contabil_automacao.domain.models import Client
from ma_contabil_automacao.integrations.folders.filesystem_document_locator import FilesystemDocumentLocator
from ma_contabil_automacao.integrations.folders.folder_client_repository import FolderClientRepository
from ma_contabil_automacao.integrations.gmail.mock_email_sender import MockEmailSender
from ma_contabil_automacao.modules.guias_fgts_inss.controller import GuiasController


class FilesystemFolderTests(unittest.TestCase):
    def test_folder_repository_lists_client_directory_names(self):
        with self._temporary_directory() as temp_dir:
            root = Path(temp_dir)
            (root / "01 - PEDRO MARCELINO").mkdir()
            (root / "22 - O SABOIA AUTOCENTER").mkdir()
            (root / "cadastro.xlsx").write_text("nao deve entrar", encoding="utf-8")

            clients = FolderClientRepository(root).list_active_clients()

            self.assertEqual([client.folder_name for client in clients], ["01 - PEDRO MARCELINO", "22 - O SABOIA AUTOCENTER"])
            self.assertEqual([client.email for client in clients], ["", ""])

    def test_filesystem_locator_uses_payment_guide_for_inss_and_any_pdf_for_das(self):
        with self._temporary_directory() as temp_dir:
            root = Path(temp_dir)
            client_name = "01 - PEDRO MARCELINO"
            self._write(root, client_name, "INSS", "062026", "DeclaracaoCompleta.pdf")
            self._write(root, client_name, "INSS", "062026", "GuiaPagamento_50305619000182_062026.pdf")
            self._write(root, client_name, "INSS", "062026", "Recibo.pdf")
            self._write(root, client_name, "INSS", "062026", "ignorar.txt")
            self._write(root, client_name, "FGTS", "062026", "Recolhimento.pdf")
            self._write_das(root, client_name, "062026", "M A CONTABIL DAS-062026.pdf")

            row = FilesystemDocumentLocator(root).locate_for_client(
                Client(folder_name=client_name, email="cliente@example.com"),
                parse_competence("06/2026"),
            )

            self.assertEqual(row.inss.selected.name, "GuiaPagamento_50305619000182_062026.pdf")
            self.assertEqual(row.das.selected.name, "M A CONTABIL DAS-062026.pdf")

    def test_filesystem_locator_treats_inss_without_payment_guide_as_missing(self):
        with self._temporary_directory() as temp_dir:
            root = Path(temp_dir)
            client_name = "01 - PEDRO MARCELINO"
            self._write(root, client_name, "INSS", "062026", "DeclaracaoCompleta.pdf")
            self._write(root, client_name, "INSS", "062026", "Recibo.pdf")
            self._write(root, client_name, "FGTS", "062026", "FGTS.pdf")
            self._write_das(root, client_name, "062026", "DAS.pdf")

            row = FilesystemDocumentLocator(root).locate_for_client(
                Client(folder_name=client_name, email="cliente@example.com"),
                parse_competence("06/2026"),
            )

            self.assertTrue(row.inss.is_missing)

    def test_controller_evaluates_real_folder_statuses(self):
        with self._temporary_directory() as temp_dir:
            root = Path(temp_dir)
            self._write(root, "01 - PRONTO", "INSS", "062026", "GuiaPagamento.pdf")
            self._write(root, "01 - PRONTO", "FGTS", "062026", "FGTS A.pdf")
            self._write(root, "01 - PRONTO", "FGTS", "062026", "FGTS B.pdf")
            self._write_das(root, "01 - PRONTO", "062026", "DAS.pdf")
            self._write(root, "02 - MULTIPLO", "INSS", "062026", "GuiaPagamento.pdf")
            self._write(root, "02 - MULTIPLO", "FGTS", "062026", "FGTS.pdf")
            self._write_das(root, "02 - MULTIPLO", "062026", "DAS A.pdf")
            self._write_das(root, "02 - MULTIPLO", "062026", "DAS B.pdf")
            self._write(root, "03 - SEM PDF", "FGTS", "062026", "FGTS.pdf")
            self._write_das(root, "03 - SEM PDF", "062026", "DAS.pdf")
            self._write(root, "04 - SEM EMAIL", "INSS", "062026", "GuiaPagamento.pdf")
            self._write(root, "04 - SEM EMAIL", "FGTS", "062026", "FGTS.pdf")
            self._write_das(root, "04 - SEM EMAIL", "062026", "DAS.pdf")

            controller = GuiasController(
                client_repository=FolderClientRepository(
                    root,
                    email_lookup={
                        "01 - PRONTO": "pronto@example.com",
                        "02 - MULTIPLO": "multiplo@example.com",
                        "03 - SEM PDF": "sempdf@example.com",
                    },
                ),
                document_locator=FilesystemDocumentLocator(root),
                email_sender=MockEmailSender(),
            )

            rows = controller.locate_documents("06/2026")
            statuses = {row.client.folder_name: row.status for row in rows}

            self.assertEqual(statuses["01 - PRONTO"], ClientRowStatus.READY)
            self.assertEqual(statuses["02 - MULTIPLO"], ClientRowStatus.NEEDS_CHOICE)
            self.assertEqual(statuses["03 - SEM PDF"], ClientRowStatus.PENDING)
            self.assertEqual(statuses["04 - SEM EMAIL"], ClientRowStatus.NO_EMAIL)

    def _write(self, root: Path, client_name: str, kind: str, competence: str, file_name: str) -> None:
        folder = root / client_name / "Departamento Pessoal" / kind / competence
        folder.mkdir(parents=True, exist_ok=True)
        (folder / file_name).write_text("conteudo simulado", encoding="utf-8")

    def _write_das(self, root: Path, client_name: str, competence: str, file_name: str) -> None:
        folder = root / client_name / "Documentos" / "SIMPLES NACIONAL" / competence
        folder.mkdir(parents=True, exist_ok=True)
        (folder / file_name).write_text("conteudo simulado", encoding="utf-8")

    @contextmanager
    def _temporary_directory(self):
        base = Path("work") / "test-temp"
        base.mkdir(parents=True, exist_ok=True)
        path = base / f"case-{uuid.uuid4().hex}"
        path.mkdir()
        try:
            yield str(path)
        finally:
            shutil.rmtree(path, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
