"""Алерты: всплеск объёма на минутках + развороты тренда на часовиках (T-Invest API)."""
import asyncio
import logging
from collections import deque
from dataclasses import dataclass, field
from datetime import timedelta

from t_tech.invest import AsyncClient, CandleInterval
from t_tech.invest.utils import now, quotation_to_decimal

from src.core import utils

utils.init_()

logging.basicConfig(format="%(asctime)s %(levelname)s %(message)s", level=logging.INFO)
log = logging.getLogger("alerts")

TOKEN = utils.TOKEN

# ---------- настройки ----------
MINUTE_WATCH = {                    # минутки: всплеск объёма
    "SBER": "BBG004730N88",
}
HOUR_WATCH = {                      # часовики: развороты + объём
    "BTCUSDF": "BTCUSDF",
}

AVG_WINDOW = 10                     # сколько свечей смотрим назад для определения средней
SPIKE_FACTOR = 1.75                 # объём > 1.75 × среднее за AVG_WINDOW закрытых минуток
REVERSAL_TREND_LEN = 3              # сколько последних закрытых часовых свечей идут трендом
REVERSAL_BREAK_K = 2                # разворот = пробой max(high)/min(low) последних K свечей
REVERSAL_VOL_FACTOR = 1.3           # объём растёт относительно среднего за AVG_WINDOW часовых

BACKOFF_BASE = 2.0                  # сек, экспоненциальная пауза при переподключении стрима


@dataclass
class Watch:
    figi: str
    name: str
    closed: deque = field(default_factory=deque)    # закрытые свечи (candle)
    live: object = None                             # текущая неоконченная свеча
    alerted_candle: object = None                   # время свечи, по которой уже алертели

    def push_closed(self, c) -> None:
        if not self.closed or self.closed[-1].time < c.time:
            self.closed.append(c)
        else:
            self.closed[-1] = c                     # дубль/обновление — перезапишем

    def avg_volume(self) -> float:
        return sum(x.volume for x in self.closed) / len(self.closed) if self.closed else 0.0

    def on_candle(self, c) -> None:
        if self.live is not None and c.time > self.live.time:
            self.push_closed(self.live)             # предыдущая свеча завершилась
        self.live = c


def on_minute(w: Watch) -> None:
    """Минутка: объём текущей (живой) свечи выше 1.75 × среднего за 10 закрытых."""
    if w.alerted_candle == w.live.time:
        return
    avg = w.avg_volume()
    if avg and w.live.volume > SPIKE_FACTOR * avg:
        price = quotation_to_decimal(w.live.close)
        log.warning("⚡ [%s] объём %.0f > %.2f×средн. (%.0f), close=%s",
            w.name, w.live.volume, SPIKE_FACTOR, avg, price)
        w.alerted_candle = w.live.time


def on_hour(w: Watch) -> None:
    """Часовик: разворот тренда на живой свече + рост объёма."""
    if w.alerted_candle == w.live.time or len(w.closed) < REVERSAL_TREND_LEN:
        return
    tail = list(w.closed)[-REVERSAL_TREND_LEN:]
    avg = w.avg_volume()
    if not avg or w.live.volume <= REVERSAL_VOL_FACTOR * avg:
        return
    window = list(w.closed)[-REVERSAL_BREAK_K:]

    up = all(a.close > b.close for a, b in zip(tail, tail[1:]))        # растущий тренд
    down = all(a.close < b.close for a, b in zip(tail, tail[1:]))      # падающий
    price = quotation_to_decimal(w.live.close)

    if up and price < min(quotation_to_decimal(x.low) for x in window):
        log.warning("🔻 [%s] разворот ВНИЗ: 3 свечи вверх, пробой min(low), объём %.0f (×%.2f средн.)",
            w.name, w.live.volume, w.live.volume / avg)
        w.alerted_candle = w.live.time
    elif down and price > max(quotation_to_decimal(x.high) for x in window):
        log.warning("🔺 [%s] разворот ВВЕРХ: 3 свечи вниз, пробой max(high), объём %.0f (×%.2f средн.)",
            w.name, w.live.volume, w.live.volume / avg)
        w.alerted_candle = w.live.time


async def warm_up(client: AsyncClient, states: dict, interval, lookback: timedelta) -> None:
    """Подтягиваем историю, чтобы средние объёмы считались сразу, а не копились по живым."""
    for w in states.values():
        async for c in client.get_all_candles(
            figi=w.figi,
            from_=now() - lookback,
            interval=interval,
        ):
            w.push_closed(c)


async def candle_loop(client: AsyncClient, w: Watch, interval, handler) -> None:
    """Стрим свечей одного инструмента с переподключением."""
    backoff = BACKOFF_BASE
    while True:
        try:
            stream = client.create_market_data_stream()
            async for c in stream.subscribe_candles(instrument_id=w.figi, interval=interval):
                backoff = BACKOFF_BASE
                w.on_candle(c)
                handler(w)
        except asyncio.CancelledError:
            raise
        except Exception:
            log.exception("стрим [%s] упал, переподключаемся через %.0f сек", w.name, backoff)
            await asyncio.sleep(backoff)
            backoff = min(backoff * 2, 60)


async def main():

    states_min = {figi: Watch(figi, name) for name, figi in MINUTE_WATCH.items()}
    states_hour = {figi: Watch(figi, name) for name, figi in HOUR_WATCH.items()}

    async with AsyncClient(TOKEN, app_name="volume-alerts") as client:
        await warm_up(client, states_min, CandleInterval.CANDLE_INTERVAL_1_MIN, timedelta(hours=2))
        await warm_up(client, states_hour, CandleInterval.CANDLE_INTERVAL_HOUR, timedelta(days=2))

        tasks = [asyncio.create_task(candle_loop(client, w, CandleInterval.CANDLE_INTERVAL_1_MIN, on_minute))
                 for w in states_min.values()]
        tasks += [asyncio.create_task(candle_loop(client, w, CandleInterval.CANDLE_INTERVAL_HOUR, on_hour))
                  for w in states_hour.values()]
        await asyncio.gather(*tasks)


if __name__ == "__main__":
    asyncio.run(main())
