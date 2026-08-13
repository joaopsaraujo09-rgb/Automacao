from __future__ import annotations

import base64
import mimetypes
from datetime import datetime
from email.message import EmailMessage
from pathlib import Path

from ma_contabil_automacao.domain.models import EmailPreview, SendResult
from ma_contabil_automacao.integrations.gmail.gmail_account_manager import load_authorized_credentials


class GmailEmailSender:
    def __init__(
        self,
        credentials_path: Path,
        token_path: Path,
        service=None,
    ) -> None:
        self.credentials_path = credentials_path
        self.token_path = token_path
        self._service = service

    def send(self, preview: EmailPreview) -> SendResult:
        try:
            service = self._service or self._build_service()
            raw = create_raw_message(preview)
            response = service.users().messages().send(userId="me", body={"raw": raw}).execute()
            message_id = response.get("id", "sem-id")
            return SendResult(
                client_name=preview.client_name,
                success=True,
                hour=datetime.now().strftime("%H:%M:%S"),
                observation=f"E-mail enviado pelo Gmail. ID: {message_id}",
            )
        except Exception as exc:
            return SendResult(
                client_name=preview.client_name,
                success=False,
                hour=datetime.now().strftime("%H:%M:%S"),
                observation=f"Falha no envio pelo Gmail: {exc}",
            )

    def _build_service(self):
        creds = self._load_credentials()
        from googleapiclient.discovery import build

        return build("gmail", "v1", credentials=creds)

    def _load_credentials(self):
        return load_authorized_credentials(self.credentials_path, self.token_path, interactive=False)


def create_raw_message(preview: EmailPreview) -> str:
    message = create_email_message(preview)
    return base64.urlsafe_b64encode(message.as_bytes()).decode()


def create_email_message(preview: EmailPreview) -> EmailMessage:
    message = EmailMessage()
    message["To"] = preview.recipient
    message["Subject"] = preview.subject
    message.set_content(preview.message)

    for attachment in preview.attachments:
        if not attachment.exists():
            raise FileNotFoundError(f"Anexo nao encontrado: {attachment}")
        content_type, _ = mimetypes.guess_type(attachment.name)
        maintype, subtype = (content_type or "application/octet-stream").split("/", 1)
        message.add_attachment(
            attachment.read_bytes(),
            maintype=maintype,
            subtype=subtype,
            filename=attachment.name,
        )

    return message
