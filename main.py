"""
Main module

Function main() to run by default
"""
import time
import winsound
import sys
import numpy as np
from scipy.stats import median_abs_deviation
from datetime import timedelta, datetime, timezone
from t_tech.invest.exceptions import RequestError
from t_tech.invest.grpc import Client, GetMaxLotsRequest, GetTechAnalysisRequest
from t_tech.invest.grpc.schemas import InstrumentIdType, InstrumentRequest
from t_tech.invest import CandleInterval
from t_tech.invest.schemas import CandleSource
from t_tech.invest.utils import now
from t_tech.invest.constants import INVEST_GRPC_API
from windows_toasts import Toast, WindowsToaster, ToastDuration
from colorama import Fore, Style
import options
import db
import utils
import notify
import candles


utils.initial_init()

def main():

    if not utils.TOKEN:
        print(Fore.RED + Style.BRIGHT + 'Error: TOKEN not found.')
        sys.exit(1)

    try:
        with Client(utils.TOKEN) as client:
            # Get user info
            response = client.users.get_info()
            # print(response)
            # Provide Accounts info
            # accounts = client.users.get_accounts()
            # print(accounts)
    except RequestError:
        utils.print_to_console_with_timestamp('Connection error on start', Fore.RED, Style.BRIGHT)
    finally:
        notify.notify_to_smartphone('Client started')
        with Client(utils.TOKEN, target=INVEST_GRPC_API) as client:
            response = client.users.get_accounts()
            for account in response.accounts:
                if account.name == options.ACCOUNT_NAME:
                    account_id = account.id
            while True:
                for instrument in options.INSTRUMENTS:
                    r = client.instruments.get_instrument_by(
                        InstrumentRequest(
                            id_type=InstrumentIdType.INSTRUMENT_ID_TYPE_TICKER,
                            id=instrument["ticker"],
                            class_code=instrument["class_code"],
                            )
                        )
                    
                    if (r.instrument.buy_available_flag == False) and (r.instrument.sell_available_flag == False):
                        print(Fore.RED + Style.BRIGHT + "Ticker " + r.instrument.ticker + " is not being traded")
                    try:
                        for candle in client.get_all_candles(
                            instrument_id=r.instrument.figi,
                            from_=now() - timedelta(minutes=options.TIME_DELTA),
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
                                        length = options.RSI_MINUTE_INTERVAL
                                    )
                                )
                                for technical_indicator in response.technical_indicators:
                                    rsi_value = technical_indicator.signal.units + technical_indicator.signal.nano / 1e9
                            except RequestError:
                                utils.print_to_console_with_timestamp("Connection error on RSI", Fore.LIGHTYELLOW_EX, Style.DIM)
                            finally:
                                #   Volume
                                if candle.volume > instrument["target_volume"]:
                                    # Check if this candle already written in db
                                    candles_data = db.get_candles_data(r.instrument.figi, candle.time.astimezone().isoformat())
                                    if len(candles_data) == 0:
                                        
                                        # ::TODO candles history to define impulse or not
                                        history = candles.get_minute_candles(r.instrument.figi, 2000)
                                        if len(history) > 0:
                                            values = []
                                            for candle in history:
                                                values.append(utils.quotation_to_float(candle.high))
                                                values.append(utils.quotation_to_float(candle.low))
                                                values.append(utils.quotation_to_float(candle.open))
                                                values.append(utils.quotation_to_float(candle.close))
                                            # data = np.array([10, 12, 12, 13, 12, 11, 14, 13, 15, 100])
                                            values = np.array(values)
                                            median = np.median(values)
                                            mad = median_abs_deviation(values, scale='normal') # scale='normal' приводит к масштабу std
                                            # Оценка степени выброса для каждой точки
                                            mod_z_scores = np.abs(values - median) / mad
                                            # print("Степень выброса:", np.round(mod_z_scores, 2))
                                            # Порог > 3.5 обычно указывает на сильный выброс
                                            outliers = values[mod_z_scores > 3.5]
                                            if len(outliers) > 0:
                                                impulse = False
                                                print('Без импульса')
                                            else:
                                                impulse = True
                                                print('С импульсом - делай реверс')
                                        else:
                                            print('No history candles available = unable to distinguish impulse.')  
                                        
                                        if (rsi_value < options.RSI_MINUTE_BUY_LEVEL): # "BUY signal"
                                            max_lots = client.orders.get_max_lots(
                                                GetMaxLotsRequest(account_id=account_id, instrument_id=r.instrument.figi)
                                            ).buy_margin_limits.buy_max_lots
                                            signal = "BUY"
                                            signal_value = round(candle.low.units + candle.low.nano * 1e-9, 3)
                                            notify.notify_to_smartphone(f"BUY: {r.instrument.name}. Price = {str(signal_value)}, Max lots = {str(max_lots)}. Volume = {str(candle.volume)}. Buy = {str(candle.volume_buy)}, Sell = {str(candle.volume_sell)}.")
                                            print(Fore.GREEN + Style.BRIGHT + f"{candle.time.astimezone().strftime("%H:%M")} - {r.instrument.name}")
                                            print(Fore.GREEN + Style.BRIGHT + f"Signal: {signal}, Price = {str(signal_value)}, Max lots = {str(max_lots)}")                           
                                            print(Fore.GREEN + Style.BRIGHT + f"RSI = {rsi_value}, Volume = {str(candle.volume)}. Buy = {str(candle.volume_buy)}, Sell = {str(candle.volume_sell)}")
                                            print("")
                                        elif (rsi_value > options.RSI_MINUTE_SELL_LEVEL): # "SELL signal"
                                            max_lots = client.orders.get_max_lots(
                                                GetMaxLotsRequest(account_id=account_id, instrument_id=r.instrument.figi)
                                            ).sell_margin_limits.sell_max_lots
                                            signal = "SELL"
                                            signal_value = round(candle.high.units + candle.high.nano * 1e-9, 3)
                                            notify.notify_to_smartphone(f"SELL: {r.instrument.name}. Price = {str(signal_value)}, Max lots = {str(max_lots)}. Volume = {str(candle.volume)}. Buy = {str(candle.volume_buy)}, Sell = {str(candle.volume_sell)}.")
                                            print(Fore.LIGHTRED_EX + Style.BRIGHT + f"{candle.time.astimezone().strftime("%H:%M")} - {r.instrument.name}")
                                            print(Fore.LIGHTRED_EX + Style.BRIGHT + f"Signal: {signal}, Price = {str(signal_value)}, Max lots = {str(max_lots)}")                           
                                            print(Fore.LIGHTRED_EX + Style.BRIGHT + f"RSI = {rsi_value}, Volume = {str(candle.volume)}. Buy = {str(candle.volume_buy)}, Sell = {str(candle.volume_sell)}")
                                            print("")
                                        else: # RSI with no signal
                                            signal = "NOTHING TO DO, HIGH VOLATILITY DETECTED"
                                            signal_value = round(candle.close.units + candle.close.nano * 1e-9, 3)
                                            signal_value = utils.quotation_to_float(candle.close, 3)
                                            max_lots = 0
                                            print(f"{candle.time.astimezone().strftime("%H:%M")} - {r.instrument.name}")
                                            print(f"Signal: {signal}, Price = {str(signal_value)}, Max lots = {str(max_lots)}")                           
                                            print(f"RSI = {rsi_value}, Volume = {str(candle.volume)}. Buy = {str(candle.volume_buy)}, Sell = {str(candle.volume_sell)}")
                                            print("")
                                        if options.MAKE_BEEP and (signal == "BUY" or signal == "SELL"):
                                            winsound.Beep(1100, 800)
                                        if options.MAKE_BALOON and (signal == "BUY" or signal == "SELL"):
                                            toaster = WindowsToaster('TI_script')
                                            newToast = Toast()
                                            newToast.duration = ToastDuration.Long
                                            newToast.text_fields = [
                                                f"{str(candle.time.astimezone().strftime("%H:%M"))} - {r.instrument.name}",
                                                f"{signal} price = {signal_value}, max_lots = {max_lots}",
                                                f"RSI = {rsi_value}, Volume = {str(candle.volume)}. Buy = {str(candle.volume_buy)}, Sell = {str(candle.volume_sell)}"
                                            ]
                                            # newToast.on_activated = toast.on_toast_click()
                                            toaster.show_toast(newToast)
                                        db.insert_candle_data(r.instrument, candle, rsi_value)
                    except RequestError:
                        utils.print_to_console_with_timestamp("Connection error", Fore.RED, Style.BRIGHT)
                time.sleep(options.SLEEP_TIME)

if __name__ == "__main__":
    main()
