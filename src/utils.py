import json
import os
from datetime import datetime
from pathlib import Path
from typing import Any
from urllib.error import HTTPError

import pandas as pd
import requests
import yfinance as yf
from dotenv import load_dotenv
from pandas import DataFrame

load_dotenv()

APILAYER_API_KEY = os.environ.get("APILAYER_API_KEY")


def get_time_for_greeting():
    """
    Функция возвращает «Доброе утро» / «Добрый день» / «Добрый вечер» / «Доброй ночи»
    в зависимости от текущего времени.
    """
    try:
        user_hour_now = datetime.now().hour

        if 5 <= user_hour_now < 12:
            return "Доброе утро"
        elif 12 <= user_hour_now < 17:
            return "Добрый день"
        elif 17 <= user_hour_now < 22:
            return "Добрый вечер"
        else:
            return "Доброй ночи"
    except Exception as e:
        print(f"Произошла ошибка: {e}")
        return "Не удалось определить время суток"


def get_operations_period(date_time: str, date_format: str = "%Y-%m-%d %H:%M:%S") -> list:
    """
    Функция принимает дату и ее формат, возвращает начала месяца в указанной дате и заданную
    """
    try:
        dt = datetime.strptime(date_time, date_format)

        begin_of_month = dt.replace(day=1, hour=0, minute=0, second=0)

        return [
            begin_of_month.strftime("%d.%m.%Y %H:%M:%S"),
            dt.strftime("%d.%m.%Y %H:%M:%S"),
        ]

    except ValueError as e:
        print(f"Ошибка при преобразовании даты: {e}")
        return []
    except Exception as e:
        print(f"Произошла ошибка: {e}")
        return []


def get_path_and_period(path: str, operations_period: list) -> DataFrame:
    """
    Функция принимает путь к excel-файлу с операциями, дату начала месяца и текущую,
    и возвращает таблицу в соответствии с выбранным диапазоном
    """
    try:
        df = pd.read_excel(path, sheet_name="Отчет по операциям")

        df["Дата операции"] = pd.to_datetime(df["Дата операции"], dayfirst=True)

        # if len(operations_period) != 2:
        #     raise ValueError("operations_period должен содержать две даты.")

        begin_of_month = datetime.strptime(operations_period[0], "%d.%m.%Y %H:%M:%S")
        end_of_month = datetime.strptime(operations_period[1], "%d.%m.%Y %H:%M:%S")

        filtered_df = df[(df["Дата операции"] >= begin_of_month) & (df["Дата операции"] <= end_of_month)]

        sorted_df = filtered_df.sort_values(by="Дата операции")

        return sorted_df

    except FileNotFoundError:
        print(f"Файл по пути {path} не найден.")
        return pd.DataFrame()
    except ValueError as ve:
        print(f"Ошибка при обработке дат: {ve}")
        return pd.DataFrame()
    except Exception as e:
        print(f"Произошла ошибка: {e}")
        return pd.DataFrame()


def get_card_number_with_spent(sorted_df: DataFrame) -> list:
    """
    Функция принимает DataFrame и возвращает список карт с расходами
    """
    try:
        sorted_df["Номер карты"] = sorted_df["Номер карты"].str.replace(r"^\*", "", regex=True)

        result_spent = (
            sorted_df[sorted_df["Сумма операции"] < 0]
            .groupby("Номер карты")
            .agg(
                total_spent=("Сумма операции с округлением", "sum"),
                cashback=("Кэшбэк", "sum"),
            )
            .reset_index()
        )

        result_spent.columns = ["last_digits", "total_spent", "cashback"]

        return result_spent.to_dict(orient="records")

    except Exception as ex:
        print(ex)
        return []


def get_top_transactions(sorted_df: DataFrame) -> list[dict]:
    try:
        if sorted_df.empty:
            raise ValueError("DataFrame is empty")

        top_5 = sorted_df.sort_values(by="Сумма операции с округлением", ascending=False).head(5)

        required_columns = ["Дата платежа", "Сумма операции", "Категория", "Описание"]
        if not all(column in top_5.columns for column in required_columns):
            raise KeyError("Missing required columns in DataFrame")

        top_transactions = top_5[required_columns]
        top_transactions.columns = ["date", "amount", "category", "description"]

        return top_transactions.to_dict(orient="records")

    except KeyError as e:
        print(f"Ошибка: отсутствуют необходимые столбцы в DataFrame. {e}")
        return []
    except Exception as e:
        print(f"Произошла ошибка: {e}")
        return []


def get_currency_rates() -> list[dict]:
    """
    Функция получает текущий курс валют через Exchange Rates Data API
    """
    try:
        url_eur: str = "https://api.apilayer.com/exchangerates_data/latest?symbols=RUB&base=EUR"
        url_usd: str = "https://api.apilayer.com/exchangerates_data/latest?symbols=RUB&base=USD"

        headers: dict = {"apikey": APILAYER_API_KEY}
        payload: dict = {}

        response_eur = requests.request("GET", url_eur, headers=headers, data=payload)
        response_eur.raise_for_status()  # Проверяем статус ответа
        response_usd = requests.request("GET", url_usd, headers=headers, data=payload)
        response_usd.raise_for_status()

        result_eur: Any = response_eur.json()
        result_usd: Any = response_usd.json()

        if "rates" not in result_eur or "RUB" not in result_eur["rates"]:
            raise ValueError("EUR response missing 'rates' or 'RUB'")
        if "rates" not in result_usd or "RUB" not in result_usd["rates"]:
            raise ValueError("USD response missing 'rates' or 'RUB'")

        res_all: list = [
            {"currency": "EUR", "rate": result_eur["rates"]["RUB"]},
            {"currency": "USD", "rate": result_usd["rates"]["RUB"]},
        ]

        return res_all

    except HTTPError as http_err:
        print(f"HTTP error occurred: {http_err}")
        return []
    except ValueError as val_err:
        print(f"Value error occurred: {val_err}")
        return []
    except Exception as err:
        print(f"An error occurred: {err}")
        return []


def get_stock_prices():
    """
    Функция получает текущие цены акций через yfinance
    """
    try:
        current_dir = Path(__file__).parent
        root_dir = current_dir.parent
        file_path = root_dir / "user_settings.json"

        try:
            with open(file_path, "r", encoding="utf-8") as file:
                data = json.load(file)
        except FileNotFoundError:
            print(f"Файл не найден: {file_path}")
            return []
        except json.JSONDecodeError:
            print(f"Ошибка декодирования JSON файла: {file_path}")
            return []

        if "user_stocks" not in data:
            print("В JSON файле отсутствует ключ 'user_stocks'")
            return []

        tickers = data["user_stocks"]
        prices = []

        for ticker in tickers:
            try:
                stock = yf.Ticker(ticker)
                info = stock.fast_info

                if "lastPrice" not in info:
                    raise ValueError(f"Нет данных о цене для {ticker}")

                prices.append({"stock": ticker, "price": f"{info.last_price:.2f}"})
            except Exception as e:
                print(f"Ошибка при получении данных для {ticker}: {e}")

        return prices

    except Exception as e:
        print(f"Критическая ошибка: {e}")
        return []
