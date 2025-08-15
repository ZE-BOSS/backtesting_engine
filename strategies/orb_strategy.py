import pandas as pd
import numpy as np
from .base_strategy import BaseStrategy

class ORBStrategy(BaseStrategy):
    def generate_signals(self, data: pd.DataFrame) -> list:
        """
        Optimized Opening Range Breakout (ORB) strategy
        """
        orb_period = 15  # 15-min opening range
        tp_mult = self.params.get("tp_mult", 2.0)
        sl_atr_mult = self.params.get("sl_atr_mult", 1.2)
        ma_window = self.params.get("trend_ma", 20)
        min_rr = self.params.get("min_rr", 1.5)
        signals = []

        # Precompute ORB high/low
        orb_high = data['high'].rolling(orb_period).max().shift(1)
        orb_low = data['low'].rolling(orb_period).min().shift(1)

        # Short-term MA for trend filter
        data['ma'] = data['close'].rolling(ma_window).mean()

        # ATR for volatility-based SL
        tr = pd.DataFrame({
            'hl': data['high'] - data['low'],
            'hc': abs(data['high'] - data['close'].shift()),
            'lc': abs(data['low'] - data['close'].shift())
        }).max(axis=1)
        data['atr'] = tr.rolling(14).mean()

        # Vectorized masks
        valid_atr = data['atr'] > 0
        buy_mask = (data['close'] > orb_high) & (orb_high.notna()) & (data['close'] > data['ma']) & valid_atr
        sell_mask = (data['close'] < orb_low) & (orb_low.notna()) & (data['close'] < data['ma']) & valid_atr

        for idx in data.index[buy_mask]:
            row = data.loc[idx]
            entry = row['close']
            sl = entry - row['atr'] * sl_atr_mult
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

        for idx in data.index[sell_mask]:
            row = data.loc[idx]
            entry = row['close']
            sl = entry + row['atr'] * sl_atr_mult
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
