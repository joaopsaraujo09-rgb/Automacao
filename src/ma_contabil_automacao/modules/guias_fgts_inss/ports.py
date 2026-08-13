from __future__ import annotations

from pathlib import Path
from typing import Protocol

from ma_contabil_automacao.domain.models import Client, ClientDocumentRow, Competence, EmailPreview, SendHistoryRecord, SendResult


class ClientRepository(Protocol):
    def list_active_clients(self) -> list[Client]:
        raise NotImplementedError


class DocumentLocator(Protocol):
    def locate_for_client(self, client: Client, competence: Competence) -> ClientDocumentRow:
        raise NotImplementedError


class EmailSender(Protocol):
    def send(self, preview: EmailPreview) -> SendResult:
        raise NotImplementedError


class SendHistoryRepository(Protocol):
    def append(self, record: SendHistoryRecord) -> None:
        raise NotImplementedError


class FolderOpener(Protocol):
    def open_folder(self, path: Path) -> None:
        raise NotImplementedError
