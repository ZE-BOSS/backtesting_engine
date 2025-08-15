import pandas as pd
import numpy as np
from .base_strategy import BaseStrategy

class FibonacciStrategy(BaseStrategy):
    def generate_signals(self, data: pd.DataFrame) -> list:
        """
        Optimized Fibonacci retracement strategy
        """
        fib_levels = [0.382, 0.5, 0.618]  # high-probability levels
        tp_mult = self.params.get("tp_mult", 2.0)
        sl_atr_mult = self.params.get("sl_atr_mult", 1.2)
        trend_ma_window = self.params.get("trend_ma", 20)
        min_rr = self.params.get("min_rr", 1.5)
        signals = []

        data = data.copy()
        data['prev_high'] = data['high'].shift(1)
        data['prev_low'] = data['low'].shift(1)
        data['ma'] = data['close'].rolling(trend_ma_window).mean()

        # ATR calculation
        tr = pd.DataFrame({
            'hl': data['high'] - data['low'],
            'hc': abs(data['high'] - data['close'].shift()),
            'lc': abs(data['low'] - data['close'].shift())
        }).max(axis=1)
        data['atr'] = tr.rolling(14).mean()

        # Drop first row with NaN
        data = data.iloc[1:]

        for level in fib_levels:
            retrace_price = data['prev_high'] - (data['prev_high'] - data['prev_low']) * level

            # Buy signals: only above MA trend
            mask = (data['close'] < retrace_price) & (data['close'] > data['ma']) & (data['atr'] > 0)
            for idx in mask.index[mask]:
                row = data.loc[idx]
                entry = row['close']
                sl = row['prev_low'] - row['atr'] * sl_atr_mult
                tp = entry + (entry - sl) * tp_mult
                rr = (tp - entry) / (entry - sl)
                if rr >= min_rr:
                    signals.append({
                        "timestamp": idx,
                        "type": "buy",
                        "entry": entry,
                        "stop_loss": sl,
                        "take_profit": tp
                    })

            # Sell signals: only below MA trend
            mask = (data['close'] > retrace_price) & (data['close'] < data['ma']) & (data['atr'] > 0)
            for idx in mask.index[mask]:
                row = data.loc[idx]
                entry = row['close']
                sl = row['prev_high'] + row['atr'] * sl_atr_mult
                tp = entry - (sl - entry) * tp_mult
                rr = (entry - tp) / (sl - entry)
                if rr >= min_rr:
                    signals.append({
                        "timestamp": idx,
                        "type": "sell",
                        "entry": entry,
                        "stop_loss": sl,
                        "take_profit": tp
                    })

        return signals
