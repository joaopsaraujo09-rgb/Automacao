from __future__ import annotations

from pathlib import Path

from ma_contabil_automacao.domain.models import SendResult


class SendReportExporter:
    def export(self, results: list[SendResult], output_path: Path) -> Path:
        if not results:
            raise ValueError("Nao ha resultados de envio para exportar.")

        try:
            from openpyxl import Workbook
            from openpyxl.styles import Font, PatternFill
            from openpyxl.utils import get_column_letter
        except ModuleNotFoundError as exc:
            raise RuntimeError("A biblioteca openpyxl nao esta instalada.") from exc

        workbook = Workbook()
        sheet = workbook.active
        sheet.title = "Relatorio"
        headers = ["Cliente", "Resultado", "Hora", "Observacao"]
        sheet.append(headers)

        header_fill = PatternFill("solid", fgColor="1F4E78")
        for cell in sheet[1]:
            cell.font = Font(color="FFFFFF", bold=True)
            cell.fill = header_fill

        for result in results:
            sheet.append(
                [
                    result.client_name,
                    "Sucesso" if result.success else "Erro",
                    result.hour,
                    result.observation,
                ]
            )

        for column_index, _ in enumerate(headers, start=1):
            column_letter = get_column_letter(column_index)
            max_length = max(len(str(cell.value or "")) for cell in sheet[column_letter])
            sheet.column_dimensions[column_letter].width = min(max(max_length + 2, 12), 80)

        output_path.parent.mkdir(parents=True, exist_ok=True)
        workbook.save(output_path)
        workbook.close()
        return output_path
