import pandas as pd

class BacktestEngine:
    def __init__(self, strategy, data, risk_per_trade=0.01):
        self.strategy = strategy
        self.data = data
        self.risk_per_trade = risk_per_trade
        self.trades = []

    def run(self):
        signals = self.strategy.generate_signals(self.data)
        
        for signal in signals:
            self._execute_trade(signal)
        return pd.DataFrame(self.trades)

    def _execute_trade(self, signal):
        entry = signal["entry"]
        sl = signal["stop_loss"]
        tp = signal["take_profit"]
        trade_type = signal["type"]

        # Find outcome
        trade_data = self.data[self.data.index >= signal["timestamp"]]
        hit_tp = (trade_data["high"] >= tp).any() if trade_type == "buy" else (trade_data["low"] <= tp).any()
        hit_sl = (trade_data["low"] <= sl).any() if trade_type == "buy" else (trade_data["high"] >= sl).any()

        result = None
        if hit_tp and not hit_sl:
            result = "win"
            pnl = abs(tp - entry)
        elif hit_sl and not hit_tp:
            result = "loss"
            pnl = -abs(entry - sl)
        else:
            result = "breakeven"
            pnl = 0

        self.trades.append({
            "timestamp": signal["timestamp"],
            "type": trade_type,
            "entry": entry,
            "stop_loss": sl,
            "take_profit": tp,
            "result": result,
            "pnl": pnl
        })
