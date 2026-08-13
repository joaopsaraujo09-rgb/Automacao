import unittest

from ma_contabil_automacao.app import build_controller
from ma_contabil_automacao.domain.enums import ClientRowStatus, DocumentKind


class MockFlowTests(unittest.TestCase):
    def test_mock_flow_builds_expected_client_statuses(self):
        controller = build_controller()

        rows = controller.locate_documents("06/2026")

        statuses = {row.client.folder_name: row.status for row in rows}
        self.assertEqual(statuses["01 - PEDRO MARCELINO"], ClientRowStatus.READY)
        self.assertEqual(statuses["22 - O SABOIA AUTOCENTER"], ClientRowStatus.NEEDS_CHOICE)
        self.assertEqual(statuses["03 - CLAUDIA LUZIA"], ClientRowStatus.NO_EMAIL)
        self.assertEqual(statuses["02 - LUCIANO TARCHICHE"], ClientRowStatus.PENDING)

    def test_mock_flow_requires_pdf_choice_before_preview(self):
        controller = build_controller()
        rows = controller.locate_documents("06/2026")
        saboia = next(row for row in rows if row.client.folder_name == "22 - O SABOIA AUTOCENTER")

        self.assertFalse(saboia.can_send)
        selected = saboia.das.candidates[0]
        controller.choose_document(saboia, DocumentKind.DAS, selected)

        preview = controller.create_preview(saboia, test_mode=True, test_recipient="teste@example.com")
        self.assertEqual(preview.recipient, "teste@example.com")
        self.assertTrue(preview.subject.startswith("[TESTE]"))
        self.assertEqual([path.name for path in preview.attachments], ["INSS 062026.pdf", selected.name])

    def test_mock_send_never_sends_real_email(self):
        controller = build_controller()
        row = controller.locate_documents("06/2026")[0]

        preview = controller.create_preview(row, test_mode=False)
        result = controller.send_preview(preview)

        self.assertTrue(result.success)
        self.assertIn("Nenhum e-mail real", result.observation)

    def test_preview_accepts_multiple_client_recipients(self):
        controller = build_controller()
        row = controller.locate_documents("06/2026")[0]
        row.client = type(row.client)(
            folder_name=row.client.folder_name,
            email="principal@example.com; financeiro@example.com, contador@example.com",
            active=True,
        )

        preview = controller.create_preview(row, test_mode=False)

        self.assertEqual(
            preview.recipients,
            ("principal@example.com", "financeiro@example.com", "contador@example.com"),
        )
        self.assertEqual(preview.recipient, "principal@example.com, financeiro@example.com, contador@example.com")

    def test_preview_blocks_invalid_client_email(self):
        controller = build_controller()
        row = controller.locate_documents("06/2026")[0]
        row.client = type(row.client)(folder_name=row.client.folder_name, email="ok@example.com; errado", active=True)

        with self.assertRaises(ValueError):
            controller.create_preview(row, test_mode=False)


if __name__ == "__main__":
    unittest.main()
