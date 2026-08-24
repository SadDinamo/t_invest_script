import os
import time
import winsound
import pandas as pd
import numpy as np
import talib
import smtplib
from datetime import timedelta, datetime
from t_tech.invest.exceptions import RequestError
from t_tech.invest.grpc import Client, SandboxClient, Quotation, GetMaxLotsRequest
from t_tech.invest.grpc.schemas import InstrumentIdType, InstrumentRequest
from t_tech.invest import CandleInterval
from t_tech.invest.schemas import CandleSource
from t_tech.invest.utils import now
from plyer import notification
from dotenv import load_dotenv
from email.message import EmailMessage


INSTRUMENTS = [
    {"ticker": 'KCX6', "target_volume": 7500},              # кофе
    {"ticker": 'CCX6', "target_volume": 4450},              # какао
    {"ticker": 'OJX6', "target_volume": 70},                # апельсиновый сок
    {"ticker": '95U6', "target_volume": 200},               # бензин аи95
    {"ticker": 'NGU6', "target_volume": 4000},              # природный газ
    {"ticker": 'BRV6', "target_volume": 4500}               # нефть Brent
    # {"ticker": 'ETHUSDperpA', "target_volume": 800000},     # Neo etherium
    # {"ticker": 'BTCUSDperpA', "target_volume": 400000}      # Neo bitcoin
]
SLEEP_TIME = 30                         # seconds - loop for alerting
TIME_DELTA = 1                          # minutes - to look in the past for candles
MAKE_BEEP = False                       # produce sound beep on trade signal
MAKE_BALOON = True                      # produce win system baloon on trade signal
# MACD_SHORT_WINDOW = 15
# MACD_LONG_WINDOW = 20
# MACD_SIGNAL_WINDOW = 30
RSI_INTERVAL = 14                       # 14 - default RSI
SEND_MAIL = False                       # Send e-mail alerts
ACCOUNT_NAME = "Турнирный счет 450"     # Account name used for trade operations



# Load variables from the .env file into the system environment
load_dotenv()

# Retrieve the token safely
TOKEN = os.environ.get("TOKEN")
YANDEX_LOGIN = os.environ.get("YANDEX_LOGIN")
YANDEX_PASSWORD = os.environ.get("YANDEX_PASSWORD")

# Instrumants class codes:
#   TQBR:       MOEX Russian shares (T+1 Main Trading Session)
#   FQBR:       MOEX Foreign shares
#   TQCB:       MOEX Corporate bonds
#   TQOB:       MOEX Government bonds (OFZ)
#   SPBFUT:     SPB Exchange Futures market

# def calculate_macd(prices, fast, slow, signal):
#     ema_fast = np.expincov(fast, prices)
#     ema_slow = np.expincov(slow, prices)
#     macd_line = ema_fast - ema_slow
#     signal_line = np.expincov(signal, macd_line)
#     return macd_line, signal_line

def main():

    local_date_time = datetime.now().strftime("%d.%m.%Y %H:%M")

    try:
        with Client(TOKEN) as client:
            # Get user info
            response = client.users.get_info()
            # print(response)

            # Provide Accounts info
            # accounts = client.users.get_accounts()
            # print(accounts)
    except RequestError:
        print(local_date_time)
        print("Connection error")
        print("")
    finally:
        with Client(TOKEN) as client:
            response = client.users.get_accounts()
            for account in response.accounts:
                if account.name == ACCOUNT_NAME:
                    account_id = account.id

            while True:
                for instrument in INSTRUMENTS:
                    r = client.instruments.get_instrument_by(
                        InstrumentRequest(
                            id_type=InstrumentIdType.INSTRUMENT_ID_TYPE_TICKER,
                            id=instrument["ticker"],
                            class_code="SPBFUT",
                        )
                    )

                    if (r.instrument.buy_available_flag == False) and (r.instrument.sell_available_flag == False):
                        print("Ticker " + r.instrument.ticker + " is not being traded")

                    # for candle in client.get_all_candles(
                    #     instrument_id=r.instrument.figi,
                    #     from_=now() - timedelta(minutes=from_t),
                    #     interval=CandleInterval.CANDLE_INTERVAL_1_MIN,
                    #     candle_source_type=CandleSource.CANDLE_SOURCE_UNSPECIFIED,
                    # ):

                    for candle in client.get_all_candles(
                        instrument_id=r.instrument.figi,
                        from_=now() - timedelta(minutes=TIME_DELTA),
                        interval=CandleInterval.CANDLE_INTERVAL_1_MIN,
                        candle_source_type=CandleSource.CANDLE_SOURCE_UNSPECIFIED,
                    ):
                        # #   RSi
                        # candles = []
                        # for rsi_candle in client.get_all_candles(
                        #     instrument_id=r.instrument.figi,
                        #     from_=now() - timedelta(minutes=RSI_INTERVAL+1),
                        #     interval=CandleInterval.CANDLE_INTERVAL_1_MIN,
                        #     candle_source_type=CandleSource.CANDLE_SOURCE_UNSPECIFIED,
                        # ):
                        #     candles.append(rsi_candle)
                        # df = pd.DataFrame([
                        #     {
                        #         "time": c.time,
                        #         "open": c.open.units + c.open.nano / 1e9,
                        #         "high": c.high.units + c.high.nano / 1e9,
                        #         "low": c.low.units + c.low.nano / 1e9,
                        #         "close": c.close.units + c.close.nano / 1e9,
                        #         "volume": c.volume
                        #     }
                        #     for c in candles
                        # ])
                        # if not df.empty:
                        #     df["ticker_name"] = r.instrument.name
                        #     df["time"] = pd.to_datetime(df["time"])
                        #     df.set_index("time", inplace=True)
    
                        #     df["rsi"] = talib.RSI(df["close"], timeperiod=RSI_INTERVAL)
                        #     # rsi = talib.RSI(df["close"], timeperiod=RSI_INTERVAL)
                        #     print(df.tail(1))


                        #   Volume
                        if candle.volume > instrument["target_volume"]:
                            print(candle.time.astimezone())
                            if (candle.open.units + candle.open.nano * 1e-9) > (candle.close.units + candle.close.nano * 1e-9): # "BUY signal"
                                max_lots = client.orders.get_max_lots(
                                    GetMaxLotsRequest(account_id=account_id, instrument_id=r.instrument.figi)
                                ).buy_margin_limits.buy_max_lots
                                signal = "BUY"
                                signal_value = round(candle.low.units + candle.low.nano * 1e-9, 3)
                            else:
                                max_lots = client.orders.get_max_lots(
                                    GetMaxLotsRequest(account_id=account_id, instrument_id=r.instrument.figi)
                                ).sell_margin_limits.sell_max_lots
                                signal = "SELL"
                                signal_value = round(candle.high.units + candle.high.nano * 1e-9, 3)
                            print(r.instrument.figi + "  " + r.instrument.name + ", volume = " + str(candle.volume) + ". Buy = " + str(candle.volume_buy) + ", sell = " + str(candle.volume_sell))
                            print("Low = " + str(round(candle.low.units + candle.low.nano * 1e-9, 3)) + ", HIGH = " + str(round(candle.high.units + candle.high.nano * 1e-9, 3)) + 
                                  ", OPEN = " + str(round(candle.open.units + candle.open.nano * 1e-9, 3)) + ", CLOSE = " + str(round(candle.close.units + candle.close.nano * 1e-9, 3)))
                            print("Signal: " + signal + ", " + str(signal_value) + ", max_lots = " + str(max_lots))
                            print("")
                            if MAKE_BEEP:
                                winsound.Beep(1100, 800)
                            if MAKE_BALOON:
                                notification.notify(
                                    title=r.instrument.name + " " + str(candle.time.astimezone()),
                                    message="Volume = " + str(candle.volume) + ". Buy = " + str(candle.volume_buy) + ", sell = " + str(candle.volume_sell),
                                    app_name="Python",
                                    timeout=SLEEP_TIME # Duration in seconds the notification stays on screen
                                )
                            if SEND_MAIL:
                                # Создаём объект сообщения
                                msg = EmailMessage()
                                msg["From"] = "Python@nomail.com"
                                msg["To"] = "SadDinamo@Yandex.ru"
                                msg["Subject"] = "Зарегистирован торговый сигнал"
                                msg.set_content(r.instrument.name + " " 
                                                + str(candle.time.astimezone()) + "/n" + 
                                                "Volume = " + str(candle.volume) + 
                                                ". Buy = " + str(candle.volume_buy) + 
                                                ", sell = " + str(candle.volume_sell))
                                # Подключаемся к SMTP-серверу и отправляем
                                try:
                                    with smtplib.SMTP("smtp.yandex.ru", 587) as server:
                                        server.starttls()  # Запускаем шифрование
                                        server.login(YANDEX_LOGIN, YANDEX_PASSWORD)
                                        server.send_message(msg)  # send_message автоматически формирует корректное SMTP-сообщение
                                    print("Письмо успешно отправлено!")
                                except Exception as e:
                                    print(f"Произошла ошибка: {e}")
                time.sleep(SLEEP_TIME)

if __name__ == "__main__":
    main()
