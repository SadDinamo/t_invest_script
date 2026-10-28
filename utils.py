"""
Module for common functions and procedures.
"""

from decimal import Decimal
from datetime import datetime
from t_tech.invest import Quotation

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
