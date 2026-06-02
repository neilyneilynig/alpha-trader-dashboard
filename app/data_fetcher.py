import yfinance as yf
import pandas as pd
import numpy as np
import time
from typing import Optional, Dict, List

_cache: Dict = {}
_cache_ttl: Dict = {}
CACHE_DURATION = 300  # 5-minute cache


def _valid(key: str) -> bool:
    return key in _cache_ttl and (time.time() - _cache_ttl[key]) < CACHE_DURATION


def _set(key: str, value):
    _cache[key] = value
    _cache_ttl[key] = time.time()


def get_current_price(symbol: str) -> Optional[float]:
    key = f"price_{symbol}"
    if _valid(key):
        return _cache[key]
    try:
        ticker = yf.Ticker(symbol)
        hist = ticker.history(period="2d", interval="1d")
        if not hist.empty:
            price = float(hist["Close"].iloc[-1])
            _set(key, price)
            return price
    except Exception as e:
        print(f"Price fetch error {symbol}: {e}")
    return None


def get_previous_close(symbol: str) -> Optional[float]:
    key = f"prev_{symbol}"
    if _valid(key):
        return _cache[key]
    try:
        ticker = yf.Ticker(symbol)
        hist = ticker.history(period="5d", interval="1d")
        if len(hist) >= 2:
            price = float(hist["Close"].iloc[-2])
            _set(key, price)
            return price
    except Exception as e:
        print(f"Prev close error {symbol}: {e}")
    return None


def get_historical_data(symbol: str, period: str = "1y") -> pd.DataFrame:
    key = f"hist_{symbol}_{period}"
    if _valid(key):
        return _cache[key]
    try:
        ticker = yf.Ticker(symbol)
        data = ticker.history(period=period)
        if not data.empty:
            _set(key, data)
            return data
    except Exception as e:
        print(f"History error {symbol}: {e}")
    return pd.DataFrame()


def get_info(symbol: str) -> dict:
    key = f"info_{symbol}"
    if _valid(key):
        return _cache[key]
    try:
        ticker = yf.Ticker(symbol)
        info = ticker.info
        result = {
            "name": info.get("longName", symbol),
            "sector": info.get("sector", "Unknown"),
            "market_cap": info.get("marketCap", 0),
            "pe_ratio": info.get("forwardPE") or info.get("trailingPE"),
            "dividend_yield": info.get("dividendYield", 0),
            "beta": info.get("beta", 1.0),
            "week52_high": info.get("fiftyTwoWeekHigh", 0),
            "week52_low": info.get("fiftyTwoWeekLow", 0),
            "analyst_target": info.get("targetMeanPrice", 0),
        }
        _set(key, result)
        return result
    except Exception as e:
        print(f"Info error {symbol}: {e}")
        return {}


def get_index_data() -> dict:
    indices = {
        "S&P 500": "^GSPC",
        "NASDAQ": "^IXIC",
        "DAX": "^GDAXI",
        "Nikkei 225": "^N225",
        "FTSE 100": "^FTSE",
        "CAC 40": "^FCHI",
    }
    data = {}
    for name, sym in indices.items():
        try:
            ticker = yf.Ticker(sym)
            hist = ticker.history(period="5d")
            if len(hist) >= 2:
                cur = float(hist["Close"].iloc[-1])
                prev = float(hist["Close"].iloc[-2])
                chg = ((cur - prev) / prev) * 100
                data[name] = {
                    "symbol": sym,
                    "price": round(cur, 2),
                    "change_pct": round(chg, 2),
                    "change": round(cur - prev, 2),
                }
        except Exception as e:
            print(f"Index error {name}: {e}")
    return data


def invalidate_cache():
    _cache.clear()
    _cache_ttl.clear()
