from __future__ import annotations

from ma_contabil_automacao.domain.models import Client


class MockClientRepository:
    def list_active_clients(self) -> list[Client]:
        return [
            Client(folder_name="01 - PEDRO MARCELINO", email="pedro@example.com", active=True),
            Client(folder_name="22 - O SABOIA AUTOCENTER", email="financeiro@saboia.example", active=True),
            Client(folder_name="03 - CLAUDIA LUZIA", email="", active=True),
            Client(folder_name="02 - LUCIANO TARCHICHE", email="luciano@example.com", active=True),
        ]
