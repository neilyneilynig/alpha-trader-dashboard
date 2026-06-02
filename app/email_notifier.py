import smtplib
import os
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from datetime import datetime

EMAIL_FROM = os.getenv("EMAIL_FROM", "")
EMAIL_PASSWORD = os.getenv("EMAIL_PASSWORD", "").replace(" ", "")
EMAIL_TO = os.getenv("EMAIL_TO", "nelsicles@gmail.com,prithu@gmail.com,noopurnigam29@gmail.com")
SMTP_HOST = "smtp.gmail.com"
SMTP_PORT = 587


def _send(subject: str, html: str):
    if not EMAIL_FROM or not EMAIL_PASSWORD:
        print("[email] Not configured — skipping")
        return
    try:
        msg = MIMEMultipart("alternative")
        msg["Subject"] = subject
        msg["From"] = EMAIL_FROM
        msg["To"] = EMAIL_TO
        msg.attach(MIMEText(html, "html"))
        recipients = [r.strip() for r in EMAIL_TO.split(",")]
        with smtplib.SMTP(SMTP_HOST, SMTP_PORT) as s:
            s.starttls()
            s.login(EMAIL_FROM, EMAIL_PASSWORD)
            s.sendmail(EMAIL_FROM, recipients, msg.as_string())
        print(f"[email] Sent: {subject}")
    except Exception as e:
        print(f"[email] Error: {e}")


def send_trade_alert(trade: dict):
    action = trade.get("action", "TRADE")
    symbol = trade.get("symbol", "")
    color = "#00d4aa" if action == "BUY" else "#ff4560"
    icon = "🟢" if action == "BUY" else "🔴"

    reasoning = trade.get("reasoning", "")
    reasoning_preview = reasoning[:400] + "..." if len(reasoning) > 400 else reasoning

    subject = f"{icon} {action}: {symbol} — Alpha Trader"
    html = f"""
<html>
<body style="background:#0a0e1a;color:#c0caf5;font-family:monospace;padding:24px;max-width:640px">
  <h2 style="color:{color};margin-top:0">{icon} Trade Executed — {action} {symbol}</h2>
  <table style="width:100%;border-collapse:collapse;margin-bottom:20px">
    <tr style="background:#0d1321">
      <td style="padding:10px;border-bottom:1px solid #1e2a3a;color:#7a8296">Company</td>
      <td style="padding:10px;border-bottom:1px solid #1e2a3a"><b>{trade.get("company","")}</b></td>
    </tr>
    <tr>
      <td style="padding:10px;border-bottom:1px solid #1e2a3a;color:#7a8296">Action</td>
      <td style="padding:10px;border-bottom:1px solid #1e2a3a;color:{color}"><b>{action}</b></td>
    </tr>
    <tr style="background:#0d1321">
      <td style="padding:10px;border-bottom:1px solid #1e2a3a;color:#7a8296">Shares</td>
      <td style="padding:10px;border-bottom:1px solid #1e2a3a">{trade.get("shares","")}</td>
    </tr>
    <tr>
      <td style="padding:10px;border-bottom:1px solid #1e2a3a;color:#7a8296">Price</td>
      <td style="padding:10px;border-bottom:1px solid #1e2a3a">${trade.get("price","")}</td>
    </tr>
    <tr style="background:#0d1321">
      <td style="padding:10px;border-bottom:1px solid #1e2a3a;color:#7a8296">Total Value</td>
      <td style="padding:10px;border-bottom:1px solid #1e2a3a"><b>${trade.get("total_value",""):,}</b></td>
    </tr>
    <tr>
      <td style="padding:10px;border-bottom:1px solid #1e2a3a;color:#7a8296">Cash Remaining</td>
      <td style="padding:10px;border-bottom:1px solid #1e2a3a">${trade.get("cash_after",""):,}</td>
    </tr>
    <tr style="background:#0d1321">
      <td style="padding:10px;color:#7a8296">Time</td>
      <td style="padding:10px">{trade.get("timestamp","")}</td>
    </tr>
  </table>
  <h4 style="color:#7a8296;margin-bottom:6px">Reasoning</h4>
  <pre style="color:#c0caf5;background:#0d1321;padding:12px;white-space:pre-wrap;font-size:12px;border-left:3px solid {color}">{reasoning_preview}</pre>
  <p style="margin-top:20px">
    <a href="http://192.168.0.206:8000" style="color:#4361ee;text-decoration:none">
      View dashboard → http://192.168.0.206:8000
    </a>
  </p>
</body>
</html>"""
    _send(subject, html)


def send_morning_report(portfolio: dict):
    total = portfolio.get("total_portfolio_value", 0)
    pnl = portfolio.get("total_pnl", 0)
    pnl_pct = portfolio.get("total_pnl_pct", 0)
    cash = portfolio.get("cash", 0)
    holdings = portfolio.get("holdings", [])
    initial = portfolio.get("initial_capital", 50000)

    pnl_color = "#00d4aa" if pnl >= 0 else "#ff4560"
    pnl_sign = "+" if pnl >= 0 else ""
    date_str = datetime.utcnow().strftime("%A, %B %d %Y")

    rows = ""
    for h in holdings:
        day_color = "#00d4aa" if h.get("day_change_pct", 0) >= 0 else "#ff4560"
        p_color = "#00d4aa" if h.get("pnl", 0) >= 0 else "#ff4560"
        p_sign = "+" if h.get("pnl", 0) >= 0 else ""
        rows += f"""
    <tr>
      <td style="padding:8px;border-bottom:1px solid #1e2a3a"><b>{h["symbol"]}</b></td>
      <td style="padding:8px;border-bottom:1px solid #1e2a3a;color:#7a8296">{h["company"]}</td>
      <td style="padding:8px;border-bottom:1px solid #1e2a3a">${h["current_price"]:,.2f}</td>
      <td style="padding:8px;border-bottom:1px solid #1e2a3a;color:{day_color}">{h["day_change_pct"]:+.2f}%</td>
      <td style="padding:8px;border-bottom:1px solid #1e2a3a">${h["current_value"]:,.2f}</td>
      <td style="padding:8px;border-bottom:1px solid #1e2a3a;color:{p_color}">{p_sign}${h["pnl"]:,.2f}</td>
    </tr>"""

    subject = f"📊 Morning Report — Alpha Trader | ${total:,.2f}"
    html = f"""
<html>
<body style="background:#0a0e1a;color:#c0caf5;font-family:monospace;padding:24px;max-width:760px">
  <h2 style="color:#00d4aa;margin-top:0">📊 Alpha Trader — Morning Report</h2>
  <p style="color:#7a8296;margin-top:-10px">{date_str} (UTC)</p>

  <table style="width:100%;border-collapse:collapse;margin-bottom:24px">
    <tr style="background:#0d1321">
      <td style="padding:12px;font-size:14px;color:#7a8296">Portfolio Value</td>
      <td style="padding:12px;font-size:22px;color:#00d4aa"><b>${total:,.2f}</b></td>
    </tr>
    <tr>
      <td style="padding:12px;color:#7a8296">Total P&amp;L</td>
      <td style="padding:12px;color:{pnl_color}"><b>{pnl_sign}${pnl:,.2f} ({pnl_sign}{pnl_pct:.2f}%)</b></td>
    </tr>
    <tr style="background:#0d1321">
      <td style="padding:12px;color:#7a8296">Starting Capital</td>
      <td style="padding:12px">${initial:,.2f}</td>
    </tr>
    <tr>
      <td style="padding:12px;color:#7a8296">Cash Available</td>
      <td style="padding:12px">${cash:,.2f}</td>
    </tr>
    <tr style="background:#0d1321">
      <td style="padding:12px;color:#7a8296">Open Positions</td>
      <td style="padding:12px">{portfolio.get("num_positions", 0)}</td>
    </tr>
  </table>

  <h3 style="color:#c0caf5">Holdings</h3>
  <table style="width:100%;border-collapse:collapse;font-size:13px">
    <thead>
      <tr style="background:#0d1321;color:#7a8296">
        <th style="padding:8px;text-align:left">Symbol</th>
        <th style="padding:8px;text-align:left">Company</th>
        <th style="padding:8px;text-align:left">Price</th>
        <th style="padding:8px;text-align:left">Day</th>
        <th style="padding:8px;text-align:left">Value</th>
        <th style="padding:8px;text-align:left">P&amp;L</th>
      </tr>
    </thead>
    <tbody>{rows}</tbody>
  </table>

  <p style="margin-top:24px">
    <a href="http://192.168.0.206:8000" style="color:#4361ee;text-decoration:none">
      Open dashboard → http://192.168.0.206:8000
    </a>
  </p>
</body>
</html>"""
    _send(subject, html)
