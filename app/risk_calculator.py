import pandas as pd
import numpy as np
import plotly.graph_objects as go
import json
from data_fetcher import get_historical_data
from typing import List


def returns(prices: pd.Series) -> pd.Series:
    return prices.pct_change().dropna()


def sharpe(rets: pd.Series, rf: float = 0.05) -> float:
    daily_rf = rf / 252
    ex = rets - daily_rf
    if rets.std() == 0:
        return 0.0
    return round(float((ex.mean() / rets.std()) * np.sqrt(252)), 3)


def sortino(rets: pd.Series, rf: float = 0.05) -> float:
    daily_rf = rf / 252
    ex = rets - daily_rf
    down = rets[rets < 0].std() * np.sqrt(252)
    if down == 0:
        return 0.0
    return round(float((rets.mean() * 252 - rf) / down), 3)


def max_drawdown(prices: pd.Series) -> float:
    roll_max = prices.expanding().max()
    dd = (prices - roll_max) / roll_max
    return round(float(dd.min() * 100), 2)


def var(rets: pd.Series, conf: float = 0.95) -> float:
    return round(float(np.percentile(rets, (1 - conf) * 100) * 100), 3)


def cvar(rets: pd.Series, conf: float = 0.95) -> float:
    v = np.percentile(rets, (1 - conf) * 100)
    return round(float(rets[rets <= v].mean() * 100), 3)


def beta(rets: pd.Series, mkt: pd.Series) -> float:
    aligned = pd.concat([rets, mkt], axis=1).dropna()
    if len(aligned) < 10:
        return 1.0
    cov = np.cov(aligned.iloc[:, 0], aligned.iloc[:, 1])
    return round(float(cov[0, 1] / cov[1, 1]), 3)


def volatility(rets: pd.Series) -> float:
    return round(float(rets.std() * np.sqrt(252) * 100), 2)


def calmar(rets: pd.Series, prices: pd.Series) -> float:
    ann = float((rets + 1).prod() ** (252 / len(rets)) - 1)
    mdd = abs(max_drawdown(prices) / 100)
    return round(ann / mdd, 3) if mdd > 0 else 0.0


def get_portfolio_risk(holdings: list) -> dict:
    mkt_hist = get_historical_data("^GSPC", period="1y")
    mkt_ret = returns(mkt_hist["Close"]) if not mkt_hist.empty else pd.Series(dtype=float)

    all_rets = {}
    for h in holdings:
        hist = get_historical_data(h["symbol"], period="1y")
        if not hist.empty and len(hist) > 20:
            all_rets[h["symbol"]] = returns(hist["Close"])

    if not all_rets:
        return {}

    rets_df = pd.DataFrame(all_rets).dropna()
    total_val = sum(h.get("current_value", 0) for h in holdings)
    weights = {h["symbol"]: h.get("current_value", 0) / total_val
               for h in holdings if total_val > 0}

    common = [s for s in rets_df.columns if s in weights]
    if not common:
        return {}

    w = pd.Series(weights)[common]
    port_ret = (rets_df[common] * w).sum(axis=1)
    port_prices = (1 + port_ret).cumprod()

    metrics = {
        "sharpe_ratio": sharpe(port_ret),
        "sortino_ratio": sortino(port_ret),
        "max_drawdown_pct": max_drawdown(port_prices),
        "var_95_pct": var(port_ret, 0.95),
        "var_99_pct": var(port_ret, 0.99),
        "cvar_95_pct": cvar(port_ret, 0.95),
        "volatility_pct": volatility(port_ret),
        "annual_return_pct": round(float(port_ret.mean() * 252 * 100), 2),
        "beta": beta(port_ret, mkt_ret) if not mkt_ret.empty else 1.0,
        "calmar_ratio": calmar(port_ret, port_prices),
    }
    return metrics


def position_risks(holdings: list) -> list:
    rows = []
    for h in holdings:
        hist = get_historical_data(h["symbol"], period="1y")
        if hist.empty:
            continue
        r = returns(hist["Close"])
        rows.append({
            "symbol": h["symbol"],
            "var_95": abs(var(r, 0.95)),
            "var_99": abs(var(r, 0.99)),
            "max_dd": abs(max_drawdown(hist["Close"])),
            "sharpe": sharpe(r),
            "volatility": volatility(r),
            "weight": round(h.get("current_value", 0) / sum(x.get("current_value", 0) for x in holdings) * 100, 1),
        })
    return sorted(rows, key=lambda x: x["var_95"], reverse=True)


def correlation_heatmap(symbols: list) -> str:
    rets_data = {}
    for sym in symbols:
        hist = get_historical_data(sym, period="1y")
        if not hist.empty:
            rets_data[sym] = hist["Close"].pct_change().dropna()

    if len(rets_data) < 2:
        return "{}"

    df = pd.DataFrame(rets_data).dropna()
    corr = df.corr()

    fig = go.Figure(go.Heatmap(
        z=corr.values,
        x=corr.columns.tolist(),
        y=corr.index.tolist(),
        colorscale=[[0, "#ff4560"], [0.5, "#1e2a3a"], [1, "#00d4aa"]],
        zmin=-1, zmax=1,
        text=np.round(corr.values, 2),
        texttemplate="%{text}",
        textfont=dict(size=10, color="white"),
    ))
    fig.update_layout(
        plot_bgcolor="#0d1321", paper_bgcolor="#0a0e1a",
        font=dict(color="#c0caf5"),
        title=dict(text="Portfolio Correlation Matrix (1-Year Returns)", font=dict(color="#c0caf5", size=13)),
        height=480, margin=dict(l=10, r=10, t=50, b=10),
    )
    return fig.to_json()


def var_chart(holdings: list) -> str:
    rows = position_risks(holdings)
    if not rows:
        return "{}"

    rows_s = sorted(rows, key=lambda x: x["var_95"])
    syms = [r["symbol"] for r in rows_s]

    fig = go.Figure()
    fig.add_trace(go.Bar(y=syms, x=[r["var_99"] for r in rows_s],
        name="VaR 99%", orientation="h",
        marker_color="#ff4560", opacity=0.85))
    fig.add_trace(go.Bar(y=syms, x=[r["var_95"] for r in rows_s],
        name="VaR 95%", orientation="h",
        marker_color="#ffd700", opacity=0.85))
    fig.update_layout(
        barmode="overlay",
        plot_bgcolor="#0d1321", paper_bgcolor="#0a0e1a",
        font=dict(color="#c0caf5"),
        title=dict(text="Value at Risk by Position (Daily, %)", font=dict(color="#c0caf5", size=13)),
        xaxis=dict(title="Daily VaR (%)", gridcolor="#1e2a3a"),
        yaxis=dict(gridcolor="#1e2a3a"),
        height=400,
        legend=dict(bgcolor="rgba(10,14,26,0.8)", bordercolor="#1e2a3a"),
        margin=dict(l=10, r=10, t=50, b=10),
    )
    return fig.to_json()


def max_drawdown_chart(symbols: list) -> str:
    fig = go.Figure()
    colors = ["#00d4aa", "#4361ee", "#ffd700", "#ff9f43", "#ff4560",
              "#7b68ee", "#00b4d8", "#e63946", "#06d6a0", "#118ab2"]

    for i, sym in enumerate(symbols):
        hist = get_historical_data(sym, period="1y")
        if hist.empty:
            continue
        prices = hist["Close"]
        roll_max = prices.expanding().max()
        dd = ((prices - roll_max) / roll_max) * 100
        fig.add_trace(go.Scatter(
            x=hist.index, y=dd, name=sym,
            line=dict(color=colors[i % len(colors)], width=1.5),
            fill="tozeroy", fillcolor=f"rgba{tuple(list(bytes.fromhex(colors[i % len(colors)][1:])) + [20])}",
        ))

    fig.add_hline(y=0, line_color="#444", line_width=1)
    fig.update_layout(
        plot_bgcolor="#0d1321", paper_bgcolor="#0a0e1a",
        font=dict(color="#c0caf5"),
        title=dict(text="Drawdown by Position (%)", font=dict(color="#c0caf5", size=13)),
        xaxis=dict(gridcolor="#1e2a3a"),
        yaxis=dict(gridcolor="#1e2a3a", ticksuffix="%"),
        height=380,
        hovermode="x unified",
        legend=dict(bgcolor="rgba(10,14,26,0.8)", bordercolor="#1e2a3a"),
        margin=dict(l=10, r=10, t=50, b=10),
    )
    return fig.to_json()
