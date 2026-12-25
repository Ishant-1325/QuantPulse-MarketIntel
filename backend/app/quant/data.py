"""Market data ingestion, MultiIndex flattening, cross-asset alignment, and caching."""

from __future__ import annotations

import hashlib
import json
import logging
import os
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import yfinance as yf

logger = logging.getLogger(__name__)

ROOT_DIR = Path(__file__).resolve().parents[3]
CACHE_DIR = Path(os.getenv("QUANTPULSE_CACHE_DIR", ROOT_DIR / "data_cache"))
CACHE_DIR.mkdir(parents=True, exist_ok=True)

DEFAULT_TTL_SECONDS = int(os.getenv("QUANTPULSE_CACHE_TTL", 4 * 3600))
META_TTL_SECONDS = int(os.getenv("QUANTPULSE_META_TTL", 24 * 3600))


@dataclass(frozen=True)
class MarketProfile:
    market: str
    currency: str
    currency_symbol: str
    benchmark_ticker: str
    benchmark_name: str
    breadth_ticker: str
    breadth_name: str
    vol_ticker: str
    vol_name: str
    fx_ticker: str
    fx_name: str
    default_commission_bps: float
    default_slippage_bps: float
    default_tax_bps: float


NIFTY_UNIVERSE: list[dict[str, str]] = [
    {"ticker": "TCS.NS", "name": "Tata Consultancy Services", "sector": "IT Services", "market": "NSE", "sector_index": "^CNXIT"},
    {"ticker": "INFY.NS", "name": "Infosys Limited", "sector": "IT Services", "market": "NSE", "sector_index": "^CNXIT"},
    {"ticker": "WIPRO.NS", "name": "Wipro Limited", "sector": "IT Services", "market": "NSE", "sector_index": "^CNXIT"},
    {"ticker": "HCLTECH.NS", "name": "HCL Technologies", "sector": "IT Services", "market": "NSE", "sector_index": "^CNXIT"},
    {"ticker": "TECHM.NS", "name": "Tech Mahindra", "sector": "IT Services", "market": "NSE", "sector_index": "^CNXIT"},
    {"ticker": "RELIANCE.NS", "name": "Reliance Industries", "sector": "Energy & Retail", "market": "NSE", "sector_index": "^NSEI"},
    {"ticker": "HDFCBANK.NS", "name": "HDFC Bank", "sector": "Banking", "market": "NSE", "sector_index": "^NSEBANK"},
    {"ticker": "ICICIBANK.NS", "name": "ICICI Bank", "sector": "Banking", "market": "NSE", "sector_index": "^NSEBANK"},
    {"ticker": "SBIN.NS", "name": "State Bank of India", "sector": "Banking", "market": "NSE", "sector_index": "^NSEBANK"},
    {"ticker": "KOTAKBANK.NS", "name": "Kotak Mahindra Bank", "sector": "Banking", "market": "NSE", "sector_index": "^NSEBANK"},
    {"ticker": "AXISBANK.NS", "name": "Axis Bank", "sector": "Banking", "market": "NSE", "sector_index": "^NSEBANK"},
    {"ticker": "BAJFINANCE.NS", "name": "Bajaj Finance", "sector": "Financial Services", "market": "NSE", "sector_index": "^NSEBANK"},
    {"ticker": "BHARTIARTL.NS", "name": "Bharti Airtel", "sector": "Telecom", "market": "NSE", "sector_index": "^NSEI"},
    {"ticker": "ITC.NS", "name": "ITC Limited", "sector": "FMCG", "market": "NSE", "sector_index": "^NSEI"},
    {"ticker": "HINDUNILVR.NS", "name": "Hindustan Unilever", "sector": "FMCG", "market": "NSE", "sector_index": "^NSEI"},
    {"ticker": "LT.NS", "name": "Larsen & Toubro", "sector": "Infrastructure", "market": "NSE", "sector_index": "^NSEI"},
    {"ticker": "MARUTI.NS", "name": "Maruti Suzuki India", "sector": "Automobiles", "market": "NSE", "sector_index": "^NSEI"},
    {"ticker": "TATAMOTORS.NS", "name": "Tata Motors", "sector": "Automobiles", "market": "NSE", "sector_index": "^NSEI"},
    {"ticker": "M&M.NS", "name": "Mahindra & Mahindra", "sector": "Automobiles", "market": "NSE", "sector_index": "^NSEI"},
    {"ticker": "SUNPHARMA.NS", "name": "Sun Pharmaceutical", "sector": "Healthcare", "market": "NSE", "sector_index": "^NSEI"},
    {"ticker": "TITAN.NS", "name": "Titan Company", "sector": "Consumer Goods", "market": "NSE", "sector_index": "^NSEI"},
    {"ticker": "TATASTEEL.NS", "name": "Tata Steel", "sector": "Metals & Mining", "market": "NSE", "sector_index": "^NSEI"},
    {"ticker": "ONGC.NS", "name": "Oil & Natural Gas Corp.", "sector": "Energy", "market": "NSE", "sector_index": "^NSEI"},
    {"ticker": "NTPC.NS", "name": "NTPC Limited", "sector": "Utilities", "market": "NSE", "sector_index": "^NSEI"},
    {"ticker": "ASIANPAINT.NS", "name": "Asian Paints", "sector": "Consumer Goods", "market": "NSE", "sector_index": "^NSEI"},
]

US_UNIVERSE: list[dict[str, str]] = [
    {"ticker": "AAPL", "name": "Apple Inc.", "sector": "Technology", "market": "NASDAQ", "sector_index": "XLK"},
    {"ticker": "MSFT", "name": "Microsoft Corp.", "sector": "Technology", "market": "NASDAQ", "sector_index": "XLK"},
    {"ticker": "NVDA", "name": "NVIDIA Corp.", "sector": "Semiconductors", "market": "NASDAQ", "sector_index": "XLK"},
    {"ticker": "GOOGL", "name": "Alphabet Inc.", "sector": "Communication", "market": "NASDAQ", "sector_index": "QQQ"},
    {"ticker": "AMZN", "name": "Amazon.com Inc.", "sector": "Consumer", "market": "NASDAQ", "sector_index": "QQQ"},
    {"ticker": "META", "name": "Meta Platforms", "sector": "Communication", "market": "NASDAQ", "sector_index": "QQQ"},
    {"ticker": "TSLA", "name": "Tesla Inc.", "sector": "Automotive / AI", "market": "NASDAQ", "sector_index": "QQQ"},
    {"ticker": "AVGO", "name": "Broadcom Inc.", "sector": "Semiconductors", "market": "NASDAQ", "sector_index": "XLK"},
    {"ticker": "AMD", "name": "Advanced Micro Devices", "sector": "Semiconductors", "market": "NASDAQ", "sector_index": "XLK"},
    {"ticker": "NFLX", "name": "Netflix Inc.", "sector": "Communication", "market": "NASDAQ", "sector_index": "QQQ"},
    {"ticker": "ORCL", "name": "Oracle Corp.", "sector": "Technology", "market": "NYSE", "sector_index": "XLK"},
    {"ticker": "CRM", "name": "Salesforce Inc.", "sector": "Technology", "market": "NYSE", "sector_index": "XLK"},
    {"ticker": "JPM", "name": "JPMorgan Chase", "sector": "Financials", "market": "NYSE", "sector_index": "XLF"},
    {"ticker": "GS", "name": "Goldman Sachs", "sector": "Financials", "market": "NYSE", "sector_index": "XLF"},
    {"ticker": "V", "name": "Visa Inc.", "sector": "Financials", "market": "NYSE", "sector_index": "XLF"},
    {"ticker": "LLY", "name": "Eli Lilly and Co.", "sector": "Healthcare", "market": "NYSE", "sector_index": "XLV"},
    {"ticker": "UNH", "name": "UnitedHealth Group", "sector": "Healthcare", "market": "NYSE", "sector_index": "XLV"},
    {"ticker": "XOM", "name": "Exxon Mobil Corp.", "sector": "Energy", "market": "NYSE", "sector_index": "XLE"},
    {"ticker": "COST", "name": "Costco Wholesale", "sector": "Consumer", "market": "NASDAQ", "sector_index": "^GSPC"},
    {"ticker": "WMT", "name": "Walmart Inc.", "sector": "Consumer", "market": "NYSE", "sector_index": "^GSPC"},
    {"ticker": "SPY", "name": "SPDR S&P 500 ETF", "sector": "ETF / Index", "market": "NYSE", "sector_index": "^GSPC"},
    {"ticker": "QQQ", "name": "Invesco QQQ Trust", "sector": "ETF / Tech", "market": "NASDAQ", "sector_index": "XLK"},
    {"ticker": "GLD", "name": "SPDR Gold Shares", "sector": "Commodity ETF", "market": "NYSE", "sector_index": "^GSPC"},
]

INDEX_UNIVERSE: list[dict[str, str]] = [
    {"ticker": "^NSEI", "name": "NIFTY 50 Index", "sector": "Index", "market": "NSE", "sector_index": "^BSESN"},
    {"ticker": "^BSESN", "name": "BSE Sensex Index", "sector": "Index", "market": "BSE", "sector_index": "^NSEI"},
    {"ticker": "^NSEBANK", "name": "NIFTY Bank Index", "sector": "Sector Index", "market": "NSE", "sector_index": "^NSEI"},
    {"ticker": "^CNXIT", "name": "NIFTY IT Index", "sector": "Sector Index", "market": "NSE", "sector_index": "^NSEI"},
    {"ticker": "^GSPC", "name": "S&P 500 Index", "sector": "Index", "market": "US", "sector_index": "QQQ"},
]

UNIVERSES: dict[str, dict[str, Any]] = {
    "nifty_leaders": {
        "label": "NSE NIFTY Leaders",
        "description": "25 liquid Indian large-cap equities on NSE",
        "tickers": NIFTY_UNIVERSE,
    },
    "us_megacap": {
        "label": "US Mega-Cap & ETFs",
        "description": "23 flagship US equities, financials, energy, healthcare & ETFs",
        "tickers": US_UNIVERSE,
    },
    "indices": {
        "label": "Global Indices",
        "description": "Major Indian & US benchmark and sector indices",
        "tickers": INDEX_UNIVERSE,
    },
}

ALL_KNOWN_TICKERS: dict[str, dict[str, str]] = {
    item["ticker"]: item for item in (NIFTY_UNIVERSE + US_UNIVERSE + INDEX_UNIVERSE)
}


def get_sector_index_ticker(ticker: str) -> str:
    t = ticker.upper().strip()
    known = ALL_KNOWN_TICKERS.get(t)
    if known and known.get("sector_index"):
        return known["sector_index"]
    if t.endswith(".NS") or t.endswith(".BO"):
        return "^NSEI"
    return "^GSPC"


def get_market_profile(ticker: str) -> MarketProfile:
    t = ticker.upper().strip()
    if t.endswith(".NS") or t.endswith(".BO") or t in {"^NSEI", "^BSESN", "^NSEBANK", "^CNXIT"}:
        return MarketProfile(
            market="NSE / India",
            currency="INR",
            currency_symbol="₹",
            benchmark_ticker="^NSEI",
            benchmark_name="NIFTY 50",
            breadth_ticker="^BSESN",
            breadth_name="BSE Sensex",
            vol_ticker="^INDIAVIX",
            vol_name="India VIX",
            fx_ticker="INR=X",
            fx_name="USD/INR",
            default_commission_bps=3.0,
            default_slippage_bps=4.0,
            default_tax_bps=10.0,  # STT + exchange/stamp approximation on delivery side
        )
    return MarketProfile(
        market="US Equities",
        currency="USD",
        currency_symbol="$",
        benchmark_ticker="^GSPC",
        benchmark_name="S&P 500",
        breadth_ticker="QQQ",
        breadth_name="NASDAQ 100",
        vol_ticker="^VIX",
        vol_name="CBOE VIX",
        fx_ticker="DX-Y.NYB",
        fx_name="US Dollar Index",
        default_commission_bps=1.0,
        default_slippage_bps=2.5,
        default_tax_bps=0.5,
    )


def flatten_ohlcv(df: pd.DataFrame) -> pd.DataFrame:
    """Normalize yfinance output (including MultiIndex columns in yfinance >=0.2.50)."""
    if df is None or df.empty:
        return pd.DataFrame()

    out = df.copy()
    if isinstance(out.columns, pd.MultiIndex):
        # yfinance returns (Price, Ticker) levels; take Price level.
        lvl0 = [str(c) for c in out.columns.get_level_values(0)]
        expected = {"Open", "High", "Low", "Close", "Adj Close", "Volume"}
        if any(x in expected for x in lvl0):
            out.columns = out.columns.get_level_values(0)
        else:
            out.columns = out.columns.get_level_values(-1)

    # Deduplicate any repeated column names
    out = out.loc[:, ~out.columns.duplicated()].copy()

    # Standardize capitalization
    col_map = {c: str(c).strip().title() for c in out.columns}
    out = out.rename(columns=col_map)

    # Prefer adjusted close if Close is missing
    if "Close" not in out.columns and "Adj Close" in out.columns:
        out["Close"] = out["Adj Close"]

    required = ["Open", "High", "Low", "Close", "Volume"]
    for col in required:
        if col not in out.columns:
            if col == "Volume":
                out[col] = 0.0
            else:
                raise ValueError(f"Missing required OHLCV column '{col}' in market data.")

    out = out[required].copy()
    out.index = pd.to_datetime(out.index)
    if out.index.tz is not None:
        out.index = out.index.tz_localize(None)
    out.index = out.index.normalize()
    out.index.name = "Date"

    out = out[~out.index.duplicated(keep="last")].sort_index()
    for col in required:
        out[col] = pd.to_numeric(out[col], errors="coerce")

    out = out.dropna(subset=["Open", "High", "Low", "Close"])
    out = out[out["Close"] > 0]
    out["Volume"] = out["Volume"].fillna(0.0).clip(lower=0.0)
    return out.astype(np.float64)


def _cache_key(prefix: str, *parts: str) -> Path:
    raw = "|".join(parts)
    digest = hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]
    safe = "".join(ch if ch.isalnum() or ch in "._-" else "_" for ch in parts[0])
    return CACHE_DIR / f"{prefix}_{safe}_{digest}.parquet"


def _meta_cache_path(ticker: str) -> Path:
    safe = "".join(ch if ch.isalnum() or ch in "._-" else "_" for ch in ticker.upper())
    return CACHE_DIR / f"meta_{safe}.json"


def _is_fresh(path: Path, ttl_seconds: int) -> bool:
    if not path.exists():
        return False
    return (time.time() - path.stat().st_mtime) < ttl_seconds


def load_legacy_csv_fallback(ticker: str) -> pd.DataFrame | None:
    """Fallback to local bundled dataset CSV if offline for TCS.NS."""
    if ticker.upper() != "TCS.NS":
        return None
    candidates = [
        ROOT_DIR / "datasets" / "TCS.NS_dataset.csv",
        ROOT_DIR / "outputs" / "TCS.NS_dataset.csv",
    ]
    for path in candidates:
        if path.exists():
            try:
                raw = pd.read_csv(path, header=[0, 1], index_col=0)
                df = flatten_ohlcv(raw)
                if not df.empty:
                    logger.warning("Loaded legacy fallback CSV for %s from %s", ticker, path)
                    return df
            except Exception:
                continue
    return None


def fetch_ohlcv(
    ticker: str,
    period: str = "5y",
    interval: str = "1d",
    force_refresh: bool = False,
) -> pd.DataFrame:
    """Fetch dividend/split-adjusted daily OHLCV with local parquet cache."""
    ticker = ticker.upper().strip()
    cache_path = _cache_key("ohlcv", ticker, period, interval)

    if not force_refresh and _is_fresh(cache_path, DEFAULT_TTL_SECONDS):
        try:
            df = pd.read_parquet(cache_path)
            if not df.empty:
                return df
        except Exception as exc:
            logger.warning("Cache read failed for %s: %s", ticker, exc)

    try:
        raw = yf.download(
            ticker,
            period=period,
            interval=interval,
            auto_adjust=True,
            progress=False,
            threads=False,
        )
        df = flatten_ohlcv(raw)
        if not df.empty:
            try:
                df.to_parquet(cache_path)
            except Exception as exc:
                logger.warning("Cache write failed for %s: %s", ticker, exc)
            return df
    except Exception as exc:
        logger.warning("yfinance download failed for %s (%s): %s", ticker, period, exc)

    # Fallback to stale cache if live network fails
    if cache_path.exists():
        try:
            df = pd.read_parquet(cache_path)
            if not df.empty:
                logger.warning("Using stale cached data for %s", ticker)
                return df
        except Exception:
            pass

    legacy = load_legacy_csv_fallback(ticker)
    if legacy is not None:
        return legacy

    raise ValueError(f"No market data available for ticker '{ticker}' (period={period}).")


def _safe_fetch_close(symbol: str, period: str, target_index: pd.DatetimeIndex, force_refresh: bool = False) -> pd.Series:
    """Download auxiliary macro/sector close series with strictly causal forward-fill alignment."""
    try:
        aux_df = fetch_ohlcv(symbol, period=period, force_refresh=force_refresh)
        if aux_df is not None and not aux_df.empty:
            return aux_df["Close"].reindex(target_index, method="ffill")
    except Exception as exc:
        logger.warning("Auxiliary series %s unavailable: %s", symbol, exc)
    return pd.Series(np.nan, index=target_index, dtype=np.float64)


def fetch_market_bundle(
    ticker: str,
    period: str = "5y",
    force_refresh: bool = False,
) -> dict[str, Any]:
    """Fetch target equity + causally aligned benchmark, volatility, sector & macro series."""
    ticker = ticker.upper().strip()
    profile = get_market_profile(ticker)
    df = fetch_ohlcv(ticker, period=period, force_refresh=force_refresh)

    sector_ticker = get_sector_index_ticker(ticker)
    # Strictly causal alignment (.ffill() ONLY, never .bfill()!)
    bench_close = _safe_fetch_close(profile.benchmark_ticker, period, df.index, force_refresh)
    vol_close = _safe_fetch_close(profile.vol_ticker, period, df.index, force_refresh)
    fx_close = _safe_fetch_close(profile.fx_ticker, period, df.index, force_refresh)
    crude_close = _safe_fetch_close("CL=F", period, df.index, force_refresh)
    yield_close = _safe_fetch_close("^TNX", period, df.index, force_refresh)
    breadth_close = _safe_fetch_close(profile.breadth_ticker, period, df.index, force_refresh)
    sector_close = (
        bench_close
        if sector_ticker == profile.benchmark_ticker
        else _safe_fetch_close(sector_ticker, period, df.index, force_refresh)
    )

    macro_series = {
        "fx_close": fx_close,
        "crude_close": crude_close,
        "yield_close": yield_close,
        "breadth_close": breadth_close,
        "sector_close": sector_close,
    }

    metadata = fetch_ticker_metadata(ticker, df=df, force_refresh=force_refresh)

    return {
        "ticker": ticker,
        "period": period,
        "profile": profile,
        "ohlcv": df,
        "benchmark_close": bench_close,
        "vol_close": vol_close,
        "macro_series": macro_series,
        "sector_ticker": sector_ticker,
        "metadata": metadata,
    }


def fetch_market_overview_pulse() -> list[dict[str, Any]]:
    """Lightweight market strip quotes for landing page & overview dashboard."""
    items = [
        {"ticker": "^NSEI", "label": "NIFTY 50", "unit": ""},
        {"ticker": "^BSESN", "label": "Sensex", "unit": ""},
        {"ticker": "^INDIAVIX", "label": "India VIX", "unit": ""},
        {"ticker": "^GSPC", "label": "S&P 500", "unit": ""},
        {"ticker": "^VIX", "label": "CBOE VIX", "unit": ""},
        {"ticker": "INR=X", "label": "USD / INR", "unit": "₹"},
        {"ticker": "CL=F", "label": "WTI Crude", "unit": "$"},
        {"ticker": "^TNX", "label": "US 10Y Yield", "unit": "%"},
    ]
    out: list[dict[str, Any]] = []
    for item in items:
        try:
            df = fetch_ohlcv(item["ticker"], period="1mo")
            if len(df) >= 2:
                last = float(df["Close"].iloc[-1])
                prev = float(df["Close"].iloc[-2])
                chg_pct = ((last / prev) - 1.0) * 100.0
                out.append({
                    **item,
                    "price": round(last, 2),
                    "change_pct": round(chg_pct, 2),
                    "as_of": str(df.index[-1].date()),
                    "sparkline": [round(float(x), 2) for x in df["Close"].iloc[-14:].to_numpy()],
                })
        except Exception as exc:
            logger.warning("Overview pulse skip %s: %s", item["ticker"], exc)
    return out


def fetch_ticker_metadata(
    ticker: str,
    df: pd.DataFrame | None = None,
    force_refresh: bool = False,
) -> dict[str, Any]:
    """Retrieve ticker fundamentals and descriptive metadata safely."""
    ticker = ticker.upper().strip()
    profile = get_market_profile(ticker)
    meta_path = _meta_cache_path(ticker)

    if not force_refresh and _is_fresh(meta_path, META_TTL_SECONDS):
        try:
            return json.loads(meta_path.read_text(encoding="utf-8"))
        except Exception:
            pass

    known = ALL_KNOWN_TICKERS.get(ticker, {})
    meta: dict[str, Any] = {
        "ticker": ticker,
        "name": known.get("name", ticker),
        "sector": known.get("sector", "Equities"),
        "industry": known.get("sector", "Equities"),
        "exchange": known.get("market", profile.market),
        "currency": profile.currency,
        "currency_symbol": profile.currency_symbol,
        "market_cap": None,
        "pe_ratio": None,
        "forward_pe": None,
        "pb_ratio": None,
        "dividend_yield": None,
        "beta": None,
        "fifty_two_week_high": None,
        "fifty_two_week_low": None,
        "summary": "",
    }

    try:
        info = yf.Ticker(ticker).info or {}
        if info:
            meta["name"] = info.get("shortName") or info.get("longName") or meta["name"]
            meta["sector"] = info.get("sector") or meta["sector"]
            meta["industry"] = info.get("industry") or meta["industry"]
            meta["exchange"] = info.get("exchange") or meta["exchange"]
            meta["currency"] = info.get("currency") or meta["currency"]
            meta["market_cap"] = _safe_num(info.get("marketCap"))
            meta["pe_ratio"] = _safe_num(info.get("trailingPE"))
            meta["forward_pe"] = _safe_num(info.get("forwardPE"))
            meta["pb_ratio"] = _safe_num(info.get("priceToBook"))
            dy = _safe_num(info.get("dividendYield"))
            meta["dividend_yield"] = dy * 100.0 if (dy is not None and dy < 0.25) else dy
            meta["beta"] = _safe_num(info.get("beta"))
            meta["fifty_two_week_high"] = _safe_num(info.get("fiftyTwoWeekHigh"))
            meta["fifty_two_week_low"] = _safe_num(info.get("fiftyTwoWeekLow"))
            summary = info.get("longBusinessSummary") or ""
            meta["summary"] = summary[:420] + ("…" if len(summary) > 420 else "")
    except Exception as exc:
        logger.warning("Metadata lookup failed for %s: %s", ticker, exc)

    if df is not None and len(df) >= 20:
        tail_252 = df.iloc[-min(len(df), 252):]
        if meta["fifty_two_week_high"] is None:
            meta["fifty_two_week_high"] = float(tail_252["High"].max())
        if meta["fifty_two_week_low"] is None:
            meta["fifty_two_week_low"] = float(tail_252["Low"].min())

    try:
        meta_path.write_text(json.dumps(meta, indent=2), encoding="utf-8")
    except Exception:
        pass
    return meta


def _safe_num(val: Any) -> float | None:
    try:
        if val is None:
            return None
        f = float(val)
        if np.isnan(f) or np.isinf(f):
            return None
        return f
    except (TypeError, ValueError):
        return None
