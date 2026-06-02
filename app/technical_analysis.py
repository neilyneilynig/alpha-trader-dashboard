import pandas as pd
import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import json
from data_fetcher import get_historical_data


def rsi(prices: pd.Series, period: int = 14) -> pd.Series:
    delta = prices.diff()
    gain = delta.clip(lower=0).rolling(period).mean()
    loss = (-delta.clip(upper=0)).rolling(period).mean()
    rs = gain / loss.replace(0, np.nan)
    return 100 - (100 / (1 + rs))


def macd(prices: pd.Series, fast=12, slow=26, signal=9):
    ema_f = prices.ewm(span=fast, adjust=False).mean()
    ema_s = prices.ewm(span=slow, adjust=False).mean()
    macd_line = ema_f - ema_s
    sig_line = macd_line.ewm(span=signal, adjust=False).mean()
    hist = macd_line - sig_line
    return macd_line, sig_line, hist


def bollinger(prices: pd.Series, period=20, std=2):
    mid = prices.rolling(period).mean()
    s = prices.rolling(period).std()
    return mid + s * std, mid, mid - s * std


def sma(prices: pd.Series, period: int) -> pd.Series:
    return prices.rolling(period).mean()


def ema(prices: pd.Series, span: int) -> pd.Series:
    return prices.ewm(span=span, adjust=False).mean()


def generate_signal(symbol: str) -> dict:
    hist = get_historical_data(symbol, period="1y")
    if hist.empty or len(hist) < 50:
        return {"signal": "NEUTRAL", "strength": 50, "rsi": None,
                "rsi_signal": "N/A", "macd_signal": "N/A",
                "above_sma200": None, "above_sma50": None,
                "bb_position": None, "current_price": None}

    prices = hist["Close"]
    current = float(prices.iloc[-1])

    # RSI
    r = rsi(prices)
    cur_rsi = float(r.iloc[-1])
    rsi_sig = "BULLISH" if cur_rsi < 40 else ("BEARISH" if cur_rsi > 70 else "NEUTRAL")

    # MACD
    ml, sl, _ = macd(prices)
    macd_sig = ("BULLISH" if ml.iloc[-1] > sl.iloc[-1] else "BEARISH")

    # MAs
    s50 = sma(prices, 50)
    s200 = sma(prices, 200)
    above50 = current > float(s50.iloc[-1]) if not pd.isna(s50.iloc[-1]) else False
    above200 = current > float(s200.iloc[-1]) if not pd.isna(s200.iloc[-1]) else False

    # Bollinger
    upper, mid, lower = bollinger(prices)
    bb_pos = 0.5
    if not pd.isna(upper.iloc[-1]) and (upper.iloc[-1] - lower.iloc[-1]) > 0:
        bb_pos = (current - float(lower.iloc[-1])) / (float(upper.iloc[-1]) - float(lower.iloc[-1]))

    # Score
    score = sum([
        rsi_sig == "BULLISH",
        macd_sig == "BULLISH",
        above50,
        above200,
        bb_pos < 0.35,
    ])

    if score >= 4:
        sig, strength = "STRONG BUY", 90
    elif score == 3:
        sig, strength = "BUY", 72
    elif score == 2:
        sig, strength = "NEUTRAL", 50
    elif score == 1:
        sig, strength = "SELL", 28
    else:
        sig, strength = "STRONG SELL", 10

    return {
        "signal": sig,
        "strength": strength,
        "rsi": round(cur_rsi, 2),
        "rsi_signal": rsi_sig,
        "macd_signal": macd_sig,
        "above_sma50": above50,
        "above_sma200": above200,
        "bb_position": round(bb_pos * 100, 1),
        "current_price": round(current, 2),
    }


def create_stock_chart(symbol: str, period: str = "6mo") -> str:
    hist = get_historical_data(symbol, period=period)
    if hist.empty:
        return "{}"

    prices = hist["Close"]
    r = rsi(prices)
    ml, sl, mh = macd(prices)
    ub, mb, lb = bollinger(prices)
    s20 = sma(prices, 20)
    s50 = sma(prices, 50)
    s200 = sma(prices, 200)

    fig = make_subplots(
        rows=3, cols=1,
        shared_xaxes=True,
        vertical_spacing=0.04,
        row_heights=[0.58, 0.21, 0.21],
        subplot_titles=[f"{symbol} — Candlestick + Bollinger Bands", "RSI (14)", "MACD (12/26/9)"],
    )

    # Candlestick
    fig.add_trace(go.Candlestick(
        x=hist.index, open=hist["Open"], high=hist["High"],
        low=hist["Low"], close=hist["Close"], name=symbol,
        increasing_line_color="#00d4aa", decreasing_line_color="#ff4560",
        increasing_fillcolor="#00d4aa", decreasing_fillcolor="#ff4560",
    ), row=1, col=1)

    # Bollinger bands
    fig.add_trace(go.Scatter(x=hist.index, y=ub, name="BB Upper",
        line=dict(color="rgba(100,130,255,0.6)", width=1), showlegend=False), row=1, col=1)
    fig.add_trace(go.Scatter(x=hist.index, y=lb, name="BB Lower",
        line=dict(color="rgba(100,130,255,0.6)", width=1),
        fill="tonexty", fillcolor="rgba(100,130,255,0.07)", showlegend=False), row=1, col=1)
    fig.add_trace(go.Scatter(x=hist.index, y=mb, name="BB Mid",
        line=dict(color="rgba(100,130,255,0.4)", width=1, dash="dot"), showlegend=False), row=1, col=1)

    # Moving averages
    fig.add_trace(go.Scatter(x=hist.index, y=s20, name="SMA 20",
        line=dict(color="#ffd700", width=1.2)), row=1, col=1)
    fig.add_trace(go.Scatter(x=hist.index, y=s50, name="SMA 50",
        line=dict(color="#ff9f43", width=1.2)), row=1, col=1)
    fig.add_trace(go.Scatter(x=hist.index, y=s200, name="SMA 200",
        line=dict(color="#ff4560", width=1.5)), row=1, col=1)

    # RSI
    fig.add_trace(go.Scatter(x=hist.index, y=r, name="RSI",
        line=dict(color="#00d4aa", width=1.5)), row=2, col=1)
    fig.add_hrect(y0=70, y1=100, fillcolor="rgba(255,69,96,0.1)", line_width=0, row=2, col=1)
    fig.add_hrect(y0=0, y1=30, fillcolor="rgba(0,212,170,0.1)", line_width=0, row=2, col=1)
    fig.add_hline(y=70, line_dash="dash", line_color="rgba(255,69,96,0.6)", line_width=1, row=2, col=1)
    fig.add_hline(y=30, line_dash="dash", line_color="rgba(0,212,170,0.6)", line_width=1, row=2, col=1)

    # MACD
    colors = ["#00d4aa" if v >= 0 else "#ff4560" for v in mh]
    fig.add_trace(go.Bar(x=hist.index, y=mh, name="MACD Hist",
        marker_color=colors, opacity=0.7), row=3, col=1)
    fig.add_trace(go.Scatter(x=hist.index, y=ml, name="MACD",
        line=dict(color="#4361ee", width=1.5)), row=3, col=1)
    fig.add_trace(go.Scatter(x=hist.index, y=sl, name="Signal",
        line=dict(color="#ff9f43", width=1.5)), row=3, col=1)

    fig.update_layout(
        plot_bgcolor="#0d1321",
        paper_bgcolor="#0a0e1a",
        font=dict(color="#c0caf5", size=11),
        xaxis_rangeslider_visible=False,
        height=680,
        margin=dict(l=10, r=10, t=40, b=10),
        legend=dict(bgcolor="rgba(10,14,26,0.8)", bordercolor="#1e2a3a",
                    orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        hoverlabel=dict(bgcolor="#0d1321", bordercolor="#1e2a3a"),
    )
    for i in range(1, 4):
        fig.update_yaxes(gridcolor="#1e2a3a", zerolinecolor="#1e2a3a", row=i, col=1)
        fig.update_xaxes(gridcolor="#1e2a3a", row=i, col=1)

    return fig.to_json()
