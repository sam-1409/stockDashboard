"""
STOCKPULSE — Real-Time Stock Market Dashboard
Fetches live data via yfinance. Falls back to realistic simulation when blocked.
"""
import streamlit as st
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import numpy as np
from datetime import datetime
import time
import hashlib

try:
    import yfinance as yf
    YFINANCE_AVAILABLE = True
except ImportError:
    YFINANCE_AVAILABLE = False

# ── Page Config ───────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="STOCKPULSE — Live Market Dashboard",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Custom CSS ─────────────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Space+Mono:wght@400;700&family=Syne:wght@400;600;700;800&display=swap');
:root {
  --bg:#060a0f; --surf:#0b1017; --bdr:#192231;
  --acc:#00e5a0; --acc2:#ff4d6d; --acc3:#f5c518;
  --txt:#dce8f5; --mut:#4e6179; --up:#00e5a0; --dn:#ff4d6d;
}
html,body,[data-testid="stAppViewContainer"],[data-testid="stMain"]{
  background-color:var(--bg)!important;color:var(--txt)!important;
  font-family:'Syne',sans-serif;
}
[data-testid="stSidebar"]{background-color:var(--surf)!important;border-right:1px solid var(--bdr)!important;}
h1,h2,h3{font-family:'Syne',sans-serif!important;}
label,.stSelectbox label,.stMultiSelect label,.stSlider label,.stCheckbox label{
  color:var(--mut)!important;font-family:'Space Mono',monospace!important;
  font-size:.68rem!important;letter-spacing:.1em!important;text-transform:uppercase!important;
}
.hero{font-family:'Syne',sans-serif;font-weight:800;font-size:2.2rem;letter-spacing:-.02em;color:var(--txt);line-height:1;}
.hero-sub{font-family:'Space Mono',monospace;font-size:.65rem;color:var(--mut);letter-spacing:.15em;text-transform:uppercase;margin-top:4px;}
.acc{color:var(--acc);} .acc2{color:var(--acc2);} .acc3{color:var(--acc3);}
.kpi{background:var(--surf);border:1px solid var(--bdr);border-radius:10px;padding:16px 18px;position:relative;overflow:hidden;}
.kpi::before{content:'';position:absolute;top:0;left:0;right:0;height:2px;}
.kpi.up::before{background:var(--up);} .kpi.dn::before{background:var(--dn);} .kpi.neu::before{background:var(--acc3);}
.kpi-lbl{font-family:'Space Mono',monospace;font-size:.62rem;color:var(--mut);text-transform:uppercase;letter-spacing:.1em;margin-bottom:5px;}
.kpi-val{font-family:'Syne',sans-serif;font-size:1.55rem;font-weight:700;color:var(--txt);line-height:1.1;}
.kpi-d{font-family:'Space Mono',monospace;font-size:.72rem;margin-top:3px;}
.kpi-d.up{color:var(--up);} .kpi-d.dn{color:var(--dn);}
.sec{font-family:'Space Mono',monospace;font-size:.62rem;color:var(--mut);text-transform:uppercase;letter-spacing:.15em;border-left:2px solid var(--acc);padding-left:10px;margin-bottom:14px;}
.tbadge{display:inline-block;background:#0b1017;border:1px solid #192231;color:#00e5a0;font-family:'Space Mono',monospace;font-size:.72rem;padding:3px 10px;border-radius:4px;margin:2px;}
.sim{background:#1a0d00;border:1px solid #f5c51840;border-radius:8px;padding:10px 16px;font-family:'Space Mono',monospace;font-size:.72rem;color:var(--acc3);margin-bottom:14px;}
.stButton>button{background:transparent;border:1px solid var(--acc);color:var(--acc);font-family:'Space Mono',monospace;font-size:.68rem;letter-spacing:.1em;text-transform:uppercase;border-radius:6px;padding:7px 14px;}
.stButton>button:hover{background:var(--acc);color:var(--bg);}
hr{border-color:var(--bdr)!important;}
#MainMenu,footer,header{visibility:hidden;}
[data-testid="stDecoration"]{display:none;}
</style>
""", unsafe_allow_html=True)

# ── Stock Metadata ─────────────────────────────────────────────────────────────
META = {
    "AAPL":  {"name":"Apple Inc.",           "sector":"Technology","pe":28.4,"fpe":24.1,"pb":40.2,"mc":2.9e12,"beta":1.24,"dy":0.0055,"gm":.462,"om":.302,"pm":.253,"ev_eb":20.1,"eps":6.56},
    "MSFT":  {"name":"Microsoft Corp.",      "sector":"Technology","pe":34.2,"fpe":28.7,"pb":13.1,"mc":3.1e12,"beta":0.91,"dy":0.0079,"gm":.694,"om":.448,"pm":.358,"ev_eb":25.4,"eps":11.8},
    "GOOGL": {"name":"Alphabet Inc.",        "sector":"Technology","pe":22.1,"fpe":18.9,"pb":6.8, "mc":2.0e12,"beta":1.06,"dy":0.0,  "gm":.574,"om":.272,"pm":.239,"ev_eb":15.2,"eps":7.51},
    "NVDA":  {"name":"NVIDIA Corporation",   "sector":"Technology","pe":55.3,"fpe":38.2,"pb":42.1,"mc":2.4e12,"beta":1.72,"dy":0.0003,"gm":.748,"om":.547,"pm":.489,"ev_eb":41.3,"eps":1.67},
    "META":  {"name":"Meta Platforms Inc.",  "sector":"Technology","pe":24.8,"fpe":21.3,"pb":8.4, "mc":1.4e12,"beta":1.21,"dy":0.0035,"gm":.812,"om":.418,"pm":.345,"ev_eb":16.4,"eps":19.12},
    "AMZN":  {"name":"Amazon.com Inc.",      "sector":"Technology","pe":40.1,"fpe":32.6,"pb":9.2, "mc":2.1e12,"beta":1.18,"dy":0.0,  "gm":.487,"om":.101,"pm":.089,"ev_eb":19.8,"eps":4.22},
    "JPM":   {"name":"JPMorgan Chase & Co.", "sector":"Finance",   "pe":12.1,"fpe":11.4,"pb":1.9, "mc":580e9, "beta":1.08,"dy":0.0241,"gm":.612,"om":.334,"pm":.298,"ev_eb":None,"eps":18.22},
    "GS":    {"name":"Goldman Sachs Group",  "sector":"Finance",   "pe":13.4,"fpe":12.1,"pb":1.5, "mc":148e9, "beta":1.32,"dy":0.0218,"gm":.524,"om":.278,"pm":.241,"ev_eb":None,"eps":42.11},
    "BAC":   {"name":"Bank of America",      "sector":"Finance",   "pe":13.8,"fpe":12.6,"pb":1.2, "mc":312e9, "beta":1.45,"dy":0.0261,"gm":.581,"om":.289,"pm":.258,"ev_eb":None,"eps":3.21},
    "XOM":   {"name":"Exxon Mobil Corp.",    "sector":"Energy",    "pe":14.2,"fpe":12.8,"pb":1.8, "mc":490e9, "beta":0.84,"dy":0.0351,"gm":.384,"om":.181,"pm":.144,"ev_eb":8.2, "eps":8.68},
    "CVX":   {"name":"Chevron Corporation",  "sector":"Energy",    "pe":13.6,"fpe":12.1,"pb":1.7, "mc":280e9, "beta":0.78,"dy":0.0398,"gm":.362,"om":.162,"pm":.128,"ev_eb":7.4, "eps":11.22},
    "^GSPC": {"name":"S&P 500 Index",        "sector":"Index",     "pe":22.1,"fpe":20.1,"pb":None,"mc":None,  "beta":1.0, "dy":0.0142,"gm":None,"om":None,"pm":None,"ev_eb":None,"eps":None},
    "^DJI":  {"name":"Dow Jones Industrial", "sector":"Index",     "pe":None,"fpe":None,"pb":None,"mc":None,  "beta":0.9, "dy":None,  "gm":None,"om":None,"pm":None,"ev_eb":None,"eps":None},
    "^IXIC": {"name":"NASDAQ Composite",     "sector":"Index",     "pe":None,"fpe":None,"pb":None,"mc":None,  "beta":1.1, "dy":None,  "gm":None,"om":None,"pm":None,"ev_eb":None,"eps":None},
    "BTC-USD":{"name":"Bitcoin USD",         "sector":"Crypto",    "pe":None,"fpe":None,"pb":None,"mc":1.3e12,"beta":1.95,"dy":None,  "gm":None,"om":None,"pm":None,"ev_eb":None,"eps":None},
    "ETH-USD":{"name":"Ethereum USD",        "sector":"Crypto",    "pe":None,"fpe":None,"pb":None,"mc":290e9, "beta":2.1, "dy":None,  "gm":None,"om":None,"pm":None,"ev_eb":None,"eps":None},
    "SOL-USD":{"name":"Solana USD",          "sector":"Crypto",    "pe":None,"fpe":None,"pb":None,"mc":78e9,  "beta":2.4, "dy":None,  "gm":None,"om":None,"pm":None,"ev_eb":None,"eps":None},
}

BASE_PX = {
    "AAPL":185,"MSFT":415,"GOOGL":175,"NVDA":875,"META":530,"AMZN":195,
    "JPM":218,"GS":510,"BAC":41,"WFC":59,"MS":102,"XOM":108,"CVX":152,
    "BP":35,"COP":115,"SLB":47,"^GSPC":5100,"^DJI":39000,"^IXIC":16200,
    "^RUT":2050,"BTC-USD":68000,"ETH-USD":3800,"SOL-USD":185,
}

PERIOD_MAP = {
    "1 Day":("1d","5m"),"5 Days":("5d","15m"),"1 Month":("1mo","1h"),
    "3 Months":("3mo","1d"),"6 Months":("6mo","1d"),"1 Year":("1y","1d"),
    "2 Years":("2y","1wk"),"5 Years":("5y","1mo"),
}
N_BARS = {
    ("1d","5m"):78,("5d","15m"):130,("1mo","1h"):168,("3mo","1d"):63,
    ("6mo","1d"):126,("1y","1d"):252,("2y","1wk"):104,("5y","1mo"):60,
}

# ── Simulation ──────────────────────────────────────────────────────────────────
def ticker_seed(t):
    return int(hashlib.md5(t.encode()).hexdigest()[:8], 16) % (2**31)

def simulate_df(ticker, period, interval):
    n   = N_BARS.get((period, interval), 120)
    rng = np.random.default_rng(ticker_seed(ticker))
    base= BASE_PX.get(ticker, 100.0)
    vol = 0.03 if "USD" in ticker else 0.008 if "^" in ticker else 0.015
    px  = [base]
    for _ in range(n - 1):
        px.append(px[-1] * (1 + rng.normal(0.0003, vol)))
    px = np.array(px)
    op = px * (1 + rng.uniform(-0.003, 0.003, n))
    hi = np.maximum(op, px) * (1 + np.abs(rng.normal(0, 0.004, n)))
    lo = np.minimum(op, px) * (1 - np.abs(rng.normal(0, 0.004, n)))
    bv = 80e6 if ticker in ("AAPL","MSFT","AMZN") else (3e9 if "^" in ticker else 20e6)
    if "USD" in ticker: bv = 30e9
    vols = rng.lognormal(np.log(bv), 0.4, n).astype(int)
    now  = datetime.now()
    freq_map = {"5m":"5min","15m":"15min","30m":"30min","1h":"h","1d":"B","1wk":"W","1mo":"ME"}
    freq = freq_map.get(interval, "B")
    idx  = pd.date_range(end=now, periods=n, freq=freq)
    return pd.DataFrame({"Open":op,"High":hi,"Low":lo,"Close":px,"Volume":vols}, index=idx)

# ── Data fetching ─────────────────────────────────────────────────────────────
@st.cache_data(ttl=60)
def fetch_df(ticker, period, interval):
    if YFINANCE_AVAILABLE:
        try:
            df = yf.Ticker(ticker).history(period=period, interval=interval)
            if not df.empty:
                return df, False
        except Exception:
            pass
    return simulate_df(ticker, period, interval), True

@st.cache_data(ttl=60)
def fetch_quote(ticker):
    if YFINANCE_AVAILABLE:
        try:
            fi = yf.Ticker(ticker).fast_info
            return {"price":round(fi.last_price,2),"prev":round(fi.previous_close,2),
                    "hi":round(fi.day_high,2),"lo":round(fi.day_low,2),
                    "vol":int(fi.three_month_average_volume or 0),"mc":fi.market_cap or 0}, False
        except Exception:
            pass
    rng = np.random.default_rng(ticker_seed(ticker) + int(time.time()//60))
    base= BASE_PX.get(ticker, 100.0)
    chg = base * rng.normal(0.0003, 0.012)
    p   = round(base + chg, 2)
    mc  = META.get(ticker, {}).get("mc", 0) or 0
    return {"price":p,"prev":round(p - chg, 2),
            "hi":round(p*(1+abs(rng.normal(0,.006))),2),
            "lo":round(p*(1-abs(rng.normal(0,.006))),2),
            "vol":int(rng.lognormal(np.log(80e6),.3)), "mc":mc}, True

# ── Indicators ────────────────────────────────────────────────────────────────
def add_indicators(df):
    if df.empty or len(df) < 14: return df
    d = df.copy()
    d["SMA20"] = d["Close"].rolling(20).mean()
    d["SMA50"] = d["Close"].rolling(50).mean()
    e12 = d["Close"].ewm(span=12, adjust=False).mean()
    e26 = d["Close"].ewm(span=26, adjust=False).mean()
    d["MACD"]   = e12 - e26
    d["MACD_S"] = d["MACD"].ewm(span=9, adjust=False).mean()
    d["MACD_H"] = d["MACD"] - d["MACD_S"]
    delta = d["Close"].diff()
    gain  = delta.clip(lower=0).rolling(14).mean()
    loss  = (-delta.clip(upper=0)).rolling(14).mean()
    d["RSI"]    = 100 - 100 / (1 + gain / loss.replace(0, np.nan))
    d["BB_M"]   = d["Close"].rolling(20).mean()
    std         = d["Close"].rolling(20).std()
    d["BB_U"]   = d["BB_M"] + 2*std
    d["BB_L"]   = d["BB_M"] - 2*std
    hl = d["High"] - d["Low"]
    hc = (d["High"] - d["Close"].shift()).abs()
    lc = (d["Low"]  - d["Close"].shift()).abs()
    d["ATR"]    = pd.concat([hl,hc,lc],axis=1).max(axis=1).rolling(14).mean()
    d["V_MA"]   = d["Volume"].rolling(20).mean()
    return d

# ── Formatting ────────────────────────────────────────────────────────────────
def fmtl(n):
    if not n: return "—"
    if n>=1e12: return f"${n/1e12:.2f}T"
    if n>=1e9:  return f"${n/1e9:.2f}B"
    if n>=1e6:  return f"${n/1e6:.2f}M"
    return f"${n:,.0f}"

def fmtv(n):
    if not n: return "—"
    if n>=1e9: return f"{n/1e9:.2f}B"
    if n>=1e6: return f"{n/1e6:.1f}M"
    if n>=1e3: return f"{n/1e3:.1f}K"
    return str(int(n))

def sf(v, f=None, fb="—"):
    if v is None: return fb
    try: return f(v) if f else str(v)
    except: return fb

# ── Chart helpers ─────────────────────────────────────────────────────────────
BG="060a0f"; GR="#192231"; TX="#dce8f5"; UP="#00e5a0"; DN="#ff4d6d"; YL="#f5c518"

def bl(title="", h=500):
    return dict(
        title=dict(text=title, font=dict(color=TX,size=12,family="Space Mono"), x=0.01),
        paper_bgcolor=f"#{BG}", plot_bgcolor=f"#{BG}",
        font=dict(color=TX, family="Syne"), height=h,
        margin=dict(l=8,r=8,t=38,b=8),
        xaxis=dict(gridcolor=GR, zerolinecolor=GR, showline=False, color=TX),
        yaxis=dict(gridcolor=GR, zerolinecolor=GR, showline=False, color=TX, side="right"),
        legend=dict(bgcolor="rgba(0,0,0,0)", font=dict(size=11)),
        hovermode="x unified",
        hoverlabel=dict(bgcolor="#0b1017", font_color=TX, bordercolor=GR),
    )

def candle_fig(df, ticker, bb, sma, vol):
    rows = 2 if vol else 1
    rh   = [.70,.30] if vol else [1]
    fig  = make_subplots(rows=rows, cols=1, shared_xaxes=True,
                         row_heights=rh, vertical_spacing=.025)
    fig.add_trace(go.Candlestick(
        x=df.index, open=df.Open, high=df.High, low=df.Low, close=df.Close,
        name=ticker, increasing_line_color=UP, increasing_fillcolor=UP,
        decreasing_line_color=DN, decreasing_fillcolor=DN, line_width=1), row=1,col=1)
    if bb and "BB_U" in df:
        fig.add_trace(go.Scatter(x=df.index,y=df.BB_U,name="BB Upper",
            line=dict(color=YL,width=1,dash="dot"),opacity=.5),row=1,col=1)
        fig.add_trace(go.Scatter(x=df.index,y=df.BB_L,name="BB Lower",
            line=dict(color=YL,width=1,dash="dot"),fill="tonexty",
            fillcolor="rgba(245,197,24,.04)",opacity=.5),row=1,col=1)
        fig.add_trace(go.Scatter(x=df.index,y=df.BB_M,
            line=dict(color='rgba(245, 197, 24, 0.38)', width=1),showlegend=False),row=1,col=1)
    if sma and "SMA20" in df:
        fig.add_trace(go.Scatter(x=df.index,y=df.SMA20,name="SMA 20",
            line=dict(color="#60a5fa",width=1.5)),row=1,col=1)
    if sma and "SMA50" in df:
        fig.add_trace(go.Scatter(x=df.index,y=df.SMA50,name="SMA 50",
            line=dict(color="#a78bfa",width=1.5)),row=1,col=1)
    if vol:
        cols = [UP if c>=o else DN for c,o in zip(df.Close,df.Open)]
        fig.add_trace(go.Bar(x=df.index,y=df.Volume,marker_color=cols,
            opacity=.55,showlegend=False),row=2,col=1)
        if "V_MA" in df:
            fig.add_trace(go.Scatter(x=df.index,y=df.V_MA,name="Vol MA20",
                line=dict(color=UP,width=1.2),showlegend=False),row=2,col=1)
    layout = bl(f"{ticker} — Candlestick Chart", 540)
    layout["xaxis_rangeslider_visible"] = False
    layout["yaxis2"] = dict(gridcolor=GR,color=TX,showgrid=False,side="right")
    fig.update_layout(**layout)
    return fig

def macd_fig(df):
    fig = go.Figure()
    if "MACD" not in df: return fig
    clrs = [UP if v>=0 else DN for v in df.MACD_H.fillna(0)]
    fig.add_trace(go.Bar(x=df.index,y=df.MACD_H,name="Histogram",marker_color=clrs,opacity=.65))
    fig.add_trace(go.Scatter(x=df.index,y=df.MACD,name="MACD",line=dict(color=UP,width=1.8)))
    fig.add_trace(go.Scatter(x=df.index,y=df.MACD_S,name="Signal",line=dict(color=DN,width=1.8)))
    fig.add_hline(y=0, line_color=GR)
    fig.update_layout(**bl("MACD (12 / 26 / 9)", 250))
    return fig

def rsi_fig(df):
    fig = go.Figure()
    if "RSI" not in df: return fig
    fig.add_hrect(
    y0=70,
    y1=100,
    fillcolor='rgba(255,77,109,0.09)',
    line_width=0
    )
    fig.add_hrect(
    y0=0,
    y1=30,
    fillcolor='rgba(0,229,160,0.09)',
    line_width=0
    )
    fig.add_hline(y=70,line_dash="dot",line_color=DN,opacity=.45)
    fig.add_hline(y=30,line_dash="dot",line_color=UP,opacity=.45)
    fig.add_hline(y=50,line_dash="dot",line_color=GR,opacity=.6)
    fig.add_trace(
    go.Scatter(
        x=df.index,
        y=df.RSI,
        name="RSI 14",
        line=dict(color=YL, width=2),
        fill="tozeroy",
        fillcolor='rgba(245,197,24,0.05)'
    )
    )
    layout = bl("RSI (14) — Momentum Oscillator", 250)
    layout["yaxis"]["range"] = [0,100]
    fig.update_layout(**layout)
    return fig

def atr_fig(df):
    fig = go.Figure()
    if "ATR" not in df: return fig
    fig.add_trace(go.Scatter(x=df.index,y=df.ATR,name="ATR 14",
        line=dict(color="#a78bfa",width=2),fill="tozeroy",fillcolor="#a78bfa12"))
    fig.update_layout(**bl("ATR (14) — Volatility", 230))
    return fig

def compare_fig(tickers, period, interval):
    palette=[UP,"#60a5fa",YL,DN,"#a78bfa","#fb923c"]
    fig=go.Figure()
    for i,t in enumerate(tickers[:6]):
        df,_=fetch_df(t,period,interval)
        if df.empty: continue
        norm=df["Close"]/df["Close"].iloc[0]*100
        fig.add_trace(go.Scatter(x=df.index,y=norm,name=t,
            line=dict(color=palette[i%len(palette)],width=2)))
    fig.add_hline(y=100,line_dash="dot",line_color=GR)
    fig.update_layout(**bl("Normalized Relative Performance (base=100)", 380))
    return fig

# ── Sidebar ───────────────────────────────────────────────────────────────────
POPULAR = {
    "Tech":    ["AAPL","MSFT","GOOGL","NVDA","META","AMZN"],
    "Finance": ["JPM","GS","BAC","WFC","MS"],
    "Energy":  ["XOM","CVX","BP","COP","SLB"],
    "Indices": ["^GSPC","^DJI","^IXIC","^RUT"],
    "Crypto":  ["BTC-USD","ETH-USD","SOL-USD"],
}

with st.sidebar:
    st.markdown('<div class="hero">STOCK<span class="acc">PULSE</span></div>', unsafe_allow_html=True)
    st.markdown('<div class="hero-sub">Live Market Intelligence</div>', unsafe_allow_html=True)
    st.markdown("---")
    st.markdown('<div class="sec">Primary Ticker</div>', unsafe_allow_html=True)
    ticker = (st.text_input("Symbol", value="AAPL", label_visibility="collapsed").upper().strip() or "AAPL")
    st.markdown('<div class="sec">Watchlist</div>', unsafe_allow_html=True)
    sector = st.selectbox("Sector", list(POPULAR.keys()), label_visibility="collapsed")
    cmp    = st.multiselect("Compare", POPULAR[sector], default=POPULAR[sector][:3], label_visibility="collapsed")
    custom = st.text_input("Custom tickers", value="", label_visibility="collapsed")
    if custom:
        cmp += [t.strip().upper() for t in custom.split(",") if t.strip()]
    if ticker not in cmp: cmp = [ticker] + cmp
    st.markdown("---")
    st.markdown('<div class="sec">Time Range</div>', unsafe_allow_html=True)
    plabel = st.select_slider("Period", list(PERIOD_MAP.keys()), value="3 Months", label_visibility="collapsed")
    period, interval = PERIOD_MAP[plabel]
    st.markdown("---")
    st.markdown('<div class="sec">Overlays</div>', unsafe_allow_html=True)
    show_bb  = st.checkbox("Bollinger Bands", value=True)
    show_sma = st.checkbox("SMA (20 / 50)",   value=True)
    show_vol = st.checkbox("Volume Bars",      value=True)
    st.markdown("---")
    st.markdown('<div class="sec">Indicators</div>', unsafe_allow_html=True)
    show_macd = st.checkbox("MACD",             value=True)
    show_rsi  = st.checkbox("RSI",              value=True)
    show_atr  = st.checkbox("ATR (Volatility)", value=False)
    show_cmp  = st.checkbox("Comparison Chart", value=True)
    st.markdown("---")
    auto_ref  = st.checkbox("Auto-refresh (60s)", value=False)
    if st.button("↺  Refresh Now"):
        st.cache_data.clear(); st.rerun()
    st.markdown(f'<div style="font-family:Space Mono;font-size:.58rem;color:#4e6179;margin-top:6px;">LAST UPDATED: {datetime.now().strftime("%H:%M:%S")}</div>', unsafe_allow_html=True)

# ── Fetch ─────────────────────────────────────────────────────────────────────
quote, sim = fetch_quote(ticker)
df_raw, _  = fetch_df(ticker, period, interval)
df         = add_indicators(df_raw)
info       = META.get(ticker, {})

price = quote["price"]; prev = quote["prev"]
chg   = price - prev;  pct  = (chg/prev*100) if prev else 0
up    = chg >= 0;  arr = "▲" if up else "▼"; cc = UP if up else DN
dcls  = "up" if up else "dn"

# ── Simulation banner ─────────────────────────────────────────────────────────
if sim:
    st.markdown('<div class="sim">⚠ <strong>SIMULATED DATA MODE</strong> — Yahoo Finance unreachable in this sandbox. Realistic generated data shown for demonstration. Live data streams automatically in production.</div>', unsafe_allow_html=True)

# ── Header ────────────────────────────────────────────────────────────────────
name = info.get("name", ticker); sec_name = info.get("sector", "")
rsi_now  = df["RSI"].iloc[-1]  if "RSI"    in df.columns and len(df)>0 else None
macd_now = df["MACD_H"].iloc[-1] if "MACD_H" in df.columns and len(df)>0 else None
sig  = "OVERBOUGHT" if rsi_now and rsi_now>70 else "OVERSOLD" if rsi_now and rsi_now<30 else "NEUTRAL"
sc   = DN if sig=="OVERBOUGHT" else UP if sig=="OVERSOLD" else YL
msig = "BULLISH" if macd_now and macd_now>0 else "BEARISH"
mc   = UP if msig=="BULLISH" else DN

h1, h2 = st.columns([3,1])
with h1:
    st.markdown(f"""
    <div style="margin-bottom:4px;">
      <span class="tbadge">{ticker}</span>
      {'<span class="tbadge" style="color:#4e6179;border-color:#192231;">'+sec_name+'</span>' if sec_name else ''}
    </div>
    <div style="font-family:Syne;font-size:1.55rem;font-weight:800;color:#dce8f5;line-height:1.1;">{name}</div>
    <div style="font-family:Space Mono;font-size:1.85rem;font-weight:700;color:#dce8f5;margin-top:6px;">
      ${price:,.2f}<span style="font-size:.95rem;color:{cc};margin-left:10px;">{arr} {abs(chg):.2f} ({abs(pct):.2f}%)</span>
    </div>""", unsafe_allow_html=True)
with h2:
    st.markdown(f"""
    <div style="background:#0b1017;border:1px solid #192231;border-radius:10px;padding:14px 18px;margin-top:8px;">
      <div class="kpi-lbl" style="margin-bottom:10px;">Signal Summary</div>
      <div style="display:flex;justify-content:space-between;padding:6px 0;border-bottom:1px solid #192231;">
        <span style="font-family:Space Mono;font-size:.65rem;color:#4e6179;">TREND</span>
        <span style="font-family:Space Mono;font-size:.65rem;color:{cc};font-weight:700;">{'BULLISH' if up else 'BEARISH'}</span>
      </div>
      <div style="display:flex;justify-content:space-between;padding:6px 0;border-bottom:1px solid #192231;">
        <span style="font-family:Space Mono;font-size:.65rem;color:#4e6179;">RSI</span>
        <span style="font-family:Space Mono;font-size:.65rem;color:{sc};font-weight:700;">{sig}{f' ({rsi_now:.0f})' if rsi_now else ''}</span>
      </div>
      <div style="display:flex;justify-content:space-between;padding:6px 0;">
        <span style="font-family:Space Mono;font-size:.65rem;color:#4e6179;">MACD</span>
        <span style="font-family:Space Mono;font-size:.65rem;color:{mc};font-weight:700;">{msig}</span>
      </div>
    </div>""", unsafe_allow_html=True)

st.markdown("---")

# ── KPIs ──────────────────────────────────────────────────────────────────────
def kpi(col, lbl, val, delta=None, cls="neu"):
    dh = f'<div class="kpi-d {cls}">{delta}</div>' if delta else ""
    col.markdown(f'<div class="kpi {cls}"><div class="kpi-lbl">{lbl}</div><div class="kpi-val">{val}</div>{dh}</div>', unsafe_allow_html=True)

k = st.columns(6)
kpi(k[0],"Price",      f"${price:,.2f}",         f"{arr} {abs(pct):.2f}%", dcls)
kpi(k[1],"Prev Close", f"${prev:,.2f}")
kpi(k[2],"Day High",   f"${quote['hi']:,.2f}",    cls="up")
kpi(k[3],"Day Low",    f"${quote['lo']:,.2f}",     cls="dn")
kpi(k[4],"Avg Volume", fmtv(quote["vol"]))
kpi(k[5],"Market Cap", fmtl(quote["mc"]))

st.markdown("<br>", unsafe_allow_html=True)

# ── Candlestick ───────────────────────────────────────────────────────────────
if not df.empty:
    st.markdown('<div class="sec">Price Action</div>', unsafe_allow_html=True)
    st.plotly_chart(candle_fig(df,ticker,show_bb,show_sma,show_vol),
                    use_container_width=True, config={"displayModeBar":False})
else:
    st.warning(f"No data for **{ticker}**.")

# ── Technical Indicators ──────────────────────────────────────────────────────
active = [(n,f) for n,f,s in [("MACD",macd_fig,show_macd),("RSI",rsi_fig,show_rsi),("ATR",atr_fig,show_atr)] if s]
if active and not df.empty:
    st.markdown('<div class="sec">Technical Indicators</div>', unsafe_allow_html=True)
    cols = st.columns(len(active))
    for col,(name_i,fn) in zip(cols,active):
        with col:
            st.plotly_chart(fn(df), use_container_width=True, config={"displayModeBar":False})

# ── Comparison ────────────────────────────────────────────────────────────────
if show_cmp and len(cmp)>=2:
    st.markdown('<div class="sec">Relative Performance</div>', unsafe_allow_html=True)
    st.plotly_chart(compare_fig(cmp,period,interval),
                    use_container_width=True, config={"displayModeBar":False})

# ── Fundamentals ─────────────────────────────────────────────────────────────
st.markdown('<div class="sec">Fundamentals & Metrics</div>', unsafe_allow_html=True)
f1,f2,f3 = st.columns(3)
cs = 'style="background:#0b1017;border:1px solid #192231;border-radius:10px;padding:16px;"'

def sr(lbl, val):
    return f'<div style="display:flex;justify-content:space-between;padding:8px 0;border-bottom:1px solid #192231;"><span style="font-family:Space Mono;font-size:.62rem;color:#4e6179;text-transform:uppercase;">{lbl}</span><span style="font-family:Space Mono;font-size:.7rem;color:#dce8f5;font-weight:700;">{val}</span></div>'

with f1:
    st.markdown(f'<div {cs}><div class="sec" style="margin-bottom:10px;">Valuation</div>{sr("P/E Ratio",sf(info.get("pe"),lambda x:f"{x:.1f}"))}{sr("Fwd P/E",sf(info.get("fpe"),lambda x:f"{x:.1f}"))}{sr("EV/EBITDA",sf(info.get("ev_eb"),lambda x:f"{x:.1f}"))}{sr("Price/Book",sf(info.get("pb"),lambda x:f"{x:.1f}"))}{sr("EPS (TTM)",sf(info.get("eps"),lambda x:f"${x:.2f}"))}{sr("Beta",sf(info.get("beta"),lambda x:f"{x:.2f}"))}</div>', unsafe_allow_html=True)

with f2:
    st.markdown(f'<div {cs}><div class="sec" style="margin-bottom:10px;">Margins & Growth</div>{sr("Gross Margin",sf(info.get("gm"),lambda x:f"{x*100:.1f}%"))}{sr("Op. Margin",sf(info.get("om"),lambda x:f"{x*100:.1f}%"))}{sr("Profit Margin",sf(info.get("pm"),lambda x:f"{x*100:.1f}%"))}{sr("Market Cap",fmtl(info.get("mc",0) or 0))}{sr("Div. Yield",sf(info.get("dy"),lambda x:f"{x*100:.2f}%"))}{sr("Sector",info.get("sector","—"))}</div>', unsafe_allow_html=True)

with f3:
    hi52 = df["Close"].max() if not df.empty else price*1.15
    lo52 = df["Close"].min() if not df.empty else price*.80
    pfh  = (price-hi52)/hi52*100
    v20  = df["Volume"].rolling(20).mean().iloc[-1] if not df.empty and len(df)>20 else 0
    atrv = df["ATR"].iloc[-1] if "ATR" in df.columns and len(df)>0 else None
    st.markdown(f'<div {cs}><div class="sec" style="margin-bottom:10px;">Market Stats</div>{sr("52W High",f"${hi52:,.2f}")}{sr("52W Low",f"${lo52:,.2f}")}{sr("vs 52W High",f"{pfh:.1f}%")}{sr("Avg Vol 20d",fmtv(v20))}{sr("ATR (14)",sf(atrv,lambda x:f"${x:.2f}"))}{sr("RSI (14)",sf(rsi_now,lambda x:f"{x:.1f}"))}</div>', unsafe_allow_html=True)

# ── Raw Data ──────────────────────────────────────────────────────────────────
with st.expander("📋  Raw OHLCV Data (last 50 bars)"):
    if not df.empty:
        disp = df[["Open","High","Low","Close","Volume"]].tail(50).sort_index(ascending=False)
        st.dataframe(disp.style.format({"Open":"${:.2f}","High":"${:.2f}","Low":"${:.2f}",
                                        "Close":"${:.2f}","Volume":"{:,.0f}"}), use_container_width=True)

# ── Auto-refresh ──────────────────────────────────────────────────────────────
if auto_ref:
    time.sleep(60); st.cache_data.clear(); st.rerun()