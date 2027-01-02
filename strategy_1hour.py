from t_tech.invest.grpc import Client
from t_tech.invest import CandleInterval
import utils
import candles
import notify


# Options
PERIOD_LENGTH = 600 # Период в минутах для поиска свечей в прошлом
COEF_OUTLIER = 1.75 # Коэфициент статистического выброса (от средней за PERIOD_LENGTH период) для вывода о ненормальном объеме свечи

utils.initial_init()

with Client(utils.TOKEN) as client:
    figi = utils.get_figi_from_ticker('BTCUSDF')
    print('Starting...')
    while True:
        close_prices=[]
        volumes=[]
        candles = candles.get_candles(
            figi=figi,
            timedelta_=PERIOD_LENGTH,
            candle_interval=CandleInterval.CANDLE_INTERVAL_HOUR
        )
        for candle in candles:
            close_prices.append(utils.quotation_to_float(candle.close))
            volumes.append(candle.volume)
            # print(candle)
        if len(candles) == 0:
            print(f"Не удалось найти ни одной часовой свечи в периоде {PERIOD_LENGTH} минут.")
        else:
            if volumes[-1]/sum(volumes[:-1])*len(volumes[:-1])>=COEF_OUTLIER:
                print("BTCUSDF signal based on 1 hour candles")
                notify.notify_to_smartphone('BTCUSDF signal based on 1 hour candles')
            # print(volumes)
            # print(close_prices)
            # print(volumes[-1])
            print(sum(volumes[:-1])/len(volumes[:-1]))
        