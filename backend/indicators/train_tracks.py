from dataclasses import dataclass
from typing import Literal

import numpy as np
import pandas as pd

from backend.config import TRAIN_TRACKS_LOOKBACK, TRAIN_TRACKS_MIN_SEPARATION
from backend.indicators.moving_averages import Direction, detect_direction


@dataclass
class TrainTracks:
    active: bool
    direction: Literal["up", "down", "none"]
    separation_pct: float


def detect_train_tracks(
    sma20: pd.Series,
    sma40: pd.Series,
    lookback: int = TRAIN_TRACKS_LOOKBACK,
) -> TrainTracks:
    """
    Vías del Tren: SMA20 and SMA40 move in the same non-flat direction
    and maintain minimum separation for the last `lookback` bars.
    """
    if len(sma20.dropna()) < lookback + 1 or len(sma40.dropna()) < lookback + 1:
        return TrainTracks(active=False, direction="none", separation_pct=0.0)

    dir20 = detect_direction(sma20, lookback)
    dir40 = detect_direction(sma40, lookback)

    v20 = sma20.iloc[-1]
    v40 = sma40.iloc[-1]
    if np.isnan(v20) or np.isnan(v40) or v40 == 0:
        return TrainTracks(active=False, direction="none", separation_pct=0.0)

    separation = abs(v20 - v40) / v40

    if dir20 == dir40 and dir20 != "flat" and separation >= TRAIN_TRACKS_MIN_SEPARATION:
        direction: Literal["up", "down"] = "up" if dir20 == "rising" else "down"
        return TrainTracks(active=True, direction=direction, separation_pct=float(separation))

    return TrainTracks(active=False, direction="none", separation_pct=float(separation))
