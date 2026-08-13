from __future__ import annotations

from pathlib import Path


class ClientTemplateExporter:
    def export(self, output_path: Path) -> Path:
        try:
            from openpyxl import Workbook
            from openpyxl.styles import Font, PatternFill
            from openpyxl.utils import get_column_letter
        except ModuleNotFoundError as exc:
            raise RuntimeError("A biblioteca openpyxl nao esta instalada.") from exc

        workbook = Workbook()
        sheet = workbook.active
        sheet.title = "Clientes"
        rows = [
            ["Pasta", "Email", "Ativo"],
            ["01 - PEDRO MARCELINO", "cliente@email.com", "Sim"],
            ["22 - O SABOIA AUTOCENTER", "financeiro@empresa.com.br; contador@empresa.com.br", "Sim"],
            ["02 - LUCIANO TARCHICHE", "luciano@email.com", "Nao"],
        ]
        for row in rows:
            sheet.append(row)

        header_fill = PatternFill("solid", fgColor="1F4E78")
        for cell in sheet[1]:
            cell.font = Font(color="FFFFFF", bold=True)
            cell.fill = header_fill

        sheet.freeze_panes = "A2"
        for column_index in range(1, 4):
            column_letter = get_column_letter(column_index)
            max_length = max(len(str(cell.value or "")) for cell in sheet[column_letter])
            sheet.column_dimensions[column_letter].width = max(max_length + 2, 14)

        output_path.parent.mkdir(parents=True, exist_ok=True)
        workbook.save(output_path)
        workbook.close()
        return output_path
