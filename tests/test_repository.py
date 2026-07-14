import json

import pytest

from subscription_agent.repository import ObligationDataError, get_obligations


@pytest.fixture
def obligations_file(tmp_path):
    records = [
        {
            "id": "1", "title": "A", "amount": 10, "currency": "usd",
            "category": "Cloud", "next_payment_date": "2026-07-10", "status": "active",
        },
        {
            "id": "2", "title": "B", "amount": 20, "currency": "EUR",
            "category": "education", "next_payment_date": "2026-07-11", "status": "paused",
        },
        {
            "id": "3", "title": "C", "amount": 30, "currency": "RUB",
            "category": "cloud", "next_payment_date": "2026-07-12", "status": "active",
        },
    ]
    path = tmp_path / "obligations.json"
    path.write_text(json.dumps(records), encoding="utf-8")
    return path


def test_get_obligations_returns_all_valid_records(obligations_file):
    result = get_obligations(data_path=obligations_file)
    assert len(result) == 3
    assert result[0]["currency"] == "USD"


def test_get_obligations_combines_filters_case_insensitively(obligations_file):
    result = get_obligations(status="ACTIVE", category="CLOUD", data_path=obligations_file)
    assert [item["id"] for item in result] == ["1", "3"]


def test_get_obligations_rejects_invalid_fixture(tmp_path):
    path = tmp_path / "broken.json"
    path.write_text("not json", encoding="utf-8")
    with pytest.raises(ObligationDataError, match="Cannot load obligations"):
        get_obligations(data_path=path)
