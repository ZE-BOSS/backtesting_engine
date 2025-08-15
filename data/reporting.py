import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

def generate_report(trades_df, starting_balance=100.0, plot_curve=True):
    if trades_df.empty:
        print("No trades to analyze.")
        return {}

    df = trades_df.copy()
    df['timestamp'] = pd.to_datetime(df['timestamp'])
    df['pnl'] = pd.to_numeric(df['pnl'], errors='coerce').fillna(0)
    df['balance'] = starting_balance + df['pnl'].cumsum()
    df['high_watermark'] = df['balance'].cummax()
    df['drawdown'] = df['high_watermark'] - df['balance']
    df['drawdown_pct'] = (df['drawdown'] / df['high_watermark']) * 100

    # Trade counts
    total = len(df)
    wins = len(df[df['result'] == 'win'])
    losses = len(df[df['result'] == 'loss'])
    breakeven = len(df[df['result'] == 'breakeven'])
    win_rate = wins / total if total > 0 else 0

    # PnL stats
    avg_pnl = df['pnl'].mean()
    avg_win = df[df['result'] == 'win']['pnl'].mean() if wins > 0 else 0
    avg_loss = df[df['result'] == 'loss']['pnl'].mean() if losses > 0 else 0
    max_drawdown = df['drawdown'].max()
    max_drawdown_pct = df['drawdown_pct'].max()
    ending_balance = df['balance'].iloc[-1]
    net_profit = ending_balance - starting_balance
    roi = net_profit / starting_balance * 100

    # Risk/reward
    df['rr'] = df.apply(lambda row: 
                        abs(row['take_profit'] - row['entry']) / abs(row['entry'] - row['stop_loss']) 
                        if row['stop_loss'] != row['entry'] else np.nan, axis=1)
    avg_rr = df['rr'].mean(skipna=True)

    # Print summary
    print("="*40)
    print("TRADING PERFORMANCE REPORT")
    print("="*40)
    print(f"Starting Balance: ${starting_balance:.2f}")
    print(f"Ending Balance  : ${ending_balance:.2f}")
    print(f"Net Profit      : ${net_profit:+.2f} ({roi:+.2f}%)")
    print(f"Total Trades    : {total}")
    print(f"Wins / Losses / Breakeven : {wins} / {losses} / {breakeven} ({win_rate:.1%} win rate)")
    print(f"Avg PnL / Avg Win / Avg Loss : {avg_pnl:.2f} / {avg_win:.2f} / {avg_loss:.2f}")
    print(f"Avg Risk/Reward : {avg_rr:.2f}")
    print(f"Max Drawdown    : ${max_drawdown:.2f} ({max_drawdown_pct:.2f}%)")
    print("="*40)

    if plot_curve:
        plt.figure(figsize=(12,5))
        plt.plot(df['timestamp'], df['balance'], label='Equity Curve', color='blue')
        plt.fill_between(df['timestamp'], df['balance'], df['high_watermark'], color='red', alpha=0.2, label='Drawdown')
        plt.title("Equity Curve & Drawdown")
        plt.xlabel("Time")
        plt.ylabel("Balance")
        plt.grid(True)
        plt.legend()
        plt.show()

        # Risk/reward scatter
        plt.figure(figsize=(10,5))
        colors = df['result'].map({'win':'green','loss':'red','breakeven':'gray'})
        plt.scatter(df['rr'], df['pnl'], c=colors, edgecolors='black', alpha=0.7)
        plt.axhline(0, color='black', linestyle='--')
        plt.axvline(1, color='black', linestyle='--')
        plt.title("Risk/Reward vs. PnL")
        plt.xlabel("Risk/Reward Ratio")
        plt.ylabel("PnL")
        plt.grid(True, alpha=0.3)
        plt.show()

    return {
        'starting_balance': starting_balance,
        'ending_balance': ending_balance,
        'net_profit': net_profit,
        'roi': roi,
        'total_trades': total,
        'wins': wins,
        'losses': losses,
        'breakeven': breakeven,
        'win_rate': win_rate,
        'avg_pnl': avg_pnl,
        'avg_win': avg_win,
        'avg_loss': avg_loss,
        'avg_rr': avg_rr,
        'max_drawdown': max_drawdown,
        'max_drawdown_pct': max_drawdown_pct
    }
