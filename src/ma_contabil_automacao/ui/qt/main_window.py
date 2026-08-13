from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QAction, QColor
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFileDialog,
    QFormLayout,
    QHBoxLayout,
    QHeaderView,
    QInputDialog,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QToolBar,
    QVBoxLayout,
    QWidget,
)

from ma_contabil_automacao.core.settings import save_settings, settings
from ma_contabil_automacao.domain.enums import ClientRowStatus, DocumentKind
from ma_contabil_automacao.domain.models import ClientDocumentRow, EmailPreview, SendResult
from ma_contabil_automacao.integrations.excel.excel_client_repository import ExcelClientRepository
from ma_contabil_automacao.integrations.excel.report_exporter import SendReportExporter
from ma_contabil_automacao.integrations.folders.filesystem_document_locator import FilesystemDocumentLocator
from ma_contabil_automacao.integrations.folders.folder_client_repository import FolderClientRepository
from ma_contabil_automacao.integrations.gmail.gmail_account_manager import GmailAccountManager, GmailCredentialsMissing
from ma_contabil_automacao.integrations.gmail.gmail_email_sender import GmailEmailSender
from ma_contabil_automacao.integrations.gmail.mock_email_sender import MockEmailSender
from ma_contabil_automacao.integrations.history.jsonl_send_history_repository import JsonlSendHistoryRepository
from ma_contabil_automacao.modules.guias_fgts_inss.controller import GuiasController


STATUS_COLORS = {
    ClientRowStatus.READY: QColor("#1f8f4d"),
    ClientRowStatus.SENT: QColor("#1f8f4d"),
    ClientRowStatus.NEEDS_CHOICE: QColor("#b7791f"),
    ClientRowStatus.PENDING: QColor("#c53030"),
    ClientRowStatus.NO_EMAIL: QColor("#c53030"),
    ClientRowStatus.ERROR: QColor("#c53030"),
}


class ConfirmationDialog(QDialog):
    def __init__(self, preview: EmailPreview, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Conferencia obrigatoria")
        self.setMinimumWidth(560)

        layout = QVBoxLayout(self)
        form = QFormLayout()
        form.addRow("Empresa", QLabel(preview.client_name))
        form.addRow("Competencia", QLabel(preview.competence))
        form.addRow("Destino", QLabel(preview.recipient))
        form.addRow("Assunto", QLabel(preview.subject))

        files = QLabel("\n".join(f"- {path.name}" for path in preview.attachments))
        form.addRow("Arquivos", files)
        layout.addLayout(form)

        message = QLabel(preview.message)
        message.setWordWrap(True)
        layout.addWidget(message)

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Cancel | QDialogButtonBox.StandardButton.Ok)
        buttons.button(QDialogButtonBox.StandardButton.Ok).setText("Enviar")
        buttons.button(QDialogButtonBox.StandardButton.Cancel).setText("Cancelar")
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)


class HistoryDialog(QDialog):
    headers = ["Cliente", "Competencia", "Destino", "Resultado", "Hora", "Modo", "Arquivos", "Observacao"]

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Historico de envios")
        self.resize(980, 560)
        self.records = JsonlSendHistoryRepository().list_recent()

        layout = QVBoxLayout(self)
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Pesquisar cliente, competencia ou destino")
        self.search_input.textChanged.connect(self._render)
        layout.addWidget(self.search_input)

        self.table = QTableWidget(0, len(self.headers))
        self.table.setHorizontalHeaderLabels(self.headers)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.table.setAlternatingRowColors(True)
        layout.addWidget(self.table)

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)
        self._render()

    def _render(self) -> None:
        query = self.search_input.text().strip().lower()

        def matches(record) -> bool:
            text = " ".join([record.client_name, record.competence, record.recipient, record.subject]).lower()
            return query in text

        visible = [record for record in self.records if matches(record)]
        self.table.setRowCount(len(visible))
        for row_index, record in enumerate(visible):
            values = [
                record.client_name,
                record.competence,
                record.recipient,
                "Sucesso" if record.success else "Erro",
                record.hour,
                "Teste" if record.test_mode else "Real",
                " / ".join(Path(path).name for path in record.attachments),
                record.observation,
            ]
            for col, value in enumerate(values):
                item = QTableWidgetItem(value)
                item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEditable)
                self.table.setItem(row_index, col, item)


class GmailSettingsDialog(QDialog):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.manager = GmailAccountManager(
            credentials_path=settings.gmail_credentials_path or Path("config") / "google_credentials.json",
            token_path=settings.gmail_token_path,
            account_path=settings.gmail_account_path,
        )
        self.setWindowTitle("Configuracoes do Gmail")
        self.setMinimumWidth(640)
        self._build_ui()
        self._refresh()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)

        info = QLabel(
            "A conta remetente e a Conta Google autorizada neste computador. "
            "Na primeira configuracao, o sistema pode pedir o arquivo OAuth do Google Cloud e copia-lo para a pasta config."
        )
        info.setWordWrap(True)
        layout.addWidget(info)

        form = QFormLayout()
        self.status_label = QLabel()
        self.name_label = QLabel()
        self.email_label = QLabel()
        self.credentials_label = QLabel()
        form.addRow("Status", self.status_label)
        form.addRow("Nome", self.name_label)
        form.addRow("E-mail remetente", self.email_label)
        form.addRow("Arquivo OAuth", self.credentials_label)
        layout.addLayout(form)

        actions = QHBoxLayout()
        self.connect_button = QPushButton("Conectar conta Google")
        self.connect_button.clicked.connect(self.connect_account)
        actions.addWidget(self.connect_button)

        self.change_button = QPushButton("Trocar Conta")
        self.change_button.clicked.connect(self.change_account)
        actions.addWidget(self.change_button)

        self.disconnect_button = QPushButton("Desconectar")
        self.disconnect_button.clicked.connect(self.disconnect_account)
        actions.addWidget(self.disconnect_button)
        layout.addLayout(actions)

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def _refresh(self) -> None:
        status = self.manager.status()
        self.status_label.setText("Conectado" if status.connected else "Nao conectado")
        self.name_label.setText(status.name or "-")
        self.email_label.setText(status.email or "-")
        credentials_path = Path(status.credentials_path)
        credentials_status = f"{credentials_path} ({'encontrado' if credentials_path.exists() else 'nao encontrado'})"
        self.credentials_label.setText(credentials_status)

    def connect_account(self) -> None:
        credentials_source = None
        if not self.manager.credentials_path.exists():
            QMessageBox.information(
                self,
                "Arquivo OAuth necessario",
                "Para conectar ao Gmail, selecione uma vez o arquivo credentials.json criado no Google Cloud. "
                "O sistema copiara esse arquivo para config\\google_credentials.json e nao pedira novamente.",
            )
            selected, _ = QFileDialog.getOpenFileName(
                self,
                "Selecionar credentials.json do Google",
                "",
                "JSON (*.json)",
            )
            if not selected:
                return
            credentials_source = Path(selected)

        try:
            self.manager.connect(credentials_source_path=credentials_source)
        except (GmailCredentialsMissing, FileNotFoundError, RuntimeError, OSError) as exc:
            QMessageBox.warning(self, "Gmail", str(exc))
            return
        self._refresh()
        QMessageBox.information(self, "Gmail", "Conta Google conectada com sucesso.")

    def change_account(self) -> None:
        self.manager.disconnect(remove_credentials=False)
        self.connect_account()

    def disconnect_account(self) -> None:
        if QMessageBox.question(self, "Desconectar", "Remover a autorizacao Gmail deste computador?") != QMessageBox.StandardButton.Yes:
            return
        self.manager.disconnect(remove_credentials=False)
        self._refresh()


class MainWindow(QMainWindow):
    headers = ["Cliente", "Email", "INSS", "Simples Nacional", "Arquivos", "Status", "Selecionar"]

    def __init__(self, controller: GuiasController) -> None:
        super().__init__()
        self.controller = controller
        self.rows: list[ClientDocumentRow] = []
        self.visible_rows: list[ClientDocumentRow] = []
        self.last_results: list[SendResult] = []

        self.setWindowTitle("M.A. Contabil Automacao")
        self.resize(1180, 720)
        self._build_ui()
        self._update_gmail_status()

    def _build_ui(self) -> None:
        self._build_menu()
        toolbar = QToolBar("Principal")
        self.addToolBar(toolbar)

        toolbar.addWidget(QLabel("Pasta raiz"))
        self.root_path_input = QLineEdit(str(settings.root_clients_path or ""))
        self.root_path_input.setPlaceholderText(r"Z:\CLIENTES DO ESCRITORIO")
        self.root_path_input.setFixedWidth(260)
        toolbar.addWidget(self.root_path_input)

        self.browse_button = QPushButton("...")
        self.browse_button.setFixedWidth(34)
        self.browse_button.clicked.connect(self.browse_root_path)
        toolbar.addWidget(self.browse_button)

        toolbar.addWidget(QLabel("Cadastro Excel"))
        self.excel_path_input = QLineEdit(str(settings.excel_clients_path or ""))
        self.excel_path_input.setPlaceholderText("clientes.xlsx")
        self.excel_path_input.setFixedWidth(220)
        toolbar.addWidget(self.excel_path_input)

        self.browse_excel_button = QPushButton("...")
        self.browse_excel_button.setFixedWidth(34)
        self.browse_excel_button.clicked.connect(self.browse_excel_path)
        toolbar.addWidget(self.browse_excel_button)

        toolbar.addSeparator()
        toolbar.addWidget(QLabel("Competencia"))
        self.competence_input = QLineEdit(settings.last_competence)
        self.competence_input.setFixedWidth(110)
        toolbar.addWidget(self.competence_input)

        self.locate_button = QPushButton("Localizar Documentos")
        self.locate_button.clicked.connect(self.locate_documents)
        toolbar.addWidget(self.locate_button)

        toolbar.addSeparator()
        toolbar.addWidget(QLabel("Pesquisa"))
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Cliente ou e-mail")
        self.search_input.textChanged.connect(self.apply_filters)
        toolbar.addWidget(self.search_input)

        self.filter_combo = QComboBox()
        self.filter_combo.addItems(["Todos", "Prontos", "Pendentes", "Sem Email"])
        self.filter_combo.currentTextChanged.connect(self.apply_filters)
        toolbar.addWidget(self.filter_combo)

        toolbar.addSeparator()
        self.test_mode = QCheckBox("Modo Teste")
        toolbar.addWidget(self.test_mode)
        self.test_email = QLineEdit()
        self.test_email.setPlaceholderText("email de teste")
        self.test_email.setText(settings.test_recipient)
        self.test_email.setFixedWidth(220)
        toolbar.addWidget(self.test_email)

        toolbar.addSeparator()
        self.gmail_enabled = QCheckBox("Gmail Real")
        self.gmail_enabled.setChecked(settings.use_gmail_api)
        toolbar.addWidget(self.gmail_enabled)

        self.gmail_status_label = QLabel()
        self.gmail_status_label.setToolTip("Configure em Configuracoes > Gmail.")
        toolbar.addWidget(self.gmail_status_label)

        central = QWidget()
        layout = QVBoxLayout(central)

        actions = QHBoxLayout()
        self.view_button = QPushButton("Visualizar")
        self.view_button.clicked.connect(self.preview_current)
        actions.addWidget(self.view_button)

        self.open_folder_button = QPushButton("Abrir Pasta")
        self.open_folder_button.clicked.connect(self.open_current_folder)
        actions.addWidget(self.open_folder_button)

        self.send_button = QPushButton("Enviar")
        self.send_button.clicked.connect(self.send_selected)
        actions.addWidget(self.send_button)

        self.export_report_button = QPushButton("Exportar Relatorio")
        self.export_report_button.clicked.connect(self.export_last_report)
        actions.addWidget(self.export_report_button)

        self.history_button = QPushButton("Historico")
        self.history_button.clicked.connect(self.show_history)
        actions.addWidget(self.history_button)
        actions.addStretch()
        layout.addLayout(actions)

        self.table = QTableWidget(0, len(self.headers))
        self.table.setHorizontalHeaderLabels(self.headers)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.table.setAlternatingRowColors(True)
        self.table.doubleClicked.connect(self.preview_current)
        layout.addWidget(self.table)

        self.status_label = QLabel("Etapa 1: dados simulados. Nenhum e-mail real sera enviado.")
        layout.addWidget(self.status_label)

        self.setCentralWidget(central)

    def _build_menu(self) -> None:
        settings_menu = self.menuBar().addMenu("Configuracoes")
        gmail_action = QAction("Gmail", self)
        gmail_action.triggered.connect(self.show_gmail_settings)
        settings_menu.addAction(gmail_action)

    def browse_root_path(self) -> None:
        selected = QFileDialog.getExistingDirectory(self, "Selecionar pasta principal dos clientes", self.root_path_input.text())
        if selected:
            self.root_path_input.setText(selected)

    def browse_excel_path(self) -> None:
        selected, _ = QFileDialog.getOpenFileName(
            self,
            "Selecionar planilha de clientes",
            self.excel_path_input.text(),
            "Planilhas Excel (*.xlsx *.xlsm)",
        )
        if selected:
            self.excel_path_input.setText(selected)

    def locate_documents(self) -> None:
        root_path = self.root_path_input.text().strip()
        excel_path = self.excel_path_input.text().strip()
        if excel_path and not root_path:
            QMessageBox.warning(self, "Pasta raiz obrigatoria", "Informe a pasta raiz dos clientes para localizar os documentos.")
            return

        if root_path:
            path = Path(root_path)
            client_repository = ExcelClientRepository(Path(excel_path)) if excel_path else FolderClientRepository(path)
            self.controller.set_data_sources(
                client_repository=client_repository,
                document_locator=FilesystemDocumentLocator(path),
            )
            settings.root_clients_path = path
            settings.excel_clients_path = Path(excel_path) if excel_path else None
        else:
            self.controller.reset_data_sources()
            settings.root_clients_path = None
            settings.excel_clients_path = None
        settings.last_competence = self.competence_input.text().strip()
        settings.test_recipient = self.test_email.text().strip()
        self._save_gmail_settings()
        save_settings()

        try:
            self.rows = self.controller.locate_documents(self.competence_input.text())
        except (ValueError, FileNotFoundError, NotADirectoryError) as exc:
            QMessageBox.warning(self, "Nao foi possivel localizar", str(exc))
            return
        self.apply_filters()
        mode = "Excel + pastas reais" if excel_path else ("pastas reais" if root_path else "dados simulados")
        self.status_label.setText(f"{len(self.rows)} clientes carregados usando {mode}.")

    def apply_filters(self) -> None:
        query = self.search_input.text().strip().lower()
        selected_filter = self.filter_combo.currentText()

        def matches(row: ClientDocumentRow) -> bool:
            text_match = query in row.client.display_name.lower() or query in row.client.email.lower()
            if not text_match:
                return False
            if selected_filter == "Prontos":
                return row.status in {ClientRowStatus.READY, ClientRowStatus.SENT}
            if selected_filter == "Pendentes":
                return row.status in {ClientRowStatus.PENDING, ClientRowStatus.NEEDS_CHOICE, ClientRowStatus.ERROR}
            if selected_filter == "Sem Email":
                return row.status == ClientRowStatus.NO_EMAIL
            return True

        self.visible_rows = [row for row in self.rows if matches(row)]
        self._render_table()

    def _render_table(self) -> None:
        self.table.setRowCount(len(self.visible_rows))
        for row_index, row in enumerate(self.visible_rows):
            values = [
                row.client.display_name,
                self._email_display(row),
                row.inss.display_name,
                row.das.display_name,
                row.files_display,
                row.status.value,
            ]
            for col, value in enumerate(values):
                item = QTableWidgetItem(value)
                item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEditable)
                if col == 5:
                    item.setForeground(STATUS_COLORS.get(row.status, QColor("#333333")))
                self.table.setItem(row_index, col, item)

            checkbox_item = QTableWidgetItem()
            checkbox_item.setFlags(Qt.ItemFlag.ItemIsUserCheckable | Qt.ItemFlag.ItemIsEnabled)
            checkbox_item.setCheckState(Qt.CheckState.Checked if row.selected else Qt.CheckState.Unchecked)
            self.table.setItem(row_index, 6, checkbox_item)

    def _email_display(self, row: ClientDocumentRow) -> str:
        addresses = row.client.email_addresses
        if len(addresses) <= 1:
            return row.client.email or "-"
        return f"{len(addresses)} destinatarios: " + ", ".join(addresses)

    def _sync_selection(self) -> None:
        for table_row, row in enumerate(self.visible_rows):
            item = self.table.item(table_row, 6)
            row.selected = item.checkState() == Qt.CheckState.Checked if item else False

    def _current_row(self) -> ClientDocumentRow | None:
        index = self.table.currentRow()
        if index < 0 or index >= len(self.visible_rows):
            return None
        return self.visible_rows[index]

    def preview_current(self) -> None:
        row = self._current_row()
        if row is None:
            QMessageBox.information(self, "Visualizar", "Selecione um cliente.")
            return
        self._resolve_choices(row)
        try:
            preview = self.controller.create_preview(row, self.test_mode.isChecked(), self.test_email.text())
        except ValueError as exc:
            QMessageBox.warning(self, "Envio bloqueado", str(exc))
            self.apply_filters()
            return
        dialog = ConfirmationDialog(preview, self)
        dialog.exec()

    def send_selected(self) -> None:
        if not self._configure_email_sender():
            return
        self._sync_selection()
        selected = [row for row in self.rows if row.selected]
        if not selected:
            current = self._current_row()
            selected = [current] if current else []
        if not selected:
            QMessageBox.information(self, "Enviar", "Selecione pelo menos um cliente.")
            return

        if QMessageBox.question(self, "Confirmar envio", f"Enviar {len(selected)} cliente(s) selecionado(s)?") != QMessageBox.StandardButton.Yes:
            return

        results: list[SendResult] = []
        for row in selected:
            self._resolve_choices(row)
            try:
                preview = self.controller.create_preview(row, self.test_mode.isChecked(), self.test_email.text())
            except ValueError as exc:
                QMessageBox.warning(self, "Envio bloqueado", f"{row.client.display_name}: {exc}")
                continue
            dialog = ConfirmationDialog(preview, self)
            if dialog.exec() == QDialog.DialogCode.Accepted:
                results.append(self.controller.send_preview(preview))
        self.apply_filters()
        self.last_results = results
        self._show_results(results)

    def _resolve_choices(self, row: ClientDocumentRow) -> None:
        for selection in row.documents:
            if selection.needs_choice:
                names = [path.name for path in selection.candidates]
                chosen, ok = QInputDialog.getItem(self, "Escolher PDF", f"{selection.kind.value} de {row.client.display_name}", names, 0, False)
                if ok and chosen:
                    selected_path = next(path for path in selection.candidates if path.name == chosen)
                    self.controller.choose_document(row, selection.kind, selected_path)

    def open_current_folder(self) -> None:
        row = self._current_row()
        if row is None:
            QMessageBox.information(self, "Abrir Pasta", "Selecione um cliente.")
            return
        QMessageBox.information(self, "Abrir Pasta", self.controller.mock_open_folder_message(row))

    def _show_results(self, results: list[SendResult]) -> None:
        if not results:
            return
        lines = ["Cliente | Resultado | Hora | Observacao"]
        for result in results:
            status = "Sucesso" if result.success else "Erro"
            lines.append(f"{result.client_name} | {status} | {result.hour} | {result.observation}")
        QMessageBox.information(self, "Relatorio de envio", "\n".join(lines))

    def export_last_report(self) -> None:
        if not self.last_results:
            QMessageBox.information(self, "Exportar Relatorio", "Nao ha relatorio de envio para exportar.")
            return
        selected, _ = QFileDialog.getSaveFileName(
            self,
            "Salvar relatorio de envio",
            "relatorio_envio.xlsx",
            "Planilhas Excel (*.xlsx)",
        )
        if not selected:
            return
        try:
            output = SendReportExporter().export(self.last_results, Path(selected))
        except (ValueError, RuntimeError) as exc:
            QMessageBox.warning(self, "Exportar Relatorio", str(exc))
            return
        QMessageBox.information(self, "Exportar Relatorio", f"Relatorio salvo em:\n{output}")

    def show_history(self) -> None:
        HistoryDialog(self).exec()

    def show_gmail_settings(self) -> None:
        GmailSettingsDialog(self).exec()
        self._update_gmail_status()

    def maybe_show_gmail_assistant(self) -> None:
        if GmailAccountManager(
            credentials_path=settings.gmail_credentials_path or Path("config") / "google_credentials.json",
            token_path=settings.gmail_token_path,
            account_path=settings.gmail_account_path,
        ).status().connected:
            return
        if QMessageBox.question(
            self,
            "Configurar Gmail",
            "Nenhuma conta Gmail esta conectada. Deseja abrir a configuracao agora?",
        ) == QMessageBox.StandardButton.Yes:
            self.show_gmail_settings()

    def _configure_email_sender(self) -> bool:
        self._save_gmail_settings()
        save_settings()
        if not self.gmail_enabled.isChecked():
            self.controller.set_email_sender(MockEmailSender())
            return True

        manager = GmailAccountManager(
            credentials_path=settings.gmail_credentials_path or Path("config") / "google_credentials.json",
            token_path=settings.gmail_token_path,
            account_path=settings.gmail_account_path,
        )
        if not manager.status().connected:
            QMessageBox.information(self, "Gmail", "Conecte uma conta Google antes de enviar com Gmail Real.")
            self.show_gmail_settings()
        if not manager.status().connected:
            return False

        self.controller.set_email_sender(
            GmailEmailSender(
                credentials_path=manager.credentials_path,
                token_path=settings.gmail_token_path,
            )
        )
        return True

    def _save_gmail_settings(self) -> None:
        settings.use_gmail_api = self.gmail_enabled.isChecked()
        settings.gmail_credentials_path = settings.gmail_credentials_path or Path("config") / "google_credentials.json"
        self._update_gmail_status()

    def _update_gmail_status(self) -> None:
        if not hasattr(self, "gmail_status_label"):
            return
        status = GmailAccountManager(
            credentials_path=settings.gmail_credentials_path or Path("config") / "google_credentials.json",
            token_path=settings.gmail_token_path,
            account_path=settings.gmail_account_path,
        ).status()
        if status.connected:
            self.gmail_status_label.setText(f"Conectado: {status.email or status.name or 'Conta Google'}")
        else:
            self.gmail_status_label.setText("Nao conectado")


def run(controller: GuiasController, argv: list[str]) -> int:
    app = QApplication(argv)
    window = MainWindow(controller)
    window.show()
    QTimer.singleShot(700, window.maybe_show_gmail_assistant)
    return app.exec()
