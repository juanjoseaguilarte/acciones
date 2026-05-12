import asyncio
import logging
import time
from datetime import datetime

import numpy as np
import pandas as pd

from backend.analysis.quality_scorer import compute_quality_score
from backend.analysis.stage_detector import classify_stage
from backend.config import (
    COMPANY_NAMES,
    OHLCV_BARS,
    SCAN_INTERVALS,
    SECTORS,
    STOCK_UNIVERSE,
    DEFAULT_TIMEFRAME,
)
from backend.data.fetcher import fetch_all_timeframes
from backend.indicators.moving_averages import compute_all_smas
from backend.indicators.pivots import find_pivots
from backend.indicators.train_tracks import detect_train_tracks
from backend.models.schemas import (
    OHLCVBar,
    PivotPoint,
    QualityScore,
    ScanResult,
    SMAStatus,
    StockSignal,
    TimeframeAnalysis,
    TrainTracksStatus,
)

logger = logging.getLogger(__name__)


def _df_to_ohlcv(df: pd.DataFrame, n: int = OHLCV_BARS) -> list[OHLCVBar]:
    df_tail = df.tail(n)
    bars = []
    for ts, row in df_tail.iterrows():
        try:
            if hasattr(ts, "timestamp"):
                t = int(ts.timestamp())
            else:
                t = int(pd.Timestamp(ts).timestamp())
            bars.append(
                OHLCVBar(
                    time=t,
                    open=float(row["Open"]),
                    high=float(row["High"]),
                    low=float(row["Low"]),
                    close=float(row["Close"]),
                    volume=float(row.get("Volume", 0)),
                )
            )
        except Exception:
            pass
    return bars


def _pivot_to_schema(p) -> PivotPoint:
    try:
        ts = int(p.timestamp.timestamp())
    except Exception:
        ts = 0
    return PivotPoint(timestamp=ts, price=p.price, kind=p.kind, credible=p.credible)


def _analyze_ticker_timeframe(
    ticker: str, tf: str, df: pd.DataFrame
) -> TimeframeAnalysis | None:
    try:
        if len(df) < 50:
            return None

        smas = compute_all_smas(df)
        sma20, sma40, sma200 = smas["sma20"], smas["sma40"], smas["sma200"]

        tt = detect_train_tracks(sma20, sma40)
        pivots = find_pivots(df, sma20)
        stage, confidence = classify_stage(df, sma20, sma40, pivots, tt)

        last_price = float(df["Close"].iloc[-1])
        sma20_val = float(sma20.iloc[-1]) if not np.isnan(sma20.iloc[-1]) else 0.0
        sma40_val = float(sma40.iloc[-1]) if not np.isnan(sma40.iloc[-1]) else 0.0
        sma200_val = float(sma200.iloc[-1]) if not np.isnan(sma200.iloc[-1]) else 0.0

        recent_pivots = [_pivot_to_schema(p) for p in pivots[-10:]]
        ohlcv = _df_to_ohlcv(df)

        return TimeframeAnalysis(
            timeframe=tf,
            sma20=SMAStatus(value=sma20_val, direction=smas["dir20"]),
            sma40=SMAStatus(value=sma40_val, direction=smas["dir40"]),
            sma200=SMAStatus(value=sma200_val, direction=smas["dir200"]),
            train_tracks=TrainTracksStatus(
                active=tt.active,
                direction=tt.direction,
                separation_pct=tt.separation_pct,
            ),
            pivots=recent_pivots,
            stage=stage,
            stage_confidence=confidence,
            last_price=last_price,
            ohlcv=ohlcv,
        )
    except Exception as e:
        logger.debug("Timeframe analysis failed for %s/%s: %s", ticker, tf, e)
        return None


def _analyze_ticker(
    ticker: str,
    raw: dict[str, dict[str, pd.DataFrame]],
) -> StockSignal | None:
    tf_analyses: dict[str, TimeframeAnalysis] = {}

    for tf in ("15m", "1h", "4h"):
        df = raw.get(tf, {}).get(ticker)
        if df is not None and not df.empty:
            result = _analyze_ticker_timeframe(ticker, tf, df)
            if result is not None:
                tf_analyses[tf] = result

    if not tf_analyses:
        return None

    # Primary timeframe for dominant stage
    primary = tf_analyses.get("1h") or tf_analyses.get("4h") or next(iter(tf_analyses.values()))
    dominant_stage = primary.stage
    if dominant_stage not in (2, 4):
        return None

    signal_type = "bullish" if dominant_stage == 2 else "bearish"
    quality = compute_quality_score(tf_analyses, signal_type)

    return StockSignal(
        ticker=ticker,
        company_name=COMPANY_NAMES.get(ticker, ticker),
        sector=SECTORS.get(ticker, "Unknown"),
        current_price=primary.last_price,
        signal_type=signal_type,
        dominant_stage=dominant_stage,
        quality_score=quality,
        timeframes=tf_analyses,
        last_updated=datetime.now(),
    )


async def run_scan(
    tickers: list[str] | None = None,
    force: bool = False,
    active_timeframe: str = DEFAULT_TIMEFRAME,
) -> ScanResult:
    if tickers is None:
        tickers = STOCK_UNIVERSE

    t0 = time.time()
    errors: list[str] = []

    raw = await fetch_all_timeframes(tickers=tickers, force=force)

    loop = asyncio.get_event_loop()
    signals: list[StockSignal] = []

    for ticker in tickers:
        try:
            signal = await loop.run_in_executor(None, _analyze_ticker, ticker, raw)
            if signal is not None:
                signals.append(signal)
        except Exception as e:
            logger.warning("Ticker %s failed: %s", ticker, e)
            errors.append(ticker)

    bullish = sorted(
        [s for s in signals if s.signal_type == "bullish"],
        key=lambda x: x.quality_score.total,
        reverse=True,
    )[:10]

    bearish = sorted(
        [s for s in signals if s.signal_type == "bearish"],
        key=lambda x: x.quality_score.total,
        reverse=True,
    )[:10]

    next_scan = SCAN_INTERVALS.get(active_timeframe, 300)

    return ScanResult(
        bullish=bullish,
        bearish=bearish,
        scanned_at=datetime.now(),
        total_scanned=len(tickers),
        scan_duration_seconds=round(time.time() - t0, 2),
        errors=errors,
        next_scan_in_seconds=next_scan,
    )
