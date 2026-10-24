import os
import time
import winsound
import ctypes
import sqlite3
from datetime import timedelta, datetime, timezone
from t_tech.invest.exceptions import RequestError
from t_tech.invest.grpc import Client, SandboxClient, GetMaxLotsRequest, GetTechAnalysisRequest
from t_tech.invest.grpc.schemas import InstrumentIdType, InstrumentRequest
from t_tech.invest import CandleInterval, StopOrderDirection, PostStopOrderRequest, TakeProfitType, StopOrderType, StopOrderExpirationType
from t_tech.invest.schemas import CandleSource
from t_tech.invest.utils import now
from t_tech.invest.constants import INVEST_GRPC_API
from dotenv import load_dotenv
from windows_toasts import Toast, WindowsToaster, ToastDuration
from colorama import init, Fore, Style
from decimal import Decimal
from typing import Union


# CONSTANTS VALUE

#Ты лучший мировой биржевой аналитик и трейдер. Дай список оценочной себестоимости CIF базы фьючерсов на московской бирже , в сравнении с ценой фьючерсов для: природного газа, какао, нефть брент, золота, кофе, серебра, пшеницы, меди, палладия, платины, сахара, апльсинового сока, никеля и цинка

# Сводная таблица: Себестоимость (CIF/AISC) vs Цена фьючерсов (конец октября 2026)
# Актив (Фьючерс MOEX)	Базовый инструмент / Ед. изм.	Оценочная себестоимость (CIF / AISC)*	Текущая цена фьючерса (октябрь 2026)	Статус маржинальности / Драйвер
# Нефть Brent (BR)	1 баррель	$35 – $48 (до $75 для нефтеносных песков)	~$113.85	Сверхдоходы. Премия за риски в Ормузском проливе.
# Природный газ (NG)	1 MMBtu (Henry Hub)	$1.50 – $2.10	~$2.76	Комфортная. Поддержка зимним спросом в США.
# Золото (GD)	1 тр. унция	~$1,709 (AISC)	~$4,015	Рекордная маржа. Покупки мировых ЦБ.
# Серебро (SILV)	1 тр. унция	$18 – $24 (AISC)	~$54.07	Высокая. Дефицит предложения и спрос со стороны солнечной энергетики.
# Платина (PL)	1 тр. унция	$950 – $1,100	~$1,589	Стабильная. Рост промышленного потребления.
# Палладий (PD)	1 тр. унция	$900 – $1,050	~$1,044	Критическая. Рынок у дна окупаемости из-за экспансии электромобилей.
# Медь (Co)	1 фунт (в тоннах на LME)	$2.50 / фунт (~$5,500/т)	$6.39 / фунт (~$14,090/т)	Высокая. Дефицит медного концентрата и сбои плавки.
# Никель (NIC)	1 метрическая тонна	$11,000 – $13,000	~$15,829	Сжатая. Давление избыточных поставок из Индонезии.
# Цинк (ZN)	1 метрическая тонна	$2,200 – $2,500	~$3,710	Хорошая. Закрытие европейских заводов из-за тарифов на энергию.
# Какао (COCO)	1 метрическая тонна	$2,000 – $3,000	~$5,657	Повышенная. Цены скорректировались с пиков $12,000.
# Кофе (COF)	1 фунт (Arabica/Robusta)	$1.45 – $1.90	~$2.62	Высокая. Засуха в Латинской Америке ограничивает урожай.
# Пшеница (WHEAT)	1 бушель (CBOT SRW)	$4.80 – $5.60	~$6.29	Умеренная. Жара в ЕС и риски экспорта в Черноморском регионе.
# Сахар (SUGR)	1 фунт	$0.14 – $0.17	~$0.199	Сбалансированная. Окупаемость за счет снижения перепроизводства в Бразилии.
# Апельс. сок (JCE)	1 фунт	$1.25 – $1.45	~$1.425	Около нуля. Обвал рынка из-за падения потребления в США.

# *Примечание: Для металлов указан показатель AISC (All-In Sustaining Costs); для агро- и энергоносителей — средняя операционная себестоимость извлечения/производства (Cash Cost) на ключевых мировых базисах.

INSTRUMENTS = [
    {"ticker": 'KCX6', "target_volume": 20000},                         # кофе 11 2026
    {"ticker": 'KCG7', "target_volume": 20000},                         # кофе 02 2027
    {"ticker": 'CCX6', "target_volume": 35000},                         # какао 11 2026
    {"ticker": 'CCG7', "target_volume": 35000},                         # какао 02 2027
    {"ticker": 'PTZ6', "target_volume": 300, "cost_price": 1006},       # платина 12 2026
    {"ticker": 'PTH7', "target_volume": 300, "cost_price": 1006},       # платина 03 2027
    {"ticker": 'PDZ6', "target_volume": 750, "cost_price": 975},        # палладий 12 2026
    {"ticker": 'PDH7', "target_volume": 750, "cost_price": 975},        # палладий 03 2027
    {"ticker": 'OJX6', "target_volume": 200, "cost_price": 1.35},       # апельсиновый сок 11 2026
    {"ticker": 'OJF7', "target_volume": 200, "cost_price": 1.35},       # апельсиновый сок 01 2027
    {"ticker": 'NGX6', "target_volume": 21000, "cost_price": 2.5},      # природный газ 11 2026
    {"ticker": 'NGV6', "target_volume": 21000, "cost_price": 2.5},      # природный газ 10 2026
    {"ticker": 'NGZ6', "target_volume": 21000, "cost_price": 2.5},      # природный газ 12 2026
    {"ticker": 'NGJ7', "target_volume": 21000, "cost_price": 2.5},      # природный газ 01 2027
    {"ticker": 'BRX6', "target_volume": 8000},                          # нефть Brent 11 2026
    {"ticker": 'BRF7', "target_volume": 8000},                          # нефть Brent 01 2027
    {"ticker": 'BRG7', "target_volume": 8000},                          # нефть Brent 02 2027
]
SLEEP_TIME = 10                                 # seconds - loop for alerting
TIME_DELTA = 1                                  # minutes - to look in the past for candles
MAKE_BEEP = False                               # produce sound beep on trade signal
MAKE_BALOON = True                              # produce win system baloon on trade signal
RSI_INTERVAL = 14                               # RSI default interval
RSI_MINUTE_INTERVAL = 14                        # 14 - default minute RSI
RSI_MINUTE_SELL_LEVEL = 65                      # above this = minute RSI SELL signal
RSI_MINUTE_BUY_LEVEL = 35                       # below this = minute RSI BUY signal
RSI_5MIN_INTERVAL = 14
RSI_5MIN_SELL_LEVEL = 65
RSI_5MIN_BUY_LEVEL = 35
ACCOUNT_NAME = "Турнирный счет 450"             # Account name used for trade operations


# FUNCTIONS SECTION

def decimal_to_quotation(): # TODO::
    return 1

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
        limit_price: Union[Decimal, float, int]
    ) -> dict:
    """
    Создаёт лимитную стоп-лосс заявку (Выход из позиции при падении цены).

    Args:
        figi: FIGI-код инструмента.
        quantity: Количество лотов.
        account_id: ID аккаунта.
        stop_price: Цена активации стоп-заявки.
        limit_price: Лимитная цена, по которой заявка выставится в стакан.

    Returns:
        Ответ от API с ID заявки.
    """
    
    # Преобразуем цены в формат Quotation, требуемый API
    stop_price_quotation = decimal_to_quotation(Decimal(str(stop_price)))
    limit_price_quotation = decimal_to_quotation(Decimal(str(limit_price)))

    # Формируем запрос на выставление стоп-ордера
    request = PostStopOrderRequest(
        figi=figi,
        quantity=quantity,
        price=limit_price_quotation,          # Цена исполнения в стакане
        stop_price=stop_price_quotation,    # Цена триггера (активации)
        direction=StopOrderDirection.STOP_ORDER_DIRECTION_SELL, # Продажа для закрытия лонга
        account_id=account_id,
        stop_order_type=StopOrderType.STOP_ORDER_TYPE_STOP_LOSS, # Тип: Стоп-лосс
        expiration_type=1  # 1 - Хорош до отмены (Good 'til Cancelled), 2 - До конца дня
    )
    
    # Отправляем запрос через клиент
    response = client.stop_orders.post_stop_order(request=request)
    
    return response


def on_toast_click(activated_event_args=None):
    # Get the handle of the current console window
    hwnd = ctypes.windll.kernel32.GetConsoleWindow()
    if hwnd:
        # Force the window to restore and bring it to the foreground
        ctypes.windll.user32.ShowWindow(hwnd, 9)  # 9 = SW_RESTORE
        ctypes.windll.user32.SetForegroundWindow(hwnd)      

# Init colorama - console font with specified color
init(autoreset=True)

# Load variables from the .env file into the system environment
load_dotenv()

# Retrieve the token safely
TOKEN = os.environ.get("TOKEN")

# Подключение к базе (файл создастся, если его нет)
with sqlite3.connect('tinvest.db') as conn:
    cursor = conn.cursor()

    # Создаём таблицу
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS signals (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ticker TEXT NOT NULL,
            description TEXT,
            date DATETIME NOT NULL,
            open real,
            close real,
            high real,
            low real,
            rsi_interval int,
            rsi_value real,
            candle_volume_buy,
            candle_volume_sell
        )
    ''')

# Instrumants class codes:
#   TQBR:       MOEX Russian shares (T+1 Main Trading Session)
#   FQBR:       MOEX Foreign shares
#   TQCB:       MOEX Corporate bonds
#   TQOB:       MOEX Government bonds (OFZ)
#   SPBFUT:     SPB Exchange Futures market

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
        print(Fore.RED + Style.BRIGHT + "Connection error on start")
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

                    try:
                        for candle in client.get_all_candles(
                            instrument_id=r.instrument.figi,
                            from_=now() - timedelta(minutes=TIME_DELTA),
                            interval=CandleInterval.CANDLE_INTERVAL_1_MIN,
                            candle_source_type=CandleSource.CANDLE_SOURCE_UNSPECIFIED,
                        ):
                            # RSI
                            try:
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
                                        length = RSI_MINUTE_INTERVAL
                                    )
                                )

                                for technical_indicator in response.technical_indicators:
                                    rsi_value = technical_indicator.signal.units + technical_indicator.signal.nano / 1e9
                            except RequestError:
                                print(Fore.RED + Style.BRIGHT + datetime.now().strftime("%d.%m.%Y %H:%M"))
                                print(Fore.RED + Style.BRIGHT + "Connection error on RSI")
                                print("")
                            finally:

                                #   Volume
                                if candle.volume > instrument["target_volume"]:
                                    # Check if this candle already written in db
                                    cursor.execute(
                                        'SELECT * FROM signals WHERE ticker = ? AND date = ?',
                                        (r.instrument.figi, candle.time.astimezone().isoformat())
                                    )
                                    rows = cursor.fetchall()
                                    if len(rows) == 0:
                                        if (rsi_value < RSI_MINUTE_BUY_LEVEL): # "BUY signal"
                                            max_lots = client.orders.get_max_lots(
                                                GetMaxLotsRequest(account_id=account_id, instrument_id=r.instrument.figi)
                                            ).buy_margin_limits.buy_max_lots
                                            signal = "BUY"
                                            signal_value = round(candle.low.units + candle.low.nano * 1e-9, 3)
                                            print(Fore.GREEN + Style.BRIGHT + f"{candle.time.astimezone().strftime("%H:%M")} - {r.instrument.name}")
                                            print(Fore.GREEN + Style.BRIGHT + f"Signal: {signal}, Price = {str(signal_value)}, Max lots = {str(max_lots)}")                           
                                            print(Fore.GREEN + Style.BRIGHT + f"RSI = {rsi_value}, Volume = {str(candle.volume)}. Buy = {str(candle.volume_buy)}, Sell = {str(candle.volume_sell)}")
                                            print("")
                                        elif (rsi_value > RSI_MINUTE_SELL_LEVEL): # "SELL signal"
                                            max_lots = client.orders.get_max_lots(
                                                GetMaxLotsRequest(account_id=account_id, instrument_id=r.instrument.figi)
                                            ).sell_margin_limits.sell_max_lots
                                            signal = "SELL"
                                            signal_value = round(candle.high.units + candle.high.nano * 1e-9, 3)
                                            print(Fore.LIGHTRED_EX + Style.BRIGHT + f"{candle.time.astimezone().strftime("%H:%M")} - {r.instrument.name}")
                                            print(Fore.LIGHTRED_EX + Style.BRIGHT + f"Signal: {signal}, Price = {str(signal_value)}, Max lots = {str(max_lots)}")                           
                                            print(Fore.LIGHTRED_EX + Style.BRIGHT + f"RSI = {rsi_value}, Volume = {str(candle.volume)}. Buy = {str(candle.volume_buy)}, Sell = {str(candle.volume_sell)}")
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
                                        # Вставляем данные (используем параметризованные запросы — это важно для безопасности)
                                        cursor.execute(
                                            'INSERT INTO signals (ticker, description, date, open, close, high, low, rsi_interval, rsi_value, candle_volume_buy, candle_volume_sell) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)',
                                            (
                                                r.instrument.figi,
                                                r.instrument.name,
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
                    except RequestError:
                        print(Fore.RED + Style.BRIGHT + datetime.now().strftime("%d.%m.%Y %H:%M"))
                        print(Fore.RED + Style.BRIGHT + "Connection error")
                        print("")
                time.sleep(SLEEP_TIME)

if __name__ == "__main__":
    main()
