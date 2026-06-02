from fastapi import FastAPI, Request, Depends
from fastapi.responses import HTMLResponse, JSONResponse
from sqlalchemy.orm import Session
from contextlib import asynccontextmanager
from pathlib import Path
import json
import asyncio

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger

from database import init_db, get_db, Trade, SessionLocal
from portfolio_manager import init_portfolio, portfolio_state
from data_fetcher import get_historical_data, get_index_data, invalidate_cache
from technical_analysis import create_stock_chart, generate_signal
from email_notifier import send_morning_report
from trading_engine import run_trading_cycle, send_status_email
from risk_calculator import (
    get_portfolio_risk,
    position_risks,
    correlation_heatmap,
    var_chart,
    max_drawdown_chart,
    returns,
    var,
    sharpe,
    max_drawdown,
    volatility,
)
import plotly.graph_objects as go
import pandas as pd
import numpy as np


def _morning_report_job():
    db = SessionLocal()
    try:
        state = portfolio_state(db)
        send_morning_report(state)
    finally:
        db.close()


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    db = SessionLocal()
    try:
        init_portfolio(db)
    finally:
        db.close()

    scheduler = AsyncIOScheduler()
    # 6 AM UTC daily morning report
    scheduler.add_job(_morning_report_job, CronTrigger(hour=6, minute=0))
    # Trading engine every 2 hours
    scheduler.add_job(run_trading_cycle, "interval", hours=2)
    scheduler.start()
    print("[scheduler] Morning report at 06:00 UTC | Trading engine every 2 h")

    # Fire first trading cycle + status email immediately in background
    loop = asyncio.get_event_loop()
    loop.run_in_executor(None, send_status_email)
    loop.run_in_executor(None, run_trading_cycle)

    yield

    scheduler.shutdown()


app = FastAPI(title="Alpha Trader Dashboard", lifespan=lifespan)
_HTML = (Path(__file__).parent / "templates" / "index.html").read_text()


@app.get("/", response_class=HTMLResponse)
async def dashboard():
    return HTMLResponse(content=_HTML)


@app.get("/api/portfolio")
def api_portfolio(db: Session = Depends(get_db)):
    return portfolio_state(db)


@app.get("/api/trades")
def api_trades(db: Session = Depends(get_db)):
    trades = db.query(Trade).order_by(Trade.timestamp.desc()).all()
    return [
        {
            "id": t.id,
            "symbol": t.symbol,
            "company": t.company_name,
            "action": t.action,
            "shares": round(t.shares, 6),
            "price": round(t.price, 4),
            "total_value": round(t.total_value, 2),
            "timestamp": t.timestamp.isoformat() if t.timestamp else None,
            "reasoning": t.reasoning,
            "market": t.market,
            "sector": t.sector,
            "cash_after": round(t.portfolio_cash_after, 2) if t.portfolio_cash_after else None,
        }
        for t in trades
    ]


@app.get("/api/chart/stock/{symbol}")
def api_stock_chart(symbol: str, period: str = "6mo"):
    raw = create_stock_chart(symbol.upper(), period)
    return JSONResponse(content=json.loads(raw) if raw != "{}" else {})


@app.get("/api/chart/allocation")
def api_allocation(db: Session = Depends(get_db)):
    state = portfolio_state(db)
    holdings = state["holdings"]
    if not holdings:
        return {}

    sector_map: dict = {}
    market_map: dict = {}
    for h in holdings:
        sector_map[h["sector"]] = sector_map.get(h["sector"], 0) + h["current_value"]
        market_map[h["market"]] = market_map.get(h["market"], 0) + h["current_value"]
    market_map["Cash"] = state["cash"]

    palette = ["#00d4aa", "#4361ee", "#ffd700", "#ff4560", "#ff9f43",
               "#7b68ee", "#00b4d8", "#06d6a0", "#e63946", "#118ab2"]

    def pie(labels, values, title):
        fig = go.Figure(go.Pie(
            labels=labels, values=values, hole=0.42,
            marker=dict(colors=palette[:len(labels)],
                        line=dict(color="#0a0e1a", width=2)),
            textfont=dict(size=11, color="white"),
        ))
        fig.update_layout(
            plot_bgcolor="#0d1321", paper_bgcolor="#0a0e1a",
            font=dict(color="#c0caf5"),
            title=dict(text=title, font=dict(color="#c0caf5", size=13)),
            height=340,
            margin=dict(l=10, r=10, t=50, b=10),
            legend=dict(bgcolor="rgba(10,14,26,0.8)", bordercolor="#1e2a3a"),
        )
        return json.loads(fig.to_json())

    return {
        "sector": pie(list(sector_map.keys()), list(sector_map.values()), "Sector Allocation"),
        "market": pie(list(market_map.keys()), list(market_map.values()), "Geographic Allocation"),
    }


@app.get("/api/chart/portfolio")
def api_portfolio_chart(db: Session = Depends(get_db)):
    state = portfolio_state(db)
    holdings = state["holdings"]
    if not holdings:
        return {}

    portfolio_ts: pd.Series = None
    for h in holdings:
        hist = get_historical_data(h["symbol"], period="1y")
        if hist.empty:
            continue
        s = hist["Close"] * h["shares"]
        if portfolio_ts is None:
            portfolio_ts = s
        else:
            portfolio_ts, s = portfolio_ts.align(s, fill_value=0)
            portfolio_ts = portfolio_ts + s

    if portfolio_ts is None:
        return {}

    portfolio_ts = portfolio_ts + state["cash"]
    sp = get_historical_data("^GSPC", period="1y")

    fig = go.Figure()

    norm = (portfolio_ts / portfolio_ts.iloc[0]) * 50_000
    fig.add_trace(go.Scatter(
        x=portfolio_ts.index, y=norm,
        name="Alpha Portfolio",
        line=dict(color="#00d4aa", width=2.5),
        fill="tozeroy", fillcolor="rgba(0,212,170,0.08)",
    ))

    if not sp.empty:
        sp_norm = (sp["Close"] / sp["Close"].iloc[0]) * 50_000
        sp_a = sp_norm.reindex(portfolio_ts.index, method="ffill")
        fig.add_trace(go.Scatter(
            x=sp_a.index, y=sp_a,
            name="S&P 500 Benchmark",
            line=dict(color="#ff4560", width=1.8, dash="dash"),
        ))

    fig.add_hline(y=50_000, line_dash="dot", line_color="#ffd700",
                  annotation_text="Initial $50,000",
                  annotation_font_color="#ffd700", annotation_position="bottom right")

    fig.update_layout(
        plot_bgcolor="#0d1321", paper_bgcolor="#0a0e1a",
        font=dict(color="#c0caf5"),
        title=dict(text="Portfolio Performance vs S&P 500 (1 Year)", font=dict(color="#c0caf5", size=13)),
        xaxis=dict(gridcolor="#1e2a3a"),
        yaxis=dict(gridcolor="#1e2a3a", tickprefix="$", tickformat=",.0f"),
        height=440,
        hovermode="x unified",
        legend=dict(bgcolor="rgba(10,14,26,0.8)", bordercolor="#1e2a3a"),
        margin=dict(l=10, r=10, t=50, b=10),
    )
    return json.loads(fig.to_json())


@app.get("/api/risk")
def api_risk(db: Session = Depends(get_db)):
    state = portfolio_state(db)
    holdings = state["holdings"]
    if not holdings:
        return {}
    return {
        "portfolio_metrics": get_portfolio_risk(holdings),
        "position_risks": position_risks(holdings),
    }


@app.get("/api/chart/correlation")
def api_correlation(db: Session = Depends(get_db)):
    state = portfolio_state(db)
    syms = [h["symbol"] for h in state["holdings"]]
    raw = correlation_heatmap(syms)
    return JSONResponse(content=json.loads(raw) if raw != "{}" else {})


@app.get("/api/chart/var")
def api_var(db: Session = Depends(get_db)):
    state = portfolio_state(db)
    raw = var_chart(state["holdings"])
    return JSONResponse(content=json.loads(raw) if raw != "{}" else {})


@app.get("/api/chart/drawdown")
def api_drawdown(db: Session = Depends(get_db)):
    state = portfolio_state(db)
    syms = [h["symbol"] for h in state["holdings"]]
    raw = max_drawdown_chart(syms)
    return JSONResponse(content=json.loads(raw) if raw != "{}" else {})


@app.get("/api/analysis/{symbol}")
def api_analysis(symbol: str):
    sym = symbol.upper()
    sig = generate_signal(sym)
    hist = get_historical_data(sym, period="1y")
    extra = {}
    if not hist.empty:
        r = returns(hist["Close"])
        extra = {
            "sharpe": sharpe(r),
            "var_95": abs(var(r, 0.95)),
            "max_drawdown": abs(max_drawdown(hist["Close"])),
            "volatility": volatility(r),
            "ytd_return": round(float((hist["Close"].iloc[-1] / hist["Close"].iloc[0] - 1) * 100), 2),
            "high_52w": round(float(hist["High"].max()), 2),
            "low_52w": round(float(hist["Low"].min()), 2),
        }
    return {**sig, **extra}


@app.get("/api/signals")
def api_signals(db: Session = Depends(get_db)):
    state = portfolio_state(db)
    return {h["symbol"]: generate_signal(h["symbol"]) for h in state["holdings"]}


@app.get("/api/markets")
def api_markets():
    return get_index_data()


@app.post("/api/refresh")
def api_refresh():
    invalidate_cache()
    return {"status": "cache cleared"}


@app.post("/api/send-report")
def api_send_report(db: Session = Depends(get_db)):
    state = portfolio_state(db)
    send_morning_report(state)
    return {"status": "report sent"}
