import calendar
import math
from datetime import datetime
from typing import Any, Dict, List

import pandas as pd
from pandas import DataFrame


def investment_bank(month: str, transactions: List[Dict[str, Any]], limit: int) -> float:
    """
    Функция принимает на вход 3 аргумента:
    :param month: Месяц, для которого рассчитывается отложенная сумма (строка в формате 'YYYY-MM').
    :param transactions: Список словарей, содержащий информацию о транзакциях, в которых содержатся следующие поля:
        Дата операции — дата, когда произошла транзакция (строка в формате 'YYYY-MM-DD').
        Сумма операции — сумма транзакции в оригинальной валюте (число).
    :param limit: Предел, до которого нужно округлять суммы операций (целое число).

     и возвращает сумму, которую удалось бы отложить в «Инвесткопилку».
    """
    date_format: str = "%Y-%m"
    sum_of_month: int = 0

    date_parse: datetime = datetime.strptime(month, date_format)
    begin_of_month: datetime = date_parse.replace(day=1, hour=0, minute=0, second=0)

    days: int = calendar.monthrange(date_parse.year, date_parse.month)[1]
    end_of_month: datetime = date_parse.replace(day=days, hour=23, minute=59, second=59)

    df: DataFrame = pd.DataFrame(transactions)

    df["Дата операции"] = pd.to_datetime(df["Дата операции"])
    filtered_df: DataFrame = df[(df["Дата операции"] >= begin_of_month) & (df["Дата операции"] <= end_of_month)]

    for index, row in filtered_df.iterrows():
        rounding_up: int = math.ceil(row["Сумма операции"] / limit) * limit
        sum_of_month += rounding_up - row["Сумма операции"]

    return sum_of_month
