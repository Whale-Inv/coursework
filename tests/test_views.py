import json
from unittest.mock import MagicMock, patch

from src.views import main_page


# Тест успешного выполнения
def test_main_page_success():
    mock_greeting = "Доброе утро"
    mock_cards = [{"last_digits": "1234", "total_spent": -1000}]
    mock_top_transactions = [{"date": "2025-10-01", "amount": 1000}]
    mock_currency_rates = [{"currency": "USD", "rate": 90}]
    mock_stock_prices = [{"stock": "AAPL", "price": "150.00"}]

    with patch("datetime.datetime"):
        with patch("src.views.get_time_for_greeting", return_value=mock_greeting):
            with patch("src.views.get_operations_period", return_value="period"):
                with patch("src.views.get_path_and_period", return_value=MagicMock()):
                    with patch("src.views.get_card_number_with_spent", return_value=mock_cards):
                        with patch("src.views.get_top_transactions", return_value=mock_top_transactions):
                            with patch("src.views.get_currency_rates", return_value=mock_currency_rates):
                                with patch("src.views.get_stock_prices", return_value=mock_stock_prices):
                                    result = main_page("2025-10-01 10:00:00")

                                expected_data = {
                                    "greeting": mock_greeting,
                                    "cards": mock_cards,
                                    "top_transactions": mock_top_transactions,
                                    "currency_rates": mock_currency_rates,
                                    "stock_prices": mock_stock_prices,
                                }

                                assert json.loads(result) == expected_data


def test_main_page_invalid_date():
    result = main_page("2025-05-20 14:45")  # Неверный формат
    assert json.loads(result) == {"error": "Неверный формат даты"}


def test_main_page_file_not_found():
    with patch("src.views.get_path_and_period", side_effect=FileNotFoundError):
        result = main_page("2025-10-01 10:00:00")
        assert json.loads(result) == {"error": "Файл не найден"}


def test_main_page_general_error():
    with patch("src.views.get_path_and_period", side_effect=Exception):
        result = main_page("2025-10-01 10:00:00")
        assert json.loads(result) == {"error": "Внутренняя ошибка сервера"}
