import httpx
import pytest

from subscription_agent.currency import CurrencyConversionError, convert_currency


def client_for(handler):
    return httpx.Client(transport=httpx.MockTransport(handler))


def test_convert_currency_uses_returned_rate():
    def handler(request):
        assert request.url.params["from"] == "USD"
        assert request.url.params["to"] == "RUB"
        return httpx.Response(200, json={"amount": 1, "base": "USD", "rates": {"RUB": 89.45}})

    with client_for(handler) as client:
        result = convert_currency(10, "usd", "rub", client=client)
    assert result == pytest.approx(894.5)


def test_convert_currency_same_currency_skips_http():
    def handler(_request):
        raise AssertionError("HTTP must not be called")

    with client_for(handler) as client:
        result = convert_currency(12.34, "EUR", "eur", client=client)
    assert result == 12.34


def test_convert_currency_reports_http_failure():
    with client_for(lambda _request: httpx.Response(503)) as client:
        with pytest.raises(CurrencyConversionError, match="could not convert"):
            convert_currency(10, "USD", "RUB", client=client)


def test_convert_currency_reports_missing_rate():
    with client_for(lambda _request: httpx.Response(200, json={"rates": {}})) as client:
        with pytest.raises(CurrencyConversionError, match="rate is unavailable"):
            convert_currency(10, "USD", "RUB", client=client)


@pytest.mark.parametrize("amount", [-1, float("nan"), float("inf")])
def test_convert_currency_rejects_invalid_amount(amount):
    with pytest.raises(ValueError, match="finite non-negative"):
        convert_currency(amount, "USD", "EUR")

