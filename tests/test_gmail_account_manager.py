import shutil
import unittest
import uuid
from contextlib import contextmanager
from pathlib import Path

from ma_contabil_automacao.integrations.gmail.gmail_account_manager import GmailAccountInfo, GmailAccountManager


class GmailAccountManagerTests(unittest.TestCase):
    def test_install_credentials_copies_file_to_config_path(self):
        with self._temporary_directory() as temp_dir:
            base = Path(temp_dir)
            source = base / "credentials.json"
            target = base / "config" / "google_credentials.json"
            source.write_text('{"installed": {}}', encoding="utf-8")

            manager = GmailAccountManager(credentials_path=target, token_path=base / "token.json", account_path=base / "account.json")
            installed = manager.install_credentials(source)

            self.assertEqual(installed, target)
            self.assertEqual(target.read_text(encoding="utf-8"), source.read_text(encoding="utf-8"))

    def test_status_reports_connected_account_from_saved_account_file(self):
        with self._temporary_directory() as temp_dir:
            base = Path(temp_dir)
            token = base / "token.json"
            account = base / "account.json"
            token.write_text("{}", encoding="utf-8")
            account.write_text('{"connected": true, "email": "remetente@example.com", "name": "Remetente"}', encoding="utf-8")

            manager = GmailAccountManager(credentials_path=base / "credentials.json", token_path=token, account_path=account)
            status = manager.status()

            self.assertTrue(status.connected)
            self.assertEqual(status.email, "remetente@example.com")
            self.assertEqual(status.name, "Remetente")

    def test_disconnect_removes_token_and_account_but_keeps_credentials_by_default(self):
        with self._temporary_directory() as temp_dir:
            base = Path(temp_dir)
            credentials = base / "credentials.json"
            token = base / "token.json"
            account = base / "account.json"
            for path in [credentials, token, account]:
                path.write_text("{}", encoding="utf-8")

            GmailAccountManager(credentials_path=credentials, token_path=token, account_path=account).disconnect()

            self.assertTrue(credentials.exists())
            self.assertFalse(token.exists())
            self.assertFalse(account.exists())

    @contextmanager
    def _temporary_directory(self):
        base = Path("work") / "test-temp"
        base.mkdir(parents=True, exist_ok=True)
        path = base / f"gmail-account-{uuid.uuid4().hex}"
        path.mkdir()
        try:
            yield str(path)
        finally:
            shutil.rmtree(path, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
