
"""
Candles module

Functions to work with candles
"""

from t_tech.invest.grpc import Client
from t_tech.invest.exceptions import RequestError
from t_tech.invest.utils import now
from t_tech.invest import CandleInterval
from t_tech.invest.schemas import CandleSource
from colorama import Fore, Style
from datetime import timedelta, datetime, timezone
import utils


def get_minute_candles(figi, minutes_count):
    """
    Function
    Gets minute candles for given period, for figi provided
    """
    with Client(utils.TOKEN) as client:
        candles = []
        try:
            for candle in client.get_all_candles(
                instrument_id=figi,
                from_=now() - timedelta(minutes=minutes_count),
                interval=CandleInterval.CANDLE_INTERVAL_1_MIN,
                candle_source_type=CandleSource.CANDLE_SOURCE_UNSPECIFIED,
            ):
                candles.append(candle)
            # for candle in candles:
            #     print(candle)
        except RequestError:
            utils.print_to_console_with_timestamp("Connection error on get_minute_candles", Fore.LIGHTYELLOW_EX, Style.DIM)
        return candles