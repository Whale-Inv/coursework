import pytest
from datetime import datetime
from pandas import DataFrame
from typing import List, Dict, Any

from src.services import investment_bank


test_transactions = [
    {"Дата операции": "2023-10-01", "Сумма операции": 123},
    {"Дата операции": "2023-10-05", "Сумма операции": 45},
    {"Дата операции": "2023-10-10", "Сумма операции": 99},
    {"Дата операции": "2023-10-15", "Сумма операции": 200},
    {"Дата операции": "2023-11-01", "Сумма операции": 100}  # Транзакция из другого месяца
]


@pytest.fixture
def sample_transactions() -> List[Dict[str, Any]]:
    return test_transactions

# Базовый тест
def test_investment_bank_basic(sample_transactions):
    result = investment_bank("2023-10", sample_transactions, 100)
    assert result == 133

# Тест с другим лимитом округления
def test_investment_bank_different_limit(sample_transactions):
    result = investment_bank("2023-10", sample_transactions, 50)
    assert result == 33