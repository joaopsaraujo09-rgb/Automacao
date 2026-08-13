from __future__ import annotations

from enum import StrEnum


class DocumentKind(StrEnum):
    DAS = "DAS"
    FGTS = "FGTS"
    INSS = "INSS"


class ClientRowStatus(StrEnum):
    READY = "Pronto"
    PENDING = "Pendente"
    NO_EMAIL = "Sem Email"
    NEEDS_CHOICE = "Escolher PDF"
    SENT = "Enviado"
    ERROR = "Erro"
