import sqlite3
from typing import Any
from options import RSI_MINUTE_INTERVAL


def auto_create_tables():
    """
        Создает таблицы:
         * для записи статистики по ценовым алертам на тикеры
         * 
    """
    with sqlite3.connect('tinvest.db') as conn:
        cursor = conn.cursor()

        # Создаём таблицу для данных по алертам
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS signals (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ticker TEXT NOT NULL,
                description TEXT,
                date DATETIME NOT NULL,
                open REAL,
                close REAL,
                high REAL,
                low REAL,
                rsi_interval INT,
                rsi_value REAL,
                candle_volume_buy INT,
                candle_volume_sell INT
            )
        ''')

        # создаем таблицу для данных по фьючерсам
        # https://developer.tbank.ru/invest/api/instruments-service-futures
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS futures (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                figi TEXT NOT NULL,
                ticker TEXT NOT NULL,
                classCode TEXT,
                lot INT,
                currency TEXT,
                klong_units INT,
                klong_nano INT,
                kshort_units INT,
                kshort_nano INT,
                dlong_units INT,
                dlong_nano INT,
                dshort_units INT,
                dshort_nano INT,
                dlong_min_units INT,
                dlong_min_nano INT,
                dshort_min_units INT,
                dshort_min_nano INT,
                short_enabled_flag BOOL,
                name TEXT,
                exchange TEXT,
                first_trade_date DATETIME,
                last_trade_date DATETIME,
                futures_type TEXT,
                asset_type TEXT,
                basic_asset TEXT,
                basic_asset_size_units INT,
                basic_asset_size_nano INT,
                country_of_risk TEXT,
                country_of_risk_name TEXT,
                sector TEXT,
                expiration_date DATETIME,
                trading_status TEXT,
                otc_flag BOOL,
                buy_available_flag BOOL,
                sell_available_flag BOOL,
                min_price_increment_units INT,
                min_price_increment_nano INT,
                api_trade_available_flag BOOL,
                uid TEXT,
                real_exchange TEXT,
                position_uid TEXT,
                basic_asset_position_uid TEXT,
                for_iis_flag BOOL,
                for_kval_investor_flag BOOL,
                weekend_flag BOOL,
                blocked_tca_flag BOOL,
                first_one_min_candle_date DATETIME,
                first_one_day_candle_date DATETIME,
                inition_margin_on_buy_currency TEXT,
                inition_margin_on_buy_units INT,
                inition_margin_on_buy_nano INT,
                inition_margin_on_sell_currency TEXT,
                inition_margin_on_sell_units INT,
                inition_margin_on_sell_nano INT,
                min_price_increment_amount_units INT,
                min_price_increment_amount_nano INT,
                d_long_client_units INT,
                d_long_client_nano INT,
                d_short_client_units INT,
                d_short_client_nano INT
                )
        ''')

def get_candles_data(figi, candle_time) -> list[Any]:

    with sqlite3.connect('tinvest.db') as conn:
        cursor = conn.cursor()
        cursor.execute(
                'SELECT * FROM signals WHERE ticker = ? AND date = ?',
                (figi, candle_time)
        )
        return cursor.fetchall()

def insert_candle_data(instrument, candle, rsi_value):
    """
        Вставляет данные по алерту на конкретную свечу.    
    """
    with sqlite3.connect('tinvest.db') as conn:
        cursor = conn.cursor()
        cursor.execute(
        'INSERT INTO signals (ticker, description, date, open, close, high, low, rsi_interval, rsi_value, candle_volume_buy, candle_volume_sell) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)',
        (
            instrument.figi,
            instrument.name,
            candle.time.astimezone().isoformat(),
            round(candle.open.units + candle.open.nano * 1e-9, 3),
            round(candle.close.units + candle.close.nano * 1e-9, 3),
            round(candle.high.units + candle.high.nano * 1e-9, 3),
            round(candle.low.units + candle.low.nano * 1e-9, 3),
            RSI_MINUTE_INTERVAL,
            rsi_value,
            candle.volume_buy,
            candle.volume_sell
        )
    )
    conn.commit()  # Сохраняем изменения