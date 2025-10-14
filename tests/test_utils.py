import json
import os
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import MagicMock, mock_open, patch

import pandas as pd
import pytest
import yfinance as yf
from pandas._testing import assert_frame_equal
from requests.exceptions import HTTPError

from src.utils import (
    get_card_number_with_spent,
    get_currency_rates,
    get_operations_period,
    get_path_and_period,
    get_stock_prices,
    get_time_for_greeting,
    get_top_transactions,
)


# greeting
def test_morning_greeting():
    # Тестирование времени с 5:00 до 11:59
    with patch("src.utils.datetime") as mock_datetime:
        mock_datetime.now.return_value = datetime(2025, 10, 10, 5, 0, tzinfo=timezone.utc)
        assert get_time_for_greeting() == "Доброе утро"

        mock_datetime.now.return_value = datetime(2025, 10, 10, 11, 59, tzinfo=timezone.utc)
        assert get_time_for_greeting() == "Доброе утро"


def test_day_greeting():
    # Тестирование времени с 12:00 до 16:59
    with patch("src.utils.datetime") as mock_datetime:
        mock_datetime.now.return_value = datetime(2025, 10, 10, 12, 0, tzinfo=timezone.utc)
        assert get_time_for_greeting() == "Добрый день"

        mock_datetime.now.return_value = datetime(2025, 10, 10, 16, 59, tzinfo=timezone.utc)
        assert get_time_for_greeting() == "Добрый день"


def test_evening_greeting():
    # Тестирование времени с 17:00 до 21:59
    with patch("src.utils.datetime") as mock_datetime:
        mock_datetime.now.return_value = datetime(2025, 10, 10, 17, 0, tzinfo=timezone.utc)
        assert get_time_for_greeting() == "Добрый вечер"

        mock_datetime.now.return_value = datetime(2025, 10, 10, 21, 59, tzinfo=timezone.utc)
        assert get_time_for_greeting() == "Добрый вечер"


def test_night_greeting():
    # Тестирование времени с 00:00 до 4:59
    with patch("src.utils.datetime") as mock_datetime:
        mock_datetime.now.return_value = datetime(2025, 10, 10, 0, 0, tzinfo=timezone.utc)
        assert get_time_for_greeting() == "Доброй ночи"

        mock_datetime.now.return_value = datetime(2025, 10, 10, 4, 59, tzinfo=timezone.utc)
        assert get_time_for_greeting() == "Доброй ночи"


def test_edge_cases():
    # Тестирование граничных значений
    with patch("src.utils.datetime") as mock_datetime:
        # Проверка на границе между днем и вечером
        mock_datetime.now.return_value = datetime(2025, 10, 10, 17, 0, tzinfo=timezone.utc)
        assert get_time_for_greeting() == "Добрый вечер"

        mock_datetime.now.return_value = datetime(2025, 10, 10, 16, 59, tzinfo=timezone.utc)
        assert get_time_for_greeting() == "Добрый день"

        # Проверка на границе между вечером и ночью
        mock_datetime.now.return_value = datetime(2025, 10, 10, 22, 0, tzinfo=timezone.utc)
        assert get_time_for_greeting() == "Доброй ночи"

        mock_datetime.now.return_value = datetime(2025, 10, 10, 21, 59, tzinfo=timezone.utc)
        assert get_time_for_greeting() == "Добрый вечер"


def test_exception_handling():
    # Тестирование обработки исключений
    with patch("src.utils.datetime") as mock_datetime:
        mock_datetime.now.side_effect = Exception("Test exception")
        assert get_time_for_greeting() == "Не удалось определить время суток"


# get_operation_period
def test_normal_case():
    # Базовый тест с обычной датой
    result = get_operations_period("2025-10-10 14:30:00")
    expected = ["01.10.2025 00:00:00", "10.10.2025 14:30:00"]
    assert result == expected


def test_first_day_of_month():
    # Тест с первой датой месяца
    result = get_operations_period("2025-10-01 00:00:00")
    expected = ["01.10.2025 00:00:00", "01.10.2025 00:00:00"]
    assert result == expected


def test_last_day_of_month():
    # Тест с последней датой месяца
    result = get_operations_period("2025-10-31 23:59:59")
    expected = ["01.10.2025 00:00:00", "31.10.2025 23:59:59"]
    assert result == expected


def test_custom_date_format():
    # Тест с нестандартным форматом даты
    result = get_operations_period("10.10.2025 14:30:00", "%d.%m.%Y %H:%M:%S")
    expected = ["01.10.2025 00:00:00", "10.10.2025 14:30:00"]
    assert result == expected


def test_invalid_date_format():
    # Тест с неверным форматом даты
    result = get_operations_period("2025-10-10 14:30:00", "%d-%m-%Y %H:%M:%S")
    assert result == []


def test_invalid_date_value():
    # Тест с некорректной датой
    result = get_operations_period("2025-02-30 14:30:00")
    assert result == []


def test_empty_input():
    # Тест с пустым вводом
    result = get_operations_period("")
    assert result == []


def test_wrong_type_input():
    # Тест с неправильным типом данных
    result = get_operations_period(123456)
    assert result == []


def test_leap_year():
    # Тест с високосным годом
    result = get_operations_period("2024-02-29 12:00:00")
    expected = ["01.02.2024 00:00:00", "29.02.2024 12:00:00"]
    assert result == expected


def test_different_time():
    # Тест с разным временем
    result = get_operations_period("2025-10-10 23:59:59")
    expected = ["01.10.2025 00:00:00", "10.10.2025 23:59:59"]
    assert result == expected


# get_path_and_period
# Создаем тестовые данные
def create_test_df():
    data = {
        "Дата операции": [
            datetime(2025, 10, 1, 10, 0),
            datetime(2025, 10, 5, 12, 0),
            datetime(2025, 10, 15, 14, 0),
            datetime(2025, 10, 20, 16, 0),
            datetime(2025, 10, 31, 18, 0),
        ],
        "Номер карты": ["*1234", "*1234", "*5678", "*5678", "*1234"],
        "Операция": ["Покупка", "Продажа", "Перевод", "Оплата", "Снятие"],
        "Сумма операции": [1000, -500, 200, -300, -100],
        "Сумма операции с округлением": [1000, -500, 200, -300, -100],
        "Кэшбэк": [100, 50, 20, 30, 10],
    }
    return pd.DataFrame(data)


# Создаем тестовый Excel файл
@pytest.fixture
def temp_excel_file(tmpdir):
    df = create_test_df()
    file_path = tmpdir.join("test_operations.xlsx")
    df.to_excel(file_path, sheet_name="Отчет по операциям", index=False)
    return str(file_path)


def test_filter_period(temp_excel_file):
    operations_period = ["05.10.2025 00:00:00", "15.10.2025 23:59:59"]

    result = get_path_and_period(temp_excel_file, operations_period)

    expected = pd.DataFrame(
        {
            "Дата операции": [datetime(2025, 10, 5, 12, 0), datetime(2025, 10, 15, 14, 0)],
            "Номер карты": ["*1234", "*5678"],
            "Операция": ["Продажа", "Перевод"],
            "Сумма операции": [-500, 200],
            "Сумма операции с округлением": [-500, 200],
            "Кэшбэк": [50, 20],
        }
    ).sort_values(by="Дата операции")

    # Сброс индекса для корректного сравнения
    result = result.reset_index(drop=True)
    expected = expected.reset_index(drop=True)

    assert_frame_equal(result, expected)


def test_file_not_found():
    result = get_path_and_period("non_existent_file.xlsx", ["01.10.2025", "31.10.2025"])
    assert result.empty


def test_invalid_period_length():
    operations_period = ["01.10.2025"]  # Только одна дата
    result = get_path_and_period(temp_excel_file, operations_period)
    assert result.empty


def test_invalid_date_format():
    operations_period = ["01.10.2025 00:00:00"]  # Неполный период
    result = get_path_and_period(temp_excel_file, operations_period)
    assert result.empty


def test_empty_period(temp_excel_file):
    operations_period = ["31.10.2025 23:59:59", "01.10.2025 00:00:00"]  # Обратный период
    result = get_path_and_period(temp_excel_file, operations_period)
    assert result.empty


def test_no_matching_records(temp_excel_file):
    operations_period = ["01.11.2025 00:00:00", "30.11.2025 23:59:59"]
    result = get_path_and_period(temp_excel_file, operations_period)
    assert result.empty


def test_invalid_sheet_name(temp_excel_file):
    # Создаем файл с другим именем листа
    with patch("pandas.read_excel") as mock_read_excel:
        mock_read_excel.side_effect = ValueError("No sheet named 'Отчет по операциям'")
        result = get_path_and_period(temp_excel_file, ["01.10.2025", "31.10.2025"])
        assert result.empty


def test_missing_date_column(temp_excel_file):
    # Создаем файл без колонки 'Дата операции'
    with patch("pandas.read_excel") as mock_read_excel:
        mock_read_excel.return_value = pd.DataFrame({"Операция": ["Покупка", "Продажа"], "Сумма": [1000, -500]})
        result = get_path_and_period(temp_excel_file, ["01.10.2025", "31.10.2025"])
        assert result.empty


def test_invalid_date_format_in_file(temp_excel_file):
    # Создаем файл с некорректным форматом даты
    with patch("pandas.read_excel") as mock_read_excel:
        mock_read_excel.return_value = pd.DataFrame(
            {"Дата операции": ["01.10.2025", "05.10.2025"], "Операция": ["Покупка", "Продажа"], "Сумма": [1000, -500]}
        )
        result = get_path_and_period(temp_excel_file, ["01.10.2025", "31.10.2025"])
        assert result.empty


def test_correct_sorting(temp_excel_file):
    operations_period = ["01.10.2025 00:00:00", "31.10.2025 23:59:59"]
    result = get_path_and_period(temp_excel_file, operations_period)
    expected = create_test_df().sort_values(by="Дата операции")
    assert_frame_equal(result, expected)


def test_partial_match(temp_excel_file):
    operations_period = ["10.10.2025 00:00:00", "20.10.2025 23:59:59"]
    result = get_path_and_period(temp_excel_file, operations_period)
    expected = create_test_df()[
        (create_test_df()["Дата операции"] >= datetime(2025, 10, 10))
        & (create_test_df()["Дата операции"] <= datetime(2025, 10, 20, 23, 59, 59))
    ].sort_values(by="Дата операции")
    assert_frame_equal(result, expected)


def test_edge_case_dates(temp_excel_file):
    operations_period = ["01.10.2025 00:00:00", "01.10.2025 23:59:59"]
    result = get_path_and_period(temp_excel_file, operations_period)
    expected = create_test_df()[
        (create_test_df()["Дата операции"].dt.date == datetime(2025, 10, 1).date())
    ].sort_values(by="Дата операции")

    assert_frame_equal(result, expected)


# get_card_number_with_spent
# Создаем тестовые данные
def create_new_test_df():
    data = {
        "Номер карты": ["*1234", "*5678", "*1234", "*9999"],
        "Сумма операции": [-1000, -500, -200, 300],
        "Сумма операции с округлением": [-1000, -500, -200, 300],
        "Кэшбэк": [100, 50, 20, 30],
    }
    return pd.DataFrame(data)


def test_invalid_data():
    # Создаем DataFrame с некорректными данными
    df = pd.DataFrame(
        {
            "Номер карты": ["1234"],
            "Сумма операция": ["не число"],
            "Сумма операция с округлением": [100],
            "Кэшбэк": [10],
        }
    )

    result = get_card_number_with_spent(df)
    assert result == []


# Тест на отсутствующие колонки
def test_missing_columns():
    df = create_test_df().drop(columns=["Сумма операции с округлением"])

    result = get_card_number_with_spent(df)
    assert result == []


# Тест на маскированные карты
def test_star_masking():
    df = pd.DataFrame(
        {
            "Номер карты": ["*1234", "*5678", "*1234"],
            "Сумма операции": [-1000, -500, -200],
            "Сумма операции с округлением": [-1000, -500, -200],
            "Кэшбэк": [100, 50, 20],
        }
    )

    result = get_card_number_with_spent(df)

    expected = [
        {"last_digits": "1234", "total_spent": -1200, "cashback": 120},
        {"last_digits": "5678", "total_spent": -500, "cashback": 50},
    ]

    assert result == expected


# get_top_transactions
# Создаем тестовые данные
def created_test_df():
    data = {
        "Дата платежа": [
            pd.Timestamp("2025-10-01 10:00:00"),
            pd.Timestamp("2025-10-02 12:00:00"),
            pd.Timestamp("2025-10-03 14:00:00"),
            pd.Timestamp("2025-10-04 16:00:00"),
            pd.Timestamp("2025-10-05 18:00:00"),
            pd.Timestamp("2025-10-06 20:00:00"),
        ],
        "Сумма операции с округлением": [1000, 500, 2000, 1500, 800, 1200],
        "Сумма операции": [1000.5, 499.9, 2000.1, 1499.9, 799.9, 1200.1],
        "Категория": ["Магазины", "Транспорт", "Рестораны", "Супермаркеты", "Развлечения", "Аптеки"],
        "Описание": ["Покупка продуктов", "Оплата проезда", "Ужин", "Хлеб", "Кино", "Лекарства"],
    }
    return pd.DataFrame(data)


def empty_df():
    df = pd.DataFrame(columns=["column1", "column2", "column3"])
    return df


# Тест нормального случая
def test_normal_case():
    df = created_test_df()
    result = get_top_transactions(df)

    expected = [
        {
            "date": pd.Timestamp("2025-10-03 14:00:00"),
            "amount": 2000.1,
            "category": "Рестораны",
            "description": "Ужин",
        },
        {
            "date": pd.Timestamp("2025-10-04 16:00:00"),
            "amount": 1499.9,
            "category": "Супермаркеты",
            "description": "Хлеб",
        },
        {
            "date": pd.Timestamp("2025-10-06 20:00:00"),
            "amount": 1200.1,
            "category": "Аптеки",
            "description": "Лекарства",
        },
        {
            "date": pd.Timestamp("2025-10-01 10:00:00"),
            "amount": 1000.5,
            "category": "Магазины",
            "description": "Покупка продуктов",
        },
        {
            "date": pd.Timestamp("2025-10-05 18:00:00"),
            "amount": 799.9,
            "category": "Развлечения",
            "description": "Кино",
        },
    ]

    assert result == expected


# Тест на пустой DataFrame
def test_empty_dataframe():
    result = get_top_transactions(pd.DataFrame())
    assert result == []


# Тест на отсутствие необходимых колонок
def test_missing_columns():
    df = created_test_df().drop(columns=["Категория"])
    result = get_top_transactions(df)
    assert result == []


# Тест на меньше 5 транзакций
def test_less_than_five():
    df = created_test_df().head(3)
    result = get_top_transactions(df)

    expected = [
        {
            "date": pd.Timestamp("2025-10-03 14:00:00"),
            "amount": 2000.1,
            "category": "Рестораны",
            "description": "Ужин",
        },
        {
            "date": pd.Timestamp("2025-10-01 10:00:00"),
            "amount": 1000.5,
            "category": "Магазины",
            "description": "Покупка продуктов",
        },
        {
            "date": pd.Timestamp("2025-10-02 12:00:00"),
            "amount": 499.9,
            "category": "Транспорт",
            "description": "Оплата проезда",
        },
    ]

    assert result == expected


# get_currency_rates
# Тест успешного выполнения
def test_get_currency_rates_success():
    # Мокаем ответы API
    mock_eur_response = {"rates": {"RUB": 75.0}}
    mock_usd_response = {"rates": {"RUB": 65.0}}

    with patch("requests.request") as mock_request:
        # Настраиваем мок для EUR
        mock_eur = MagicMock()
        mock_eur.raise_for_status.return_value = None
        mock_eur.json.return_value = mock_eur_response

        # Настраиваем мок для USD
        mock_usd = MagicMock()
        mock_usd.raise_for_status.return_value = None
        mock_usd.json.return_value = mock_usd_response

        # Задаем последовательность вызовов
        mock_request.side_effect = [mock_eur, mock_usd]

        result = get_currency_rates()

        assert len(result) == 2
        assert result[0] == {"currency": "EUR", "rate": 75.0}
        assert result[1] == {"currency": "USD", "rate": 65.0}


# Тест на HTTP ошибку
def test_get_currency_rates_http_error():
    with patch("requests.request") as mock_request:
        mock_request.side_effect = HTTPError("Mock HTTP Error")

        result = get_currency_rates()
        assert result == []


# Тест на отсутствующие данные в ответе
def test_get_currency_rates_missing_data():
    mock_response = {"rates": {}}  # Отсутствуют данные о RUB

    with patch("requests.request") as mock_request:
        mock_eur = MagicMock()
        mock_eur.raise_for_status.return_value = None
        mock_eur.json.return_value = mock_response

        mock_usd = MagicMock()
        mock_usd.raise_for_status.return_value = None
        mock_usd.json.return_value = mock_response

        mock_request.side_effect = [mock_eur, mock_usd]

        result = get_currency_rates()
        assert result == []


# Тест на общий exception
def test_get_currency_rates_general_error():
    with patch("requests.request") as mock_request:
        mock_request.side_effect = Exception("Mock Exception")

        result = get_currency_rates()
        assert result == []


# get_stock_prices
# Тест на отсутствие файла
def test_get_stock_prices_file_not_found():
    with patch("builtins.open", side_effect=FileNotFoundError):
        result = get_stock_prices()
        assert result == []


# Тест на ошибку декодирования JSON
def test_get_stock_prices_json_decode_error():
    with patch("builtins.open", mock_open(read_data="{invalid json")):
        result = get_stock_prices()
        assert result == []
