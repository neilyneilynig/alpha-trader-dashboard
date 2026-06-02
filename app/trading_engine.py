"""
Autonomous trading engine.
Runs every 2 hours. Checks signals on all positions + watchlist,
executes BUY/SELL via execute_trade(), which emails on every trade.
"""

import yfinance as yf
from datetime import datetime
from technical_analysis import generate_signal
from portfolio_manager import portfolio_state, execute_trade
from database import SessionLocal, Position
from email_notifier import send_morning_report, _send

# Extra tickers to scan for new positions beyond the current portfolio
WATCHLIST = [
    "GOOGL", "AAPL", "TSM", "AVGO", "AMD",
    "JPM", "V", "MA", "BRK-B",
    "UNH", "ABBV", "JNJ",
    "BABA", "SE", "SHOP",
]

# Trading rules
BUY_ALLOC_PCT   = 0.04   # spend 4 % of cash per BUY signal
SELL_PCT        = 0.25   # sell 25 % of position on SELL
STRONG_SELL_PCT = 0.50   # sell 50 % on STRONG SELL
MAX_POSITION_PCT = 0.15  # never let one stock exceed 15 % of portfolio
MIN_CASH_PCT    = 0.05   # always keep ≥ 5 % cash


def _ticker_meta(symbol: str) -> dict:
    """Fetch company name / market / sector from yfinance."""
    try:
        info = yf.Ticker(symbol).info
        name   = info.get("longName") or info.get("shortName") or symbol
        sector = info.get("sector", "Unknown")
        country = info.get("country", "US")
        market = "US" if country in ("United States", "") else \
                 ("JP" if country == "Japan" else \
                  ("EU" if country in ("Germany", "Netherlands", "France", "Denmark") else "US"))
        return {"company": name, "sector": sector, "market": market}
    except Exception:
        return {"company": symbol, "sector": "Unknown", "market": "US"}


def _sell_reasoning(symbol: str, sig: dict, signal: str) -> str:
    return (
        f"{signal} — automated signal exit\n"
        f"RSI: {sig.get('rsi', 'N/A')}  |  MACD: {sig.get('macd_signal', 'N/A')}  |  "
        f"Above SMA50: {sig.get('above_sma50')}  |  Above SMA200: {sig.get('above_sma200')}\n"
        f"BB position: {sig.get('bb_position')}%\n"
        f"Triggered at {datetime.utcnow().isoformat()} UTC"
    )


def _buy_reasoning(symbol: str, sig: dict, signal: str) -> str:
    return (
        f"{signal} — automated signal entry\n"
        f"RSI: {sig.get('rsi', 'N/A')}  |  MACD: {sig.get('macd_signal', 'N/A')}  |  "
        f"Above SMA50: {sig.get('above_sma50')}  |  Above SMA200: {sig.get('above_sma200')}\n"
        f"BB position: {sig.get('bb_position')}%  |  Strength: {sig.get('strength')}/100\n"
        f"Triggered at {datetime.utcnow().isoformat()} UTC"
    )


def run_trading_cycle():
    db = SessionLocal()
    trades_executed = []

    try:
        state = portfolio_state(db)
        total = state["total_portfolio_value"]
        cash  = state["cash"]
        holdings_map = {h["symbol"]: h for h in state["holdings"]}

        print(f"\n[engine] === Trading cycle start — {datetime.utcnow().isoformat()} UTC ===")
        print(f"[engine] Portfolio: ${total:,.2f}  |  Cash: ${cash:,.2f}  |  Positions: {len(holdings_map)}")

        # ── 1. Check existing positions for SELL signals ───────────────────
        for symbol, holding in list(holdings_map.items()):
            sig = generate_signal(symbol)
            signal = sig.get("signal", "NEUTRAL")
            print(f"[engine] {symbol}: {signal} (RSI {sig.get('rsi')})")

            pos_pct = holding["current_value"] / total if total else 0

            if signal == "STRONG SELL":
                meta = {"company": holding["company"], "market": holding["market"], "sector": holding["sector"]}
                result = execute_trade(db, symbol, "SELL", STRONG_SELL_PCT,
                                       meta["company"], meta["market"], meta["sector"],
                                       _sell_reasoning(symbol, sig, signal))
                if result:
                    trades_executed.append(result)
                    # refresh cash after trade
                    state = portfolio_state(db)
                    cash = state["cash"]

            elif signal == "SELL":
                meta = {"company": holding["company"], "market": holding["market"], "sector": holding["sector"]}
                result = execute_trade(db, symbol, "SELL", SELL_PCT,
                                       meta["company"], meta["market"], meta["sector"],
                                       _sell_reasoning(symbol, sig, signal))
                if result:
                    trades_executed.append(result)
                    state = portfolio_state(db)
                    cash = state["cash"]

            elif signal in ("BUY", "STRONG BUY") and pos_pct < MAX_POSITION_PCT:
                # Top up existing position if under-weight
                min_cash_floor = total * MIN_CASH_PCT
                available = cash - min_cash_floor
                if available > 200:  # worth doing
                    alloc = min(BUY_ALLOC_PCT, (MAX_POSITION_PCT - pos_pct))
                    meta = {"company": holding["company"], "market": holding["market"], "sector": holding["sector"]}
                    result = execute_trade(db, symbol, "BUY", alloc,
                                           meta["company"], meta["market"], meta["sector"],
                                           _buy_reasoning(symbol, sig, signal))
                    if result:
                        trades_executed.append(result)
                        state = portfolio_state(db)
                        cash = state["cash"]

        # ── 2. Scan watchlist for new BUY opportunities ────────────────────
        state = portfolio_state(db)
        cash  = state["cash"]
        total = state["total_portfolio_value"]
        holdings_map = {h["symbol"]: h for h in state["holdings"]}
        min_cash_floor = total * MIN_CASH_PCT

        for symbol in WATCHLIST:
            if symbol in holdings_map:
                continue  # already holding — handled above
            if cash - min_cash_floor < 500:
                print("[engine] Cash too low for new positions — stopping watchlist scan")
                break

            sig = generate_signal(symbol)
            signal = sig.get("signal", "NEUTRAL")
            print(f"[engine] watchlist {symbol}: {signal}")

            if signal in ("STRONG BUY", "BUY"):
                meta = _ticker_meta(symbol)
                result = execute_trade(db, symbol, "BUY", BUY_ALLOC_PCT,
                                       meta["company"], meta["market"], meta["sector"],
                                       _buy_reasoning(symbol, sig, signal))
                if result:
                    trades_executed.append(result)
                    state = portfolio_state(db)
                    cash  = state["cash"]
                    total = state["total_portfolio_value"]
                    holdings_map = {h["symbol"]: h for h in state["holdings"]}

        print(f"[engine] Cycle complete — {len(trades_executed)} trade(s) executed")

    except Exception as e:
        print(f"[engine] ERROR: {e}")
        import traceback; traceback.print_exc()
    finally:
        db.close()

    return trades_executed


def send_status_email():
    """Send a one-off status/test email confirming the engine is live."""
    db = SessionLocal()
    try:
        state = portfolio_state(db)
        total = state["total_portfolio_value"]
        pnl   = state["total_pnl"]
        pnl_pct = state["total_pnl_pct"]
        n     = state["num_positions"]
        cash  = state["cash"]
        pnl_color = "#00d4aa" if pnl >= 0 else "#ff4560"
        pnl_sign  = "+" if pnl >= 0 else ""
        now = datetime.utcnow().strftime("%Y-%m-%d %H:%M UTC")

        html = f"""
<html>
<body style="background:#0a0e1a;color:#c0caf5;font-family:monospace;padding:24px;max-width:600px">
  <h2 style="color:#00d4aa;margin-top:0">✅ Alpha Trader — Engine Online</h2>
  <p style="color:#7a8296">Automated trading is now active as of {now}</p>
  <table style="width:100%;border-collapse:collapse;margin-bottom:20px">
    <tr style="background:#0d1321">
      <td style="padding:10px;color:#7a8296">Portfolio Value</td>
      <td style="padding:10px;color:#00d4aa;font-size:20px"><b>${total:,.2f}</b></td>
    </tr>
    <tr>
      <td style="padding:10px;color:#7a8296">Total P&amp;L</td>
      <td style="padding:10px;color:{pnl_color}"><b>{pnl_sign}${pnl:,.2f} ({pnl_sign}{pnl_pct:.2f}%)</b></td>
    </tr>
    <tr style="background:#0d1321">
      <td style="padding:10px;color:#7a8296">Cash Available</td>
      <td style="padding:10px">${cash:,.2f}</td>
    </tr>
    <tr>
      <td style="padding:10px;color:#7a8296">Open Positions</td>
      <td style="padding:10px">{n}</td>
    </tr>
  </table>
  <h3 style="color:#c0caf5">What happens next</h3>
  <ul style="color:#c0caf5;line-height:1.8">
    <li>Trading engine runs <b>every 2 hours</b> — checks signals on all {n} holdings + {len(WATCHLIST)} watchlist stocks</li>
    <li>BUY signals → adds to position (4% of cash each time)</li>
    <li>SELL signals → trims 25% of position</li>
    <li>STRONG SELL → trims 50% of position</li>
    <li>You get an email <b>every time a trade fires</b></li>
    <li>Morning report lands at <b>06:00 UTC daily</b></li>
  </ul>
  <p style="margin-top:20px">
    <a href="http://192.168.0.206:8000" style="color:#4361ee;text-decoration:none">
      View live dashboard → http://192.168.0.206:8000
    </a>
  </p>
</body>
</html>"""
        _send("✅ Alpha Trader — Automated Trading Is Now Live", html)
    finally:
        db.close()
