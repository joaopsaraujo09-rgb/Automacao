from __future__ import annotations

from pathlib import Path

from ma_contabil_automacao.domain.models import Client


class FolderClientRepository:
    def __init__(self, root_path: Path, email_lookup: dict[str, str] | None = None) -> None:
        self.root_path = root_path
        self.email_lookup = email_lookup or {}

    def list_active_clients(self) -> list[Client]:
        if not self.root_path.exists():
            raise FileNotFoundError(f"Pasta principal nao encontrada: {self.root_path}")
        if not self.root_path.is_dir():
            raise NotADirectoryError(f"Caminho nao e uma pasta: {self.root_path}")

        clients = []
        for item in sorted(self.root_path.iterdir(), key=lambda path: path.name.casefold()):
            if item.is_dir():
                clients.append(
                    Client(
                        folder_name=item.name,
                        email=self.email_lookup.get(item.name, ""),
                        active=True,
                    )
                )
        return clients
