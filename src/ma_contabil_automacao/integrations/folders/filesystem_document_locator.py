from __future__ import annotations

from pathlib import Path
import unicodedata

from ma_contabil_automacao.domain.enums import DocumentKind
from ma_contabil_automacao.domain.models import Client, ClientDocumentRow, Competence, DocumentSelection


class FilesystemDocumentLocator:
    def __init__(self, root_path: Path) -> None:
        self.root_path = root_path

    def locate_for_client(self, client: Client, competence: Competence) -> ClientDocumentRow:
        base_path = self.root_path / client.folder_name
        return ClientDocumentRow(
            client=client,
            competence=competence,
            base_path=base_path,
            das=self._locate_kind(base_path, DocumentKind.DAS, competence),
            inss=self._locate_kind(base_path, DocumentKind.INSS, competence),
            fgts=self._locate_kind(base_path, DocumentKind.FGTS, competence),
        )

    def _locate_kind(self, base_path: Path, kind: DocumentKind, competence: Competence) -> DocumentSelection:
        competence_path = self._competence_path(base_path, kind, competence)
        candidates = self._list_pdfs(competence_path)
        if kind == DocumentKind.INSS:
            candidates = [path for path in candidates if self._is_inss_payment_guide(path)]
        selected = candidates[0] if len(candidates) == 1 else None
        return DocumentSelection(kind=kind, candidates=candidates, selected=selected)

    def _competence_path(self, base_path: Path, kind: DocumentKind, competence: Competence) -> Path:
        if kind == DocumentKind.DAS:
            return base_path / "Documentos" / "SIMPLES NACIONAL" / competence.folder_name
        return base_path / "Departamento Pessoal" / kind.value / competence.folder_name

    def _list_pdfs(self, folder: Path) -> list[Path]:
        if not folder.exists() or not folder.is_dir():
            return []
        return sorted(
            [path for path in folder.iterdir() if path.is_file() and path.suffix.casefold() == ".pdf"],
            key=lambda path: path.name.casefold(),
        )

    def _is_inss_payment_guide(self, path: Path) -> bool:
        normalized = unicodedata.normalize("NFKD", path.stem)
        normalized = "".join(char for char in normalized if not unicodedata.combining(char))
        compact = "".join(char for char in normalized.casefold() if char.isalnum())
        return "guiapagamento" in compact
