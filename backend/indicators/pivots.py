from dataclasses import dataclass
from typing import Literal

import numpy as np
import pandas as pd

from backend.config import PIVOT_BARS, PIVOT_CREDIBILITY_PCT


@dataclass
class Pivot:
    index: int          # integer position in dataframe
    timestamp: pd.Timestamp
    price: float
    kind: Literal["MR", "mR"]
    credible: bool


def find_pivots(df: pd.DataFrame, sma20: pd.Series) -> list[Pivot]:
    """
    Detect MR (Máximo Relevante) and mR (Mínimo Relevante) using the 3+3 rule.
    MR: bar whose HIGH has 3 strictly lower highs to the left AND 3 to the right.
    mR: bar whose LOW has 3 strictly higher lows to the left AND 3 to the right.
    Credibility filter: pivot within PIVOT_CREDIBILITY_PCT of SMA20 at that bar.
    """
    highs = df["High"].values
    lows = df["Low"].values
    sma20_vals = sma20.values
    n = len(df)
    pivots: list[Pivot] = []

    N = PIVOT_BARS

    for i in range(N, n - N):
        sma_val = sma20_vals[i]
        if np.isnan(sma_val):
            continue

        # Check MR: 3 lower highs to left and right
        h = highs[i]
        if not np.isnan(h):
            left_ok = all(highs[i - j] < h for j in range(1, N + 1))
            right_ok = all(highs[i + j] < h for j in range(1, N + 1))
            if left_ok and right_ok:
                distance = abs(h - sma_val) / sma_val if sma_val != 0 else 1.0
                pivots.append(
                    Pivot(
                        index=i,
                        timestamp=df.index[i],
                        price=float(h),
                        kind="MR",
                        credible=distance <= PIVOT_CREDIBILITY_PCT,
                    )
                )

        # Check mR: 3 higher lows to left and right
        lo = lows[i]
        if not np.isnan(lo):
            left_ok = all(lows[i - j] > lo for j in range(1, N + 1))
            right_ok = all(lows[i + j] > lo for j in range(1, N + 1))
            if left_ok and right_ok:
                distance = abs(lo - sma_val) / sma_val if sma_val != 0 else 1.0
                pivots.append(
                    Pivot(
                        index=i,
                        timestamp=df.index[i],
                        price=float(lo),
                        kind="mR",
                        credible=distance <= PIVOT_CREDIBILITY_PCT,
                    )
                )

    pivots.sort(key=lambda p: p.index)
    return pivots


def get_credible_mrs(pivots: list[Pivot]) -> list[Pivot]:
    return [p for p in pivots if p.kind == "MR" and p.credible]


def get_credible_mRs(pivots: list[Pivot]) -> list[Pivot]:
    return [p for p in pivots if p.kind == "mR" and p.credible]


def is_sequence_rising(pivots: list[Pivot], min_count: int = 2) -> bool:
    """True if the last `min_count` pivots form a rising sequence."""
    recent = pivots[-min_count:]
    if len(recent) < min_count:
        return False
    return all(recent[i].price < recent[i + 1].price for i in range(len(recent) - 1))


def is_sequence_falling(pivots: list[Pivot], min_count: int = 2) -> bool:
    """True if the last `min_count` pivots form a falling sequence."""
    recent = pivots[-min_count:]
    if len(recent) < min_count:
        return False
    return all(recent[i].price > recent[i + 1].price for i in range(len(recent) - 1))
