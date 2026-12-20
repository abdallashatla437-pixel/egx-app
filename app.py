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
.top-bar { background: #0f2942; color: #ffffff; border-radius: 12px; padding: 10px 18px; margin-bottom: 8px;
           display: flex; align-items: center; justify-content: space-between; flex-wrap: wrap; gap: 8px; }
.badge { background: #1d6fd6; color: #fff; font-weight: 800; padding: 4px 10px; border-radius: 6px; font-size: 0.9rem; }

/* تيبل المجاميع الأربع والمجموعة الأساسية — بيز أزرق زي فيسبوك والكتابة بيضاء */
.fam-table-wrap { background: #1877f2; border: 1px solid #0f2942; border-radius: 12px; padding: 8px 10px; margin-bottom: 10px; color: #ffffff; }
.fam-table { width: 100%; border-collapse: collapse; table-layout: fixed; color: #ffffff; }
.fam-table th, .fam-table td { border: 1px solid rgba(255, 255, 255, 0.28); padding: 7px 10px; text-align: right; color: #ffffff !important; vertical-align: middle; }
.fam-table th { background: #0f2942; font-size: 0.82rem; font-weight: 800; }
.fam-table td.fam-pass { background: #14532d; font-weight: 700; }
.fam-table td.fam-fail { background: #1665b8; font-weight: 600; }
.fam-sub { font-size: 0.72rem; color: #f1f5f9 !important; margin-top: 2px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.prio-pill { background: #16a34a; color: #ffffff !important; font-weight: 800; padding: 4px 12px; border-radius: 999px; font-size: 0.82rem; display: inline-block; }
.norm-pill { background: #0f2942; color: #ffffff !important; font-weight: 700; padding: 4px 12px; border-radius: 999px; font-size: 0.82rem; display: inline-block; }
.core-chips { display: flex; flex-wrap: wrap; gap: 6px; margin-top: 6px; }
.core-chip { background: #0f2942; color: #ffffff !important; border: 1px solid rgba(255, 255, 255, 0.35); border-radius: 8px; padding: 4px 10px; font-size: 0.78rem; font-weight: 700; }
.core-chip-active { background: #14532d; border-color: #86efac; }

.card { background: #ffffff; border: 1px solid #dbe2ea; border-radius: 12px; padding: 10px; }
.stButton > button { border-radius: 8px !important; font-weight: 700 !important; font-size: 0.78rem !important;
                     padding: 4px 8px !important; text-align: right !important; }
.stButton > button[kind="primary"] { background-color: #1877f2 !important; color: #ffffff !important; border: 1.5px solid #0f2942 !important; }
.stButton > button[kind="secondary"] { background-color: #f8fafc !important; color: #0f172a !important; border: 1px solid #cbd5e1 !important; }
.stButton > button[kind="secondary"]:hover { background-color: #e2e8f0 !important; }
.stock-meta { font-size: 0.72rem; color: #475569; margin: -6px 4px 8px; display: flex; justify-content: space-between; }
.stTextInput input { background-color: #1877f2 !important; color: #ffffff !important; border: 1.5px solid #0f2942 !important; border-radius: 8px !important; }
.stTextInput input::placeholder { color: #e2e8f0 !important; opacity: 1; }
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


def score_four_families(daily_df: pd.DataFrame, min_score: float = 60.0, min_pass: int = 3) -> dict:
    """
    تقييم السهم عبر 4 عائلات مستقلة (0-100):
    1. الهيكل (Structure) + بونص شمعة انعكاسية عند دعم مؤكد فقط
    2. الزخم (Momentum)
    3. السيولة والحجم (Volume)
    4. التوقيت (Timing)
    """
    if daily_df is None or len(daily_df) < 60:
        return {
            "structure": (0.0, False, "بيانات غير كافية"),
            "momentum": (0.0, False, "بيانات غير كافية"),
            "volume": (0.0, False, "بيانات غير كافية"),
            "timing": (0.0, False, "بيانات غير كافية"),
            "passed_count": 0,
            "weighted_score": 0.0,
            "is_priority": False,
        }

    df = daily_df.copy()
    close = df["Close"]
    low = df["Low"]
    high = df["High"]
    op = df["Open"]

    # 1) الهيكل (Structure)
    sma20 = close.rolling(20).mean().iloc[-1]
    sma50 = close.rolling(50).mean().iloc[-1]
    support20 = low.rolling(20).min().iloc[-1]
    res20 = high.rolling(20).max().iloc[-1]
    last_c = close.iloc[-1]
    near_support = (last_c - support20) / max(support20, 1e-9) <= 0.06
    breakout = last_c >= res20 * 0.99

    s_score = 35.0
    reasons_s = []
    if last_c > sma20:
        s_score += 20
        reasons_s.append("فوق SMA20")
    if sma20 >= sma50:
        s_score += 20
        reasons_s.append("ترند متوسط صاعد")
    if near_support:
        s_score += 15
        reasons_s.append(f"قرب دعم {support20:.2f}")
    if breakout:
        s_score += 10
        reasons_s.append("اختراق قمة 20 يوم")

    body = (close - op).abs()
    lower_wick = (pd.concat([op, close], axis=1).min(axis=1) - low)
    hammer = (lower_wick > body * 2) & (close > op)
    bull_engulf = (close > op) & (close.shift(1) < op.shift(1)) & (close > op.shift(1)) & (op < close.shift(1))
    if near_support and (hammer.iloc[-1] or bull_engulf.iloc[-1]):
        s_score = min(100.0, s_score + 8.0)
        reasons_s.append("شمعة انعكاسية عند الدعم")

    # 2) الزخم (Momentum)
    macd, sig = calc_macd(close)
    rsi = calc_rsi(close, 14)
    stoch_k, stoch_d = calc_stochastic(df, 14, 3)

    m_score = 20.0
    reasons_m = []
    if macd.iloc[-1] > sig.iloc[-1]:
        m_score += 30
        reasons_m.append("MACD إيجابي")
    if (macd.iloc[-1] > sig.iloc[-1]) and (macd.iloc[-2] <= sig.iloc[-2]):
        m_score += 15
        reasons_m.append("تقاطع MACD صاعد")
    if 40 <= rsi.iloc[-1] <= 75:
        m_score += 20
        reasons_m.append(f"RSI {rsi.iloc[-1]:.1f}")
    if stoch_k.iloc[-1] > stoch_d.iloc[-1]:
        m_score += 15
        reasons_m.append("Stoch صاعد")
    m_score = min(100.0, m_score)

    # 3) السيولة والحجم (Volume)
    direction = np.sign(close.diff().fillna(0))
    proxy_vol = df["Volume"] if "Volume" in df.columns and df["Volume"].notna().any() else (close * 1000)
    obv = (direction * proxy_vol).cumsum()
    obv_rising = obv.iloc[-1] > obv.rolling(10).mean().iloc[-1]
    obv_break = obv.iloc[-1] >= obv.rolling(20).max().iloc[-1] * 0.99

    v_score = 35.0
    reasons_v = []
    if obv_rising:
        v_score += 35
        reasons_v.append("OBV صاعد")
    if obv_break:
        v_score += 30
        reasons_v.append("OBV قرب قمة")
    v_score = min(100.0, v_score)

    # 4) التوقيت (Timing)
    pos_in_cycle = (len(df) % 20) / 20.0
    low_60 = low.rolling(60).min().iloc[-1]
    dist_low60 = (last_c - low_60) / max(low_60, 1e-9)

    t_score = 40.0
    reasons_t = []
    if dist_low60 <= 0.35:
        t_score += 30
        reasons_t.append("مسافة معتدلة من القاع")
    if pos_in_cycle <= 0.35 or pos_in_cycle >= 0.85:
        t_score += 30
        reasons_t.append("نافذة دورة زمنية")
    t_score = min(100.0, t_score)

    fam_items = {
        "structure": (round(s_score, 1), s_score >= min_score, "، ".join(reasons_s[:2]) or "هيكل محايد"),
        "momentum": (round(m_score, 1), m_score >= min_score, "، ".join(reasons_m[:2]) or "زخم محايد"),
        "volume": (round(v_score, 1), v_score >= min_score, "، ".join(reasons_v[:2]) or "حجم محايد"),
        "timing": (round(t_score, 1), t_score >= min_score, "، ".join(reasons_t[:2]) or "توقيت محايد"),
    }

    passed_count = sum(1 for _, ok, _ in fam_items.values() if ok)
    weights = {"structure": 0.30, "momentum": 0.30, "volume": 0.25, "timing": 0.15}
    weighted_score = round(sum(fam_items[k][0] * weights[k] for k in weights), 1)

    return {
        **fam_items,
        "passed_count": passed_count,
        "weighted_score": weighted_score,
        "is_priority": passed_count >= min_pass,
    }


@st.cache_data(ttl=1800)
def scan_core_priority_stocks(symbols: list[str], min_score: float = 60.0, min_pass: int = 3) -> list[dict]:
    """تجميع الأسهم التي نجحت في 3 من 4 أو أكثر في المجموعة الأساسية (الأولويات)."""
    core = []
    for sym in symbols[:35]:
        hist = fetch_daily_history(sym)
        if hist.empty:
            continue
        res = score_four_families(hist, min_score=min_score, min_pass=min_pass)
        if res["passed_count"] >= min_pass:
            core.append({
                "symbol": sym,
                "passed_count": res["passed_count"],
                "weighted_score": res["weighted_score"],
                "structure": res["structure"][0],
                "momentum": res["momentum"][0],
                "volume": res["volume"][0],
                "timing": res["timing"][0],
            })
    core.sort(key=lambda x: (x["passed_count"], x["weighted_score"]), reverse=True)
    return core


def render_families_and_core_tables(symbol: str, fam: dict, core_stocks: list[dict], min_pass: int):
    """تيبل المجاميع الأربع + تيبل المجموعة الأساسية (الأولويات) فوق الشاشة ببيز أزرق والكتابة أبيض."""
    cols = [
        ("الهيكل", "structure"),
        ("الزخم", "momentum"),
        ("السيولة", "volume"),
        ("التوقيت", "timing"),
    ]
    ths = "".join(f"<th>{label}</th>" for label, _ in cols) + "<th>الأولوية</th>"
    tds = []
    for _, key in cols:
        sc, ok, reason = fam[key]
        cls = "fam-pass" if ok else "fam-fail"
        status = "ناجح" if ok else "فشل"
        tds.append(
            f'<td class="{cls}"><div>{sc:.0f}/100 ({status})</div><div class="fam-sub">{reason}</div></td>'
        )
    passed = fam["passed_count"]
    pill = (
        f'<span class="prio-pill">أولوية ({passed}/4)</span>'
        if passed >= min_pass
        else f'<span class="norm-pill">{passed}/4</span>'
    )
    tds.append(f'<td><div>{pill}</div><div class="fam-sub">موزون: {fam["weighted_score"]:.1f}</div></td>')

    if core_stocks:
        chips_html = "".join(
            f'<span class="core-chip {"core-chip-active" if item["symbol"] == symbol else ""}">'
            f'{item["symbol"]} ({item["passed_count"]}/4 · {item["weighted_score"]:.0f})</span>'
            for item in core_stocks[:12]
        )
        core_summary = f'{len(core_stocks)} سهم مرشح'
    else:
        chips_html = '<span class="core-chip">لا توجد أسهم محققة للحد الحالي</span>'
        core_summary = "0 سهم"

    html = (
        '<div class="fam-table-wrap">'
        f'<table class="fam-table"><thead><tr><th>السهم</th>{ths}</tr></thead>'
        f'<tbody><tr><td><b>{symbol}</b><div class="fam-sub">المجاميع الأربع</div></td>{"".join(tds)}</tr></tbody></table>'
        f'<table class="fam-table" style="margin-top:8px;"><thead><tr><th>المجموعة الأساسية (الأولويات: {min_pass}/4 فأكثر)</th><th style="width:140px;">الإجمالي</th></tr></thead>'
        f'<tbody><tr><td><div class="core-chips">{chips_html}</div></td><td><b>{core_summary}</b></td></tr></tbody></table>'
        '</div>'
    )
    st.markdown(html, unsafe_allow_html=True)


def build_chart_signals(daily_df: pd.DataFrame, interval: str) -> pd.DataFrame:
    """
    حساب إشارات MACD by Signal على اليومي (D) وتأكيدها على الأسبوعي (W)
    مع RSI (14) و Stochastic (14, 3, 3) في أوضاع شراء على نفس الفريم المختار.
    """
    d
