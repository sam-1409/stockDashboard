# 📈 STOCKPULSE — Real-Time Stock Market Dashboard

A sleek, production-grade stock market dashboard built with **Streamlit**, **Plotly**, **yfinance**, and **Pandas**. Track live market data, run technical analysis, and compare multiple assets side-by-side.

---

## 🚀 Quick Start

### 1. Install Dependencies
```bash
pip install -r requirements.txt
```

### 2. Run the Dashboard
```bash
streamlit run app.py
```

Then open your browser to `http://localhost:8501`

---

## ✨ Features

### 📊 Live Price Data
- Real-time quotes via yfinance (Yahoo Finance)
- Candlestick charts with OHLCV data
- 8 selectable time periods: 1 Day → 5 Years
- Auto-refresh every 60 seconds (optional)

### 📉 Technical Indicators
| Indicator | Description |
|-----------|-------------|
| **SMA 20 / 50** | Simple Moving Averages |
| **Bollinger Bands** | 20-period ±2σ bands |
| **MACD** | 12/26/9 Moving Average Convergence Divergence |
| **RSI (14)** | Relative Strength Index with overbought/oversold zones |
| **ATR (14)** | Average True Range (volatility) |

### 💹 Multi-Asset Comparison
- Normalize and compare up to 6 tickers simultaneously
- Pre-loaded sector watchlists: Tech, Finance, Energy, Indices, Crypto
- Add custom tickers manually

### 📋 Fundamentals Panel
- **Valuation**: P/E, Forward P/E, EV/EBITDA, Price/Book, EPS
- **Growth & Margins**: Revenue, Gross/Op/Profit margins, Revenue & Earnings growth
- **Market Stats**: Beta, Dividend Yield, 52-week High/Low, Float Shares, Short %

### 🎨 Design
- Dark terminal aesthetic with neon accents
- Responsive two-column layout
- Interactive Plotly charts with hover tooltips

---

## 🗂 Project Structure
```
stock_dashboard/
├── app.py              # Main Streamlit application
├── requirements.txt    # Python dependencies
└── README.md           # This file
```

---

## ⚙️ Configuration

All controls live in the **sidebar**:

| Control | Options |
|---------|---------|
| Primary Ticker | Any valid symbol (AAPL, MSFT, BTC-USD, ^GSPC…) |
| Watchlist | Pre-built sector lists + custom input |
| Time Range | 1D / 5D / 1M / 3M / 6M / 1Y / 2Y / 5Y |
| Overlays | Bollinger Bands, SMA 20/50, Volume |
| Indicators | MACD, RSI, ATR |
| Auto-refresh | Toggle 60-second auto-refresh |

---

## 📡 Data Source

All market data is sourced from **Yahoo Finance** via the `yfinance` library. Data is cached for 60 seconds to avoid rate limits. For production use, consider a paid data provider (Alpha Vantage, Polygon.io, Tiingo).

---

## 🔮 Extending the Dashboard

### Add a new indicator (e.g. Stochastic)
```python
# In compute_indicators():
low14  = df["Low"].rolling(14).min()
high14 = df["High"].rolling(14).max()
df["%K"] = 100 * (df["Close"] - low14) / (high14 - low14)
df["%D"] = df["%K"].rolling(3).mean()
```

### Swap data provider
Replace `yfinance` calls in `fetch_stock_data()` / `fetch_quote()` with any REST API of your choice.

---

## 🧰 Tech Stack
- **Streamlit** — Web framework
- **Plotly** — Interactive charts
- **yfinance** — Market data
- **Pandas** — Data processing
- **NumPy** — Numerical computations

---