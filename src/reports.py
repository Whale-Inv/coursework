import json
from datetime import datetime
from typing import Any, Optional

import pandas as pd
from dateutil.relativedelta import relativedelta


def decorator_write_in_file(filename: str = "result_of"):
    def my_decorator(func: Any):
        def wrapper(*args: tuple, **kwargs: dict):
            result: Any = func(*args, **kwargs)
            if isinstance(result, pd.DataFrame):
                result_dict: Any = result.map(lambda x: x.strftime("%Y-%m-%d") if isinstance(x, pd.Timestamp) else x)
                result_dict = result_dict.to_dict(orient="records")
            else:
                result_dict = result

            with open(filename + ".json", "w", encoding="utf-8") as file:
                json.dump(result_dict, file, ensure_ascii=False, indent=4)
            return result

        return wrapper

    return my_decorator


@decorator_write_in_file("result_of_spending_by_category")
def spending_by_category(transactions: pd.DataFrame, category: str, date: Optional[str] = None) -> pd.DataFrame:
    """
    Функция принимает на вход:
        :param transactions: дата фрейм с транзакциями
        :param category: название категории
        :param date: опциональную дату
    Если дата не передана, то берется текущая дата.
    Функция возвращает траты по заданной категории за последние три месяца (от переданной даты).
    """
    if date is None:
        date_parse = datetime.now()
    else:
        date_parse = datetime.strptime(date, "%Y-%m-%d")

    three_months_ago = date_parse - relativedelta(months=3)

    transactions["Дата операции"] = pd.to_datetime(transactions["Дата операции"])
    filtered_df = transactions[
        (transactions["Категория"] == category)
        & (transactions["Дата операции"] >= three_months_ago)
        & (transactions["Дата операции"] <= date_parse)
    ]

    return filtered_df
