from __future__ import annotations

import json
from dataclasses import asdict
from pathlib import Path

from ma_contabil_automacao.domain.models import SendHistoryRecord


class JsonlSendHistoryRepository:
    def __init__(self, history_path: Path = Path("data") / "send_history.jsonl") -> None:
        self.history_path = history_path

    def append(self, record: SendHistoryRecord) -> None:
        self.history_path.parent.mkdir(parents=True, exist_ok=True)
        payload = asdict(record)
        with self.history_path.open("a", encoding="utf-8") as history_file:
            history_file.write(json.dumps(payload, ensure_ascii=False) + "\n")

    def list_all(self) -> list[SendHistoryRecord]:
        if not self.history_path.exists():
            return []

        records = []
        for line in self.history_path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            payload = json.loads(line)
            payload["attachments"] = tuple(payload.get("attachments", []))
            records.append(SendHistoryRecord(**payload))
        return records

    def list_recent(self, limit: int = 200) -> list[SendHistoryRecord]:
        if limit <= 0:
            return []
        return list(reversed(self.list_all()))[:limit]
