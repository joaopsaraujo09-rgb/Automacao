from __future__ import annotations

import unicodedata
from pathlib import Path
from typing import Any

from ma_contabil_automacao.domain.models import Client


class ExcelClientRepository:
    def __init__(self, workbook_path: Path) -> None:
        self.workbook_path = workbook_path

    def list_active_clients(self) -> list[Client]:
        if not self.workbook_path.exists():
            raise FileNotFoundError(f"Planilha de clientes nao encontrada: {self.workbook_path}")
        if self.workbook_path.suffix.casefold() not in {".xlsx", ".xlsm"}:
            raise ValueError("Informe uma planilha Excel no formato .xlsx ou .xlsm.")

        try:
            from openpyxl import load_workbook
        except ModuleNotFoundError as exc:
            raise RuntimeError("A biblioteca openpyxl nao esta instalada.") from exc

        workbook = load_workbook(self.workbook_path, read_only=True, data_only=True)
        try:
            sheet = workbook.active
            rows = sheet.iter_rows(values_only=True)
            header = next(rows, None)
            if header is None:
                return []

            columns = self._map_columns(header)
            clients = []
            for row_number, row in enumerate(rows, start=2):
                folder_name = self._cell_text(row, columns["pasta"])
                if not folder_name:
                    continue

                active_value = self._cell_text(row, columns["ativo"])
                if not self._is_active(active_value):
                    continue

                clients.append(
                    Client(
                        folder_name=folder_name,
                        email=self._cell_text(row, columns["email"]),
                        active=True,
                    )
                )
            return clients
        finally:
            workbook.close()

    def _map_columns(self, header: tuple[Any, ...]) -> dict[str, int]:
        normalized = {self._normalize(value): index for index, value in enumerate(header)}
        aliases = {
            "pasta": ["pasta", "cliente", "empresa"],
            "email": ["email", "e-mail", "mail"],
            "ativo": ["ativo", "status"],
        }

        columns: dict[str, int] = {}
        missing = []
        for target, names in aliases.items():
            match = next((normalized[name] for name in names if name in normalized), None)
            if match is None:
                missing.append(target.capitalize())
            else:
                columns[target] = match

        if missing:
            raise ValueError("Cabecalhos obrigatorios ausentes na planilha: " + ", ".join(missing))
        return columns

    def _cell_text(self, row: tuple[Any, ...], index: int) -> str:
        if index >= len(row) or row[index] is None:
            return ""
        return str(row[index]).strip()

    def _is_active(self, value: str) -> bool:
        normalized = self._normalize(value)
        return normalized in {"sim", "s", "ativo", "true", "1", "yes", "y"}

    def _normalize(self, value: Any) -> str:
        text = "" if value is None else str(value).strip().casefold()
        text = unicodedata.normalize("NFKD", text)
        text = "".join(char for char in text if not unicodedata.combining(char))
        return text
