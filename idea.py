import os
import time
import json
from datetime import timedelta
from decimal import Decimal
import pandas as pd
import ta  # pip install ta

from t_tech.invest import Client, CandleInterval, OrderDirection, OrderType
from t_tech.invest.constants import INVEST_GRPC_API_SANDBOX
from t_tech.invest.schemas import HistoricCandle
from t_tech.invest.utils import quotation_to_decimal, now

# --- Настройки стратегии ---
CONFIG = {
    "instrument_id": "BBG004730N88",  # Пример: Сбербанк (SBER)
    "target_volume": 5000.0,          # Минимальный совокупный объем свечи
    "volume_imbalance": 1.5,          # Превышение одного объема над другим (в X раз)
    "order_quantity": 1,              # Размер лота для входа в позицию
    "tp_percent": 0.01,               # Take Profit: +1.0% от цены входа
    "sl_percent": 0.005,              # Начальный Stop Loss / Трейлинг шаг: 0.5%
    "state_file": "bot_position.json" # Файл для сохранения состояния позиции
}

RSI_PERIOD = 14
RSI_OVERSOLD = 35
RSI_OVERBOUGHT = 65

class AdvancedTradingBot:
    def __init__(self, config: dict):
        self.cfg = config
        self.active_position = self.load_position_state()

    def load_position_state(self) -> dict or None:
        """Загружает состояние позиции из JSON-файла при старте."""
        filename = self.cfg["state_file"]
        if os.path.exists(filename):
            try:
                with open(filename, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    if data:
                        print(f" Найдено сохраненное состояние позиции! Восстановление данных...")
                        return {
                            "direction": data["direction"],
                            "entry_price": Decimal(str(data["entry_price"])),
                            "tp": Decimal(str(data["tp"])),
                            "sl": Decimal(str(data["sl"])),
                            "order_id": data.get("order_id", "")
                        }
            except Exception as e:
                print(f" Не удалось прочитать файл состояния {filename}: {e}")
        return None

    def save_position_state(self):
        """Сохраняет текущую позицию из памяти в JSON-файл."""
        filename = self.cfg["state_file"]
        try:
            if self.active_position:
                state_to_save = {
                    "direction": self.active_position["direction"],
                    "entry_price": float(self.active_position["entry_price"]),
                    "tp": float(self.active_position["tp"]),
                    "sl": float(self.active_position["sl"]),
                    "order_id": self.active_position["order_id"]
                }
                with open(filename, "w", encoding="utf-8") as f:
                    json.dump(state_to_save, f, indent=4)
            else:
                if os.path.exists(filename):
                    os.remove(filename)  # Удаляем файл, если позиции нет
        except Exception as e:
            print(f" Ошибка записи файла состояния: {e}")

    def prepare_dataframe(self, candles: list[HistoricCandle]) -> pd.DataFrame:
        """Формирует DataFrame из свечей SDK."""
        data = []
        for candle in candles:
            close_price = quotation_to_decimal(candle.close)
            data.append({
                "time": candle.time,
                "close": float(close_price),
                "close_decimal": close_price,
                "volume": float(candle.volume),
                "volume_buy": float(candle.volume_buy) if hasattr(candle, 'volume_buy') else 0.0,
                "volume_sell": float(candle.volume_sell) if hasattr(candle, 'volume_sell') else 0.0
            })
        df = pd.DataFrame(data)
        if df.empty:
            return df
        df["rsi"] = ta.momentum.rsi(df["close"], window=RSI_PERIOD)
        return df

    def manage_risks_and_signals(self, client, account_id: str, df: pd.DataFrame):
        """Контролирует лимиты, подтягивает Трейлинг-Стоп и обрабатывает входы."""
        if len(df) < RSI_PERIOD + 1:
            return

        latest = df.iloc[-1]
        current_price = latest["close_decimal"]
        
        # --- 1. Обработка открытой позиции (Риски + Трейлинг) ---
        if self.active_position:
            pos = self.active_position
            is_long = pos["direction"] == "BUY"
            sl_mult = Decimal(str(self.cfg["sl_percent"]))

            # --- Механизм Trailing Stop ---
            if is_long:
                # Для лонга: считаем потенциальный новый стоп от текущей пиковой цены
                calculated_new_sl = current_price * (Decimal('1') - sl_mult)
                if calculated_new_sl > pos["sl"]:
                    print(f" Trailing Stop: Подтягиваем SL вверх для BUY позиции: {pos['sl']:.4f} -> {calculated_new_sl:.4f}")
                    pos["sl"] = calculated_new_sl
                    self.save_position_state()
            else:
                # Для шорта: считаем потенциальный новый стоп (он должен падать вслед за ценой)
                calculated_new_sl = current_price * (Decimal('1') + sl_mult)
                if calculated_new_sl < pos["sl"]:
                    print(f" Trailing Stop: Опускаем SL вниз для SELL позиции: {pos['sl']:.4f} -> {calculated_new_sl:.4f}")
                    pos["sl"] = calculated_new_sl
                    self.save_position_state()

            # --- Проверка триггеров закрытия ---
            tp_hit = (current_price >= pos["tp"]) if is_long else (current_price <= pos["tp"])
            sl_hit = (current_price <= pos["sl"]) if is_long else (current_price >= pos["sl"])
            
            if tp_hit or sl_hit:
                reason = "TAKE PROFIT" if tp_hit else "TRAILING STOP LOSS"
                exit_direction = OrderDirection.ORDER_DIRECTION_SELL if is_long else OrderDirection.ORDER_DIRECTION_BUY
                
                print(f" Выход по риску ({reason}). Текущая цена: {current_price}. Выставляем закрывающий ордер...")
                
                try:
                    close_order = client.orders.post_order(
                        instrument_id=self.cfg["instrument_id"],
                        quantity=self.cfg["order_quantity"],
                        direction=exit_direction,
                        account_id=account_id,
                        order_type=OrderType.ORDER_TYPE_MARKET,
                        order_id=f"exit_{int(time.time())}"
                    )
                    print(f" Позиция успешно закрыта биржей. ID ордера: {close_order.order_id}")
                    self.active_position = None
                    self.save_position_state()  # Удалит файл состояния
                except Exception as e:
                    print(f" Ошибка при попытке маркет-закрытия позиции: {e}")
            return

        # --- 2. Генерация сигналов на вход ---
        rsi = latest["rsi"]
        total_vol = latest["volume"]
        buy_vol = latest["volume_buy"]
        sell_vol = latest["volume_sell"]

        if total_vol > self.cfg["target_volume"]:
            if rsi < RSI_OVERSOLD and (buy_vol > sell_vol * self.cfg["volume_imbalance"]):
                print(f"🚨 СИГНАЛ ВХОДА BUY: RSI={rsi:.2f}, Объем={total_vol}. Открытие Лонга...")
                self.execute_entry(client, account_id, OrderDirection.ORDER_DIRECTION_BUY, current_price)
                
            elif rsi > RSI_OVERBOUGHT and (sell_vol > buy_vol * self.cfg["volume_imbalance"]):
                print(f"🚨 СИГНАЛ ВХОДА SELL: RSI={rsi:.2f}, Объем={total_vol}. Открытие Шорта...")
                self.execute_entry(client, account_id, OrderDirection.ORDER_DIRECTION_SELL, current_price)

    def execute_entry(self, client, account_id: str, direction: OrderDirection, entry_price: Decimal):
        """Открывает сделку по рынку, рассчитывает уровни и фиксирует состояние."""
        try:
            order_id_ref = f"entry_{int(time.time())}"
            order = client.orders.post_order(
                instrument_id=self.cfg["instrument_id"],
                quantity=self.cfg["order_quantity"],
                direction=direction,
                account_id=account_id,
                order_type=OrderType.ORDER_TYPE_MARKET,
                order_id=order_id_ref
            )
            print(f" Ордер на вход принят биржей. ID: {order.order_id}")

            tp_mult = Decimal(str(self.cfg["tp_percent"]))
            sl_mult = Decimal(str(self.cfg["sl_percent"]))
            
            if direction == OrderDirection.ORDER_DIRECTION_BUY:
                tp_price = entry_price * (Decimal('1') + tp_mult)
                sl_price = entry_price * (Decimal('1') - sl_mult)
                dir_str = "BUY"
            else:
                tp_price = entry_price * (Decimal('1') - tp_mult)
                sl_price = entry_price * (Decimal('1') + sl_mult)
                dir_str = "SELL"

            self.active_position = {
                "direction": dir_str,
                "entry_price": entry_price,
                "tp": tp_price,
                "sl": sl_price,
                "order_id": order.order_id
            }
            self.save_position_state()
            print(f" Позиция сохранена в ОЗУ и JSON. Вход: {entry_price} | TP: {tp_price:.4f} | Начальный SL: {sl_price:.4f}")

        except Exception as e:
            print(f" Не удалось открыть позицию: {e}")


def run_loop():
    TOKEN = os.environ.get("INVEST_TOKEN", "your_api_token_here")
    bot = AdvancedTradingBot(CONFIG)

    with Client(TOKEN, target=INVEST_GRPC_API_SANDBOX) as client:
        accounts = client.users.get_accounts()
        account_id = accounts.accounts[0].id  # Выбираем первый активный аккаунт
        print(f"Робот инициализирован. Аккаунт: {account_id}")

        while True:
            try:
                candles_generator = client.get_all_candles(
                    instrument_id=CONFIG["instrument_id"],
                    from_=now() - timedelta(hours=2),
