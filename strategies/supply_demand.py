import pandas as pd
import numpy as np

class SupplyDemandStrategy:
    def __init__(self, params):
        """
        Optimized Supply & Demand Strategy
        
        params: dict with keys:
            swing_window: int, window for swing point detection (default=20)
            min_zone_touches: int, minimum touches to validate a zone (default=2)
            zone_lookback: int, max bars to keep zones active (default=100)
            trend_window: int, window for trend MA (default=50)
            atr_window: int, window for ATR calculation (default=14)
            sl_mult: float, multiplier for ATR-based stop loss (default=1.5)
            tp_mult: float, multiplier for ATR-based take profit (default=3.0)
            require_volume: bool, require volume confirmation (default=True)
            volume_factor: float, volume multiplier threshold (default=1.5)
            consolidation_threshold: float, price range threshold for consolidation (default=0.002)
            zone_tolerance: float, price tolerance for zone identification (default=0.0015)
        """
        self.params = params
        self.swing_window = params.get('swing_window', 20)
        self.min_zone_touches = params.get('min_zone_touches', 2)
        self.zone_lookback = params.get('zone_lookback', 100)
        self.trend_window = params.get('trend_window', 50)
        self.atr_window = params.get('atr_window', 14)
        self.sl_mult = params.get('sl_mult', 1.5)
        self.tp_mult = params.get('tp_mult', 3.0)
        self.require_volume = params.get('require_volume', True)
        self.volume_factor = params.get('volume_factor', 1.5)
        self.consolidation_threshold = params.get('consolidation_threshold', 0.002)
        self.zone_tolerance = params.get('zone_tolerance', 0.0015)
        self.supply_zones = []
        self.demand_zones = []

    def _find_swing_points(self, data):
        """Identify swing highs and lows using custom implementation"""
        highs = data['high'].values
        lows = data['low'].values
        swing_highs = []
        swing_lows = []
        
        # Find swing highs
        for i in range(self.swing_window, len(highs) - self.swing_window):
            if highs[i] == max(highs[i-self.swing_window:i+self.swing_window+1]):
                swing_highs.append((data.index[i], highs[i]))
        
        # Find swing lows
        for i in range(self.swing_window, len(lows) - self.swing_window):
            if lows[i] == min(lows[i-self.swing_window:i+self.swing_window+1]):
                swing_lows.append((data.index[i], lows[i]))
        
        return swing_highs, swing_lows

    def _consolidation_zones(self, data):
        """Identify consolidation zones where price moved sideways"""
        zones = []
        for i in range(1, len(data)):
            curr = data.iloc[i]
            
            # Check for consolidation (small price range)
            range_pct = abs(curr['high'] - curr['low']) / curr['close']
            if range_pct < self.consolidation_threshold:
                if not zones:
                    # Start new zone with current bar
                    zones.append([i, i, curr['high'], curr['low']])
                else:
                    last_zone = zones[-1]
                    if i-1 == last_zone[1]:  # Continuous consolidation
                        # Extend existing zone
                        last_zone[1] = i
                        last_zone[2] = max(last_zone[2], curr['high'])
                        last_zone[3] = min(last_zone[3], curr['low'])
                    else:
                        # Start new zone
                        zones.append([i, i, curr['high'], curr['low']])
        return zones

    def _identify_zones(self, data):
        """Identify supply and demand zones using swing points and consolidation areas"""
        # Identify swing points
        swing_highs, swing_lows = self._find_swing_points(data)
        
        # Identify consolidation zones
        consolidation_zones = self._consolidation_zones(data)
        
        # Process swing highs into supply zones
        supply_zones = []
        for timestamp, price in swing_highs:
            # Check if we can merge with nearby zone
            merged = False
            for zone in supply_zones:
                if abs(price - zone['price']) <= self.zone_tolerance:
                    zone['price'] = (zone['price'] * zone['touches'] + price) / (zone['touches'] + 1)
                    zone['touches'] += 1
                    zone['last_touch'] = timestamp
                    merged = True
                    break
            if not merged:
                supply_zones.append({
                    'price': price,
                    'touches': 1,
                    'created': timestamp,
                    'last_touch': timestamp
                })
        
        # Process swing lows into demand zones
        demand_zones = []
        for timestamp, price in swing_lows:
            # Check if we can merge with nearby zone
            merged = False
            for zone in demand_zones:
                if abs(price - zone['price']) <= self.zone_tolerance:
                    zone['price'] = (zone['price'] * zone['touches'] + price) / (zone['touches'] + 1)
                    zone['touches'] += 1
                    zone['last_touch'] = timestamp
                    merged = True
                    break
            if not merged:
                demand_zones.append({
                    'price': price,
                    'touches': 1,
                    'created': timestamp,
                    'last_touch': timestamp
                })
        
        # Process consolidation zones
        for start_idx, end_idx, high, low in consolidation_zones:
            # Supply zone (top of consolidation)
            merged = False
            for zone in supply_zones:
                if abs(high - zone['price']) <= self.zone_tolerance:
                    zone['price'] = (zone['price'] * zone['touches'] + high) / (zone['touches'] + 1)
                    zone['touches'] += 1
                    zone['last_touch'] = data.index[end_idx]
                    merged = True
                    break
            if not merged:
                supply_zones.append({
                    'price': high,
                    'touches': 1,
                    'created': data.index[start_idx],
                    'last_touch': data.index[end_idx]
                })
            
            # Demand zone (bottom of consolidation)
            merged = False
            for zone in demand_zones:
                if abs(low - zone['price']) <= self.zone_tolerance:
                    zone['price'] = (zone['price'] * zone['touches'] + low) / (zone['touches'] + 1)
                    zone['touches'] += 1
                    zone['last_touch'] = data.index[end_idx]
                    merged = True
                    break
            if not merged:
                demand_zones.append({
                    'price': low,
                    'touches': 1,
                    'created': data.index[start_idx],
                    'last_touch': data.index[end_idx]
                })
        
        # Filter zones by minimum touches and recency
        self.supply_zones = [
            z for z in supply_zones 
            if z['touches'] >= self.min_zone_touches
            and z['last_touch'] >= data.index[-self.zone_lookback]
        ]
        
        self.demand_zones = [
            z for z in demand_zones 
            if z['touches'] >= self.min_zone_touches
            and z['last_touch'] >= data.index[-self.zone_lookback]
        ]
        
        return data

    def _precalculate_indicators(self, data):
        """Precalculate technical indicators"""
        # Moving average for trend
        data['ma'] = data['close'].rolling(self.trend_window).mean()
        
        # ATR for volatility
        tr = pd.DataFrame({
            'hl': data['high'] - data['low'],
            'hc': abs(data['high'] - data['close'].shift()),
            'lc': abs(data['low'] - data['close'].shift())
        }).max(axis=1)
        data['atr'] = tr.rolling(self.atr_window).mean()
        
        # Volume moving average
        vol_col = 'volume' if 'volume' in data.columns else 'tick_volume'
        if vol_col in data.columns:
            data['vol_ma'] = data[vol_col].rolling(10).mean()
        
        return data

    def generate_signals(self, data):
        """
        Generate buy/sell signals based on supply/demand zones
        Returns list of dicts for BacktestEngine compatibility
        """
        signals = []
        data = self._precalculate_indicators(data)
        data = self._identify_zones(data)
        
        # Get volume column name
        vol_col = 'volume' if 'volume' in data.columns else 'tick_volume'
        has_volume = vol_col in data.columns
        
        for i in range(max(self.swing_window, self.trend_window, self.atr_window), len(data)):
            row = data.iloc[i]
            prev_row = data.iloc[i-1] if i > 0 else row
            
            # Check demand zones for buy signals
            for zone in self.demand_zones:
                zone_low = zone['price'] * (1 - self.zone_tolerance)
                zone_high = zone['price'] * (1 + self.zone_tolerance)
                
                # Price enters demand zone
                in_zone = row['low'] <= zone_high and row['high'] >= zone_low
                
                # Volume confirmation
                vol_ok = not self.require_volume or not has_volume or row[vol_col] > self.volume_factor * row['vol_ma']
                
                # Trend filter (bullish if above MA)
                trend_ok = row['close'] > row['ma']
                
                if in_zone and vol_ok and trend_ok:
                    entry = row['close']
                    stop_loss = row['low'] - self.sl_mult * row['atr']
                    take_profit = entry + self.tp_mult * row['atr']
                    
                    signals.append({
                        'timestamp': row.name,
                        'type': 'buy',
                        'entry': entry,
                        'stop_loss': stop_loss,
                        'take_profit': take_profit,
                        'result': 'open',
                        'pnl': 0
                    })
                    # Remove zone after use to prevent duplicate signals
                    self.demand_zones.remove(zone)
                    break
            
            # Check supply zones for sell signals
            for zone in self.supply_zones:
                zone_low = zone['price'] * (1 - self.zone_tolerance)
                zone_high = zone['price'] * (1 + self.zone_tolerance)
                
                # Price enters supply zone
                in_zone = row['high'] >= zone_low and row['low'] <= zone_high
                
                # Volume confirmation
                vol_ok = not self.require_volume or not has_volume or row[vol_col] > self.volume_factor * row['vol_ma']
                
                # Trend filter (bearish if below MA)
                trend_ok = row['close'] < row['ma']
                
                if in_zone and vol_ok and trend_ok:
                    entry = row['close']
                    stop_loss = row['high'] + self.sl_mult * row['atr']
                    take_profit = entry - self.tp_mult * row['atr']
                    
                    signals.append({
                        'timestamp': row.name,
                        'type': 'sell',
                        'entry': entry,
                        'stop_loss': stop_loss,
                        'take_profit': take_profit,
                        'result': 'open',
                        'pnl': 0
                    })
                    # Remove zone after use to prevent duplicate signals
                    self.supply_zones.remove(zone)
                    break

        return signals

    @staticmethod
    def get_default_params():
        return {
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