from __future__ import annotations

import importlib.util
import sys
from dataclasses import dataclass
from enum import StrEnum

from ma_contabil_automacao.core.settings import AppSettings


class DiagnosticLevel(StrEnum):
    OK = "OK"
    WARNING = "AVISO"
    ERROR = "ERRO"


@dataclass(frozen=True, slots=True)
class DiagnosticItem:
    level: DiagnosticLevel
    name: str
    message: str
    action: str = ""


def run_diagnostics(settings: AppSettings) -> list[DiagnosticItem]:
    checks = [
        _check_python_version(),
        _check_dependency("openpyxl", required=True),
        _check_dependency("PySide6", required=False, action="Instale as dependencias com: pip install -e ."),
        _check_dependency(
            "googleapiclient",
            required=False,
            action="Necessario apenas para Gmail real. Instale com: pip install -r requirements.txt",
        ),
        _check_path("Pasta raiz", settings.root_clients_path, required=False, must_be_dir=True),
        _check_path("Cadastro Excel", settings.excel_clients_path, required=False, must_be_dir=False),
        _check_gmail_settings(settings),
    ]
    return checks


def has_errors(items: list[DiagnosticItem]) -> bool:
    return any(item.level == DiagnosticLevel.ERROR for item in items)


def format_diagnostics(items: list[DiagnosticItem]) -> str:
    lines = ["Diagnostico M.A. Contabil Automacao", ""]
    for item in items:
        lines.append(f"[{item.level.value}] {item.name}: {item.message}")
        if item.action:
            lines.append(f"  Acao: {item.action}")
    return "\n".join(lines)


def _check_python_version() -> DiagnosticItem:
    version = sys.version_info
    current = f"{version.major}.{version.minor}.{version.micro}"
    if version >= (3, 13):
        return DiagnosticItem(DiagnosticLevel.OK, "Python", f"Versao {current}.")
    return DiagnosticItem(
        DiagnosticLevel.WARNING,
        "Python",
        f"Versao {current}. O projeto foi especificado para Python 3.13+.",
        "Instale Python 3.13+ para o ambiente final.",
    )


def _check_dependency(module_name: str, required: bool, action: str = "") -> DiagnosticItem:
    available = importlib.util.find_spec(module_name) is not None
    if available:
        return DiagnosticItem(DiagnosticLevel.OK, module_name, "Dependencia encontrada.")
    level = DiagnosticLevel.ERROR if required else DiagnosticLevel.WARNING
    return DiagnosticItem(level, module_name, "Dependencia nao encontrada.", action)


def _check_path(name, path, required: bool, must_be_dir: bool) -> DiagnosticItem:
    if path is None:
        level = DiagnosticLevel.ERROR if required else DiagnosticLevel.WARNING
        return DiagnosticItem(level, name, "Nao configurado.", "Configure este caminho na interface.")
    if not path.exists():
        level = DiagnosticLevel.ERROR if required else DiagnosticLevel.WARNING
        return DiagnosticItem(level, name, f"Caminho nao encontrado: {path}", "Verifique se a unidade de rede esta conectada.")
    if must_be_dir and not path.is_dir():
        return DiagnosticItem(DiagnosticLevel.ERROR, name, f"Nao e uma pasta: {path}")
    if not must_be_dir and not path.is_file():
        return DiagnosticItem(DiagnosticLevel.ERROR, name, f"Nao e um arquivo: {path}")
    return DiagnosticItem(DiagnosticLevel.OK, name, f"Encontrado: {path}")


def _check_gmail_settings(settings: AppSettings) -> DiagnosticItem:
    if not settings.use_gmail_api:
        return DiagnosticItem(DiagnosticLevel.OK, "Gmail", "Envio real desativado. O sistema usara envio simulado.")
    if settings.gmail_credentials_path is None:
        return DiagnosticItem(
            DiagnosticLevel.ERROR,
            "Gmail",
            "Gmail real ativado, mas credentials.json nao foi configurado.",
            "Selecione o credentials.json na interface.",
        )
    if not settings.gmail_credentials_path.exists():
        return DiagnosticItem(
            DiagnosticLevel.ERROR,
            "Gmail",
            f"Arquivo OAuth nao encontrado: {settings.gmail_credentials_path}",
            "Abra Configuracoes > Gmail e conecte a conta Google.",
        )
    if not settings.gmail_token_path.exists():
        return DiagnosticItem(
            DiagnosticLevel.ERROR,
            "Gmail",
            "Arquivo OAuth encontrado, mas a conta Google ainda nao foi autorizada.",
            "Abra Configuracoes > Gmail e clique em Conectar conta Google.",
        )
    return DiagnosticItem(DiagnosticLevel.OK, "Gmail", "Conta Gmail configurada para envio real.")
