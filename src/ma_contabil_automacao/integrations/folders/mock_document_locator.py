from __future__ import annotations

from pathlib import Path

from ma_contabil_automacao.domain.enums import DocumentKind
from ma_contabil_automacao.domain.models import Client, ClientDocumentRow, Competence
from ma_contabil_automacao.modules.guias_fgts_inss.controller import make_selection


class MockDocumentLocator:
    def locate_for_client(self, client: Client, competence: Competence) -> ClientDocumentRow:
        base_path = Path(r"Z:\CLIENTES DO ESCRITORIO") / client.folder_name

        scenarios = {
            "01 - PEDRO MARCELINO": (
                ["DARF INSS Junho.pdf"],
                ["Guia FGTS Junho.pdf"],
                ["DAS Junho.pdf"],
            ),
            "22 - O SABOIA AUTOCENTER": (
                ["INSS 062026.pdf"],
                ["FGTS.pdf", "Recolhimento FGTS Junho.pdf"],
                ["DAS 062026.pdf", "SIMPLES 062026.pdf"],
            ),
            "03 - CLAUDIA LUZIA": (
                ["INSS Claudia.pdf"],
                ["FGTS Claudia.pdf"],
                ["DAS Claudia.pdf"],
            ),
            "02 - LUCIANO TARCHICHE": (
                [],
                ["FGTS Luciano.pdf"],
                ["DAS Luciano.pdf"],
            ),
        }
        inss_names, fgts_names, das_names = scenarios.get(client.folder_name, ([], [], []))

        return ClientDocumentRow(
            client=client,
            competence=competence,
            base_path=base_path,
            das=make_selection(DocumentKind.DAS, das_names),
            inss=make_selection(DocumentKind.INSS, inss_names),
            fgts=make_selection(DocumentKind.FGTS, fgts_names),
        )
