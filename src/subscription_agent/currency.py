from __future__ import annotations

from decimal import Decimal, InvalidOperation

import httpx


class CurrencyConversionError(RuntimeError):
    """Вызывается, когда не удаётся получить достоверный результат конвертации."""


def _currency_code(value: str) -> str:
    code = value.strip().upper()
    if len(code) != 3 or not code.isalpha():
        raise ValueError(f"Некорректный код валюты ISO 4217: {value!r}")
    return code


def convert_currency(
    amount: float,
    from_currency: str,
    to_currency: str,
    *,
    base_url: str = "https://api.frankfurter.app",
    timeout: float = 10.0,
    client: httpx.Client | None = None,
) -> float:
    try:
        decimal_amount = Decimal(str(amount))
    except InvalidOperation as exc:
        raise ValueError("Сумма должна быть числовой") from exc
    if not decimal_amount.is_finite() or decimal_amount < 0:
        raise ValueError("Сумма должна быть конечным неотрицательным числом")

    source = _currency_code(from_currency)
    target = _currency_code(to_currency)
    if source == target:
        return float(decimal_amount)

    owns_client = client is None
    http_client = client or httpx.Client(timeout=timeout, follow_redirects=True)
    try:
        response = http_client.get(
            f"{base_url.rstrip('/')}/latest",
            params={"from": source, "to": target},
        )
        response.raise_for_status()
        payload = response.json()
        rate = Decimal(str(payload["rates"][target]))
        if not rate.is_finite() or rate <= 0:
            raise ValueError("Курс должен быть положительным")
        return float(decimal_amount * rate)
    except (httpx.HTTPError, KeyError, ValueError, InvalidOperation) as exc:
        raise CurrencyConversionError(
            f"Frankfurter не смог конвертировать {source} в {target}; "
            "курс недоступен или сервис не отвечает"
        ) from exc
    finally:
        if owns_client:
            http_client.close()