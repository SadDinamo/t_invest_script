import sqlite3
from typing import Any
from options import RSI_MINUTE_INTERVAL


def auto_create_tables():
    """
        Создает таблицу для записи статистики по ценовым алертам на тикеры.    
    """
    with sqlite3.connect('tinvest.db') as conn:
        cursor = conn.cursor()

        # Создаём таблицу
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

def get_candles_data(figi, candle_time) -> list[Any]:

    with sqlite3.connect('tinvest.db') as conn:
        cursor = conn.cursor()
        cursor.execute(
                'SELECT * FROM signals WHERE ticker = ? AND date = ?',
                (figi, candle_time.astimezone().isoformat())
        )
        return cursor.fetchall()

def insert_candle_data(instrument, candle, rsi_value):
    """
        Вставляет данные по алерту на конкретную свечу.    
    """
    with sqlite3.connect('tinvest.db') as conn:
        cursor = conn.cursor()
        cursor.execute(
        'INSERT INTO signals (ticker, description, date, open, close, high, low, rsi_interval, rsi_value, candle_volume_buy, candle_volume_sell) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)',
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