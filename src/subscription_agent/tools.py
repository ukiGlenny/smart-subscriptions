from __future__ import annotations

from langchain_core.tools import StructuredTool

from subscription_agent.config import Settings
from subscription_agent.currency import CurrencyConversionError, convert_currency
from subscription_agent.repository import ObligationDataError, get_obligations


def build_tools(settings: Settings) -> list[StructuredTool]:
    def obligations_tool(
        status: str | None = None,
        category: str | None = None,
    ) -> list[dict[str, object]] | dict[str, str | bool]:
        """Получить обязательства пользователя. Используйте фильтры по статусу/категории только по запросу."""
        try:
            return get_obligations(
                status=status,
                category=category,
                data_path=settings.obligations_path,
            )
        except ObligationDataError as exc:
            return {"ok": False, "error": str(exc)}

    def currency_tool(
        amount: float,
        from_currency: str,
        to_currency: str,
    ) -> float | dict[str, str | bool]:
        """Конвертировать сумму по актуальному курсу Frankfurter; возвращает только число."""
        try:
            return convert_currency(
                amount,
                from_currency,
                to_currency,
                base_url=settings.frankfurter_base_url,
                timeout=settings.request_timeout_seconds,
            )
        except (CurrencyConversionError, ValueError) as exc:
            return {"ok": False, "error": str(exc)}

    return [
        StructuredTool.from_function(
            func=obligations_tool,
            name="get_obligations",
            description=(
                "Читает обязательства из локального реестра. Каждая запись содержит сумму, валюту, "
                "категорию, дату следующего платежа и статус. Необязательные фильтры по статусу и категории "
                "являются точными."
            ),
        ),
        StructuredTool.from_function(
            func=currency_tool,
            name="convert_currency",
            description=(
                "Конвертирует сумму между валютами ISO 4217 по актуальному курсу Frankfurter. "
                "Вызывайте отдельно для каждой суммы, чья валюта отличается от запрошенной общей валюты."
            ),
        ),
    ]
