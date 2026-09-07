import os
import time
import winsound
import smtplib
import ctypes
from datetime import timedelta, datetime, timezone
from t_tech.invest.exceptions import RequestError
from t_tech.invest.grpc import Client, SandboxClient, GetMaxLotsRequest, GetTechAnalysisRequest
from t_tech.invest.grpc.schemas import InstrumentIdType, InstrumentRequest
from t_tech.invest import CandleInterval
from t_tech.invest.schemas import CandleSource
from t_tech.invest.utils import now
from t_tech.invest.constants import INVEST_GRPC_API
# from plyer import notification
from dotenv import load_dotenv
from email.message import EmailMessage
from windows_toasts import Toast, WindowsToaster, ToastDuration
from colorama import init, Fore, Style

def on_toast_click(activated_event_args=None):
    # Get the handle of the current console window
    hwnd = ctypes.windll.kernel32.GetConsoleWindow()
    if hwnd:
        # Force the window to restore and bring it to the foreground
        ctypes.windll.user32.ShowWindow(hwnd, 9)  # 9 = SW_RESTORE
        ctypes.windll.user32.SetForegroundWindow(hwnd)

INSTRUMENTS = [
    {"ticker": 'KCX6', "target_volume": 7500},              # кофе
    {"ticker": 'CCX6', "target_volume": 10000},              # какао
    {"ticker": '95U6', "target_volume": 200},               # бензин аи95
    {"ticker": 'NGU6', "target_volume": 6500},              # природный газ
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
RSI_SELL_LEVEL = 65                     # above this = SELL
RSI_BUY_LEVEL = 35                      # below this = BUY
SEND_MAIL = False                       # Send e-mail alerts
ACCOUNT_NAME = "Турнирный счет 450"     # Account name used for trade operations

# Init colorama - console font with specified color
init(autoreset=True)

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
        print(Fore.RED + Style.BRIGHT + local_date_time)
        print(Fore.RED + Style.BRIGHT + "Connection error")
        print("")
    finally:
        with Client(TOKEN, target=INVEST_GRPC_API) as client:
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
                        print(Fore.RED + Style.BRIGHT + "Ticker " + r.instrument.ticker + " is not being traded")

                    for candle in client.get_all_candles(
                        instrument_id=r.instrument.figi,
                        from_=now() - timedelta(minutes=TIME_DELTA),
                        interval=CandleInterval.CANDLE_INTERVAL_1_MIN,
                        candle_source_type=CandleSource.CANDLE_SOURCE_UNSPECIFIED,
                    ):
                        #   RSI
                        to_time = datetime.now(timezone.utc)
                        from_time = to_time - timedelta(minutes=1)
                        response = client.market_data.get_tech_analysis(
                                request = GetTechAnalysisRequest(
                                indicator_type = GetTechAnalysisRequest.IndicatorType.INDICATOR_TYPE_RSI,
                                instrument_uid = r.instrument.uid,
                                from_ = from_time,
                                to = to_time,
                                interval = GetTechAnalysisRequest.IndicatorInterval.INDICATOR_INTERVAL_ONE_MINUTE,
                                type_of_price=GetTechAnalysisRequest.TypeOfPrice.TYPE_OF_PRICE_CLOSE,
                                length = RSI_INTERVAL
                            )
                        )

                        for technical_indicator in response.technical_indicators:
                            rsi_value = technical_indicator.signal.units + technical_indicator.signal.nano / 1e9

                        #   Volume
                        if candle.volume > instrument["target_volume"]:
                            if (rsi_value < RSI_BUY_LEVEL): # "BUY signal"
                                max_lots = client.orders.get_max_lots(
                                    GetMaxLotsRequest(account_id=account_id, instrument_id=r.instrument.figi)
                                ).buy_margin_limits.buy_max_lots
                                signal = "BUY"
                                signal_value = round(candle.low.units + candle.low.nano * 1e-9, 3)
                                print(Fore.GREEN + Style.BRIGHT + f"{candle.time.astimezone().strftime("%H:%M")} - {r.instrument.name}")
                                print(Fore.GREEN + Style.BRIGHT + f"Signal: {signal}, Price = {str(signal_value)}, Max lots = {str(max_lots)}")                           
                                print(Fore.GREEN + Style.BRIGHT + f"RSI = {rsi_value}, Volume = {str(candle.volume)}. Buy = {str(candle.volume_buy)}, Sell = {str(candle.volume_sell)}")
                                print("")
                            elif (rsi_value > RSI_SELL_LEVEL): # "SELL signal"
                                max_lots = client.orders.get_max_lots(
                                    GetMaxLotsRequest(account_id=account_id, instrument_id=r.instrument.figi)
                                ).sell_margin_limits.sell_max_lots
                                signal = "SELL"
                                signal_value = round(candle.high.units + candle.high.nano * 1e-9, 3)
                                print(Fore.RED + Style.BRIGHT + f"{candle.time.astimezone().strftime("%H:%M")} - {r.instrument.name}")
                                print(Fore.RED + Style.BRIGHT + f"Signal: {signal}, Price = {str(signal_value)}, Max lots = {str(max_lots)}")                           
                                print(Fore.RED + Style.BRIGHT + f"RSI = {rsi_value}, Volume = {str(candle.volume)}. Buy = {str(candle.volume_buy)}, Sell = {str(candle.volume_sell)}")
                                print("")
                            else: # RSI with no signal
                                signal = "NOTHING TO DO, HIGH VOLATILITY DETECTED"
                                signal_value = round(candle.close.units + candle.close.nano * 1e-9, 3)
                                max_lots = 0
                                print(f"{candle.time.astimezone().strftime("%H:%M")} - {r.instrument.name}")
                                print(f"Signal: {signal}, Price = {str(signal_value)}, Max lots = {str(max_lots)}")                           
                                print(f"RSI = {rsi_value}, Volume = {str(candle.volume)}. Buy = {str(candle.volume_buy)}, Sell = {str(candle.volume_sell)}")
                                print("")
                            if MAKE_BEEP and (signal == "BUY" or signal == "SELL"):
                                winsound.Beep(1100, 800)
                            if MAKE_BALOON and (signal == "BUY" or signal == "SELL"):
                                # notification.notify(
                                #     title=r.instrument.name + " " + str(candle.time.astimezone()),
                                #     message="Volume = " + str(candle.volume) + ". Buy = " + str(candle.volume_buy) + ", sell = " + str(candle.volume_sell),
                                #     app_name="Python",
                                #     timeout=SLEEP_TIME # Duration in seconds the notification stays on screen
                                # )
                                toaster = WindowsToaster('TI_script')
                                newToast = Toast()
                                newToast.duration = ToastDuration.Long
                                newToast.text_fields = [
                                    f"{str(candle.time.astimezone().strftime("%H:%M"))} - {r.instrument.name}",
                                    f"{signal} price = {signal_value}, max_lots = {max_lots}",
                                    f"RSI = {rsi_value}, Volume = {str(candle.volume)}. Buy = {str(candle.volume_buy)}, Sell = {str(candle.volume_sell)}"
                                ]
                                newToast.on_activated = on_toast_click()
                                toaster.show_toast(newToast)

                            if SEND_MAIL and (signal == "BUY" or signal == "SELL"):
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
