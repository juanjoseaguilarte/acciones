from typing import Literal

import numpy as np
import pandas as pd

from backend.config import (
    DIRECTION_LOOKBACK,
    DIRECTION_SLOPE_THRESHOLD,
    SMA_FAST,
    SMA_SLOW,
    SMA_TREND,
)

Direction = Literal["rising", "falling", "flat"]


def compute_sma(series: pd.Series, period: int) -> pd.Series:
    return series.rolling(window=period, min_periods=period).mean()


def detect_direction(sma: pd.Series, lookback: int = DIRECTION_LOOKBACK) -> Direction:
    """Normalized slope over `lookback` bars to determine SMA direction."""
    if len(sma.dropna()) < lookback + 1:
        return "flat"
    current = sma.iloc[-1]
    previous = sma.iloc[-(lookback + 1)]
    if previous == 0 or np.isnan(previous) or np.isnan(current):
        return "flat"
    slope = (current - previous) / previous / lookback
    if slope > DIRECTION_SLOPE_THRESHOLD:
        return "rising"
    if slope < -DIRECTION_SLOPE_THRESHOLD:
        return "falling"
    return "flat"


def compute_all_smas(df: pd.DataFrame) -> dict:
    """
    Returns {
        "sma20": Series, "sma40": Series, "sma200": Series,
        "dir20": Direction, "dir40": Direction, "dir200": Direction
    }
    """
    close = df["Close"]
    sma20 = compute_sma(close, SMA_FAST)
    sma40 = compute_sma(close, SMA_SLOW)
    sma200 = compute_sma(close, SMA_TREND)

    return {
        "sma20": sma20,
        "sma40": sma40,
        "sma200": sma200,
        "dir20": detect_direction(sma20),
        "dir40": detect_direction(sma40),
        "dir200": detect_direction(sma200),
    }
