from t_tech.invest import Client, StopOrderDirection, PostStopOrderRequest, TakeProfitType, StopOrderType, StopOrderExpirationType
from utils import decimal_to_quotation
from decimal import Decimal
from typing import Union, Literal

def create_trailing_take_profit(client: Client, figi: str, quantity: int, account_id: str) -> dict:
    """
    Создаёт заявку take-profit с типом трейлинг-стоп.

    Args:
        client: grpc Client object.
        figi: FIGI-код инструмента.
        quantity: Количество лотов.
        account_id: ID аккаунта.

    Returns:
        Ответ от API с ID заявки.
    """
    # Пример использования
    # if __name__ == "__main__":
    #     TOKEN = os.getenv("TOKEN")  # ваша аутентификация
    #     with Client(TOKEN) as client:
    #         response = create_trailing_take_profit("BBG004730ZJ9", 1, "ваш_account_id")
    #         print("ID заявки:", response.stop_order_id)
    
    # Рассчитываем цену (на .35% ниже последней цены) # TODO:: переписать под макс цену
    last_price = client.market_data.get_last_prices(figi=[figi]).last_prices.price
    calculated_price = last_price - last_price * 0.0035  # .35% вниз
    price = decimal_to_quotation(calculated_price)
    stop_price = decimal_to_quotation(calculated_price) 

    # Параметры трейлинг-стопа
    trailing_data = {
        "indent": calculated_price,  # отступ
        "indent_type": "PERCENTAGE",  # процент
        "spread": decimal_to_quotation(Decimal('0.01')),  # защитный спред
        "spread_type": "PERCENTAGE"  # процент
    }

    # Формируем запрос
    request = {
        "figi": figi,
        "quantity": quantity,
        "price": price,
        "stop_price": stop_price,
        "direction": StopOrderDirection.STOP_ORDER_DIRECTION_BUY,
        "account_id": account_id,
        "expiration_type": StopOrderExpirationType.STOP_ORDER_EXPIRATION_TYPE_GOOD_TILL_CANCEL,
        "stop_order_type": StopOrderType.STOP_ORDER_TYPE_TAKE_PROFIT,
        "take_profit_type": TakeProfitType.TAKE_PROFIT_TYPE_TRAILING,
        "trailing_data": trailing_data
    }

    return client.stop_orders.post_stop_order(**request)


def create_limit_stop_loss(
    client: Client,
    figi: str, 
    quantity: int, 
    account_id: str, 
    stop_price: Union[Decimal, float, int], 
    limit_price: Union[Decimal, float, int],
    direction: Literal["long", "short"]
) -> dict:
    """
    Создаёт универсальную лимитную стоп-лосс заявку для Long или Short позиций.

    Args:
        figi: FIGI-код инструмента.
        quantity: Количество лотов.
        account_id: ID аккаунта.
        stop_price: Цена активации стоп-заявки.
        limit_price: Лимитная цена, по которой заявка выставится в стакан.
        direction: Направление защищаемой позиции ("long" или "short").

    Returns:
        Ответ от API с ID заявки.
    """
    # Преобразуем цены в формат Quotation
    stop_price_quotation = decimal_to_quotation(Decimal(str(stop_price)))
    limit_price_quotation = decimal_to_quotation(Decimal(str(limit_price)))

    # Определяем направление сделки
    # Для защиты LONG (покупка) — выставляется стоп-ордер на ПРОДАЖУ (sell)
    # Для защиты SHORT (продажа) — выставляется стоп-ордер на ПОКУПКУ (buy)
    if direction.lower() == "long":
        order_direction = StopOrderDirection.STOP_ORDER_DIRECTION_SELL
    elif direction.lower() == "short":
        order_direction = StopOrderDirection.STOP_ORDER_DIRECTION_BUY
    else:
        raise ValueError("Параметр direction должен быть либо 'long', либо 'short'")

    # Формируем запрос
    request = PostStopOrderRequest(
        figi=figi,
        quantity=quantity,
        price=limit_price_quotation,
        stop_price=stop_price_quotation,
        direction=order_direction,
        account_id=account_id,
        stop_order_type=StopOrderType.STOP_ORDER_TYPE_STOP_LOSS,
        expiration_type=1  # Хорош до отмены (GTC)
    )
    
    # Отправляем запрос через клиент
    response = client.stop_orders.post_stop_order(request=request)
    
    return response