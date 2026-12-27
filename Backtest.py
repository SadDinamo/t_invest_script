"""
Backtest module — tests trading strategy from Main.py on historical 1-minute candles.

Strategy:
  - BUY signal:  RSI(14) < 35  → open LONG
  - SELL signal: RSI(14) > 65  → close LONG
  - Stop Loss:   -1.2% from entry price
  - Take Profit: +0.5% from entry price

Usage:
    python Backtest.py <ticker> [minutes]

    ticker   — e.g. BRH7, GAZPF, NGZ6
    minutes  — lookback period in minutes (default: 10080 = 7 days)

Output: summary statistics + CSV of all trades.
"""

import sys
import os
import csv
from datetime import datetime, timedelta, timezone

import numpy as np
import pandas as pd

import utils
import options
from t_tech.invest.grpc import Client
from t_tech.invest import CandleInterval
from t_tech.invest.constants import INVEST_GRPC_API


# ── helpers ──────────────────────────────────────────────────────────────────

def calc_rsi(series: pd.Series, period: int = 14) -> pd.Series:
    """Calculate RSI (Relative Strength Index)."""
    delta = series.diff()
    gain = delta.where(delta > 0, 0.0)
    loss = -delta.where(delta < 0, 0.0)

    avg_gain = gain.ewm(alpha=1 / period, min_periods=period, adjust=False).mean()
    avg_loss = loss.ewm(alpha=1 / period, min_periods=period, adjust=False).mean()

    rs = avg_gain / avg_loss
    rsi = 100 - (100 / (1 + rs))
    return rsi


def load_candles_from_api(ticker: str, minutes: int) -> pd.DataFrame:
    """Fetch 1-minute candles from T-Invest API and return a DataFrame."""
    figi = utils.get_figi_from_ticker(ticker)
    if figi == "no figi found":
        print(f"Error: ticker '{ticker}' not found.")
        sys.exit(1)

    to_time = datetime.now(timezone.utc)
    from_time = to_time - timedelta(minutes=minutes)

    candles_list = []
    with Client(utils.TOKEN, target=INVEST_GRPC_API) as client:
        for candle in client.get_all_candles(
            figi=figi,
            from_=from_time,
            to=to_time,
            interval=CandleInterval.CANDLE_INTERVAL_1_MIN,
        ):
            candles_list.append({
                "time": candle.time.replace(tzinfo=None),
                "open": utils.quotation_to_float(candle.open),
                "high": utils.quotation_to_float(candle.high),
                "low": utils.quotation_to_float(candle.low),
                "close": utils.quotation_to_float(candle.close),
                "volume": candle.volume,
            })

    df = pd.DataFrame(candles_list)
    df = df.sort_values("time").reset_index(drop=True)
    return df


def load_candles_from_csv(filepath: str) -> pd.DataFrame:
    """Load candles from a CSV file (columns: time,open,high,low,close,volume)."""
    df = pd.read_csv(filepath, parse_dates=["time"])
    df = df.sort_values("time").reset_index(drop=True)
    return df


# ── backtest engine ──────────────────────────────────────────────────────────

def run_backtest(df: pd.DataFrame, rsi_period: int = 14,
                 buy_level: float = 35, sell_level: float = 65,
                 stop_loss_pct: float = 1.2, take_profit_pct: float = 0.5):
    """
    Run the backtest on a DataFrame with OHLCV columns.

    Returns (trades_df, stats_dict).
    """
    df = df.copy()
    df["rsi"] = calc_rsi(df["close"], rsi_period)

    # State
    position = None          # None or dict with entry info
    trades = []              # list of completed trade dicts
    trade_id = 0

    for i in range(rsi_period, len(df)):
        rsi = df.loc[i, "rsi"]
        close = df.loc[i, "close"]
        high = df.loc[i, "high"]
        low = df.loc[i, "low"]
        dt = df.loc[i, "time"]

        if position is None:
            # ── look for BUY signal ──
            if rsi < buy_level:
                entry_price = close
                trade_id += 1
                position = {
                    "trade_id": trade_id,
                    "entry_time": dt,
                    "entry_price": entry_price,
                    "stop_loss": entry_price * (1 - stop_loss_pct / 100),
                    "take_profit": entry_price * (1 + take_profit_pct / 100),
                    "entry_rsi": rsi,
                }

        else:
            # ── manage open position ──
            sl = position["stop_loss"]
            tp = position["take_profit"]
            exit_price = None
            exit_reason = None

            # Check stop loss / take profit using intrabar highs & lows
            if low <= sl:
                exit_price = sl
                exit_reason = "STOP_LOSS"
            elif high >= tp:
                exit_price = tp
                exit_reason = "TAKE_PROFIT"

            # Check SELL signal (close position)
            if exit_reason is None and rsi > sell_level:
                exit_price = close
                exit_reason = "SELL_SIGNAL"

            if exit_reason is not None:
                pnl_pct = (exit_price - position["entry_price"]) / position["entry_price"] * 100
                pnl_rub = pnl_pct * 1  # simplified (1 lot)

                trades.append({
                    "trade_id": position["trade_id"],
                    "entry_time": position["entry_time"],
                    "exit_time": dt,
                    "entry_price": position["entry_price"],
                    "exit_price": exit_price,
                    "exit_reason": exit_reason,
                    "entry_rsi": round(position["entry_rsi"], 2),
                    "exit_rsi": round(rsi, 2),
                    "pnl_pct": round(pnl_pct, 4),
                    "pnl_rub": round(pnl_rub, 2),
                    "duration_min": int((dt - position["entry_time"]).total_seconds() / 60),
                })
                position = None

    # Close any remaining open position at the last candle
    if position is not None:
        last_row = df.iloc[-1]
        pnl_pct = (last_row["close"] - position["entry_price"]) / position["entry_price"] * 100
        trades.append({
            "trade_id": position["trade_id"],
            "entry_time": position["entry_time"],
            "exit_time": last_row["time"],
            "entry_price": position["entry_price"],
            "exit_price": last_row["close"],
            "exit_reason": "END_OF_DATA",
            "entry_rsi": round(position["entry_rsi"], 2),
            "exit_rsi": round(last_row["rsi"], 2),
            "pnl_pct": round(pnl_pct, 4),
            "pnl_rub": round(pnl_pct, 2),
            "duration_min": int((last_row["time"] - position["entry_time"]).total_seconds() / 60),
        })

    trades_df = pd.DataFrame(trades) if trades else pd.DataFrame(columns=[
        "trade_id", "entry_time", "exit_time", "entry_price", "exit_price",
        "exit_reason", "entry_rsi", "exit_rsi", "pnl_pct", "pnl_rub", "duration_min"
    ])

    # ── stats ───────────────────────────────────────────────────────────────
    stats = {}
    if not trades_df.empty:
        total_trades = len(trades_df)
        winning = trades_df[trades_df["pnl_pct"] > 0]
        losing = trades_df[trades_df["pnl_pct"] <= 0]

        stats["total_trades"] = total_trades
        stats["winning_trades"] = len(winning)
        stats["losing_trades"] = len(losing)
        stats["win_rate"] = len(winning) / total_trades * 100 if total_trades else 0
        stats["avg_win"] = winning["pnl_pct"].mean() if len(winning) else 0
        stats["avg_loss"] = losing["pnl_pct"].mean() if len(losing) else 0
        stats["avg_pnl_pct"] = trades_df["pnl_pct"].mean()
        stats["total_pnl_pct"] = trades_df["pnl_pct"].sum()
        stats["max_win"] = winning["pnl_pct"].max() if len(winning) else 0
        stats["max_loss"] = losing["pnl_pct"].min() if len(losing) else 0
        stats["avg_duration_min"] = trades_df["duration_min"].mean()

        # By exit reason
        stats["by_reason"] = trades_df.groupby("exit_reason").size().to_dict()
    else:
        stats["total_trades"] = 0

    return trades_df, stats


# ── report ───────────────────────────────────────────────────────────────────

def print_report(stats: dict, ticker: str, minutes: int):
    """Print a nicely formatted backtest report."""
    print("\n" + "=" * 70)
    print(f"  BACKTEST REPORT — {ticker}  ({minutes} min lookback)")
    print("=" * 70)

    if stats["total_trades"] == 0:
        print("  No trades generated.")
        print("=" * 70 + "\n")
        return

    print(f"  Total trades:        {stats['total_trades']}")
    print(f"  Winning:             {stats['winning_trades']}  ({stats['win_rate']:.1f}%)")
    print(f"  Losing:              {stats['losing_trades']}")
    print(f"  Avg PnL per trade:   {stats['avg_pnl_pct']:+.4f}%")
    print(f"  Total PnL:           {stats['total_pnl_pct']:+.4f}%")
    print(f"  Avg win:             {stats['avg_win']:+.4f}%")
    print(f"  Avg loss:            {stats['avg_loss']:+.4f}%")
    print(f"  Max win:             {stats['max_win']:+.4f}%")
    print(f"  Max loss:            {stats['max_loss']:+.4f}%")
    print(f"  Avg duration (min):  {stats['avg_duration_min']:.1f}")

    print(f"\n  Exit reasons:")
    for reason, count in stats.get("by_reason", {}).items():
        print(f"    {reason:<20} {count}")

    print("=" * 70 + "\n")


# ── main ─────────────────────────────────────────────────────────────────────

def main():
    utils.initial_init()

    if len(sys.argv) < 2:
        print("Usage: python Backtest.py <ticker> [minutes]")
        print("  ticker   — e.g. BRH7, GAZPF, NGZ6")
        print("  minutes  — lookback period (default: 10080 = 7 days)")
        sys.exit(1)

    ticker = sys.argv[1]
    minutes = int(sys.argv[2]) if len(sys.argv) > 2 else 10080  # 7 days default

    # Try CSV first, then API
    csv_path = f"history/candles_{utils.get_figi_from_ticker(ticker)}_{ticker}.csv"
    if os.path.exists(csv_path):
        print(f"Loading candles from CSV: {csv_path}")
        df = load_candles_from_csv(csv_path)
    else:
        print(f"Fetching {minutes} minutes of 1-min candles for {ticker} from API...")
        df = load_candles_from_api(ticker, minutes)
        # Save to CSV for future runs
        csv_dir = "history"
        os.makedirs(csv_dir, exist_ok=True)
        csv_path = f"{csv_dir}/candles_{utils.get_figi_from_ticker(ticker)}_{ticker}.csv"
        df.to_csv(csv_path, index=False)
        print(f"Candles saved to: {csv_path}")

    print(f"Candles loaded: {len(df)}")
    print(f"Date range: {df['time'].iloc[0]} → {df['time'].iloc[-1]}")

    # Run backtest
    trades_df, stats = run_backtest(
        df,
        rsi_period=options.RSI_MINUTE_INTERVAL,
        buy_level=options.RSI_MINUTE_BUY_LEVEL,
        sell_level=options.RSI_MINUTE_SELL_LEVEL,
        stop_loss_pct=1.2,
        take_profit_pct=0.5,
    )

    # Report
    print_report(stats, ticker, minutes)

    # Save trades
    if not trades_df.empty:
        out_csv = f"history/backtest_{ticker}_{minutes}min.csv"
        trades_df.to_csv(out_csv, index=False)
        print(f"Trades saved to: {out_csv}")


if __name__ == "__main__":
    main()
