import json
from datetime import datetime
from unittest.mock import patch

from src.utils import (
    get_card_number_with_spent,
    get_currency_rates,
    get_operations_period,
    get_path_and_period,
    get_stock_prices,
    get_time_for_greeting,
    get_top_transactions,
)


def main_page(date_time: str) -> str:
    """
    набор функций и главная функция, принимающую на вход строку с датой и временем
    в формате YYYY-MM-DD HH:MM:SS и возвращающую JSON-ответ
    2020-05-20 14:45:15
    """
    try:
        # Проверка формата входной даты
        datetime.strptime(date_time, "%Y-%m-%d %H:%M:%S")

        path = "../data/operations.xlsx"

        try:
            # Получение приветствия
            greeting = get_time_for_greeting()

            # Получение периода операций
            operations_period = get_operations_period(date_time)

            # Получение данных из Excel
            sorted_df = get_path_and_period(path, operations_period)

            # Обработка данных
            cards = get_card_number_with_spent(sorted_df)
            top_transactions = get_top_transactions(sorted_df)
            currency_rates = get_currency_rates()
            stock_prices = get_stock_prices()

            # Формирование итогового JSON
            data: dict = {
                "greeting": greeting,
                "cards": cards,
                "top_transactions": top_transactions,
                "currency_rates": currency_rates,
                "stock_prices": stock_prices,
            }

            json_data = json.dumps(data, ensure_ascii=False, indent=4)

            return json_data

        except FileNotFoundError:
            print("Файл не найден по указанному пути")
            return json.dumps({"error": "Файл не найден"}, ensure_ascii=False)

        except ValueError as ve:
            print(f"Ошибка формата даты: {ve}")
            return json.dumps({"error": "Неверный формат даты"}, ensure_ascii=False)

        except Exception as e:
            print(f"Произошла ошибка: {e}")
            return json.dumps(
                {"error": "Внутренняя ошибка сервера"}, ensure_ascii=False
            )

    except ValueError:
        print("Неверный формат входной даты")
        return json.dumps({"error": "Неверный формат даты"}, ensure_ascii=False)
