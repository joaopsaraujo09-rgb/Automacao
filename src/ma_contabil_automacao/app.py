from __future__ import annotations

import sys

from ma_contabil_automacao.core.logging_config import configure_logging
from ma_contabil_automacao.core.settings import load_settings
from ma_contabil_automacao.integrations.excel.mock_client_repository import MockClientRepository
from ma_contabil_automacao.integrations.folders.mock_document_locator import MockDocumentLocator
from ma_contabil_automacao.integrations.gmail.mock_email_sender import MockEmailSender
from ma_contabil_automacao.integrations.history.jsonl_send_history_repository import JsonlSendHistoryRepository
from ma_contabil_automacao.modules.guias_fgts_inss.controller import GuiasController
from ma_contabil_automacao.modules.guias_fgts_inss.ports import SendHistoryRepository


def build_controller(history_repository: SendHistoryRepository | None = None) -> GuiasController:
    return GuiasController(
        client_repository=MockClientRepository(),
        document_locator=MockDocumentLocator(),
        email_sender=MockEmailSender(),
        history_repository=history_repository,
    )


def main() -> int:
    configure_logging()
    load_settings()
    controller = build_controller(history_repository=JsonlSendHistoryRepository())

    try:
        from ma_contabil_automacao.ui.qt.main_window import run
    except ModuleNotFoundError:
        from ma_contabil_automacao.ui.tk.main_window import run

    return run(controller, sys.argv)
