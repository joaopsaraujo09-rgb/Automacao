import base64
import shutil
import unittest
import uuid
from contextlib import contextmanager
from email import message_from_bytes
from email.policy import default
from pathlib import Path

from ma_contabil_automacao.domain.models import EmailPreview
from ma_contabil_automacao.integrations.gmail.gmail_email_sender import GmailEmailSender, create_raw_message


class GmailEmailSenderTests(unittest.TestCase):
    def test_create_raw_message_preserves_recipient_subject_body_and_attachments(self):
        with self._temporary_directory() as temp_dir:
            pdf = Path(temp_dir) / "Guia INSS Junho.pdf"
            pdf.write_bytes(b"%PDF-conteudo")
            preview = EmailPreview(
                client_name="01 - CLIENTE",
                competence="06/2026",
                recipients=("cliente@example.com", "financeiro@example.com"),
                subject="[TESTE] Guias INSS e Simples Nacional",
                message="Segue em anexo.",
                attachments=(pdf,),
                test_mode=True,
            )

            raw = create_raw_message(preview)
            decoded = base64.urlsafe_b64decode(raw.encode())
            message = message_from_bytes(decoded, policy=default)

            self.assertEqual(message["To"], "cliente@example.com, financeiro@example.com")
            self.assertEqual(message["Subject"], "[TESTE] Guias INSS e Simples Nacional")
            self.assertTrue(message.is_multipart())
            attachments = list(message.iter_attachments())
            self.assertEqual(len(attachments), 1)
            self.assertEqual(attachments[0].get_filename(), "Guia INSS Junho.pdf")
            self.assertEqual(attachments[0].get_content_type(), "application/pdf")
            self.assertEqual(attachments[0].get_payload(decode=True), b"%PDF-conteudo")

    def test_gmail_sender_posts_raw_message_to_gmail_service(self):
        with self._temporary_directory() as temp_dir:
            pdf = Path(temp_dir) / "INSS.pdf"
            pdf.write_bytes(b"%PDF-inss")
            preview = EmailPreview(
                client_name="01 - CLIENTE",
                competence="06/2026",
                recipients=("cliente@example.com",),
                subject="Guias",
                message="Mensagem",
                attachments=(pdf,),
                test_mode=False,
            )
            service = FakeGmailService()

            result = GmailEmailSender(
                credentials_path=Path("credentials.json"),
                token_path=Path("config/gmail_token.json"),
                service=service,
            ).send(preview)

            self.assertTrue(result.success)
            self.assertEqual(service.sent_user_id, "me")
            self.assertIn("raw", service.sent_body)

    @contextmanager
    def _temporary_directory(self):
        base = Path("work") / "test-temp"
        base.mkdir(parents=True, exist_ok=True)
        path = base / f"gmail-{uuid.uuid4().hex}"
        path.mkdir()
        try:
            yield str(path)
        finally:
            shutil.rmtree(path, ignore_errors=True)


class FakeGmailService:
    def __init__(self) -> None:
        self.sent_user_id = ""
        self.sent_body = {}

    def users(self):
        return self

    def messages(self):
        return self

    def send(self, userId, body):
        self.sent_user_id = userId
        self.sent_body = body
        return self

    def execute(self):
        return {"id": "fake-message-id"}


if __name__ == "__main__":
    unittest.main()
