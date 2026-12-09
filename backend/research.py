
import yfinance as yf
import pandas as pd
import numpy as np


def get_stock_research(symbol):

    stock = yf.Ticker(symbol)
    history = stock.history(period="6mo", auto_adjust=True)

    if history.empty:
        raise ValueError("No stock data available")

    history = history.dropna(subset=["Close"])
    history = history[history["Close"] > 0]

    if len(history) < 51:
        raise ValueError("Insufficient historical price data")

    close = history["Close"]
    volume = history["Volume"]

    current_price = float(close.iloc[-1])
    previous_price = float(close.iloc[-2])

    change = ((current_price - previous_price) / previous_price) * 100

    sma_20 = float(close.rolling(20).mean().iloc[-1])
    sma_50 = float(close.rolling(50).mean().iloc[-1])

    returns = close.pct_change().dropna()

    volatility = float(
        returns.std() * np.sqrt(252) * 100
    )

    return {
        "symbol": symbol,
        "current_price": round(current_price, 2),
        "daily_change_percent": round(change, 2),
        "sma_20": round(sma_20, 2),
        "sma_50": round(sma_50, 2),
        "annualized_volatility_percent": round(volatility, 2),
        "latest_volume": int(volume.iloc[-1]),
        "average_volume": int(volume.mean()),
        "data_source": "Yahoo Finance",
        "historical_observations": len(history),
        "latest_data_date": str(history.index[-1].date())
    }


if __name__ == "__main__":

    result = get_stock_research("RELIANCE.NS")

    for key, value in result.items():
        print(f"{key}: {value}")
