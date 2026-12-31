
"""
Candles module

Functions to work with candles
"""

from t_tech.invest.grpc import Client, GetTechAnalysisRequest
from t_tech.invest.grpc.schemas import InstrumentIdType, InstrumentRequest
from t_tech.invest.exceptions import RequestError
from t_tech.invest.utils import now
from t_tech.invest import CandleInterval
from t_tech.invest.schemas import CandleSource
from colorama import Fore, Style
from datetime import timedelta, datetime, timezone
import utils
import options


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
    
    
def get_candles(figi: str, timedelta_: int, candle_interval: CandleInterval):
    with Client(utils.TOKEN) as client:
        candles=[]
        try:
            for candle in client.get_all_candles(
                instrument_id=figi,
                from_=now()-timedelta(minutes=timedelta_),
                interval=candle_interval,
                candle_source_type=CandleSource.CANDLE_SOURCE_EXCHANGE,  # CANDLE_SOURCE_EXCHANGE - биржевые свечи без с+торговли по выходным           
            ):
                candles.append(candle)
        except RequestError:
            utils.print_to_console_with_timestamp("Connection error on get_candles", Fore.LIGHTYELLOW_EX, Style.DIM)
        return candles
    
    
def get_minute_rsi(ticker, minutes_count=options.RSI_MINUTE_INTERVAL):
    """
    Function
    Gets rsi given period in minutes, for figi provided
    """
    with Client(utils.TOKEN) as client:
        rsi_list = []
        try:
            to_time = datetime.now(timezone.utc)
            from_time = to_time-timedelta(minutes=10)
            figi = utils.get_figi_from_ticker(ticker=ticker)
            r = client.instruments.get_instrument_by(
                        InstrumentRequest(
                            id_type=InstrumentIdType.INSTRUMENT_ID_TYPE_FIGI,
                            id=figi,
                            # class_code=instrument["class_code"],
                            )
                        )
            request = GetTechAnalysisRequest(
                indicator_type = GetTechAnalysisRequest.IndicatorType.INDICATOR_TYPE_RSI,
                instrument_uid = r.instrument.uid,
                from_ = from_time,
                to = to_time,
                interval = GetTechAnalysisRequest.IndicatorInterval.INDICATOR_INTERVAL_ONE_MINUTE,
                type_of_price = GetTechAnalysisRequest.TypeOfPrice.TYPE_OF_PRICE_CLOSE,
                length = minutes_count
            )
            for rsi_value in request:
                rsi_list.append(rsi_value)

        except RequestError:
            utils.print_to_console_with_timestamp("Connection error on get_minute_rsi", Fore.LIGHTYELLOW_EX, Style.DIM)
            print(rsi_list)
        return rsi_list