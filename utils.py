from decimal import Decimal
from t_tech.invest import Quotation

def decimal_to_quotation(decimal_value: Decimal) -> Quotation:
    fractional = decimal_value % 1
    return Quotation(
        units=int(decimal_value // 1),
        nano=int(fractional * Decimal("10e8")))

def quotation_to_decimal(quotation_value: Quotation, round_value=3) -> Decimal:
    return Decimal(value=round(quotation_value.units + quotation_value.nano * 1e-9, round_value))