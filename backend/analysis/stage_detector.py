import numpy as np
import pandas as pd

from backend.config import ERRATIC_CROSSINGS_MIN, ERRATIC_CROSSINGS_WINDOW
from backend.indicators.pivots import (
    Pivot,
    get_credible_mRs,
    get_credible_mrs,
    is_sequence_falling,
    is_sequence_rising,
)
from backend.indicators.train_tracks import TrainTracks


def _count_sma_crossings(close: pd.Series, sma20: pd.Series, window: int) -> int:
    """Count how many times price crosses SMA20 in the last `window` bars."""
    if len(close) < window + 1:
        return 0
    c = close.iloc[-window:].values
    s = sma20.iloc[-window:].values
    crossings = 0
    for i in range(1, len(c)):
        if np.isnan(c[i]) or np.isnan(s[i]) or np.isnan(c[i - 1]) or np.isnan(s[i - 1]):
            continue
        above_now = c[i] > s[i]
        above_prev = c[i - 1] > s[i - 1]
        if above_now != above_prev:
            crossings += 1
    return crossings


def classify_stage(
    df: pd.DataFrame,
    sma20: pd.Series,
    sma40: pd.Series,
    pivots: list[Pivot],
    train_tracks: TrainTracks,
) -> tuple[int, float]:
    """
    Returns (stage, confidence) where stage is 0–4 and confidence is 0.0–1.0.
    Uses Power 4 Method logic: sequential 1→2→3→4 cycle.
    """
    if len(df) < 50:
        return 0, 0.0

    close = df["Close"]
    dir20 = _get_direction(sma20)
    dir40 = _get_direction(sma40)

    crossings = _count_sma_crossings(close, sma20, ERRATIC_CROSSINGS_WINDOW)
    erratic = crossings >= ERRATIC_CROSSINGS_MIN

    credible_MRs = get_credible_mrs(pivots)
    credible_mRs = get_credible_mRs(pivots)

    # --- Stage 2: Bullish trend ---
    # Train tracks up + rising mRs (confirmed by 2nd MR break)
    if train_tracks.active and train_tracks.direction == "up":
        if len(credible_MRs) >= 2:
            rising_mRs = is_sequence_rising(credible_mRs, min_count=2) if len(credible_mRs) >= 2 else False
            confidence = 0.85 if rising_mRs else 0.70
            return 2, confidence
        elif len(credible_MRs) >= 1:
            # Partial confirmation (only 1st MR)
            return 2, 0.55

    # --- Stage 4: Bearish trend ---
    if train_tracks.active and train_tracks.direction == "down":
        if len(credible_mRs) >= 2:
            falling_MRs = is_sequence_falling(credible_MRs, min_count=2) if len(credible_MRs) >= 2 else False
            confidence = 0.85 if falling_MRs else 0.70
            return 4, confidence
        elif len(credible_mRs) >= 1:
            return 4, 0.55

    # --- Stage 1: Base/Accumulation ---
    sma20_flat = dir20 == "flat"
    if erratic and (sma20_flat or dir20 == "rising") and not train_tracks.active:
        if len(credible_MRs) >= 1:
            return 1, 0.65
        return 1, 0.40

    # --- Stage 3: Distribution ---
    if erratic and dir20 != "rising":
        if len(credible_mRs) >= 1:
            return 3, 0.65
        return 3, 0.40

    # Fallback heuristic when no pivots confirmed yet
    if dir20 == "rising" and dir40 == "rising":
        return 2, 0.35
    if dir20 == "falling" and dir40 == "falling":
        return 4, 0.35

    return 0, 0.0


def _get_direction(sma: pd.Series) -> str:
    from backend.indicators.moving_averages import detect_direction
    return detect_direction(sma)
