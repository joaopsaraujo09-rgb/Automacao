from __future__ import annotations

from datetime import datetime

from ma_contabil_automacao.domain.models import EmailPreview, SendResult


class MockEmailSender:
    def send(self, preview: EmailPreview) -> SendResult:
        mode = "teste" if preview.test_mode else "simulado"
        return SendResult(
            client_name=preview.client_name,
            success=True,
            hour=datetime.now().strftime("%H:%M:%S"),
            observation=f"Envio {mode} registrado. Nenhum e-mail real foi enviado.",
        )
