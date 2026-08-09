import os, time, winsound, pandas as pd, numpy as np
from datetime import timedelta

from t_tech.invest.grpc import Client, SandboxClient
from t_tech.invest.grpc.schemas import InstrumentIdType, InstrumentRequest
from t_tech.invest import CandleInterval
from t_tech.invest.schemas import CandleSource
from t_tech.invest.utils import now
from plyer import notification
from dotenv import load_dotenv


INSTRUMENTS = [
    {"ticker": 'KCX6', "target_volume": 750}, 
    {"ticker": 'CCX6', "target_volume": 1500}, 
    {"ticker": 'OJX6', "target_volume": 70}
]
SLEEP_TIME = 30 # seconds - loop for alerting
TIME_DELTA = 2 # minutes - to look in the past for candles
MAKE_BEEP = False # produce sound beep on trade signal
MAKE_BALOON = True # produce win system baloon on trade signal
MACD_SHORT_WINDOW = 15
MACD_LONG_WINDOW = 20
MACD_SIGNAL_WINDOW = 30



# Load variables from the .env file into the system environment
load_dotenv()

# Retrieve the token safely
TOKEN = os.environ.get("TOKEN")

# Instrumants class codes:
#   TQBR:       MOEX Russian shares (T+1 Main Trading Session)
#   FQBR:       MOEX Foreign shares
#   TQCB:       MOEX Corporate bonds
#   TQOB:       MOEX Government bonds (OFZ)
#   SPBFUT:     SPB Exchange Futures market

def main():

    with Client(TOKEN) as client:
        # Get user info
        response = client.users.get_info()
        # print(response)

        # Provide Accounts info
        accounts = client.users.get_accounts()
        # print(accounts)

    with Client(TOKEN) as client:
        while True:
            for instrument in INSTRUMENTS:
                r = client.instruments.get_instrument_by(
                    InstrumentRequest(
                        id_type=InstrumentIdType.INSTRUMENT_ID_TYPE_TICKER,
                        id=instrument["ticker"],
                        class_code="SPBFUT",
                    )
                )

                macd_candles = []
                from_t = TIME_DELTA + max(MACD_SHORT_WINDOW, MACD_LONG_WINDOW, MACD_SIGNAL_WINDOW)
                for candle in client.get_all_candles(
                    instrument_id=r.instrument.figi,
                    from_=now() - timedelta(minutes=from_t),
                    interval=CandleInterval.CANDLE_INTERVAL_1_MIN,
                    candle_source_type=CandleSource.CANDLE_SOURCE_UNSPECIFIED,
                ):
                    macd_candles.append(candle)
                print(macd_candles)

                for candle in client.get_all_candles(
                    instrument_id=r.instrument.figi,
                    from_=now() - timedelta(minutes=TIME_DELTA),
                    interval=CandleInterval.CANDLE_INTERVAL_1_MIN,
                    candle_source_type=CandleSource.CANDLE_SOURCE_UNSPECIFIED,
                ):
                    if candle.volume > instrument["target_volume"]:
                        print(candle.time.astimezone())
                        print(r.instrument.figi + "  " + r.instrument.name + ", volume = " + str(candle.volume) + ". Buy = " + str(candle.volume_buy) + ", sell = " + str(candle.volume_sell))
                        print("")
                        if MAKE_BEEP:
                            winsound.Beep(1100, 800)
                        if MAKE_BALOON:
                            notification.notify(
                                title=r.instrument.name + " " + str(candle.time.astimezone()),
                                message="Volume = " + str(candle.volume) + ". Buy = " + str(candle.volume_buy) + ", sell = " + str(candle.volume_sell),
                                app_name="PY",
                                timeout=SLEEP_TIME # Duration in seconds the notification stays on screen
                            )
            time.sleep(SLEEP_TIME)


if __name__ == "__main__":
    main()
