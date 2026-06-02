# Alpha Trader Dashboard

AI-powered stock portfolio simulator that autonomously trades a $50,000 virtual portfolio across US, European, and Japanese markets.

**Live:** https://alpha-trader-dashboard.fly.dev

## What it does

- Runs a trading engine every 2 hours using Claude AI to analyze signals and make buy/sell decisions
- Tracks a 16-position portfolio across NVDA, MSFT, AMZN, SAP, LLY, ASML, and more
- Sends trade alerts and a daily morning report (6 AM UTC) via email
- Displays a live dashboard with portfolio performance, charts, risk metrics, and technical analysis

## Stack

- **Backend:** FastAPI + APScheduler + SQLAlchemy (SQLite)
- **AI:** Claude (Anthropic) for trade reasoning
- **Data:** yfinance for real-time prices
- **Charts:** Plotly
- **Deploy:** Fly.io (Singapore region, persistent volume)

## Running locally

1. Copy `.env.example` to `.env` and fill in your credentials
2. Run with Docker Compose:

```bash
docker compose up
```

Dashboard available at http://localhost:8000

## Environment variables

| Variable | Description |
|---|---|
| `EMAIL_FROM` | Gmail address to send alerts from |
| `EMAIL_PASSWORD` | Gmail app password |
| `EMAIL_TO` | Comma-separated recipient addresses |

## Deployment

Deployed on Fly.io. To deploy your own instance:

```bash
flyctl launch
flyctl secrets set EMAIL_FROM=you@gmail.com EMAIL_PASSWORD=xxxx EMAIL_TO=you@gmail.com
flyctl deploy
```
