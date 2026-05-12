import asyncio
import logging
from concurrent.futures import ThreadPoolExecutor

import pandas as pd
import yfinance as yf

from backend.config import FETCH_PERIOD, STOCK_UNIVERSE
from backend.data.cache import raw_data_cache

logger = logging.getLogger(__name__)

_executor = ThreadPoolExecutor(max_workers=4)


def _download_sync(tickers: list[str], period: str, interval: str) -> dict[str, pd.DataFrame]:
    """Synchronous yfinance batch download."""
    ticker_str = " ".join(tickers)
    try:
        raw = yf.download(
            tickers=ticker_str,
            period=period,
            interval=interval,
            group_by="ticker",
            auto_adjust=True,
            progress=False,
            threads=True,
        )
    except Exception as e:
        logger.error("yfinance download failed for interval=%s: %s", interval, e)
        return {}

    result: dict[str, pd.DataFrame] = {}
    for ticker in tickers:
        try:
            if len(tickers) == 1:
                df = raw.copy()
            else:
                df = raw[ticker].copy()
            df = df.dropna(how="all")
            if len(df) >= 10:
                result[ticker] = df
        except Exception:
            pass
    return result


def _resample_to_4h(df_1h: pd.DataFrame) -> pd.DataFrame:
    """Resample 1h OHLCV to 4h bars anchored at 09:30 ET."""
    if df_1h.empty:
        return df_1h

    try:
        idx = df_1h.index
        if idx.tz is None:
            idx = idx.tz_localize("UTC")
        idx_et = idx.tz_convert("America/New_York")
        df = df_1h.copy()
        df.index = idx_et

        df_4h = df.resample("4h", origin="09:30").agg(
            {
                "Open": "first",
                "High": "max",
                "Low": "min",
                "Close": "last",
                "Volume": "sum",
            }
        ).dropna(how="all")
        return df_4h
    except Exception as e:
        logger.warning("4h resample failed: %s", e)
        return df_1h


async def fetch_all_timeframes(
    tickers: list[str] | None = None,
    force: bool = False,
) -> dict[str, dict[str, pd.DataFrame]]:
    """
    Returns {"15m": {ticker: df}, "1h": {ticker: df}, "4h": {ticker: df}}.
    Results are cached for 15 minutes.
    """
    if tickers is None:
        tickers = STOCK_UNIVERSE

    cache_key = "raw_all"
    if not force and not raw_data_cache.is_stale(cache_key):
        return raw_data_cache.get(cache_key)

    loop = asyncio.get_event_loop()

    raw_15m, raw_1h = await asyncio.gather(
        loop.run_in_executor(_executor, _download_sync, tickers, FETCH_PERIOD["15m"], "15m"),
        loop.run_in_executor(_executor, _download_sync, tickers, FETCH_PERIOD["1h"], "1h"),
    )

    result: dict[str, dict[str, pd.DataFrame]] = {"15m": raw_15m, "1h": raw_1h, "4h": {}}
    for ticker, df_1h in raw_1h.items():
        df_4h = _resample_to_4h(df_1h)
        if len(df_4h) >= 10:
            result["4h"][ticker] = df_4h

    raw_data_cache.set(cache_key, result)
    logger.info(
        "Data fetched: 15m=%d, 1h=%d, 4h=%d tickers",
        len(result["15m"]),
        len(result["1h"]),
        len(result["4h"]),
    )
    return result
