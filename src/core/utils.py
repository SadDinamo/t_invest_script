"""
Module for common functions and procedures.
"""


import db
import os
import sys
from decimal import Decimal
from datetime import datetime
from dotenv import load_dotenv
from t_tech.invest import Quotation
from colorama import init
from t_tech.invest.grpc import Client
from t_tech.invest.grpc.schemas import InstrumentIdType, InstrumentRequest, FindInstrumentRequest, InstrumentStatus
import logging


log = logging.getLogger("src.core.utils")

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


def init_():
    db.auto_create_tables()

    # Init colorama - console font with specified color
    init(autoreset=True)

    # Load variables from the .env file into the system environment
    load_dotenv()

    # Retrieve the token
    global TOKEN
    TOKEN = os.environ.get("TOKEN")

    if not TOKEN:
        log.critical('Не удалось загрузить токен')
        sys.exit(1)


def get_figi_from_ticker(ticker: str) -> str:
    with Client(TOKEN) as client:
        r = client.instruments.find_instrument(
            FindInstrumentRequest(query=ticker)
        )
        # точное совпадение тикера, чтобы не поймать SBER вместо SBERP и т. п.;
        # BASE отсекает архивные/делистнутые бумаги
        matches = [
            i for i in r.instruments
            if i.ticker == ticker
            and i.instrument_status == InstrumentStatus.INSTRUMENT_STATUS_BASE
        ]
        if len(matches) > 1:
            for instr in matches:
                log.info("тикеру %s соответствует figi %s (%s)",
                    ticker, instr.figi, instr.name)
            raise ValueError(f"по тикеру {ticker} найдено несколько инструментов")
        if not matches:
            raise ValueError(f"по тикеру {ticker} не найдено ни одного figi")
        figi = matches[0].figi
        log.info("тикер %s -> figi %s (%s)", ticker, figi, matches[0].name)
        return figi

