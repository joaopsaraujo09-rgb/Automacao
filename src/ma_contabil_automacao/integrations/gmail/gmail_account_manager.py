from __future__ import annotations

import json
import shutil
import urllib.request
from dataclasses import asdict, dataclass
from pathlib import Path

from ma_contabil_automacao.core.settings import DEFAULT_GMAIL_ACCOUNT_PATH, DEFAULT_GMAIL_CREDENTIALS_PATH


GMAIL_SCOPES = [
    "https://www.googleapis.com/auth/gmail.send",
    "openid",
    "https://www.googleapis.com/auth/userinfo.email",
    "https://www.googleapis.com/auth/userinfo.profile",
]


@dataclass(frozen=True, slots=True)
class GmailAccountInfo:
    connected: bool
    email: str = ""
    name: str = ""
    credentials_path: str = ""
    token_path: str = ""


class GmailCredentialsMissing(FileNotFoundError):
    pass


class GmailAccountManager:
    def __init__(
        self,
        credentials_path: Path = DEFAULT_GMAIL_CREDENTIALS_PATH,
        token_path: Path = Path("config") / "gmail_token.json",
        account_path: Path = DEFAULT_GMAIL_ACCOUNT_PATH,
    ) -> None:
        self.credentials_path = credentials_path
        self.token_path = token_path
        self.account_path = account_path

    def status(self) -> GmailAccountInfo:
        if not self.token_path.exists():
            return GmailAccountInfo(
                connected=False,
                credentials_path=str(self.credentials_path),
                token_path=str(self.token_path),
            )
        if self.account_path.exists():
            data = json.loads(self.account_path.read_text(encoding="utf-8"))
            return GmailAccountInfo(
                connected=True,
                email=data.get("email", ""),
                name=data.get("name", ""),
                credentials_path=str(self.credentials_path),
                token_path=str(self.token_path),
            )
        return GmailAccountInfo(
            connected=True,
            email="",
            name="Conta Google autorizada",
            credentials_path=str(self.credentials_path),
            token_path=str(self.token_path),
        )

    def install_credentials(self, source_path: Path) -> Path:
        if not source_path.exists():
            raise FileNotFoundError(f"Arquivo nao encontrado: {source_path}")
        self.credentials_path.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source_path, self.credentials_path)
        return self.credentials_path

    def connect(self, credentials_source_path: Path | None = None, force: bool = False) -> GmailAccountInfo:
        if credentials_source_path is not None:
            self.install_credentials(credentials_source_path)
        if not self.credentials_path.exists():
            raise GmailCredentialsMissing(f"Arquivo OAuth nao encontrado: {self.credentials_path}")
        if force:
            self.disconnect(remove_credentials=False)

        creds = load_authorized_credentials(self.credentials_path, self.token_path, interactive=True)
        account = self._fetch_account_info(creds)
        self.account_path.parent.mkdir(parents=True, exist_ok=True)
        self.account_path.write_text(json.dumps(asdict(account), indent=2, ensure_ascii=False), encoding="utf-8")
        return account

    def disconnect(self, remove_credentials: bool = False) -> None:
        for path in [self.token_path, self.account_path]:
            if path.exists():
                path.unlink()
        if remove_credentials and self.credentials_path.exists():
            self.credentials_path.unlink()

    def _fetch_account_info(self, creds) -> GmailAccountInfo:
        if not creds.valid and creds.expired and creds.refresh_token:
            from google.auth.transport.requests import Request

            creds.refresh(Request())

        request = urllib.request.Request(
            "https://www.googleapis.com/oauth2/v2/userinfo",
            headers={"Authorization": f"Bearer {creds.token}"},
        )
        with urllib.request.urlopen(request, timeout=20) as response:
            payload = json.loads(response.read().decode("utf-8"))
        return GmailAccountInfo(
            connected=True,
            email=payload.get("email", ""),
            name=payload.get("name", ""),
            credentials_path=str(self.credentials_path),
            token_path=str(self.token_path),
        )


def load_authorized_credentials(credentials_path: Path, token_path: Path, interactive: bool):
    if not credentials_path.exists():
        raise GmailCredentialsMissing(f"Arquivo OAuth nao encontrado: {credentials_path}")

    try:
        from google.auth.transport.requests import Request
        from google.oauth2.credentials import Credentials
        from google_auth_oauthlib.flow import InstalledAppFlow
    except ModuleNotFoundError as exc:
        raise RuntimeError("Bibliotecas do Google nao instaladas. Execute: pip install -r requirements.txt") from exc

    creds = None
    if token_path.exists():
        creds = Credentials.from_authorized_user_file(str(token_path), GMAIL_SCOPES)

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        elif interactive:
            flow = InstalledAppFlow.from_client_secrets_file(str(credentials_path), GMAIL_SCOPES)
            creds = flow.run_local_server(port=0)
        else:
            raise RuntimeError("Conta Gmail nao conectada. Abra Configuracoes > Gmail e conecte a conta Google.")

        token_path.parent.mkdir(parents=True, exist_ok=True)
        token_path.write_text(creds.to_json(), encoding="utf-8")

    return creds
