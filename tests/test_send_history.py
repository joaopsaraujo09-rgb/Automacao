import shutil
import unittest
import uuid
from contextlib import contextmanager
from pathlib import Path

from ma_contabil_automacao.domain.models import EmailPreview, SendHistoryRecord
from ma_contabil_automacao.integrations.gmail.mock_email_sender import MockEmailSender
from ma_contabil_automacao.integrations.history.jsonl_send_history_repository import JsonlSendHistoryRepository
from ma_contabil_automacao.integrations.excel.mock_client_repository import MockClientRepository
from ma_contabil_automacao.integrations.folders.mock_document_locator import MockDocumentLocator
from ma_contabil_automacao.modules.guias_fgts_inss.controller import GuiasController


class SendHistoryTests(unittest.TestCase):
    def test_jsonl_history_repository_appends_and_reads_records(self):
        with self._temporary_directory() as temp_dir:
            path = Path(temp_dir) / "history.jsonl"
            repository = JsonlSendHistoryRepository(path)
            record = SendHistoryRecord(
                client_name="01 - CLIENTE",
                competence="06/2026",
                recipient="cliente@example.com",
                subject="Guias",
                success=True,
                hour="10:00:00",
                observation="Enviado",
                attachments=("INSS.pdf", "FGTS.pdf"),
                test_mode=False,
            )

            repository.append(record)
            records = repository.list_all()

            self.assertEqual(records, [record])

    def test_jsonl_history_repository_lists_recent_records_first(self):
        with self._temporary_directory() as temp_dir:
            path = Path(temp_dir) / "history.jsonl"
            repository = JsonlSendHistoryRepository(path)
            first = self._record("01 - PRIMEIRO")
            second = self._record("02 - SEGUNDO")

            repository.append(first)
            repository.append(second)

            self.assertEqual(repository.list_recent(limit=1), [second])
            self.assertEqual(repository.list_recent(limit=2), [second, first])

    def test_controller_records_send_history_when_repository_is_configured(self):
        with self._temporary_directory() as temp_dir:
            history_path = Path(temp_dir) / "send_history.jsonl"
            controller = GuiasController(
                client_repository=MockClientRepository(),
                document_locator=MockDocumentLocator(),
                email_sender=MockEmailSender(),
                history_repository=JsonlSendHistoryRepository(history_path),
            )
            row = controller.locate_documents("06/2026")[0]
            preview = controller.create_preview(row, test_mode=True, test_recipient="teste@example.com")

            controller.send_preview(preview)

            records = JsonlSendHistoryRepository(history_path).list_all()
            self.assertEqual(len(records), 1)
            self.assertEqual(records[0].client_name, row.client.display_name)
            self.assertEqual(records[0].recipient, "teste@example.com")
            self.assertTrue(records[0].test_mode)
            self.assertEqual(records[0].attachments, tuple(str(path) for path in preview.attachments))

    def _record(self, client_name: str) -> SendHistoryRecord:
        return SendHistoryRecord(
            client_name=client_name,
            competence="06/2026",
            recipient="cliente@example.com",
            subject="Guias",
            success=True,
            hour="10:00:00",
            observation="Enviado",
            attachments=("INSS.pdf", "FGTS.pdf"),
            test_mode=False,
        )

    @contextmanager
    def _temporary_directory(self):
        base = Path("work") / "test-temp"
        base.mkdir(parents=True, exist_ok=True)
        path = base / f"history-{uuid.uuid4().hex}"
        path.mkdir()
        try:
            yield str(path)
        finally:
            shutil.rmtree(path, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
