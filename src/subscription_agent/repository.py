from __future__ import annotations

import json
from pathlib import Path

from pydantic import TypeAdapter, ValidationError

from subscription_agent.models import Obligation


class ObligationDataError(RuntimeError):
    """Вызывается, когда не удаётся прочитать или проверить локальный файл с обязательствами."""


_obligations_adapter = TypeAdapter(list[Obligation])


def get_obligations(
    status: str | None = None,
    category: str | None = None,
    *,
    data_path: str | Path,
) -> list[dict[str, object]]:
    """Возвращает обязательства, опционально отфильтрованные по статусу и категории."""
    path = Path(data_path)
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
        obligations = _obligations_adapter.validate_python(raw)
    except (OSError, json.JSONDecodeError, ValidationError) as exc:
        raise ObligationDataError(f"Не удалось загрузить обязательства из {path}: {exc}") from exc

    normalized_status = status.casefold() if status else None
    normalized_category = category.casefold() if category else None
    selected = [
        item
        for item in obligations
        if (normalized_status is None or item.status == normalized_status)
        and (normalized_category is None or item.category == normalized_category)
    ]
    return [item.model_dump(mode="json") for item in selected]

