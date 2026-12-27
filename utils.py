"""
Module for common functions and procedures.
"""

import db
import os
from decimal import Decimal
from datetime import datetime
from dotenv import load_dotenv
from t_tech.invest import Quotation
from colorama import init
from t_tech.invest.grpc import Client
from t_tech.invest.grpc.schemas import InstrumentIdType, InstrumentRequest, FindInstrumentRequest


def decimal_to_quotation(decimal_value: Decimal) -> Quotation:
    """
    Converts Decimal to Quotation
    """
    fractional = decimal_value % 1
    return Quotation(
        units=int(decimal_value // 1),
        nano=int(fractional * Decimal("10e8")))


def quotation_to_decimal(quotation_value: Quotation, round_value=3) -> Decimal:
    """
    Converts Quotation to Decimal
    """
    return Decimal(value=round(quotation_value.units + quotation_value.nano * 1e-9, round_value))


def quotation_to_float(quotation_value: Quotation, round_value=3) -> float:
    """
    Converts Quotation to Float
    """
    return round(quotation_value.units + quotation_value.nano * 1e-9, round_value)


def print_to_console_with_timestamp(message, fore, style):
    """
    Print message to console with colored font
    """
    print(fore + style + datetime.now().strftime("%d.%m.%Y %H:%M"))
    print(fore + style + message)
    print("")


def initial_init():
    db.auto_create_tables()

    # Init colorama - console font with specified color
    init(autoreset=True)

    # Load variables from the .env file into the system environment
    load_dotenv()

    # Retrieve the token
    global TOKEN
    TOKEN = os.environ.get("TOKEN")


def get_figi_from_ticker_futures(ticker: str) -> str:
    initial_init()
    with Client(TOKEN) as client:
        r = client.instruments.get_instrument_by(
            InstrumentRequest(
                id_type=InstrumentIdType.INSTRUMENT_ID_TYPE_TICKER,
                id=ticker,
                class_code='SPBFUT'
            )
        )
        return r.instrument.figi


def get_figi_from_ticker (ticker: str) -> str:
    initial_init()
    with Client(TOKEN) as client:
        r = client.instruments.find_instrument(
            FindInstrumentRequest(query=ticker)
        )
        if len(r.instruments)>1:
            print(f'Для тикера {ticker} нашлось более 1 инструмента.')
            for instrument in r.instruments:
                print(instrument.figi)
            response='several figi found'
        elif len(r.instruments)==1:
            print(f'Для тикера {ticker} найден figi: {r.instruments[0].figi}.')
            response=r.instruments[0].figi
        else:
            print(f'Для тикера {ticker} не найдено ни одного figi.')
            response='no figi found'
    return(response)


