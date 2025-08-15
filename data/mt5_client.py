import MetaTrader5 as mt5
import pandas as pd
from datetime import datetime

class MT5Client:
    def __init__(self, timeframe=mt5.TIMEFRAME_M15):
        self.timeframe = timeframe
        self.connected = False

    def connect(self, login=None, password=None, server=None):
        if not mt5.initialize(login=login, password=password, server=server):
            raise ConnectionError(f"MT5 connection failed: {mt5.last_error()}")
        self.connected = True
        return True

    def disconnect(self):
        if self.connected:
            mt5.shutdown()
            self.connected = False

    def fetch_data(self, symbol, start_date=None, end_date=None, bars=None):
        if not self.connected:
            raise ConnectionError("MT5 not connected")

        if start_date and end_date:
            rates = mt5.copy_rates_range(symbol, self.timeframe, start_date, end_date)
        else:
            rates = mt5.copy_rates_from_pos(symbol, self.timeframe, 0, bars or 100)

        if rates is None:
            raise ValueError(f"Data fetch failed: {mt5.last_error()}")

        df = pd.DataFrame(rates)
        df['time'] = pd.to_datetime(df['time'], unit='s')
        return df

    def fetch_price(self, symbol):
        if not self.connected:
            raise ConnectionError("MT5 not connected")
        tick = mt5.symbol_info_tick(symbol)
        if tick is None:
            raise ValueError("Failed to get tick data")
        return (tick.ask + tick.bid) / 2

    def send_order(self, symbol, order_type: str, volume: float, sl: float = None, tp: float = None, deviation: int = 20):
        if not self.connected:
            raise ConnectionError("MT5 not connected")

        order_map = {"buy": mt5.ORDER_TYPE_BUY, "sell": mt5.ORDER_TYPE_SELL}
        if order_type not in order_map:
            raise ValueError("order_type must be 'buy' or 'sell'")

        request = {
            "action": mt5.TRADE_ACTION_DEAL,
            "symbol": symbol,
            "volume": volume,
            "type": order_map[order_type],
            "price": self.fetch_price(),
            "sl": sl,
            "tp": tp,
            "deviation": deviation,
            "type_filling": mt5.ORDER_FILLING_FOK,
        }

        return mt5.order_send(request)


    def modify_order(self, ticket, sl=None, tp=None):
        position = mt5.positions_get(ticket=ticket)
        if not position:
            raise ValueError(f"No position found for ticket {ticket}")
        
        request = {
            "action": mt5.TRADE_ACTION_SLTP,
            "position": ticket,
            "sl": sl,
            "tp": tp
        }
        
        return mt5.order_send(request)

    def close_order(self, ticket, deviation=20):
        position = mt5.positions_get(ticket=ticket)
        if not position:
            raise ValueError(f"No position found for ticket {ticket}")
        pos = position[0]
        request = {
            "action": mt5.TRADE_ACTION_DEAL,
            "symbol": pos.symbol,
            "volume": pos.volume,
            "type": mt5.ORDER_TYPE_SELL if pos.type == 0 else mt5.ORDER_TYPE_BUY,
            "price": mt5.symbol_info_tick(pos.symbol).bid if pos.type == 0 else mt5.symbol_info_tick(pos.symbol).ask,
            "deviation": deviation,
            "position": ticket
        }
        return mt5.order_send(request)
    
    def get_account_info(self):
        if not self.connected:
            raise ConnectionError("Not connected to MT5:", mt5.last_error())
        account_info = mt5.account_info()
        if account_info is None:
            raise ConnectionError(f"Error fetching account info: {mt5.last_error()}")
        return account_info

    def get_account_balance(self):
        account_info = self.get_account_info()
        if account_info is None:
            raise ConnectionError("Error fetching account info:", mt5.last_error())
        return account_info.balance
