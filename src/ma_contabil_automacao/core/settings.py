from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path


APP_NAME = "M.A. Contabil Automacao"
DEFAULT_GMAIL_CREDENTIALS_PATH = Path("config") / "google_credentials.json"
DEFAULT_GMAIL_ACCOUNT_PATH = Path("config") / "gmail_account.json"


@dataclass(slots=True)
class AppSettings:
    root_clients_path: Path | None = None
    excel_clients_path: Path | None = None
    gmail_credentials_path: Path | None = DEFAULT_GMAIL_CREDENTIALS_PATH
    gmail_token_path: Path = Path("config") / "gmail_token.json"
    gmail_account_path: Path = DEFAULT_GMAIL_ACCOUNT_PATH
    use_gmail_api: bool = False
    last_competence: str = "06/2026"
    test_recipient: str = ""


settings = AppSettings()


def load_settings() -> AppSettings:
    path = _settings_path()
    if not path.exists():
        return settings

    data = json.loads(path.read_text(encoding="utf-8"))
    root_value = data.get("root_clients_path") or ""
    excel_value = data.get("excel_clients_path") or ""
    gmail_credentials_value = data.get("gmail_credentials_path") or ""
    gmail_token_value = data.get("gmail_token_path") or ""
    gmail_account_value = data.get("gmail_account_path") or ""
    settings.root_clients_path = Path(root_value) if root_value else None
    settings.excel_clients_path = Path(excel_value) if excel_value else None
    settings.gmail_credentials_path = _resolve_gmail_credentials_path(gmail_credentials_value)
    settings.gmail_token_path = Path(gmail_token_value) if gmail_token_value else settings.gmail_token_path
    settings.gmail_account_path = Path(gmail_account_value) if gmail_account_value else settings.gmail_account_path
    settings.use_gmail_api = bool(data.get("use_gmail_api", False))
    settings.last_competence = data.get("last_competence") or settings.last_competence
    settings.test_recipient = data.get("test_recipient") or ""
    return settings


def save_settings() -> None:
    path = _settings_path()
    path.parent.mkdir(exist_ok=True)
    data = {
        "root_clients_path": str(settings.root_clients_path) if settings.root_clients_path else "",
        "excel_clients_path": str(settings.excel_clients_path) if settings.excel_clients_path else "",
        "gmail_credentials_path": str(settings.gmail_credentials_path) if settings.gmail_credentials_path else "",
        "gmail_token_path": str(settings.gmail_token_path),
        "gmail_account_path": str(settings.gmail_account_path),
        "use_gmail_api": settings.use_gmail_api,
        "last_competence": settings.last_competence,
        "test_recipient": settings.test_recipient,
    }
    path.write_text(json.dumps(data, indent=2), encoding="utf-8")


def _settings_path() -> Path:
    return Path("config") / "app_settings.json"


def _resolve_gmail_credentials_path(value: str) -> Path:
    if not value:
        return DEFAULT_GMAIL_CREDENTIALS_PATH
    path = Path(value)
    if path.name.casefold() == "credentials.json" and path.parent == Path("."):
        return DEFAULT_GMAIL_CREDENTIALS_PATH
    return path
