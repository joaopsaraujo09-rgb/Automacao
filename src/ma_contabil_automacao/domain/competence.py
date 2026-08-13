from __future__ import annotations

import re

from ma_contabil_automacao.domain.models import Competence


class CompetenceError(ValueError):
    pass


def parse_competence(value: str) -> Competence:
    normalized = value.strip()
    match = re.fullmatch(r"(0[1-9]|1[0-2])/(\d{4})", normalized)
    if not match:
        raise CompetenceError("Informe a competencia no formato MM/AAAA.")

    month, year = match.groups()
    return Competence(display=f"{month}/{year}", folder_name=f"{month}{year}")
