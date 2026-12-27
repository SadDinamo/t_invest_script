from t_tech.invest.grpc import Client
from t_tech.invest import CandleInterval
import utils
import candles


utils.initial_init()

with Client(utils.TOKEN) as client:
    figi = utils.get_figi_from_ticker('BTCUSDF')
    close_prices=[]
    volumes=[]
    candles = candles.get_candles(
        figi=figi,
        timedelta_=480,
        candle_interval=CandleInterval.CANDLE_INTERVAL_HOUR
    )
    for candle in candles:
        close_prices.append(utils.quotation_to_float(candle.close))
        volumes.append(candle.volume)
    if volumes[-1]/sum(volumes[:-1])*len(volumes[:-1]) > 1.75:
        print("BTCUSDF signal !")
    print(volumes)
    print(volumes[-1])
    print(sum(volumes[:-1])/len(volumes[:-1]))
    