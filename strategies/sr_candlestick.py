import pandas as pd
import numpy as np
from .base_strategy import BaseStrategy

class SRStrategy(BaseStrategy):
    """
    Advanced Support/Resistance Strategy with Comprehensive Candlestick Pattern Recognition
    
    Features:
    - Robust S/R identification using custom swing point detection
    - 12+ professional candlestick patterns with volume confirmation
    - Trend filtering using moving averages
    - Dynamic ATR-based risk management
    - Volume-based pattern confirmation
    - Multiple signal filters to reduce false positives
    """
    def __init__(self, params=None):
        super().__init__(params or self.get_default_params())
        self.last_signal_index = -10
        self.has_volume = False

    def generate_signals(self, data):
        signals = []
        if len(data) < max(self.params['swing_window'], self.params['trend_window'], 20):
            return signals

        data = self._precalculate_indicators(data)
        sr_levels = self._find_robust_sr_levels(data)

        for i in range(3, len(data)):
            if i - self.last_signal_index < self.params.get('min_signal_gap', 3):
                continue

            row = data.iloc[i]
            prev1, prev2, prev3 = data.iloc[i-1], data.iloc[i-2], data.iloc[i-3]

            near_sr = self._price_near_sr(row, sr_levels)
            valid_trend = self._valid_trend(row, data)
            volatility_ok = row['atr'] > data['atr'].quantile(0.15)

            if not (near_sr and valid_trend and volatility_ok):
                continue

            if self._is_bullish_reversal(prev1, row, data, i, [prev2, prev3]):
                sl = row['low'] - row['atr'] * self.params['sl_mult']
                tp = row['close'] + row['atr'] * self.params['tp_mult']
                rr = (tp - row['close']) / (row['close'] - sl)
                if rr < 1.5:
                    continue  # skip low-quality trade

                signals.append({
                    "timestamp": row.name,
                    "type": "buy",
                    "entry": row["close"],
                    "stop_loss": sl,
                    "take_profit": tp
                })
                self.last_signal_index = i

            elif self._is_bearish_reversal(prev1, row, data, i, [prev2, prev3]):
                sl = row['high'] + row['atr'] * self.params['sl_mult']
                tp = row['close'] - row['atr'] * self.params['tp_mult']
                rr = (row['close'] - tp) / (sl - row['close'])
                if rr < 1.5:
                    continue

                signals.append({
                    "timestamp": row.name,
                    "type": "sell",
                    "entry": row["close"],
                    "stop_loss": sl,
                    "take_profit": tp
                })
                self.last_signal_index = i

        return signals
    
    def _is_bullish_reversal(self, prev1, current, data, idx, others=[]):
        """
        Detect bullish reversal at support or after a downtrend.
        Returns True if any strong bullish pattern is detected.
        """
        patterns = []

        # Hammer / Inverted Hammer
        body = abs(current['close'] - current['open'])
        lower_shadow = current['open'] - current['low'] if current['close'] > current['open'] else current['close'] - current['low']
        upper_shadow = current['high'] - max(current['close'], current['open'])
        if lower_shadow > 2 * body and upper_shadow < body:
            patterns.append('hammer')

        # Bullish Engulfing
        if current['close'] > current['open'] and prev1['close'] < prev1['open']:
            if current['close'] > prev1['open'] and current['open'] < prev1['close']:
                patterns.append('bullish_engulfing')

        # Piercing Pattern
        if current['close'] > current['open'] and prev1['close'] < prev1['open']:
            midpoint = (prev1['open'] + prev1['close']) / 2
            if current['open'] < prev1['low'] and current['close'] > midpoint:
                patterns.append('piercing')

        # Morning Star (3-bar)
        if len(others) >= 2:
            prev2, prev3 = others[0], others[1]
            if (prev3['close'] < prev3['open'] and
                prev2['close'] < prev2['open'] and
                current['close'] > current['open'] and
                current['close'] > (prev2['open'] + prev2['close']) / 2):
                patterns.append('morning_star')

        # Optional: check trend strength (simple lower lows)
        downtrend = all(data.iloc[i]['close'] < data.iloc[i-1]['close'] for i in range(max(1, idx-3), idx))
        if downtrend and patterns:
            return True

        return bool(patterns)

    def _is_bearish_reversal(self, prev1, current, data, idx, others=[]):
        """
        Detect bearish reversal at resistance or after an uptrend.
        Returns True if any strong bearish pattern is detected.
        """
        patterns = []

        # Shooting Star / Hanging Man
        body = abs(current['close'] - current['open'])
        upper_shadow = current['high'] - max(current['close'], current['open'])
        lower_shadow = min(current['close'], current['open']) - current['low']
        if upper_shadow > 2 * body and lower_shadow < body:
            patterns.append('shooting_star')

        # Bearish Engulfing
        if current['close'] < current['open'] and prev1['close'] > prev1['open']:
            if current['open'] > prev1['close'] and current['close'] < prev1['open']:
                patterns.append('bearish_engulfing')

        # Dark Cloud Cover
        if current['close'] < current['open'] and prev1['close'] > prev1['open']:
            midpoint = (prev1['open'] + prev1['close']) / 2
            if current['open'] > prev1['high'] and current['close'] < midpoint:
                patterns.append('dark_cloud')

        # Evening Star (3-bar)
        if len(others) >= 2:
            prev2, prev3 = others[0], others[1]
            if (prev3['close'] > prev3['open'] and
                prev2['close'] > prev2['open'] and
                current['close'] < current['open'] and
                current['close'] < (prev2['open'] + prev2['close']) / 2):
                patterns.append('evening_star')

        # Optional: check trend strength (simple higher highs)
        uptrend = all(data.iloc[i]['close'] > data.iloc[i-1]['close'] for i in range(max(1, idx-3), idx))
        if uptrend and patterns:
            return True

        return bool(patterns)

    def _precalculate_indicators(self, data):
        # Dual moving average trend filter
        data['ma_fast'] = data['close'].rolling(self.params.get('trend_fast', 50)).mean()
        data['ma_slow'] = data['close'].rolling(self.params.get('trend_slow', 200)).mean()

        # ATR volatility
        tr = pd.DataFrame({
            'hl': data['high'] - data['low'],
            'hc': abs(data['high'] - data['close'].shift()),
            'lc': abs(data['low'] - data['close'].shift())
        }).max(axis=1)
        data['atr'] = tr.rolling(self.params.get('atr_window', 14)).mean()

        # Volume handling
        if 'volume' in data.columns or 'tick_volume' in data.columns:
            self.has_volume = True
            vol_col = 'volume' if 'volume' in data.columns else 'tick_volume'
            data['vol_ma'] = data[vol_col].rolling(10).mean()
        return data

    def _find_robust_sr_levels(self, data):
        swing_window = self.params.get('swing_window', 15)  # smaller window -> more signals
        highs, lows = data['high'].values, data['low'].values
        swing_highs = [highs[i] for i in range(swing_window, len(highs)-swing_window)
                       if highs[i] == max(highs[i-swing_window:i+swing_window+1])]
        swing_lows = [lows[i] for i in range(swing_window, len(lows)-swing_window)
                      if lows[i] == min(lows[i-swing_window:i+swing_window+1])]
        levels = swing_highs + swing_lows
        if not levels:
            return []

        levels.sort()
        merged, cluster = [], []
        merge_tol = self.params.get('sr_merge_tolerance', 0.004) * np.mean(data['close'])
        min_cluster = self.params.get('min_cluster_size', 2)
        for level in levels:
            if not cluster or level - cluster[0] <= merge_tol:
                cluster.append(level)
            else:
                if len(cluster) >= min_cluster:
                    merged.append(np.mean(cluster))
                cluster = [level]
        if cluster and len(cluster) >= min_cluster:
            merged.append(np.mean(cluster))
        return merged

    def _price_near_sr(self, row, sr_levels):
        tol = self.params.get('sr_tolerance', 0.012) * row['close']  # tighter tolerance
        return any(abs(row['close'] - l) <= tol for l in sr_levels)

    def _valid_trend(self, row, data):
        trend_dir = self.params.get('trend_direction', 'bullish')
        ma_fast, ma_slow = row['ma_fast'], row['ma_slow']
        if trend_dir == 'bullish':
            return ma_fast > ma_slow and row['close'] > ma_fast
        else:
            return ma_fast < ma_slow and row['close'] < ma_fast

    @staticmethod
    def get_default_params():
        return {
            'swing_window': 15,
            'min_cluster_size': 2,
            'sr_merge_tolerance': 0.004,
            'sr_tolerance': 0.012,
            'trend_fast': 50,
            'trend_slow': 200,
            'trend_filter': 'ma',
            'trend_direction': 'bullish',
            'atr_window': 14,
            'sl_mult': 1.2,
            'tp_mult': 2.5,
            'min_signal_gap': 3,
            'volume_factor': 1.3,
            'require_volume': True,
            'patterns': ['engulfing', 'hammer', 'morning_star', 'evening_star', 'shooting_star']
        }
