import streamlit as st
import yfinance as yf
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from datetime import datetime

st.set_page_config(
    page_title="محلّل البورصة المصرية | EGX",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# تصميم Light Mode بنظام الفريمات (RTL)
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Cairo:wght@400;600;700;800&display=swap');
    html, body, [class*="css"] {
        font-family: 'Cairo', sans-serif;
        direction: rtl;
    }
    .stApp {
        background-color: #f3f5f8;
        color: #0f172a;
    }
    .block-container {
        padding-top: 1rem;
        padding-bottom: 2rem;
        max-width: 1460px;
    }
    .top-frame {
        background: #ffffff;
        border: 1px solid #dbe2ea;
        border-radius: 14px;
        padding: 14px 20px;
        margin-bottom: 12px;
        box-shadow: 0 1px 3px rgba(15, 23, 42, 0.04);
    }
    .badge-egx {
        background: #0f2942;
        color: #ffffff;
        font-weight: 800;
        padding: 6px 12px;
        border-radius: 8px;
        font-size: 0.95rem;
        display: inline-block;
    }
    .pill-status {
        background: #eef2f6;
        color: #334155;
        border: 1px solid #cbd5e1;
        border-radius: 999px;
        padding: 5px 14px;
        font-size: 0.82rem;
        font-weight: 700;
        display: inline-block;
    }
    .kpi-grid {
        display: grid;
        grid-template-columns: repeat(5, 1fr);
        gap: 10px;
        margin-bottom: 12px;
    }
    .kpi-box {
        background: #ffffff;
        border: 1px solid #dbe2ea;
        border-radius: 12px;
        padding: 12px 14px;
        text-align: center;
    }
    .kpi-box.zone {
        border-color: #86efac;
        background: #f0fdf4;
    }
    .kpi-label {
        font-size: 0.78rem;
        color: #64748b;
        font-weight: 600;
        margin-bottom: 4px;
    }
    .kpi-val {
        font-size: 1.05rem;
        color: #0f172a;
        font-weight: 800;
    }
    .kpi-val.green {
        color: #15803d;
    }
    .notice-amber {
        background: #fef3c7;
        border: 1px solid #f59e0b;
        color: #78350f;
        border-radius: 10px;
        padding: 10px 16px;
        font-size: 0.85rem;
        font-weight: 600;
        margin-bottom: 12px;
    }
    .frame-card {
        background: #ffffff;
        border: 1px solid #dbe2ea;
        border-radius: 14px;
        padding: 16px 18px;
        margin-bottom: 12px;
    }
    .frame-title {
        font-size: 1.05rem;
        font-weight: 800;
        color: #0f2942;
        margin-bottom: 8px;
    }
    .stock-chip {
        display: inline-block;
        background: #f8fafc;
        border: 1px solid #cbd5e1;
        border-radius: 10px;
        padding: 8px 12px;
        margin: 4px;
        font-size: 0.85rem;
    }
    .stock-chip.rec {
        border-color: #16a34a;
        background: #f0fdf4;
    }
    .stock-chip.watch {
        border-color: #d97706;
        background: #fffbeb;
    }
    .stButton > button {
        border-radius: 999px !important;
        font-weight: 700 !important;
        font-size: 0.83rem !important;
        padding: 0.38rem 0.75rem !important;
        border: 1px solid #1d6fd6 !important;
    }
</style>
""", unsafe_allow_html=True)

# نظام الحماية بـ Streamlit Secrets
def check_login():
    if "authenticated" not in st.session_state:
        st.session_state["authenticated"] = False
    if not st.session_state["authenticated"]:
        _, col, _ = st.columns([1, 1.3, 1])
        with col:
            st.markdown('<div class="frame-card" style="margin-top:60px;text-align:center;"><h3>🔐 تسجيل الدخول — محلّل البورصة المصرية</h3><p style="color:#64748b;">ادخل بياناتك للوصول إلى المنصة</p></div>', unsafe_allow_html=True)
            with st.form("login_form"):
                u = st.text_input("اسم المستخدم")
                p = st.text_input("كلمة المرور", type="password")
                if st.form_submit_button("دخول", use_container_width=True, type="primary"):
                    try:
                        if u == st.secrets["auth"]["username"] and p == st.secrets["auth"]["password"]:
                            st.session_state["authenticated"] = True
                            st.rerun()
                        else:
                            st.error("بيانات الدخول غير صحيحة")
                    except Exception:
                        st.error("أضف [auth] في Streamlit Secrets.")
        return False
    return True

if not check_login():
    st.stop()

EGX_STOCKS = {
    "COMI.CA": "البنك التجاري الدولي",
    "ETEL.CA": "المصرية للاتصالات",
    "SWDY.CA": "السويدي إليكتريك",
    "TMGH.CA": "طلعت مصطفى القابضة",
    "HRHO.CA": "إي إف جي القابضة",
    "MFPC.CA": "موبكو",
    "EAST.CA": "إيسترن كومباني",
    "FWRY.CA": "فوري",
    "ABUK.CA": "أبو قير للأسمدة",
    "AMOC.CA": "أموك",
    "SKPC.CA": "سيدي كرير",
    "HELI.CA": "مصر الجديدة للإسكان",
    "PHDC.CA": "بالم هيلز",
    "EMFD.CA": "إعمار مصر",
    "ESRS.CA": "حديد عز",
    "ORWE.CA": "النساجون الشرقيون",
    "JUFO.CA": "جهينة",
    "EFID.CA": "إيديتا",
    "CCAP.CA": "القلعة",
    "ADIB.CA": "مصرف أبوظبي الإسلامي",
}

@st.cache_data(ttl=1800)
def fetch_ohlcv(ticker, period="5y", interval="1d"):
    df = yf.download(ticker, period=period, interval=interval, progress=False)
    if df.empty:
        return df
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)
    df = df.dropna(subset=["Open", "High", "Low", "Close"]).copy()
    if len(df) < 30:
        return pd.DataFrame()

    df["EMA_20"] = df["Close"].ewm(span=20, adjust=False).mean()
    df["EMA_50"] = df["Close"].ewm(span=50, adjust=False).mean()

    delta = df["Close"].diff()
    gain = delta.clip(lower=0).ewm(com=13, adjust=False).mean()
    loss = (-delta.clip(upper=0)).ewm(com=13, adjust=False).mean()
    df["RSI_14"] = 100 - (100 / (1 + (gain / loss.replace(0, np.nan))))

    ema12 = df["Close"].ewm(span=12, adjust=False).mean()
    ema26 = df["Close"].ewm(span=26, adjust=False).mean()
    df["MACD"] = ema12 - ema26
    df["MACDs"] = df["MACD"].ewm(span=9, adjust=False).mean()
    df["MACD_HIST"] = df["MACD"] - df["MACDs"]

    df["Vol_MA20"] = df["Volume"].rolling(20).mean()
    tr = pd.concat([
        df["High"] - df["Low"],
        (df["High"] - df["Close"].shift()).abs(),
        (df["Low"] - df["Close"].shift()).abs(),
    ], axis=1).max(axis=1)
    df["ATR_14"] = tr.rolling(14).mean()
    return df

def run_manager_analysis(df):
    last, prev = df.iloc[-1], df.iloc[-2]
    close = float(last["Close"])
    prev_close = float(prev["Close"])
    chg_pct = ((close - prev_close) / max(prev_close, 0.01)) * 100

    recent = df.tail(60)
    support = float(recent["Low"].min())
    resistance = float(recent["High"].max())
    swing_range = max(resistance - support, 0.01)
    fib_pos = (resistance - close) / swing_range

    bars_from_low = len(recent) - 1 - int(np.argmin(recent["Low"].values))
    ema20 = float(last["EMA_20"])
    ema50 = float(last["EMA_50"])
    ext_pct = ((close - ema20) / max(ema20, 0.01)) * 100

    # دايفرجنس مبسط على آخر 20 شمعة
    low_20 = float(df["Low"].tail(20).min())
    macd_20 = float(df["MACD_HIST"].tail(20).min())
    bullish_div = (float(last["Low"]) <= low_20 * 1.01) and (float(last["MACD_HIST"]) > macd_20)

    # شمعة انعكاسية
    body = abs(close - float(last["Open"]))
    lower_wick = min(float(last["Open"]), close) - float(last["Low"])
    candle_bull = lower_wick >= 2 * max(body, 0.001)

    # ريـسك وهدف
    atr = float(last["ATR_14"]) if not np.isnan(last["ATR_14"]) else close * 0.03
    stop_loss = max(support * 0.99, close - 1.5 * atr)
    if stop_loss >= close:
        stop_loss = close * 0.95
    target = resistance if resistance > close * 1.03 else close + 3.0 * atr
    rr = max(target - close, 0.01) / max(close - stop_loss, 0.01)

    score = 0
    reasons = []
    if ema20 > ema50:
        score += 20; reasons.append("كلاسيكي: EMA20 أعلى من EMA50")
    if close > float(prev["High"]):
        score += 15; reasons.append("نماذج: اختراق قمة الجلسة السابقة")
    if bullish_div:
        score += 20; reasons.append("دايفرجنس شراء: تحسن الزخم مقابل القاع")
    if candle_bull:
        score += 10; reasons.append("شموع: ذيل سفلي شرائي واضح")
    if 0.35 <= fib_pos <= 0.72:
        score += 15; reasons.append(f"موجي/فيبو: منطقة تصحيح مناسبة ({fib_pos:.2f})")
    if float(last["Volume"]) > float(last["Vol_MA20"] or 0):
        score += 10; reasons.append("سيولة: حجم أعلى من متوسط 20 جلسة")
    if rr >= 1.8 and ext_pct <= 7:
        score += 10; reasons.append(f"ريسك: نسبة عائد/مخاطرة جيدة ({rr:.2f}:1)")

    high_risk = (ext_pct > 9) or (chg_pct > 8) or (rr < 1.1)
    if high_risk:
        score = max(0, score - 20)
        bucket = "مستبعد/ريسك"
    elif score >= 65:
        bucket = "مرشح"
    else:
        bucket = "مراقبة"

    return {
        "close": close, "chg_pct": chg_pct, "score": min(100, score),
        "bucket": bucket, "reasons": reasons, "support": support,
        "resistance": resistance, "fib_pos": fib_pos, "bars_from_low": bars_from_low,
        "ext_pct": ext_pct, "rr": rr, "stop_loss": stop_loss, "target": target,
        "bullish_div": bullish_div, "vol_spike": float(last["Volume"]) > float(last["Vol_MA20"] or 0) * 1.4,
        "near_bottom": fib_pos >= 0.70, "uptrend": ema20 > ema50 and float(last["MACD"]) > float(last["MACDs"]),
        "signal_date": df.index[-1],
    }

# حالة الجلسة
if "active_frame" not in st.session_state:
    st.session_state["active_frame"] = "المدير الفني"
if "selected_ticker" not in st.session_state:
    st.session_state["selected_ticker"] = "SWDY.CA"
if "timeframe" not in st.session_state:
    st.session_state["timeframe"] = "سنتين"
if "sort_by" not in st.session_state:
    st.session_state["sort_by"] = "بالقيمة"

# الهيدر العلوي
h1, h2 = st.columns([5, 1])
with h1:
    st.markdown("""
    <div class="top-frame">
        <div style="display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:10px;">
            <div style="display:flex;align-items:center;gap:10px;">
                <span class="badge-egx">EGX</span>
                <div>
                    <div style="font-size:1.3rem;font-weight:800;color:#0f172a;">محلّل البورصة المصرية</div>
                    <div style="font-size:0.82rem;color:#64748b;">فريمات تحليلية متكاملة + المدير الفني + إدارة المخاطر</div>
                </div>
            </div>
            <span class="pill-status">البيانات محدّثة</span>
        </div>
    </div>
    """, unsafe_allow_html=True)
with h2:
    if st.button("↻ تحديث", use_container_width=True):
        st.cache_data.clear()
        st.rerun()

# جمع بيانات الأسهم
rows = []
analyses = {}
for ticker, name in EGX_STOCKS.items():
    df_t = fetch_ohlcv(ticker, period="2y", interval="1d")
    if df_t.empty:
        continue
    a = run_manager_analysis(df_t)
    analyses[ticker] = a
    rows.append({
        "ticker": ticker,
        "symbol": ticker.replace(".CA", ""),
        "name": name,
        "price": a["close"],
        "chg": a["chg_pct"],
        "score": a["score"],
        "bucket": a["bucket"],
        "rr": a["rr"],
        "ext": a["ext_pct"],
        "vol_spike": a["vol_spike"],
        "bullish_div": a["bullish_div"],
        "near_bottom": a["near_bottom"],
        "uptrend": a["uptrend"],
    })

market_df = pd.DataFrame(rows)
last_session = df_t.index[-1].strftime("%d/%m/%Y") if not market_df.empty else "-"
rec_count = int((market_df["bucket"] == "مرشح").sum()) if not market_df.empty else 0
watch_count = int((market_df["bucket"] == "مراقبة").sum()) if not market_df.empty else 0
in_zone = int((market_df["score"] >= 50).sum()) if not market_df.empty else 0

# شريط KPIs
st.markdown(f"""
<div class="kpi-grid">
    <div class="kpi-box"><div class="kpi-label">آخر تحديث للتحليل</div><div class="kpi-val">{datetime.now().strftime("%d/%m/%Y %I:%M %p")}</div></div>
    <div class="kpi-box"><div class="kpi-label">آخر جلسة في سلسلة الأسعار</div><div class="kpi-val">{last_session}</div></div>
    <div class="kpi-box"><div class="kpi-label">أسهم مفحوصة</div><div class="kpi-val">{len(market_df)} سهم</div></div>
    <div class="kpi-box"><div class="kpi-label">مرشحو المدير الفني</div><div class="kpi-val">{rec_count} سهم</div></div>
    <div class="kpi-box zone"><div class="kpi-label">في المنطقة دلوقتي</div><div class="kpi-val green">{in_zone} من {len(market_df)} سهم</div></div>
</div>
<div class="notice-amber">تنويه: البيانات التاريخية من Yahoo Finance (إغلاقات يومية وليست لحظية). القرار النهائي وإدارة المخاطر مسؤوليتك.</div>
""", unsafe_allow_html=True)

# شبكة فريمات التنقل
FRAMES = [
    "المدير الفني", "فحص سهم", "الأولويات", "الموجات الصاعدة",
    "السيولة", "شراء", "دايفرجنس شراء", "اسهم القاع", "المستبعدون",
]
cols = st.columns(5)
for i, frame_name in enumerate(FRAMES):
    with cols[i % 5]:
        is_active = (st.session_state["active_frame"] == frame_name)
        label = f"● {frame_name}" if is_active else frame_name
        if st.button(label, key=f"frame_{frame_name}", use_container_width=True, type="primary" if is_active else "secondary"):
            st.session_state["active_frame"] = frame_name
            st.rerun()

active_frame = st.session_state["active_frame"]

# محتوى الفريم النشط
if active_frame == "المدير الفني":
    st.markdown('<div class="frame-card"><div class="frame-title">🧠 المدير الفني — الترشيحات، المراقبة، وفحص سهم مباشر</div>', unsafe_allow_html=True)
    c_in, c_btn = st.columns([4, 1])
    with c_in:
        custom_sym = st.text_input("أدخل رمز السهم لتحليله فوراً (مثال: COMI أو SWDY)", placeholder="مثال: COMI", label_visibility="collapsed")
    with c_btn:
        run_custom = st.button("تحليل السهم", use_container_width=True, type="primary")

    if run_custom and custom_sym.strip():
        sym_clean = custom_sym.strip().upper().replace(".CA", "") + ".CA"
        st.session_state["selected_ticker"] = sym_clean
        df_c = fetch_ohlcv(sym_clean, period="2y", interval="1d")
        if not df_c.empty:
            ac = run_manager_analysis(df_c)
            st.success(f"تم تحليل {sym_clean} | التقييم: {ac['score']}/100 | التصنيف: {ac['bucket']} | R:R {ac['rr']:.2f}:1 | SL: {ac['stop_loss']:.2f} | TP: {ac['target']:.2f}")
        else:
            st.warning("لم يتم العثور على بيانات كافية لهذا الرمز.")

    col_rec, col_watch = st.columns(2)
    with col_rec:
        st.markdown("**🟢 الأسهم اللي رشّحها المدير الفني**")
        recs = market_df[market_df["bucket"] == "مرشح"].sort_values("score", ascending=False)
        if recs.empty:
            st.caption("لا توجد أسهم مرشحة بقوة حالياً.")
        for _, r in recs.iterrows():
            st.markdown(f'<div class="stock-chip rec"><b>{r["symbol"]}</b> — {r["name"]} | {r["price"]:.2f} | تقييم {r["score"]} | R:R {r["rr"]:.2f}</div>', unsafe_allow_html=True)
    with col_watch:
        st.markdown("**🟡 الأسهم اللي بيراقبها المدير الفني**")
        watches = market_df[market_df["bucket"] == "مراقبة"].sort_values("score", ascending=False)
        if watches.empty:
            st.caption("لا توجد أسهم قيد المراقبة حالياً.")
        for _, r in watches.iterrows():
            st.markdown(f'<div class="stock-chip watch"><b>{r["symbol"]}</b> — {r["name"]} | {r["price"]:.2f} | تقييم {r["score"]} | امتداد {r["ext"]:.1f}%</div>', unsafe_allow_html=True)
    st.markdown('</div>', unsafe_allow_html=True)
    filtered_df = market_df
else:
    if active_frame == "الأولويات":
        filtered_df = market_df[market_df["score"] >= 65]
    elif active_frame == "الموجات الصاعدة":
        filtered_df = market_df[market_df["uptrend"]]
    elif active_frame == "السيولة":
        filtered_df = market_df[market_df["vol_spike"]]
    elif active_frame == "شراء":
        filtered_df = market_df[market_df["bucket"] == "مرشح"]
    elif active_frame == "دايفرجنس شراء":
        filtered_df = market_df[market_df["bullish_div"]]
    elif active_frame == "اسهم القاع":
        filtered_df = market_df[market_df["near_bottom"]]
    elif active_frame == "المستبعدون":
        filtered_df = market_df[market_df["bucket"] == "مستبعد/ريسك"]
    else:
        filtered_df = market_df

# الفريم السفلي: شارت يساري + قائمة بحث وترتيب يمينية
chart_col, list_col = st.columns([3.4, 1.3])

with list_col:
    st.markdown('<div class="frame-card">', unsafe_allow_html=True)
    q = st.text_input("رمز أو اسم", placeholder="رمز أو اسم", label_visibility="collapsed")
    s1, s2, s3 = st.columns(3)
    if s1.button("بالقيمة", use_container_width=True):
        st.session_state["sort_by"] = "بالقيمة"
    if s2.button("بالتغير", use_container_width=True):
        st.session_state["sort_by"] = "بالتغير"
    if s3.button("أبجدي", use_container_width=True):
        st.session_state["sort_by"] = "أبجدي"

    view_df = filtered_df.copy() if not filtered_df.empty else market_df.copy()
    if q.strip():
        ql = q.strip().lower()
        view_df = view_df[view_df["symbol"].str.lower().str.contains(ql) | view_df["name"].str.lower().str.contains(ql)]

    if st.session_state["sort_by"] == "بالتغير":
        view_df = view_df.sort_values("chg", ascending=False)
    elif st.session_state["sort_by"] == "أبجدي":
        view_df = view_df.sort_values("symbol", ascending=True)
    else:
        view_df = view_df.sort_values("price", ascending=False)

    for _, r in view_df.iterrows():
        chg_color = "#16a34a" if r["chg"] >= 0 else "#dc2626"
        sign = "+" if r["chg"] >= 0 else ""
        is_sel = (st.session_state["selected_ticker"] == r["ticker"])
        btn_label = f"{'▶ ' if is_sel else ''}{r['symbol']}  |  {r['price']:.2f}  |  {sign}{r['chg']:.2f}%"
        if st.button(btn_label, key=f"row_{r['ticker']}", use_container_width=True, type="primary" if is_sel else "secondary"):
            st.session_state["selected_ticker"] = r["ticker"]
            st.rerun()
        st.markdown(f"<div style='font-size:0.75rem;color:{chg_color};margin:-6px 4px 6px;'>{r['name']} — تقييم {r['score']}</div>", unsafe_allow_html=True)
    st.markdown('</div>', unsafe_allow_html=True)

with chart_col:
    st.markdown('<div class="frame-card">', unsafe_allow_html=True)
    tf_map = {
        "يومي": ("6mo", "1d"),
        "أسبوعي": ("2y", "1wk"),
        "سنة": ("1y", "1d"),
        "سنتين": ("2y", "1d"),
        "5 سنين": ("5y", "1d"),
        "10 سنين": ("10y", "1wk"),
    }
    tf_cols = st.columns(len(tf_map))
    for i, tf_name in enumerate(tf_map.keys()):
        with tf_cols[i]:
            active_tf = (st.session_state["timeframe"] == tf_name)
            if st.button(tf_name, key=f"tf_{tf_name}", use_container_width=True, type="primary" if active_tf else "secondary"):
                st.session_state["timeframe"] = tf_name
                st.rerun()

    sel_ticker = st.session_state["selected_ticker"]
    period_str, interval_str = tf_map[st.session_state["timeframe"]]
    df_chart = fetch_ohlcv(sel_ticker, period=period_str, interval=interval_str)

    if not df_chart.empty:
        ac = run_manager_analysis(df_chart)
        sign = "+" if ac["chg_pct"] >= 0 else ""
        chg_color = "#16a34a" if ac["chg_pct"] >= 0 else "#dc2626"
        st.markdown(f"""
        <div style="display:flex;align-items:baseline;gap:12px;flex-wrap:wrap;margin:8px 0 10px;">
            <span style="font-size:1.35rem;font-weight:800;">{sel_ticker.replace(".CA", "")}</span>
            <span style="color:#475569;font-weight:600;">{EGX_STOCKS.get(sel_ticker, sel_ticker)}</span>
            <span>السعر <b>{ac["close"]:.2f}</b></span>
            <span style="color:{chg_color};font-weight:700;">{sign}{ac["chg_pct"]:.2f}%</span>
            <span style="font-size:0.85rem;color:#64748b;">SL {ac["stop_loss"]:.2f} | TP {ac["target"]:.2f} | R:R {ac["rr"]:.2f}:1</span>
        </div>
        """, unsafe_allow_html=True)

        fig = make_subplots(rows=2, cols=1, shared_xaxes=True, vertical_spacing=0.04, row_heights=[0.78, 0.22])
        fig.add_trace(go.Candlestick(
            x=df_chart.index, open=df_chart["Open"], high=df_chart["High"],
            low=df_chart["Low"], close=df_chart["Close"], name="السعر",
            increasing_line_color="#16a34a", decreasing_line_color="#dc2626",
        ), row=1, col=1)
        fig.add_trace(go.Scatter(
            x=[df_chart.index[-1]], y=[float(df_chart["High"].iloc[-1]) * 1.03],
            mode="markers", marker=dict(symbol="circle", size=10, color="#16a34a"),
            name="شمعة الإشارة",
        ), row=1, col=1)
        fig.add_hline(y=ac["stop_loss"], line_dash="dot", line_color="#dc2626", row=1, col=1)
        fig.add_hline(y=ac["target"], line_dash="dot", line_color="#16a34a", row=1, col=1)

        v_colors = ["#16a34a" if c >= o else "#dc2626" for c, o in zip(df_chart["Close"], df_chart["Open"])]
        fig.add_trace(go.Bar(x=df_chart.index, y=df_chart["Volume"], marker_color=v_colors, name="الحجم"), row=2, col=1)

        fig.update_layout(
            template="plotly_white", height=540, xaxis_rangeslider_visible=False,
            margin=dict(l=10, r=55, t=20, b=20), showlegend=False,
        )
        st.plotly_chart(fig, use_container_width=True)

        if ac["reasons"]:
            st.caption("أسباب المدير الفني: " + " • ".join(ac["reasons"]))
    else:
        st.info("اختر سهماً آخر أو انتظر تحديث البيانات.")
    st.markdown('</div>', unsafe_allow_html=True)
