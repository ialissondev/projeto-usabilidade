"""Armazenamento local leve de avaliações geradas para consulta e exportação em PDF."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Optional

from backend.app.models.schemas import UsabilityReport


class ReportStorage:
    """Persiste relatórios concluídos em disco (JSON) com cache em memória."""

    def __init__(self, data_dir: Path) -> None:
        self._reports_dir = data_dir / "reports"
        self._reports_dir.mkdir(parents=True, exist_ok=True)
        self._cache: dict[str, UsabilityReport] = {}

    def save(self, report: UsabilityReport) -> None:
        self._cache[report.evaluation_id] = report
        target = self._reports_dir / f"{report.evaluation_id}.json"
        target.write_text(report.model_dump_json(indent=2), encoding="utf-8")

    def get(self, evaluation_id: str) -> Optional[UsabilityReport]:
        if evaluation_id in self._cache:
            return self._cache[evaluation_id]

        safe_id = "".join(ch for ch in evaluation_id if ch.isalnum() or ch in ("-", "_"))
        if not safe_id or safe_id != evaluation_id:
            return None

        target = self._reports_dir / f"{safe_id}.json"
        if not target.exists():
            return None

        data = json.loads(target.read_text(encoding="utf-8"))
        report = UsabilityReport.model_validate(data)
        self._cache[evaluation_id] = report
        return report
