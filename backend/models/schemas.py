from datetime import datetime
from typing import Literal

from pydantic import BaseModel


class OHLCVBar(BaseModel):
    time: int       # unix timestamp seconds
    open: float
    high: float
    low: float
    close: float
    volume: float


class SMAStatus(BaseModel):
    value: float
    direction: Literal["rising", "falling", "flat"]


class TrainTracksStatus(BaseModel):
    active: bool
    direction: Literal["up", "down", "none"]
    separation_pct: float


class PivotPoint(BaseModel):
    timestamp: int      # unix timestamp
    price: float
    kind: Literal["MR", "mR"]
    credible: bool


class TimeframeAnalysis(BaseModel):
    timeframe: Literal["15m", "1h", "4h"]
    sma20: SMAStatus
    sma40: SMAStatus
    sma200: SMAStatus
    train_tracks: TrainTracksStatus
    pivots: list[PivotPoint]
    stage: int                  # 0–4; 0 = undefined
    stage_confidence: float     # 0.0–1.0
    last_price: float
    ohlcv: list[OHLCVBar]


class QualityScore(BaseModel):
    total: int
    train_tracks_score: int
    smoothness_score: int
    mtf_alignment_score: int
    sma200_score: int


class StockSignal(BaseModel):
    ticker: str
    company_name: str
    sector: str
    current_price: float
    signal_type: Literal["bullish", "bearish"]
    dominant_stage: int
    quality_score: QualityScore
    timeframes: dict[str, TimeframeAnalysis]
    last_updated: datetime


class ScanResult(BaseModel):
    bullish: list[StockSignal]
    bearish: list[StockSignal]
    scanned_at: datetime
    total_scanned: int
    scan_duration_seconds: float
    errors: list[str]
    next_scan_in_seconds: int
