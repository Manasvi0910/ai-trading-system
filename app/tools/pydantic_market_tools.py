"""Plain Python functions that fetch and analyze market data via yfinance.

These are registered as tools on the PydanticAI agents in
app/agents/pydantic_agents.py (via @agent.tool_plain) so the LLM can call them
to ground its analysis in real numbers instead of hallucinating prices.
"""

from typing import Any, Dict

import yfinance as yf


def get_stock_data(symbol: str, period: str = "3mo") -> Dict[str, Any]:
    """Fetch historical OHLCV data for `symbol` and summarize it.

    Raises ValueError if the symbol has no data (e.g. an invalid ticker).
    """
    ticker = yf.Ticker(symbol)
    hist = ticker.history(period=period)
    if hist.empty:
        raise ValueError(f"No market data found for symbol '{symbol}'")

    latest_close = float(hist["Close"].iloc[-1])
    first_close = float(hist["Close"].iloc[0])
    window_20 = min(20, len(hist))
    window_50 = min(50, len(hist))

    return {
        "symbol": symbol,
        "current_price": round(latest_close, 2),
        "period_high": round(float(hist["High"].max()), 2),
        "period_low": round(float(hist["Low"].min()), 2),
        "volume": int(hist["Volume"].iloc[-1]),
        "sma_20": round(float(hist["Close"].rolling(window=window_20).mean().iloc[-1]), 2),
        "sma_50": round(float(hist["Close"].rolling(window=window_50).mean().iloc[-1]), 2),
        "pct_change_period": round(((latest_close - first_close) / first_close) * 100, 2),
    }


def calculate_fibonacci_levels(symbol: str, period: str = "3mo") -> Dict[str, Any]:
    """Calculate Fibonacci retracement levels from the period's high and low."""
    data = get_stock_data(symbol, period=period)
    high = data["period_high"]
    low = data["period_low"]
    diff = high - low

    ratios = [0.0, 0.236, 0.382, 0.5, 0.618, 0.786, 1.0]
    levels = {f"{ratio:.3f}": round(high - diff * ratio, 2) for ratio in ratios}

    return {
        "symbol": symbol,
        "period_high": high,
        "period_low": low,
        "levels": levels,
    }


def calculate_rsi(symbol: str, period: str = "3mo", window: int = 14) -> float:
    """Calculate the Relative Strength Index (RSI) for `symbol`.

    Returns 50.0 (neutral) if there isn't enough history to compute a real value.
    """
    ticker = yf.Ticker(symbol)
    hist = ticker.history(period=period)
    if hist.empty or len(hist) < window + 1:
        return 50.0

    delta = hist["Close"].diff()
    gain = delta.where(delta > 0, 0.0)
    loss = -delta.where(delta < 0, 0.0)
    avg_gain = gain.rolling(window=window).mean()
    avg_loss = loss.rolling(window=window).mean().replace(0, 1e-9)
    rs = avg_gain / avg_loss
    rsi = 100 - (100 / (1 + rs))
    return round(float(rsi.iloc[-1]), 2)


def calculate_volatility(symbol: str, period: str = "3mo") -> float:
    """Annualized volatility (standard deviation of daily returns), in percent."""
    ticker = yf.Ticker(symbol)
    hist = ticker.history(period=period)
    if hist.empty or len(hist) < 2:
        return 0.0
    returns = hist["Close"].pct_change().dropna()
    return round(float(returns.std() * (252 ** 0.5) * 100), 2)


def get_sentiment_analysis(symbol: str, period: str = "1mo") -> Dict[str, Any]:
    """Lightweight momentum-based sentiment heuristic (no external news API required).

    Classifies sentiment from the recent percentage price change, so this works
    out of the box without any additional API keys or budget.
    """
    data = get_stock_data(symbol, period=period)
    pct = data["pct_change_period"]
    if pct > 5:
        sentiment = "Positive"
    elif pct < -5:
        sentiment = "Negative"
    else:
        sentiment = "Neutral"
    return {
        "symbol": symbol,
        "sentiment": sentiment,
        "period_change_pct": pct,
    }


def analyze_patterns(symbol: str, period: str = "3mo") -> Dict[str, Any]:
    """Combines RSI and moving averages into a compact technical-pattern summary."""
    data = get_stock_data(symbol, period=period)
    rsi = calculate_rsi(symbol, period=period)
    ma_signal = "bullish" if data["sma_20"] > data["sma_50"] else "bearish"
    return {
        "symbol": symbol,
        "rsi": rsi,
        "moving_average_signal": ma_signal,
        "current_price": data["current_price"],
        "sma_20": data["sma_20"],
        "sma_50": data["sma_50"],
    }
