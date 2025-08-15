class BaseStrategy:
    def __init__(self, params):
        self.params = params

    def generate_signals(self, data):
        """
        Must return a list of signals in the format:
        [
            {
                "timestamp": datetime,
                "type": "buy" or "sell",
                "entry": float,
                "stop_loss": float,
                "take_profit": float
            }
        ]
        """
        raise NotImplementedError("generate_signals() not implemented")
