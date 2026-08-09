import os, time, winsound
from datetime import timedelta

from t_tech.invest.grpc import Client
from t_tech.invest.grpc.schemas import InstrumentIdType, InstrumentRequest
from t_tech.invest import CandleInterval
from t_tech.invest.schemas import CandleSource
from t_tech.invest.utils import now
from plyer import notification

# TOKEN = os.environ["INVEST_TOKEN"]
TOKEN = "t.K2PcKG_PgQU9lWzw8R-rydlpapPJylFk5l-z29-ybqqXkfyyoL8c9k1Mus2ro33UZ9bjNrldUw_0cGfw4UJFdQ"

# INSTRUMENTS = [{"ticker": 'KCX6', "target_volume": 1100}, {"ticker": 'CCX6', "target_volume": 1500}, {"ticker": 'OJX6', "target_volume": 70}]
# SLEEP_TIME = 15 # seconds
# TIME_DELTA = 5 # minutes - to look in the past for candles
INSTRUMENTS = [{"ticker": 'KCX6', "target_volume": 750}, {"ticker": 'CCX6', "target_volume": 1500}, {"ticker": 'OJX6', "target_volume": 70}]
SLEEP_TIME = 30 # seconds - loop for alerting
TIME_DELTA = 5 # minutes - to look in the past for candles





# TQBR: MOEX Russian shares (T+1 Main Trading Session)FQBR: MOEX Foreign sharesTQCB: MOEX Corporate bondsTQOB: MOEX Government bonds (OFZ)SPBFUT: SPB Exchange Futures market

def main():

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
                        # winsound.Beep(1100, 800)
                        notification.notify(
                            title=r.instrument.name,
                            message="Volume = " + str(candle.volume) + ". Buy = " + str(candle.volume_buy) + ", sell = " + str(candle.volume_sell),
                            app_name="PY",
                            timeout=SLEEP_TIME # Duration in seconds the notification stays on screen
                        )
            time.sleep(SLEEP_TIME)


if __name__ == "__main__":
    main()
