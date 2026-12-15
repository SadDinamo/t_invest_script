from t_tech.invest.grpc import Client
import utils
import pandas as pd
from pathlib import Path
from t_tech.invest import CandleInterval
from datetime import datetime, timedelta, timezone
from t_tech.invest.constants import INVEST_GRPC_API


def get_minutes_history_futures(ticker):
    figi = utils.get_figi_from_ticker(ticker)
    with Client(utils.TOKEN, target=INVEST_GRPC_API) as client:
        # candles = client.get_all_candles(
        # figi=figi,
        # from_=datetime.now(timezone.utc) - timedelta(days=365),
        # to=datetime.now(timezone.utc),
        # interval = CandleInterval.CANDLE_INTERVAL_1_MIN,
        # )

        candles_list = []
        for candle in client.get_all_candles(
        figi=figi,
        from_=datetime.now(timezone.utc) - timedelta(days=365),
        to=datetime.now(timezone.utc),
        interval=CandleInterval.CANDLE_INTERVAL_1_MIN,
        ):
            candles_list.append(candle)

        # candles_list = []
        # for candle in candles:
        #     candles_list.append(candle)

        # Перебираем генератор, чтобы получить данные
        print(f"Загружено свечей: {len(candles_list)}")

        if candles_list:
            # Собираем данные в список словарей
            data = []
            for c in candles_list:
                data.append({
                    # Excel не поддерживает datetime с часовым поясом, поэтому убираем tzinfo
                    "time": c.time.replace(tzinfo=None),
                    "open": utils.quotation_to_float(c.open),
                    "high": utils.quotation_to_float(c.high),
                    "low": utils.quotation_to_float(c.low),
                    "close": utils.quotation_to_float(c.close),
                    "volume": c.volume,
                    "is_complete": c.is_complete,
                })

            # Создаем DataFrame и сохраняем в Excel
            df = pd.DataFrame(data)
            output_dir = Path("history")
            output_dir.mkdir(parents=True, exist_ok=True)
            file_name = f"candles_{figi}_{ticker}.xlsx"
            file_path = output_dir / file_name
            df.to_excel(file_path, index=False)
            print(f"Данные успешно сохранены в файл: {file_name}")
        else:
            print("Нет данных для сохранения.")


ticker = input("Input t tech invest ticker: ")
utils.initial_init()
get_minutes_history_futures(ticker)


def save_candles_history_to_db_for_ticker(ticker, days):
    figi = utils.get_figi_from_ticker(ticker)
    with Client(utils.TOKEN, target=INVEST_GRPC_API) as client:
        candles_list = []
        for candle in client.get_all_candles(
        figi=figi,
        from_=datetime.now(timezone.utc) - timedelta(days=days),
        to=datetime.now(timezone.utc),
        interval=CandleInterval.CANDLE_INTERVAL_1_MIN,
        ):
            candles_list.append(candle)


