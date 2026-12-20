from datetime import datetime
import json
import textwrap
import numpy as np
import pandas as pd
import requests
import streamlit as st
import streamlit.components.v1 as components

# محرك الاختيار (import آمن: لو الملف ناقص التطبيق يفضل شغال ويعرض الخطأ)
try:
    from egx_tab import render_engine_tab
    ENGINE_ERR = None
except Exception as _e:
    render_engine_tab = None
    ENGINE_ERR = _e

st.set_page_config(
    page_title="منصة البورصة المصرية | TradingView",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="collapsed",
)

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Cairo:wght@400;600;700;800&display=swap');
html, body, [class*="css"] { font-family: 'Cairo', sans-serif; direction: rtl; }
.stApp { background-color: #f3f5f8 !important; color: #0f172a !important; }
.block-container { padding-top: 2.8rem !important; padding-bottom: 1rem; max-width: 100%; padding-left: 1rem; padding-right: 1rem; }
#MainMenu, header, footer, [data-testid="stToolbar"], [data-testid="stDecoration"], [data-testid="stStatusWidget"] {
    display: none !important;
    visibility: hidden !important;
}
.top-bar { background: #0f2942; color: #ffffff; border-radius: 12px; padding: 10px 18px; margin-bottom: 10px;
           display: flex; align-items: center; justify-content: space-between; flex-wrap: wrap; gap: 8px; }
.badge { background: #1d6fd6; color: #fff; font-weight: 800; padding: 4px 10px; border-radius: 6px; font-size: 0.9rem; }
.card { background: #ffffff; border: 1px solid #dbe2ea; border-radius: 12px; padding: 10px; }
.stButton > button { border-radius: 8px !important; font-weight: 700 !important; font-size: 0.78rem !important;
                     padding: 4px 8px !important; text-align: right !important; }
.stButton > button[kind="primary"] { background-color: #0f2942 !important; color: #ffffff !important; border: 1.5px solid #1d6fd6 !important; }
.stButton > button[kind="secondary"] { background-color: #f8fafc !important; color: #0f172a !important; border: 1px solid #cbd5e1 !important; }
.stButton > button[kind="secondary"]:hover { background-color: #e2e8f0 !important; }
.stock-meta { font-size: 0.72rem; color: #475569; margin: -6px 4px 8px; display: flex; justify-content: space-between; }
.stTextInput input { background-color: #ffffff !important; color: #0f172a !important; border: 1.5px solid #1d6fd6 !important; border-radius: 8px !important; }
</style>
"""
st.markdown(CSS, unsafe_allow_html=True)

if not st.session_state.get("authenticated", False):
    _, col, _ = st.columns([1, 1.2, 1])
    with col:
        st.markdown('<div class="card" style="margin-top:80px;text-align:center;"><h3>🔐 تسجيل الدخول — منصة EGX</h3></div>', unsafe_allow_html=True)
        with st.form("login_form"):
            u = st.text_input("اسم المستخدم")
            p = st.text_input("كلمة المرور", type="password")
            if st.form_submit_button("دخول", width="stretch", type="primary"):
                try:
                    if u == st.secrets["auth"]["username"] and p == st.secrets["auth"]["password"]:
                        st.session_state["authenticated"] = True
                        st.rerun()
                    else:
                        st.error("بيانات الدخول غير صحيحة")
                except Exception:
                    st.error("أضف [auth] في Streamlit Secrets.")
    st.stop()


@st.cache_data(ttl=900)
def fetch_egx_scanner():
    """جلب أسهم البورصة المصرية مباشرة من TradingView Scanner API."""
    url = "https://scanner.tradingview.com/egypt/scan"
    payload = {
        "columns": ["name", "description", "close", "open", "change", "volume", "Value.Traded"],
        "sort": {"sortBy": "Value.Traded", "sortOrder": "desc"},
        "range": [0, 350],
    }
    headers = {
        "User-Agent": "Mozilla/5.0",
        "Content-Type": "application/json",
    }
    try:
        resp = requests.post(url, json=payload, headers=headers, timeout=20)
        resp.raise_for_status()
        data = resp.json().get("data", [])
        rows = []
        for item in data:
            d = item.get("d", [])
            if len(d) < 7:
                continue
            ticker_raw = item.get("s", "")
            symbol = d[0] or (ticker_raw.split(":")[-1] if ":" in ticker_raw else ticker_raw)
            rows.append({
                "tv_symbol": ticker_raw or f"EGX:{symbol}",
                "symbol": str(symbol),
                "company": str(d[1] or symbol),
                "price": float(d[2] or 0.0),
                "open_price": float(d[3] or 0.0),
                "chg_pct": float(d[4] or 0.0),
                "volume": float(d[5] or 0.0),
                "turnover": float(d[6] or 0.0),
            })
        df = pd.DataFrame(rows)
        if df.empty:
            return df
        return df.sort_values("turnover", ascending=False).reset_index(drop=True)
    except Exception as e:
        st.error(f"تعذر جلب القائمة من TradingView Scanner: {e}")
        return pd.DataFrame()


@st.cache_data(ttl=1800)
def fetch_daily_history(symbol: str, days: int = 900) -> pd.DataFrame:
    """جلب بيانات تاريخية يومية عبر Stooq أو Yahoo كبديل بسيط."""
    candidates = [f"{symbol.lower()}.eg", f"{symbol.upper()}.CA"]
    for ticker in candidates:
        if ticker.endswith(".eg"):
            url = f"https://stooq.com/q/d/l/?s={ticker}&i=d"
            try:
                df = pd.read_csv(url)
                if not df.empty and {"Date", "Open", "High", "Low", "Close"}.issubset(df.columns):
                    df["Date"] = pd.to_datetime(df["Date"], errors="coerce")
                    df = df.dropna(subset=["Date", "Close"]).sort_values("Date").tail(days)
                    df = df.set_index("Date")[["Open", "High", "Low", "Close"]].astype(float)
                    if len(df) >= 80:
                        return df
            except Exception:
                continue
        else:
            url = f"https://query1.finance.yahoo.com/v8/finance/chart/{ticker}?range=5y&interval=1d"
            try:
                r = requests.get(url, headers={"User-Agent": "Mozilla/5.0"}, timeout=15)
                r.raise_for_status()
                res = r.json()["chart"]["result"][0]
                ts = pd.to_datetime(res["timestamp"], unit="s")
                q = res["indicators"]["quote"][0]
                df = pd.DataFrame({
                    "Open": q["open"],
                    "High": q["high"],
                    "Low": q["low"],
                    "Close": q["close"],
                }, index=ts).dropna(subset=["Close"]).tail(days)
                if len(df) >= 80:
                    return df.astype(float)
            except Exception:
                continue
    return pd.DataFrame()


def calc_macd(series: pd.Series, fast=12, slow=26, signal=9):
    ema_fast = series.ewm(span=fast, adjust=False).mean()
    ema_slow = series.ewm(span=slow, adjust=False).mean()
    macd = ema_fast - ema_slow
    sig = macd.ewm(span=signal, adjust=False).mean()
    return macd, sig


def calc_rsi(series: pd.Series, period=14):
    delta = series.diff()
    gain = delta.clip(lower=0).ewm(alpha=1 / period, adjust=False).mean()
    loss = (-delta.clip(upper=0)).ewm(alpha=1 / period, adjust=False).mean()
    rs = gain / loss.replace(0, np.nan)
    return 100 - (100 / (1 + rs))


def calc_stochastic(df: pd.DataFrame, k_period=14, d_period=3):
    low_min = df["Low"].rolling(k_period).min()
    high_max = df["High"].rolling(k_period).max()
    k = 100 * (df["Close"] - low_min) / (high_max - low_min).replace(0, np.nan)
    d = k.rolling(d_period).mean()
    return k, d


def build_weekly_macd_signals(daily_df: pd.DataFrame) -> pd.DataFrame:
    """
    MACD Buy Signal على اليومي
