import MetaTrader5 as mt5
import pandas as pd
import numpy as np
from datetime import datetime
from core.engine import BacktestEngine
from strategies.sr_candlestick import SRStrategy
from strategies.supply_demand import SupplyDemandStrategy
from strategies.orb_strategy import ORBStrategy
from strategies.fibonacci_strategy import FibonacciStrategy  # ADDED: Fibonacci import
from data.mt5_client import MT5Client
from data.reporting import generate_report

# --- MT5 Settings ---
SYMBOL = "EURUSDm"
TIMEFRAME = mt5.TIMEFRAME_H1
START_DATE = datetime(2024, 1, 1)
END_DATE = datetime(2024, 12, 31)

# --- Initialize MT5 ---
mt5_client = MT5Client(timeframe=TIMEFRAME)
if not mt5_client.connect(
    login=210888620,
    password="S@jasper&12345",
    server="Exness-MT5Trial9"
):
    raise ConnectionError("Failed to connect to MT5")

# --- Fetch historical data ---
print("Fetching historical data...")
data = mt5_client.fetch_data(symbol=SYMBOL, start_date=START_DATE, end_date=END_DATE)
data.set_index('time', inplace=True)
print(f"Retrieved {len(data)} bars from {START_DATE.date()} to {END_DATE.date()}")

# --- Advanced Candlestick Strategy ---
print("\nRunning Advanced Candlestick Strategy...")
candle_params = {
    'swing_window': 20,
    'sr_merge_tolerance': 0.005,
    'sr_tolerance': 0.015,
    'trend_window': 200,
    'trend_filter': 'ma',
    'trend_direction': 'bullish',
    'atr_window': 14,
    'sl_mult': 1.5,
    'tp_mult': 3.0,
    'min_signal_gap': 5,
    'volume_factor': 1.5,
    'require_volume': True,
    'patterns': ['engulfing', 'hammer', 'shooting_star', 'morning_star', 'evening_star']
}

print(f"Generating Backtesting Data for Support and Resistance Strategy....")
candle_strategy = SRStrategy(candle_params)
candle_engine = BacktestEngine(candle_strategy, data)
candle_results = candle_engine.run()
print(f"Generated {len(candle_results)} trades")

# Generate comprehensive report
candle_report = generate_report(
    candle_results, 
    starting_balance=10000
)

print(f"Support And Resistance Report: {candle_report}")

# --- Supply & Demand Strategy with Correct Parameters ---
print(f"\nGenerating Backtesting Data for Supply and Demand Strategy....")
sd_params = {
    'swing_window': 20,
    'min_zone_touches': 2,
    'zone_lookback': 100,
    'trend_window': 50,
    'atr_window': 14,
    'sl_mult': 1.5,
    'tp_mult': 3.0,
    'require_volume': True,
    'volume_factor': 1.5,
    'consolidation_threshold': 0.002,
    'zone_tolerance': 0.0015
}
sd_strategy = SupplyDemandStrategy(sd_params)
sd_engine = BacktestEngine(sd_strategy, data)
sd_results = sd_engine.run()
print(f"Generated {len(sd_results)} trades")

# Generate report for Supply & Demand strategy
sd_report = generate_report(
    sd_results, 
    starting_balance=10000
)
print(f"Supply And Demand Report: {sd_report}")

# --- ORB Strategy ---
print(f"\nRunning ORB Strategy...")
orb_params = {
    'orb_period': 30,  # minutes (opening range period)
    'tp_mult': 2.0,    # take profit multiplier
    'sl_buffer': 0.0005  # stop loss buffer
}

orb_strategy = ORBStrategy(orb_params)
orb_engine = BacktestEngine(orb_strategy, data)
orb_results = orb_engine.run()
print(f"Generated {len(orb_results)} ORB trades")

# Generate report for ORB strategy
orb_report = generate_report(
    orb_results, 
    starting_balance=10000
)

print(f"ORB Strategy Report: {orb_report}")

# --- Fibonacci Retracement Strategy ---
print(f"\nRunning Fibonacci Retracement Strategy...")
fib_params = {
    'fib_levels': [0.236, 0.382, 0.5, 0.618],  # retracement levels
    'tp_mult': 3.0,    # take profit multiplier
    'sl_buffer': 0.0005  # stop loss buffer
}

fib_strategy = FibonacciStrategy(fib_params)
fib_engine = BacktestEngine(fib_strategy, data)
fib_results = fib_engine.run()
print(f"Generated {len(fib_results)} Fibonacci trades")

# Generate report for Fibonacci strategy
fib_report = generate_report(
    fib_results, 
    starting_balance=10000
)

print(f"Fibonacci Strategy Report: {fib_report}")

# --- Strategy Comparison ---
def run_strategy_comparison(strategies):
    """Compare multiple strategies side-by-side"""
    comparison = []
    for name, params, strategy_class in strategies:
        print(f"\nRunning {name} Strategy...")
        strategy = strategy_class(params)
        engine = BacktestEngine(strategy, data)
        results = engine.run()
        report = generate_report(results, starting_balance=10000, plot_curve=False)
        report['strategy'] = name
        report['num_trades'] = len(results)
        comparison.append(report)
    
    # Create comparison dataframe
    comp_df = pd.DataFrame(comparison)
    
    # Display key metrics
    print("\n" + "="*60)
    print(f"{'STRATEGY COMPARISON':^60}")
    print("="*60)
    print(comp_df)
    
    return comp_df

# Strategy comparison including all strategies
strategies_to_compare = [
    ("Support Resistance", candle_params, SRStrategy),
    ("Supply Demand", sd_params, SupplyDemandStrategy),
    ("ORB Breakout", orb_params, ORBStrategy),
    ("Fibonacci Retrace", fib_params, FibonacciStrategy),
]

comparison_results = run_strategy_comparison(strategies_to_compare)

print("\nBacktest complete!")