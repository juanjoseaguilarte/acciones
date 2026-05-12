import numpy as np

from backend.models.schemas import QualityScore, TimeframeAnalysis


def compute_quality_score(
    tf_analyses: dict[str, TimeframeAnalysis],
    signal_type: str,
) -> QualityScore:
    """
    Score 0–100 based on 4 criteria × 25 points each.
    Uses 1h as primary timeframe; cross-references all 3.
    """
    primary = tf_analyses.get("1h") or tf_analyses.get("4h") or next(iter(tf_analyses.values()))
    target_stage = 2 if signal_type == "bullish" else 4

    # 1. Train Tracks Clarity (0–25)
    tt = primary.train_tracks
    if tt.active:
        sep = tt.separation_pct
        train_score = min(25, int(sep / 0.01 * 25))
        train_score = max(10, train_score)  # at least 10 if active
    else:
        train_score = 0

    # 2. Smoothness Score (0–25)
    ohlcv = primary.ohlcv[-20:] if len(primary.ohlcv) >= 20 else primary.ohlcv
    if len(ohlcv) >= 2:
        if signal_type == "bullish":
            ordered = sum(1 for i in range(1, len(ohlcv)) if ohlcv[i].close > ohlcv[i - 1].close)
        else:
            ordered = sum(1 for i in range(1, len(ohlcv)) if ohlcv[i].close < ohlcv[i - 1].close)
        smoothness_score = int((ordered / len(ohlcv)) * 25)
    else:
        smoothness_score = 0

    # 3. Multi-Timeframe Alignment (0–25)
    matching = sum(
        1 for tf_a in tf_analyses.values() if tf_a.stage == target_stage
    )
    mtf_map = {0: 0, 1: 8, 2: 17, 3: 25}
    mtf_score = mtf_map.get(min(matching, 3), 0)

    # 4. SMA200 Position (0–25)
    price = primary.last_price
    sma200 = primary.sma200.value
    if sma200 and sma200 > 0:
        pct_diff = (price - sma200) / sma200
        if signal_type == "bullish":
            if pct_diff > 0:
                sma200_score = 25
            elif pct_diff > -0.02:
                sma200_score = 12
            else:
                sma200_score = 0
        else:
            if pct_diff < 0:
                sma200_score = 25
            elif pct_diff < 0.02:
                sma200_score = 12
            else:
                sma200_score = 0
    else:
        sma200_score = 0

    total = train_score + smoothness_score + mtf_score + sma200_score

    return QualityScore(
        total=total,
        train_tracks_score=train_score,
        smoothness_score=smoothness_score,
        mtf_alignment_score=mtf_score,
        sma200_score=sma200_score,
    )
