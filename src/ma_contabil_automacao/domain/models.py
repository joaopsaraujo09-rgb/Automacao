from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from ma_contabil_automacao.domain.email_addresses import split_email_addresses
from ma_contabil_automacao.domain.enums import ClientRowStatus, DocumentKind


@dataclass(frozen=True, slots=True)
class Competence:
    display: str
    folder_name: str


@dataclass(frozen=True, slots=True)
class Client:
    folder_name: str
    email: str
    active: bool = True

    @property
    def has_email(self) -> bool:
        return bool(self.email_addresses)

    @property
    def email_addresses(self) -> tuple[str, ...]:
        return tuple(split_email_addresses(self.email))

    @property
    def display_name(self) -> str:
        return self.folder_name


@dataclass(slots=True)
class DocumentSelection:
    kind: DocumentKind
    candidates: list[Path] = field(default_factory=list)
    selected: Path | None = None

    @property
    def is_missing(self) -> bool:
        return not self.candidates

    @property
    def needs_choice(self) -> bool:
        return len(self.candidates) > 1 and self.selected is None

    @property
    def is_ready(self) -> bool:
        return self.selected is not None and not self.needs_choice

    @property
    def display_name(self) -> str:
        if self.selected:
            return self.selected.name
        if self.needs_choice:
            return "Multiplo"
        return "Nao encontrado"


@dataclass(slots=True)
class ClientDocumentRow:
    client: Client
    competence: Competence
    base_path: Path
    das: DocumentSelection
    fgts: DocumentSelection
    inss: DocumentSelection
    selected: bool = False
    status: ClientRowStatus = ClientRowStatus.PENDING
    observation: str = ""

    @property
    def files_display(self) -> str:
        files = [doc.display_name for doc in self.documents if doc.selected]
        return " / ".join(files) if files else "-"

    @property
    def can_send(self) -> bool:
        return (
            self.client.has_email
            and all(doc.is_ready for doc in self.documents)
            and self.status in {ClientRowStatus.READY, ClientRowStatus.SENT}
        )

    @property
    def selected_paths(self) -> list[Path]:
        return [doc.selected for doc in self.documents if doc.selected is not None]

    @property
    def documents(self) -> tuple[DocumentSelection, DocumentSelection]:
        return (self.inss, self.das)


@dataclass(frozen=True, slots=True)
class EmailPreview:
    client_name: str
    competence: str
    recipients: tuple[str, ...]
    subject: str
    message: str
    attachments: tuple[Path, ...]
    test_mode: bool

    @property
    def recipient(self) -> str:
        return ", ".join(self.recipients)


@dataclass(frozen=True, slots=True)
class SendResult:
    client_name: str
    success: bool
    hour: str
    observation: str


@dataclass(frozen=True, slots=True)
class SendHistoryRecord:
    client_name: str
    competence: str
    recipient: str
    subject: str
    success: bool
    hour: str
    observation: str
    attachments: tuple[str, ...]
    test_mode: bool
