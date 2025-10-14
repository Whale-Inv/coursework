import json
import os

import pytest
import pandas as pd
from datetime import datetime
from dateutil.relativedelta import relativedelta

from src.reports import spending_by_category, decorator_write_in_file

# Создаем тестовые данные
test_transactions = pd.DataFrame({
    "Дата операции": [
        "2023-10-01", "2023-11-15", "2023-12-20",
        "2024-01-10", "2024-02-05", "2024-03-30"
    ],
    "Сумма операции": [1000, 2000, 3000, 4000, 5000, 6000],
    "Категория": [
        "Продукты", "Продукты", "Продукты",
        "Продукты", "Одежда", "Продукты"
    ]
})

# Преобразуем даты в datetime
test_transactions["Дата операции"] = pd.to_datetime(test_transactions["Дата операции"])

# Базовый тест
def test_spending_by_category_basic():
    result = spending_by_category(test_transactions, "Продукты", "2024-03-31")
    assert len(result) == 2
    assert result["Сумма операции"].sum() == 10000

# Тест с пустой категорией
def test_spending_by_category_empty_category():
    result = spending_by_category(test_transactions, "Развлечения")
    assert result.empty

# Тест с датой вне диапазона
def test_spending_by_category_date_out_of_range():
    result = spending_by_category(test_transactions, "Продукты", "2023-09-01")
    assert result.empty


# Создаем тестовые данные для DataFrame
test_df = pd.DataFrame({
    "date": [datetime(2023, 1, 1), datetime(2023, 2, 1)],
    "value": [100, 200]
})


# Пример простой функции для тестирования декоратора
def sample_function():
    return test_df


# Применяем декоратор к тестовой функции
@decorator_write_in_file("test_output")
def decorated_sample_function():
    return test_df


# Тест 1: Проверка создания файла
def test_decorator_creates_file():
    decorated_sample_function()
    assert os.path.exists("test_output.json")
    os.remove("test_output.json")


# Тест 2: Проверка содержимого файла
def test_decorator_correct_content():
    decorated_sample_function()

    with open("test_output.json", "r", encoding="utf-8") as file:
        data = json.load(file)

    expected_data = [
        {"date": "2023-01-01", "value": 100},
        {"date": "2023-02-01", "value": 200}
    ]

    assert data == expected_data
    os.remove("test_output.json")
