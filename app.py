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
    d = daily_df.copy()
    d["macd_d"], d["sig_d"] = calc_macd(d["Close"])
    d["macd_cross_up_d"] = (d["macd_d"] > d["sig_d"]) & (d["macd_d"].shift(1) <= d["sig_d"].shift(1))

    w = pd.DataFrame({
        "Open": d["Open"].resample("W-SUN").first(),
        "High": d["High"].resample("W-SUN").max(),
        "Low": d["Low"].resample("W-SUN").min(),
        "Close": d["Close"].resample("W-SUN").last(),
        "daily_buy_cross": d["macd_cross_up_d"].resample("W-SUN").max().fillna(0).astype(bool),
    }).dropna(subset=["Close"])
    w["macd_w"], w["sig_w"] = calc_macd(w["Close"])
    w["macd_bull_w"] = w["macd_w"] > w["sig_w"]

    if interval == "W":
        base = w.copy()
    else:
        base = d.copy()
        w_aligned = w["macd_bull_w"].reindex(base.index, method="ffill").fillna(False)
        base["macd_bull_w"] = w_aligned

    base["rsi"] = calc_rsi(base["Close"], 14)
    base["stoch_k"], base["stoch_d"] = calc_stochastic(base, 14, 3)

    rsi_bull = (base["rsi"] > 40) & (base["rsi"] < 75)
    stoch_bull = base["stoch_k"] > base["stoch_d"]

    base["sig_D"] = d["macd_cross_up_d"].reindex(base.index).fillna(False) & rsi_bull & stoch_bull
    base["sig_W"] = base["sig_D"] & base["macd_bull_w"]
    return base


def render_main_chart_with_signals(symbol: str, interval: str, df_sig: pd.DataFrame):
    """نفس الشارت الرئيسي للسهم: شموع + إشارات D/W مرسومة مباشرة عليه، وتحته RSI وStochastic."""
    tail = df_sig.tail(140).copy()
    labels = [dt.strftime("%Y-%m-%d") for dt in tail.index]
    payload = json.dumps({
        "symbol": f"{symbol} ({interval})",
        "labels": labels,
        "open": tail["Open"].round(4).tolist(),
        "high": tail["High"].round(4).tolist(),
        "low": tail["Low"].round(4).tolist(),
        "close": tail["Close"].round(4).tolist(),
        "sig_d": tail["sig_D"].astype(bool).tolist(),
        "sig_w": tail["sig_W"].astype(bool).tolist(),
    })

    html = textwrap.dedent(
        """
        <div style="background:#ffffff;border:1px solid #dbe2ea;border-radius:12px;padding:8px;">
          <canvas id="main_egx_canvas" style="width:100%;height:440px;display:block;"></canvas>
        </div>
        <script>
        (function() {
          const data = __PAYLOAD__;
          const canvas = document.getElementById("main_egx_canvas");
          const ctx = canvas.getContext("2d");
          const dpr = window.devicePixelRatio || 1;
          const rect = canvas.getBoundingClientRect();
          canvas.width = Math.max(600, rect.width) * dpr;
          canvas.height = 440 * dpr;
          ctx.scale(dpr, dpr);

          const W = canvas.width / dpr;
          const H = canvas.height / dpr;
          const padL = 14, padR = 64, padT = 26, padB = 34;
          const plotW = W - padL - padR;
          const plotH = H - padT - padB;

          const n = data.close.length;
          if (!n) return;
          const minV = Math.min(...data.low);
          const maxV = Math.max(...data.high);
          const span = (maxV - minV) || 1;

          const yOf = (v) => padT + (1 - (v - minV) / span) * plotH;
          const step = plotW / n;
          const candleW = Math.max(2, Math.min(10, step * 0.62));

          ctx.fillStyle = "#ffffff";
          ctx.fillRect(0, 0, W, H);

          ctx.strokeStyle = "#e2e8f0";
          ctx.lineWidth = 1;
          ctx.font = "11px sans-serif";
          ctx.fillStyle = "#475569";
          for (let i = 0; i <= 4; i++) {
            const val = minV + (span * i) / 4;
            const y = yOf(val);
            ctx.beginPath();
            ctx.moveTo(padL, y);
            ctx.lineTo(W - padR, y);
            ctx.stroke();
            ctx.fillText(val.toFixed(2), W - padR + 6, y + 4);
          }

          for (let i = 0; i < n; i++) {
            const x = padL + i * step + step / 2;
            const o = data.open[i], h = data.high[i], l = data.low[i], c = data.close[i];
            const isUp = c >= o;
            const col = isUp ? "#16a34a" : "#dc2626";

            ctx.strokeStyle = col;
            ctx.beginPath();
            ctx.moveTo(x, yOf(h));
            ctx.lineTo(x, yOf(l));
            ctx.stroke();

            const yOpen = yOf(o), yClose = yOf(c);
            const top = Math.min(yOpen, yClose);
            const bodyH = Math.max(2, Math.abs(yClose - yOpen));
            ctx.fillStyle = col;
            ctx.fillRect(x - candleW / 2, top, candleW, bodyH);

            const markerY = yOf(l) + 14;
            if (data.sig_w[i]) {
              ctx.fillStyle = "#0f766e";
              ctx.font = "bold 12px sans-serif";
              ctx.textAlign = "center";
              ctx.fillText("W", x, markerY);
              ctx.fillText("W", x, markerY + 13);
            } else if (data.sig_d[i]) {
              ctx.fillStyle = "#1d6fd6";
              ctx.font = "bold 12px sans-serif";
              ctx.textAlign = "center";
              ctx.fillText("D", x, markerY);
              ctx.fillText("D", x, markerY + 13);
            }
          }

          ctx.fillStyle = "#64748b";
          ctx.font = "11px sans-serif";
          ctx.textAlign = "center";
          const every = Math.max(1, Math.floor(n / 7));
          for (let i = 0; i < n; i += every) {
            const x = padL + i * step + step / 2;
            ctx.fillText(data.labels[i].slice(0, 7), x, H - 8);
          }

          ctx.fillStyle = "#0f2942";
          ctx.font = "bold 13px sans-serif";
          ctx.textAlign = "right";
          ctx.fillText(data.symbol, W - padR - 6, 16);
        })();
        </script>
        """
    ).replace("__PAYLOAD__", payload)

    components.html(html, height=462, scrolling=False)

    st.caption("RSI (14)")
    st.line_chart(tail[["rsi"]], height=145, width="stretch")

    st.caption("Stochastic (14, 3, 3)")
    st.line_chart(tail[["stoch_k", "stoch_d"]], height=145, width="stretch")


def format_turnover(val):
    if val >= 1e9:
        return f"{val/1e9:.2f} مليار"
    if val >= 1e6:
        return f"{val/1e6:.2f} م"
    if val >= 1e3:
        return f"{val/1e3:.0f} ألف"
    return f"{val:.0f}"


def render_tradingview_chart(tv_symbol, interval="D", height=720):
    sym_js = json.dumps(tv_symbol)
    int_js = json.dumps(interval)
    tpl = textwrap.dedent(
        """
        <div class="tradingview-widget-container" style="height:__H__px;width:100%;">
          <div id="tv_chart_container" style="height:__H__px;width:100%;"></div>
          <script type="text/javascript" src="https://s3.tradingview.com/tv.js"></script>
          <script type="text/javascript">
          new TradingView.widget({
            "autosize": true,
            "symbol": __SYM__,
            "interval": __INT__,
            "timezone": "Africa/Cairo",
            "theme": "light",
            "style": "1",
            "locale": "ar_AE",
            "enable_publishing": false,
            "withdateranges": true,
            "hide_side_toolbar": false,
            "allow_symbol_change": true,
            "save_image": true,
            "studies": ["MASimple@tv-basicstudies", "RSI@tv-basicstudies", "MACD@tv-basicstudies"],
            "show_popup_button": true,
            "popup_width": "1200",
            "popup_height": "750",
            "container_id": "tv_chart_container"
          });
          </script>
        </div>
        """
    )
    html = tpl.replace("__H__", str(height)).replace("__SYM__", sym_js).replace("__INT__", int_js)
    components.html(html, height=height + 10, scrolling=False)


st.session_state.setdefault("selected_tv_symbol", "EGX:COMI")
st.session_state.setdefault("selected_symbol", "COMI")
st.session_state.setdefault("tv_interval", "D")
st.session_state.setdefault("sort_col", "turnover")
st.session_state.setdefault("chart_engine", "signals")
st.session_state.setdefault("min_fam_score", 60.0)
st.session_state.setdefault("min_fam_pass", 3)
st.session_state.setdefault("only_priority", False)

df_egx = fetch_egx_scanner()
total_stocks = len(df_egx)

top_h, btn_h = st.columns([6, 1])
with top_h:
    st.markdown(
        f'<div class="top-bar">'
        f'<div style="display:flex;align-items:center;gap:10px;">'
        f'<span class="badge">EGX</span>'
        f'<div><b>منصة البورصة المصرية — TradingView</b>'
        f'<div style="font-size:0.75rem;color:#cbd5e1;">إجمالي الأسهم: {total_stocks} سهم | مصدر القائمة: TradingView Scanner (تأخير 15 دقيقة)</div></div></div>'
        f'<div style="font-size:0.8rem;color:#e2e8f0;">آخر تحديث: {datetime.now().strftime("%I:%M %p")}</div>'
        f'</div>',
        unsafe_allow_html=True,
    )
with btn_h:
    if st.button("↻ تحديث البيانات", width="stretch", type="primary"):
        st.cache_data.clear()
        st.rerun()

# ───────── تبديل العرض: الشارت / محرك الاختيار ─────────
ctrl_cols = st.columns([2, 1.4, 1.4, 1.4])
with ctrl_cols[0]:
    mode = st.radio("العرض", ["الشارت", "محرك الاختيار"], horizontal=True, label_visibility="collapsed")
with ctrl_cols[1]:
    st.session_state["min_fam_score"] = st.number_input("حد نجاح المجموعة", min_value=30.0, max_value=95.0, value=float(st.session_state["min_fam_score"]), step=5.0)
with ctrl_cols[2]:
    st.session_state["min_fam_pass"] = st.selectbox("أولوية من 4", [2, 3, 4], index=[2, 3, 4].index(int(st.session_state["min_fam_pass"])))
with ctrl_cols[3]:
    st.session_state["only_priority"] = st.checkbox("إظهار الأولويات فقط", value=bool(st.session_state["only_priority"]))

if mode == "محرك الاختيار":
    if render_engine_tab is None:
        st.error(f"تعذر تحميل المحرك: {ENGINE_ERR!r}")
        st.info("تأكد إن egx_engine.py و egx_tab.py مرفوعين على GitHub جنب app.py، وإن فولدر data/ موجود.")
    else:
        try:
            render_engine_tab()
        except Exception as e:
            st.error(f"خطأ أثناء تشغيل المحرك: {e!r}")
    st.stop()

if df_egx.empty:
    st.warning("مفيش بيانات راجعة حالياً. جرّب زر التحديث أو تأكد من اتصال السيرفر بـ scanner.tradingview.com.")
    st.stop()

sel_sym = st.session_state["selected_symbol"]
daily_hist = fetch_daily_history(sel_sym)
fam_res = score_four_families(
    daily_hist,
    min_score=float(st.session_state["min_fam_score"]),
    min_pass=int(st.session_state["min_fam_pass"]),
)
core_stocks = scan_core_priority_stocks(
    df_egx["symbol"].tolist(),
    min_score=float(st.session_state["min_fam_score"]),
    min_pass=int(st.session_state["min_fam_pass"]),
)
core_symbols_set = {item["symbol"] for item in core_stocks}

render_families_and_core_tables(sel_sym, fam_res, core_stocks, int(st.session_state["min_fam_pass"]))

right_list_col, left_chart_col = st.columns([1.25, 3.75], gap="small")

with right_list_col:
    st.markdown('<div class="card">', unsafe_allow_html=True)
    search_q = st.text_input("ابحث", placeholder="ابحث باسم أو رمز السهم...", label_visibility="collapsed")

    s1, s2, s3 = st.columns(3)
    if s1.button("السيولة", width="stretch", type="primary" if st.session_state["sort_col"] == "turnover" else "secondary"):
        st.session_state["sort_col"] = "turnover"
        st.rerun()
    if s2.button("التغيير", width="stretch", type="primary" if st.session_state["sort_col"] == "chg_pct" else "secondary"):
        st.session_state["sort_col"] = "chg_pct"
        st.rerun()
    if s3.button("أبجدي", width="stretch", type="primary" if st.session_state["sort_col"] == "symbol" else "secondary"):
        st.session_state["sort_col"] = "symbol"
        st.rerun()

    view_df = df_egx.copy()
    if st.session_state["only_priority"] and core_symbols_set:
        view_df = view_df[view_df["symbol"].isin(core_symbols_set)]
    if search_q.strip():
        ql = search_q.strip().lower()
        view_df = view_df[
            view_df["symbol"].str.lower().str.contains(ql, regex=False)
            | view_df["company"].str.lower().str.contains(ql, regex=False)
        ]

    sort_col = st.session_state["sort_col"]
    asc = sort_col == "symbol"
    view_df = view_df.sort_values(sort_col, ascending=asc)
    st.caption(f"عرض {len(view_df)} من {total_stocks} سهم")

    with st.container(height=640, border=False):
        for _, r in view_df.iterrows():
            sym = r["symbol"]
            tv_sym = r["tv_symbol"]
            chg = r["chg_pct"]
            sign = "+" if chg >= 0 else ""
            is_sel = st.session_state["selected_tv_symbol"] == tv_sym
            is_core = "★ " if sym in core_symbols_set else ""

            label = f"{'◀ ' if is_sel else ''}{is_core}{sym}  |  {r['price']:.2f}  |  {sign}{chg:.2f}%"
            if st.button(label, key=f"stk_{tv_sym}", width="stretch", type="primary" if is_sel else "secondary"):
                st.session_state["selected_tv_symbol"] = tv_sym
                st.session_state["selected_symbol"] = sym
                st.rerun()

            st.markdown(
                f'<div class="stock-meta">'
                f'<span style="max-width:52%;overflow:hidden;white-space:nowrap;text-overflow:ellipsis;">{r["company"]}</span>'
                f'<span>فتح: <b>{r["open_price"]:.2f}</b> | تداول: <b>{format_turnover(r["turnover"])}</b></span>'
                f'</div>',
                unsafe_allow_html=True,
            )
    st.markdown('</div>', unsafe_allow_html=True)

with left_chart_col:
    tf_options = {
        "15 دقيقة": "15",
        "4 ساعات": "240",
        "يومي": "D",
        "أسبوعي": "W",
        "شهري": "M",
    }
    tf_cols = st.columns([1, 1, 1, 1, 1, 2, 1])
    for i, (label, code) in enumerate(tf_options.items()):
        with tf_cols[i]:
            act = st.session_state["tv_interval"] == code
            if st.button(label, key=f"tf_{code}", width="stretch", type="primary" if act else "secondary"):
                st.session_state["tv_interval"] = code
                st.rerun()

    sel_tv = st.session_state["selected_tv_symbol"]
    row_sel = df_egx[df_egx["tv_symbol"] == sel_tv]
    with tf_cols[5]:
        if not row_sel.empty:
            rs = row_sel.iloc[0]
            sign = "+" if rs["chg_pct"] >= 0 else ""
            c_hex = "#15803d" if rs["chg_pct"] >= 0 else "#dc2626"
            st.markdown(
                f'<div style="text-align:left;padding:4px 8px;font-size:0.9rem;">'
                f'<b>{rs["symbol"]}</b> — {rs["company"]} | '
                f'سعر: <b>{rs["price"]:.2f}</b> | فتح: <b>{rs["open_price"]:.2f}</b> | '
                f'<span style="color:{c_hex};font-weight:800;">{sign}{rs["chg_pct"]:.2f}%</span> | '
                f'تداول: <b>{format_turnover(rs["turnover"])}</b>'
                f'</div>',
                unsafe_allow_html=True,
            )
    with tf_cols[6]:
        eng_label = "TradingView" if st.session_state["chart_engine"] == "signals" else "إشارات D/W"
        if st.button(eng_label, key="toggle_engine", width="stretch", type="secondary"):
            st.session_state["chart_engine"] = "tv" if st.session_state["chart_engine"] == "signals" else "signals"
            st.rerun()

    if st.session_state["chart_engine"] == "signals":
        if daily_hist.empty:
            st.warning("تعذر جلب البيانات التاريخية لإشارات D/W، تم عرض شارت TradingView.")
            render_tradingview_chart(sel_tv, interval=st.session_state["tv_interval"], height=710)
        else:
            df_sig = build_chart_signals(daily_hist, st.session_state["tv_interval"])
            render_main_chart_with_signals(st.session_state["selected_symbol"], st.session_state["tv_interval"], df_sig)
    else:
        render_tradingview_chart(sel_tv, interval=st.session_state["tv_interval"], height=710)
