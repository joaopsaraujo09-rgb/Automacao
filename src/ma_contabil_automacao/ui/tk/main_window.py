from __future__ import annotations

import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, simpledialog, ttk

from ma_contabil_automacao.core.settings import save_settings, settings
from ma_contabil_automacao.domain.enums import ClientRowStatus
from ma_contabil_automacao.domain.models import ClientDocumentRow, SendResult
from ma_contabil_automacao.integrations.excel.excel_client_repository import ExcelClientRepository
from ma_contabil_automacao.integrations.excel.report_exporter import SendReportExporter
from ma_contabil_automacao.integrations.folders.filesystem_document_locator import FilesystemDocumentLocator
from ma_contabil_automacao.integrations.folders.folder_client_repository import FolderClientRepository
from ma_contabil_automacao.integrations.gmail.gmail_account_manager import GmailAccountManager, GmailCredentialsMissing
from ma_contabil_automacao.integrations.gmail.gmail_email_sender import GmailEmailSender
from ma_contabil_automacao.integrations.gmail.mock_email_sender import MockEmailSender
from ma_contabil_automacao.integrations.history.jsonl_send_history_repository import JsonlSendHistoryRepository
from ma_contabil_automacao.modules.guias_fgts_inss.controller import GuiasController


class TkMainWindow:
    def __init__(self, controller: GuiasController) -> None:
        self.controller = controller
        self.rows: list[ClientDocumentRow] = []
        self.visible_rows: list[ClientDocumentRow] = []
        self.last_results: list[SendResult] = []

        self.root = tk.Tk()
        self.root.title("M.A. Contabil Automacao")
        self.root.geometry("1120x680")
        self._build_ui()
        self._update_gmail_status()
        self.root.after(700, self.maybe_show_gmail_assistant)

    def _build_ui(self) -> None:
        menu_bar = tk.Menu(self.root)
        settings_menu = tk.Menu(menu_bar, tearoff=0)
        settings_menu.add_command(label="Gmail", command=self.show_gmail_settings)
        menu_bar.add_cascade(label="Configuracoes", menu=settings_menu)
        self.root.config(menu=menu_bar)

        top = ttk.Frame(self.root, padding=10)
        top.pack(fill=tk.X)

        ttk.Label(top, text="Pasta raiz").pack(side=tk.LEFT)
        self.root_path = tk.StringVar(value=str(settings.root_clients_path or ""))
        ttk.Entry(top, width=34, textvariable=self.root_path).pack(side=tk.LEFT, padx=4)
        ttk.Button(top, text="...", width=3, command=self.browse_root_path).pack(side=tk.LEFT, padx=(0, 10))

        ttk.Label(top, text="Excel").pack(side=tk.LEFT)
        self.excel_path = tk.StringVar(value=str(settings.excel_clients_path or ""))
        ttk.Entry(top, width=28, textvariable=self.excel_path).pack(side=tk.LEFT, padx=4)
        ttk.Button(top, text="...", width=3, command=self.browse_excel_path).pack(side=tk.LEFT, padx=(0, 10))

        ttk.Label(top, text="Competencia").pack(side=tk.LEFT)
        self.competence = tk.StringVar(value=settings.last_competence)
        ttk.Entry(top, width=10, textvariable=self.competence).pack(side=tk.LEFT, padx=6)
        ttk.Button(top, text="Localizar Documentos", command=self.locate_documents).pack(side=tk.LEFT, padx=4)

        ttk.Label(top, text="Pesquisa").pack(side=tk.LEFT, padx=(18, 4))
        self.search = tk.StringVar()
        self.search.trace_add("write", lambda *_: self.apply_filters())
        ttk.Entry(top, width=28, textvariable=self.search).pack(side=tk.LEFT)

        self.filter_value = tk.StringVar(value="Todos")
        filter_combo = ttk.Combobox(top, width=12, textvariable=self.filter_value, state="readonly")
        filter_combo["values"] = ("Todos", "Prontos", "Pendentes", "Sem Email")
        filter_combo.bind("<<ComboboxSelected>>", lambda *_: self.apply_filters())
        filter_combo.pack(side=tk.LEFT, padx=8)

        self.test_mode = tk.BooleanVar(value=False)
        ttk.Checkbutton(top, text="Modo Teste", variable=self.test_mode).pack(side=tk.LEFT, padx=(20, 4))
        self.test_email = tk.StringVar(value=settings.test_recipient)
        ttk.Entry(top, width=28, textvariable=self.test_email).pack(side=tk.LEFT)

        gmail = ttk.Frame(self.root, padding=(10, 0, 10, 8))
        gmail.pack(fill=tk.X)
        self.gmail_enabled = tk.BooleanVar(value=settings.use_gmail_api)
        ttk.Checkbutton(gmail, text="Gmail Real", variable=self.gmail_enabled).pack(side=tk.LEFT, padx=(0, 8))
        self.gmail_status = tk.StringVar(value="Nao conectado")
        ttk.Label(gmail, textvariable=self.gmail_status).pack(side=tk.LEFT, padx=(12, 0))

        actions = ttk.Frame(self.root, padding=(10, 0, 10, 8))
        actions.pack(fill=tk.X)
        ttk.Button(actions, text="Visualizar", command=self.preview_current).pack(side=tk.LEFT, padx=4)
        ttk.Button(actions, text="Abrir Pasta", command=self.open_current_folder).pack(side=tk.LEFT, padx=4)
        ttk.Button(actions, text="Enviar", command=self.send_selected).pack(side=tk.LEFT, padx=4)
        ttk.Button(actions, text="Exportar Relatorio", command=self.export_last_report).pack(side=tk.LEFT, padx=4)
        ttk.Button(actions, text="Historico", command=self.show_history).pack(side=tk.LEFT, padx=4)

        columns = ("cliente", "email", "inss", "das", "arquivos", "status")
        self.tree = ttk.Treeview(self.root, columns=columns, show="headings", selectmode="extended")
        headings = {
            "cliente": "Cliente",
            "email": "Email",
            "inss": "INSS",
            "das": "Simples Nacional",
            "arquivos": "Arquivos",
            "status": "Status",
        }
        for col, text in headings.items():
            self.tree.heading(col, text=text)
            self.tree.column(col, width=160, stretch=True)
        self.tree.bind("<Double-1>", lambda *_: self.preview_current())
        self.tree.pack(fill=tk.BOTH, expand=True, padx=10, pady=4)

        self.status = tk.StringVar(value="Etapa 1: dados simulados. Nenhum e-mail real sera enviado.")
        ttk.Label(self.root, textvariable=self.status, padding=10).pack(fill=tk.X)

    def browse_root_path(self) -> None:
        selected = filedialog.askdirectory(title="Selecionar pasta principal dos clientes", initialdir=self.root_path.get() or None)
        if selected:
            self.root_path.set(selected)

    def browse_excel_path(self) -> None:
        selected = filedialog.askopenfilename(
            title="Selecionar planilha de clientes",
            initialfile=self.excel_path.get() or None,
            filetypes=[("Planilhas Excel", "*.xlsx *.xlsm")],
        )
        if selected:
            self.excel_path.set(selected)

    def locate_documents(self) -> None:
        root_path = self.root_path.get().strip()
        excel_path = self.excel_path.get().strip()
        if excel_path and not root_path:
            messagebox.showwarning("Pasta raiz obrigatoria", "Informe a pasta raiz dos clientes para localizar os documentos.")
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
        settings.last_competence = self.competence.get().strip()
        settings.test_recipient = self.test_email.get().strip()
        self._save_gmail_settings()
        save_settings()

        try:
            self.rows = self.controller.locate_documents(self.competence.get())
        except (ValueError, FileNotFoundError, NotADirectoryError) as exc:
            messagebox.showwarning("Nao foi possivel localizar", str(exc))
            return
        self.apply_filters()
        mode = "Excel + pastas reais" if excel_path else ("pastas reais" if root_path else "dados simulados")
        self.status.set(f"{len(self.rows)} clientes carregados usando {mode}.")

    def apply_filters(self) -> None:
        query = self.search.get().strip().lower()
        selected_filter = self.filter_value.get()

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
        for item in self.tree.get_children():
            self.tree.delete(item)
        for index, row in enumerate(self.visible_rows):
            self.tree.insert(
                "",
                tk.END,
                iid=str(index),
                values=(
                    row.client.display_name,
                    self._email_display(row),
                    row.inss.display_name,
                    row.das.display_name,
                    row.files_display,
                    row.status.value,
                ),
            )

    def _email_display(self, row: ClientDocumentRow) -> str:
        addresses = row.client.email_addresses
        if len(addresses) <= 1:
            return row.client.email or "-"
        return f"{len(addresses)} destinatarios: " + ", ".join(addresses)

    def _current_rows(self) -> list[ClientDocumentRow]:
        selected = self.tree.selection()
        return [self.visible_rows[int(item)] for item in selected]

    def preview_current(self) -> None:
        rows = self._current_rows()
        if not rows:
            messagebox.showinfo("Visualizar", "Selecione um cliente.")
            return
        row = rows[0]
        self._resolve_choices(row)
        try:
            preview = self.controller.create_preview(row, self.test_mode.get(), self.test_email.get())
        except ValueError as exc:
            messagebox.showwarning("Envio bloqueado", str(exc))
            self.apply_filters()
            return
        messagebox.showinfo(
            "Conferencia obrigatoria",
            "\n".join(
                [
                    f"Empresa: {preview.client_name}",
                    f"Competencia: {preview.competence}",
                    f"Destino: {preview.recipient}",
                    f"Assunto: {preview.subject}",
                    "Arquivos:",
                    *[f"- {path.name}" for path in preview.attachments],
                    "",
                    preview.message,
                ]
            ),
        )

    def send_selected(self) -> None:
        if not self._configure_email_sender():
            return
        selected = self._current_rows()
        if not selected:
            messagebox.showinfo("Enviar", "Selecione pelo menos um cliente.")
            return
        if not messagebox.askyesno("Confirmar envio", f"Enviar {len(selected)} cliente(s) selecionado(s)?"):
            return
        results: list[SendResult] = []
        for row in selected:
            self._resolve_choices(row)
            try:
                preview = self.controller.create_preview(row, self.test_mode.get(), self.test_email.get())
            except ValueError as exc:
                messagebox.showwarning("Envio bloqueado", f"{row.client.display_name}: {exc}")
                continue
            confirmation = "\n".join(
                [
                    f"Empresa: {preview.client_name}",
                    f"Destino: {preview.recipient}",
                    f"Assunto: {preview.subject}",
                    "Arquivos:",
                    *[f"- {path.name}" for path in preview.attachments],
                ]
            )
            if messagebox.askyesno("Conferencia obrigatoria", confirmation + "\n\nEnviar agora?"):
                results.append(self.controller.send_preview(preview))
        self.apply_filters()
        self.last_results = results
        self._show_results(results)

    def _resolve_choices(self, row: ClientDocumentRow) -> None:
        for selection in row.documents:
            if selection.needs_choice:
                names = [path.name for path in selection.candidates]
                chosen = simpledialog.askstring(
                    "Escolher PDF",
                    f"{selection.kind.value} de {row.client.display_name}\nOpcoes:\n" + "\n".join(names),
                )
                if chosen in names:
                    selected_path = next(path for path in selection.candidates if path.name == chosen)
                    self.controller.choose_document(row, selection.kind, selected_path)

    def open_current_folder(self) -> None:
        rows = self._current_rows()
        if not rows:
            messagebox.showinfo("Abrir Pasta", "Selecione um cliente.")
            return
        messagebox.showinfo("Abrir Pasta", self.controller.mock_open_folder_message(rows[0]))

    def _show_results(self, results: list[SendResult]) -> None:
        if not results:
            return
        lines = ["Cliente | Resultado | Hora | Observacao"]
        for result in results:
            status = "Sucesso" if result.success else "Erro"
            lines.append(f"{result.client_name} | {status} | {result.hour} | {result.observation}")
        messagebox.showinfo("Relatorio de envio", "\n".join(lines))

    def export_last_report(self) -> None:
        if not self.last_results:
            messagebox.showinfo("Exportar Relatorio", "Nao ha relatorio de envio para exportar.")
            return
        selected = filedialog.asksaveasfilename(
            title="Salvar relatorio de envio",
            initialfile="relatorio_envio.xlsx",
            defaultextension=".xlsx",
            filetypes=[("Planilhas Excel", "*.xlsx")],
        )
        if not selected:
            return
        try:
            output = SendReportExporter().export(self.last_results, Path(selected))
        except (ValueError, RuntimeError) as exc:
            messagebox.showwarning("Exportar Relatorio", str(exc))
            return
        messagebox.showinfo("Exportar Relatorio", f"Relatorio salvo em:\n{output}")

    def show_history(self) -> None:
        window = tk.Toplevel(self.root)
        window.title("Historico de envios")
        window.geometry("1000x560")

        search = tk.StringVar()
        ttk.Entry(window, textvariable=search).pack(fill=tk.X, padx=10, pady=8)

        columns = ("cliente", "competencia", "destino", "resultado", "hora", "modo", "arquivos", "observacao")
        tree = ttk.Treeview(window, columns=columns, show="headings")
        headings = {
            "cliente": "Cliente",
            "competencia": "Competencia",
            "destino": "Destino",
            "resultado": "Resultado",
            "hora": "Hora",
            "modo": "Modo",
            "arquivos": "Arquivos",
            "observacao": "Observacao",
        }
        for column, text in headings.items():
            tree.heading(column, text=text)
            tree.column(column, width=120, stretch=True)
        tree.pack(fill=tk.BOTH, expand=True, padx=10, pady=(0, 10))

        records = JsonlSendHistoryRepository().list_recent()

        def render(*_):
            for item in tree.get_children():
                tree.delete(item)
            query = search.get().strip().lower()
            for record in records:
                text = " ".join([record.client_name, record.competence, record.recipient, record.subject]).lower()
                if query not in text:
                    continue
                tree.insert(
                    "",
                    tk.END,
                    values=(
                        record.client_name,
                        record.competence,
                        record.recipient,
                        "Sucesso" if record.success else "Erro",
                        record.hour,
                        "Teste" if record.test_mode else "Real",
                        " / ".join(Path(path).name for path in record.attachments),
                        record.observation,
                    ),
                )

        search.trace_add("write", render)
        render()

    def show_gmail_settings(self) -> None:
        window = tk.Toplevel(self.root)
        window.title("Configuracoes do Gmail")
        window.geometry("660x300")
        manager = GmailAccountManager(
            credentials_path=settings.gmail_credentials_path or Path("config") / "google_credentials.json",
            token_path=settings.gmail_token_path,
            account_path=settings.gmail_account_path,
        )

        status_var = tk.StringVar()
        name_var = tk.StringVar()
        email_var = tk.StringVar()
        credentials_var = tk.StringVar()

        ttk.Label(
            window,
            text=(
                "A conta remetente e a Conta Google autorizada neste computador. "
                "Na primeira configuracao, selecione o credentials.json uma vez; o sistema copiara para config."
            ),
            wraplength=620,
        ).pack(fill=tk.X, padx=10, pady=10)

        form = ttk.Frame(window, padding=10)
        form.pack(fill=tk.X)
        for label, variable in [
            ("Status", status_var),
            ("Nome", name_var),
            ("E-mail remetente", email_var),
            ("Arquivo OAuth", credentials_var),
        ]:
            row = ttk.Frame(form)
            row.pack(fill=tk.X, pady=2)
            ttk.Label(row, text=label, width=18).pack(side=tk.LEFT)
            ttk.Label(row, textvariable=variable).pack(side=tk.LEFT)

        def refresh():
            status = manager.status()
            status_var.set("Conectado" if status.connected else "Nao conectado")
            name_var.set(status.name or "-")
            email_var.set(status.email or "-")
            path = Path(status.credentials_path)
            credentials_var.set(f"{path} ({'encontrado' if path.exists() else 'nao encontrado'})")
            self._update_gmail_status()

        def connect(force=False):
            credentials_source = None
            if force:
                manager.disconnect(remove_credentials=False)
            if not manager.credentials_path.exists():
                messagebox.showinfo(
                    "Arquivo OAuth necessario",
                    "Selecione uma vez o credentials.json criado no Google Cloud. "
                    "O sistema copiara esse arquivo para config\\google_credentials.json.",
                    parent=window,
                )
                selected = filedialog.askopenfilename(
                    title="Selecionar credentials.json do Google",
                    filetypes=[("JSON", "*.json")],
                    parent=window,
                )
                if not selected:
                    return
                credentials_source = Path(selected)
            try:
                manager.connect(credentials_source_path=credentials_source)
            except (GmailCredentialsMissing, FileNotFoundError, RuntimeError, OSError) as exc:
                messagebox.showwarning("Gmail", str(exc), parent=window)
                return
            refresh()
            messagebox.showinfo("Gmail", "Conta Google conectada com sucesso.", parent=window)

        def disconnect():
            if messagebox.askyesno("Desconectar", "Remover a autorizacao Gmail deste computador?", parent=window):
                manager.disconnect(remove_credentials=False)
                refresh()

        actions = ttk.Frame(window, padding=10)
        actions.pack(fill=tk.X)
        ttk.Button(actions, text="Conectar conta Google", command=lambda: connect(False)).pack(side=tk.LEFT, padx=4)
        ttk.Button(actions, text="Trocar Conta", command=lambda: connect(True)).pack(side=tk.LEFT, padx=4)
        ttk.Button(actions, text="Desconectar", command=disconnect).pack(side=tk.LEFT, padx=4)
        refresh()

    def maybe_show_gmail_assistant(self) -> None:
        manager = GmailAccountManager(
            credentials_path=settings.gmail_credentials_path or Path("config") / "google_credentials.json",
            token_path=settings.gmail_token_path,
            account_path=settings.gmail_account_path,
        )
        if manager.status().connected:
            return
        if messagebox.askyesno("Configurar Gmail", "Nenhuma conta Gmail esta conectada. Deseja abrir a configuracao agora?"):
            self.show_gmail_settings()

    def _configure_email_sender(self) -> bool:
        self._save_gmail_settings()
        save_settings()
        if not self.gmail_enabled.get():
            self.controller.set_email_sender(MockEmailSender())
            return True

        manager = GmailAccountManager(
            credentials_path=settings.gmail_credentials_path or Path("config") / "google_credentials.json",
            token_path=settings.gmail_token_path,
            account_path=settings.gmail_account_path,
        )
        if not manager.status().connected:
            messagebox.showinfo("Gmail", "Conecte uma conta Google antes de enviar com Gmail Real.")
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
        settings.use_gmail_api = self.gmail_enabled.get()
        settings.gmail_credentials_path = settings.gmail_credentials_path or Path("config") / "google_credentials.json"
        self._update_gmail_status()

    def _update_gmail_status(self) -> None:
        if not hasattr(self, "gmail_status"):
            return
        status = GmailAccountManager(
            credentials_path=settings.gmail_credentials_path or Path("config") / "google_credentials.json",
            token_path=settings.gmail_token_path,
            account_path=settings.gmail_account_path,
        ).status()
        if status.connected:
            self.gmail_status.set(f"Conectado: {status.email or status.name or 'Conta Google'}")
        else:
            self.gmail_status.set("Nao conectado")

    def run(self) -> int:
        self.root.mainloop()
        return 0


def run(controller: GuiasController, argv: list[str]) -> int:
    del argv
    return TkMainWindow(controller).run()
