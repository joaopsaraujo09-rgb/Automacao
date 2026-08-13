from __future__ import annotations

import logging
import os
from datetime import datetime
from pathlib import Path

from ma_contabil_automacao.domain.competence import parse_competence
from ma_contabil_automacao.domain.email_addresses import invalid_email_addresses, split_email_addresses
from ma_contabil_automacao.domain.enums import ClientRowStatus, DocumentKind
from ma_contabil_automacao.domain.models import ClientDocumentRow, DocumentSelection, EmailPreview, SendHistoryRecord, SendResult
from ma_contabil_automacao.modules.guias_fgts_inss.ports import ClientRepository, DocumentLocator, EmailSender, SendHistoryRepository

logger = logging.getLogger(__name__)


class GuiasController:
    def __init__(
        self,
        client_repository: ClientRepository,
        document_locator: DocumentLocator,
        email_sender: EmailSender,
        history_repository: SendHistoryRepository | None = None,
    ) -> None:
        self.client_repository = client_repository
        self.document_locator = document_locator
        self._default_client_repository = client_repository
        self._default_document_locator = document_locator
        self.email_sender = email_sender
        self.history_repository = history_repository
        self.rows: list[ClientDocumentRow] = []

    def set_data_sources(self, client_repository: ClientRepository, document_locator: DocumentLocator) -> None:
        self.client_repository = client_repository
        self.document_locator = document_locator
        self.rows = []

    def reset_data_sources(self) -> None:
        self.set_data_sources(self._default_client_repository, self._default_document_locator)

    def set_email_sender(self, email_sender: EmailSender) -> None:
        self.email_sender = email_sender

    def locate_documents(self, competence_text: str) -> list[ClientDocumentRow]:
        competence = parse_competence(competence_text)
        rows: list[ClientDocumentRow] = []
        for client in self.client_repository.list_active_clients():
            row = self.document_locator.locate_for_client(client, competence)
            row.status, row.observation = self._evaluate_row(row)
            if row.status != ClientRowStatus.READY:
                logger.warning(
                    "Cliente %s com status %s na competencia %s: %s",
                    row.client.display_name,
                    row.status.value,
                    competence.display,
                    row.observation,
                )
            rows.append(row)

        self.rows = rows
        logger.info("Documentos localizados para competencia %s: %s cliente(s)", competence.display, len(rows))
        return rows

    def choose_document(self, row: ClientDocumentRow, kind: DocumentKind, selected_path: Path) -> None:
        selection = next(doc for doc in row.documents if doc.kind == kind)
        selection.selected = selected_path
        row.status, row.observation = self._evaluate_row(row)
        logger.info(
            "PDF escolhido manualmente para %s/%s: %s",
            row.client.display_name,
            kind.value,
            selected_path,
        )

    def create_preview(
        self,
        row: ClientDocumentRow,
        test_mode: bool,
        test_recipient: str = "",
    ) -> EmailPreview:
        if not row.can_send:
            logger.warning("Conferencia bloqueada para %s: %s", row.client.display_name, row.observation)
            raise ValueError(row.observation or "Cliente nao esta pronto para envio.")

        recipient_source = test_recipient if test_mode else row.client.email
        recipients = tuple(split_email_addresses(recipient_source))
        if test_mode and not recipients:
            raise ValueError("Informe o e-mail de teste.")
        invalid_recipients = invalid_email_addresses(recipient_source)
        if invalid_recipients:
            raise ValueError("E-mail invalido: " + ", ".join(invalid_recipients))

        subject_prefix = "[TESTE] " if test_mode else ""
        subject = f"{subject_prefix}Guias INSS e Simples Nacional - {row.competence.display} - {row.client.display_name}"
        message = (
            "Prezados,\n\n"
            f"Segue em anexo as guias de INSS e Simples Nacional da competencia {row.competence.display}.\n\n"
            "Atenciosamente,\nM.A. Contabil Gestao Empresarial Ltda."
        )
        return EmailPreview(
            client_name=row.client.display_name,
            competence=row.competence.display,
            recipients=recipients,
            subject=subject,
            message=message,
            attachments=tuple(row.selected_paths),
            test_mode=test_mode,
        )

    def send_preview(self, preview: EmailPreview) -> SendResult:
        result = self.email_sender.send(preview)
        for row in self.rows:
            if row.client.display_name == preview.client_name:
                row.status = ClientRowStatus.SENT if result.success else ClientRowStatus.ERROR
                row.observation = result.observation
                break
        if result.success:
            logger.info("Envio concluido para %s: %s", preview.client_name, result.observation)
        else:
            logger.error("Falha de envio para %s: %s", preview.client_name, result.observation)
        self._append_history(preview, result)
        return result

    def mock_open_folder_message(self, row: ClientDocumentRow) -> str:
        if row.base_path.exists():
            os.startfile(row.base_path)
            logger.info("Pasta aberta para %s: %s", row.client.display_name, row.base_path)
            return f"Pasta aberta: {row.base_path}"
        logger.warning("Pasta nao encontrada para %s: %s", row.client.display_name, row.base_path)
        return f"Pasta nao encontrada: {row.base_path}"

    def _evaluate_row(self, row: ClientDocumentRow) -> tuple[ClientRowStatus, str]:
        missing = [doc.kind.value for doc in row.documents if doc.is_missing]
        if missing:
            return ClientRowStatus.PENDING, "PDF nao encontrado: " + ", ".join(missing)

        multiples = [doc.kind.value for doc in row.documents if doc.needs_choice]
        if multiples:
            return ClientRowStatus.NEEDS_CHOICE, "Escolha o PDF correto: " + ", ".join(multiples)

        if not row.client.has_email:
            return ClientRowStatus.NO_EMAIL, "Cliente sem e-mail cadastrado."

        invalid_recipients = invalid_email_addresses(row.client.email)
        if invalid_recipients:
            return ClientRowStatus.NO_EMAIL, "E-mail invalido: " + ", ".join(invalid_recipients)

        return ClientRowStatus.READY, "Pronto para conferencia."

    def _append_history(self, preview: EmailPreview, result: SendResult) -> None:
        if self.history_repository is None:
            return
        record = SendHistoryRecord(
            client_name=preview.client_name,
            competence=preview.competence,
            recipient=preview.recipient,
            subject=preview.subject,
            success=result.success,
            hour=result.hour,
            observation=result.observation,
            attachments=tuple(str(path) for path in preview.attachments),
            test_mode=preview.test_mode,
        )
        try:
            self.history_repository.append(record)
        except Exception:
            logger.exception("Nao foi possivel gravar historico de envio para %s", preview.client_name)


def build_manual_send_result(client_name: str, observation: str) -> SendResult:
    return SendResult(
        client_name=client_name,
        success=False,
        hour=datetime.now().strftime("%H:%M:%S"),
        observation=observation,
    )


def make_selection(kind: DocumentKind, names: list[str]) -> DocumentSelection:
    candidates = [Path(name) for name in names]
    selected = candidates[0] if len(candidates) == 1 else None
    return DocumentSelection(kind=kind, candidates=candidates, selected=selected)
