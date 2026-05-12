from typing import Literal

STOCK_UNIVERSE = [
    # Tech
    "AAPL", "MSFT", "GOOGL", "AMZN", "META", "NVDA", "TSLA", "AVGO", "ORCL", "AMD",
    # Financials
    "JPM", "BAC", "GS", "MS", "BLK", "V", "MA", "AXP", "C", "WFC",
    # Healthcare
    "JNJ", "UNH", "LLY", "ABBV", "MRK", "PFE", "TMO", "ABT", "AMGN", "GILD",
    # Consumer
    "WMT", "COST", "TGT", "MCD", "SBUX", "NKE", "HD", "LOW", "TJX", "PG",
    # Energy
    "XOM", "CVX", "COP", "SLB", "EOG", "OXY", "PSX", "VLO", "MPC", "HAL",
    # Industrials
    "CAT", "DE", "HON", "GE", "RTX", "LMT", "BA", "UPS", "FDX", "EMR",
    # ETFs
    "SPY", "QQQ", "IWM", "DIA", "XLF", "XLK", "XLE", "XLV", "XLI", "GLD",
    # Semis & Growth
    "SMCI", "MRVL", "MU", "INTC", "QCOM",
]

COMPANY_NAMES = {
    "AAPL": "Apple", "MSFT": "Microsoft", "GOOGL": "Alphabet", "AMZN": "Amazon",
    "META": "Meta", "NVDA": "NVIDIA", "TSLA": "Tesla", "AVGO": "Broadcom",
    "ORCL": "Oracle", "AMD": "AMD", "JPM": "JPMorgan", "BAC": "Bank of America",
    "GS": "Goldman Sachs", "MS": "Morgan Stanley", "BLK": "BlackRock",
    "V": "Visa", "MA": "Mastercard", "AXP": "Amex", "C": "Citigroup",
    "WFC": "Wells Fargo", "JNJ": "Johnson & Johnson", "UNH": "UnitedHealth",
    "LLY": "Eli Lilly", "ABBV": "AbbVie", "MRK": "Merck", "PFE": "Pfizer",
    "TMO": "Thermo Fisher", "ABT": "Abbott", "AMGN": "Amgen", "GILD": "Gilead",
    "WMT": "Walmart", "COST": "Costco", "TGT": "Target", "MCD": "McDonald's",
    "SBUX": "Starbucks", "NKE": "Nike", "HD": "Home Depot", "LOW": "Lowe's",
    "TJX": "TJX", "PG": "P&G", "XOM": "ExxonMobil", "CVX": "Chevron",
    "COP": "ConocoPhillips", "SLB": "SLB", "EOG": "EOG Resources",
    "OXY": "Occidental", "PSX": "Phillips 66", "VLO": "Valero", "MPC": "Marathon",
    "HAL": "Halliburton", "CAT": "Caterpillar", "DE": "Deere", "HON": "Honeywell",
    "GE": "GE Aerospace", "RTX": "RTX", "LMT": "Lockheed Martin", "BA": "Boeing",
    "UPS": "UPS", "FDX": "FedEx", "EMR": "Emerson", "SPY": "S&P 500 ETF",
    "QQQ": "Nasdaq 100 ETF", "IWM": "Russell 2000 ETF", "DIA": "Dow Jones ETF",
    "XLF": "Financials ETF", "XLK": "Technology ETF", "XLE": "Energy ETF",
    "XLV": "Healthcare ETF", "XLI": "Industrials ETF", "GLD": "Gold ETF",
    "SMCI": "Super Micro", "MRVL": "Marvell", "MU": "Micron",
    "INTC": "Intel", "QCOM": "Qualcomm",
}

SECTORS = {
    "AAPL": "Tech", "MSFT": "Tech", "GOOGL": "Tech", "AMZN": "Tech",
    "META": "Tech", "NVDA": "Tech", "TSLA": "Tech", "AVGO": "Tech",
    "ORCL": "Tech", "AMD": "Tech", "JPM": "Finance", "BAC": "Finance",
    "GS": "Finance", "MS": "Finance", "BLK": "Finance", "V": "Finance",
    "MA": "Finance", "AXP": "Finance", "C": "Finance", "WFC": "Finance",
    "JNJ": "Healthcare", "UNH": "Healthcare", "LLY": "Healthcare",
    "ABBV": "Healthcare", "MRK": "Healthcare", "PFE": "Healthcare",
    "TMO": "Healthcare", "ABT": "Healthcare", "AMGN": "Healthcare",
    "GILD": "Healthcare", "WMT": "Consumer", "COST": "Consumer",
    "TGT": "Consumer", "MCD": "Consumer", "SBUX": "Consumer",
    "NKE": "Consumer", "HD": "Consumer", "LOW": "Consumer",
    "TJX": "Consumer", "PG": "Consumer", "XOM": "Energy", "CVX": "Energy",
    "COP": "Energy", "SLB": "Energy", "EOG": "Energy", "OXY": "Energy",
    "PSX": "Energy", "VLO": "Energy", "MPC": "Energy", "HAL": "Energy",
    "CAT": "Industrial", "DE": "Industrial", "HON": "Industrial",
    "GE": "Industrial", "RTX": "Industrial", "LMT": "Industrial",
    "BA": "Industrial", "UPS": "Industrial", "FDX": "Industrial",
    "EMR": "Industrial", "SPY": "ETF", "QQQ": "ETF", "IWM": "ETF",
    "DIA": "ETF", "XLF": "ETF", "XLK": "ETF", "XLE": "ETF",
    "XLV": "ETF", "XLI": "ETF", "GLD": "ETF", "SMCI": "Tech",
    "MRVL": "Tech", "MU": "Tech", "INTC": "Tech", "QCOM": "Tech",
}

# SMA periods
SMA_FAST = 20
SMA_SLOW = 40
SMA_TREND = 200

# Direction detection
DIRECTION_SLOPE_THRESHOLD = 0.0005
DIRECTION_LOOKBACK = 5

# Train tracks
TRAIN_TRACKS_LOOKBACK = 10
TRAIN_TRACKS_MIN_SEPARATION = 0.003  # 0.3%

# Pivot 3+3
PIVOT_BARS = 3
PIVOT_CREDIBILITY_PCT = 0.04  # 4%

# Stage detection
ERRATIC_CROSSINGS_WINDOW = 20
ERRATIC_CROSSINGS_MIN = 3

# Scan intervals per timeframe (seconds)
SCAN_INTERVALS: dict[str, int] = {
    "15m": 300,   # 5 min
    "1h": 900,    # 15 min
    "4h": 1800,   # 30 min
}
DEFAULT_TIMEFRAME = "1h"

# Data periods per interval for yfinance
FETCH_PERIOD = {
    "15m": "5d",
    "1h": "60d",
}

# OHLCV bars to send to frontend
OHLCV_BARS = 80
