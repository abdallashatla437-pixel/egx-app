import streamlit as st
import yfinance as yf
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

# 1. إعدادات الصفحة
st.set_page_config(
    page_title="EGX Pro Terminal",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded",
)

# 2. تصميم CSS عصري احترافي (TradingView Dark Style)
st.markdown("""
<style>
    /* الخلفية العامة والخطوط */
    .stApp {
        background-color: #0b0e14;
        color: #e6edf3;
    }
    .block-container {
        padding-top: 1.2rem;
        padding-bottom: 2rem;
        max-width: 1400px;
    }
    /* تنسيق القائمة الجانبية */
    section[data-testid="stSidebar"] {
        background-color: #111620;
        border-right: 1px solid #1f2937;
    }
    /* تنسيق كروت الأرقام (Metrics) */
    div[data-testid="stMetric"] {
        background: linear-gradient(145deg, #161b26, #111620);
        border: 1px solid #242f40;
        border-radius: 12px;
        padding: 16px 20px;
        box-shadow: 0 4px 12px rgba(0, 0, 0, 0.25);
        transition: transform 0.2s ease, border-color 0.2s ease;
    }
    div[data-testid="stMetric"]:hover {
        transform: translateY(-2px);
        border-color: #00c853;
    }
    div[data-testid="stMetricLabel"] {
        color: #94a3b8 !important;
        font-size: 0.9rem !important;
        font-weight: 500;
    }
    div[data-testid="stMetricValue"] {
        color: #f8fafc !important;
        font-size: 1.6rem !important;
        font-weight: 700;
    }
    /* تنسيق العنوان الرئيسي (Header Banner) */
    .hero-header {
        background: linear-gradient(90deg, #131b2c 0%, #0f2922 100%);
        border: 1px solid #1f3a34;
        border-radius: 14px;
        padding: 18px 24px;
        margin-bottom: 20px;
        display: flex;
        justify-content: space-between;
        align-items: center;
    }
    .hero-title {
        font-size: 1.65rem;
        font-weight: 800;
        color: #ffffff;
        margin: 0;
    }
    .hero-sub {
        font-size: 0.92rem;
        color: #94a3b8;
        margin-top: 4px;
    }
    /* كارت تسجيل الدخول */
    .login-card {
        background: #131926;
        border: 1px solid #243044;
        border-radius: 16px;
        padding: 32px;
        box-shadow: 0 10px 30px rgba(0, 0, 0, 0.45);
        margin-top: 60px;
        text-align: center;
    }
    /* تنسيق التبويبات */
    button[data-baseweb="tab"] {
        font-size: 1rem !important;
        font-weight: 600 !important;
        color: #94a3b8 !important;
        padding: 10px 20px !important;
    }
    button[data-baseweb="tab"][aria-selected="true"] {
        color: #00e676 !important;
        border-bottom-color: #00e676 !important;
    }
    /* كروت الإشارات */
    .signal-box {
        background-color: #12211d;
        border-right: 4px solid #00e676;
        border-radius: 8px;
        padding: 12px 16px;
        margin-bottom: 8px;
        font-size: 0.95rem;
        color: #d1fae5;
    }
    .signal-empty {
        background-color: #241b15;
        border-right: 4px solid #f59e0b;
        border-radius: 8px;
        padding: 12px 16px;
        color: #fde68a;
    }
</style>
""", unsafe_allow_html=True)

# 3. نظام الحماية بـ Username و Password (من Streamlit Secrets)
def check_login():
    if "authenticated" not in st.session_state:
        st.session_state["authenticated"] = False

    if not st.session_state["authenticated"]:
        _, col2, _ = st.columns([1.2, 1.6, 1.2])
        with col2:
            st.markdown("""
            <div class="login-card">
                <h1 style="margin-bottom:4px;">📈 EGX Pro Terminal</h1>
                <p style="color:#94a3b8; margin-bottom:0;">منصة التحليل الفني الذكي للبورصة المصرية</p>
            </div>
            """, unsafe_allow_html=True)
            with st.form("login_form"):
                user = st.text_input("اسم المستخدم (Username)", placeholder="أدخل اسم المستخدم")
                pwd = st.text_input("كلمة المرور (Password)", type="password", placeholder="أدخل كلمة المرور")
                submit = st.form_submit_button("🔐 تسجيل الدخول", use_container_width=True, type="primary")
                if submit:
                    try:
                        expected_user = st.secrets["auth"]["username"]
                        expected_pwd = st.secrets["auth"]["password"]
                    except Exception:
                        st.error("تأكد من إضافة [auth] في إعدادات Secrets على Streamlit.")
                        return False
                    if user == expected_user and pwd == expected_pwd:
                        st.session_state["authenticated"] = True
                        st.rerun()
                    else:
                        st.error("اسم المستخدم أو كلمة المرور غير صحيحة")
        return False
    return True

if not check_login():
    st.stop()

# 4. قائمة أسهم البورصة المصرية
EGX_STOCKS = {
    "COMI.CA": "البنك التجاري الدولي (CIB)",
    "TMGH.CA": "مجموعة طلعت مصطفى",
    "SWDY.CA": "السويدي إليكتريك",
    "ETEL.CA": "المصرية للاتصالات",
    "FWRY.CA": "فوري لتكنولوجيا البنوك",
    "AMOC.CA": "أموك",
    "ABUK.CA": "أبو قير للأسمدة",
    "MFPC.CA": "موبكو",
    "SKPC.CA": "سيدي كرير",
    "HELI.CA": "مصر الجديدة للإسكان",
    "PHDC.CA": "بالم هيلز",
    "EMFD.CA": "إعمار مصر",
    "HRHO.CA": "إي إف جي القابضة (هيرميس)",
    "ESRS.CA": "حديد عز",
    "EAST.CA": "الشرقية للدخان",
    "ORWE.CA": "النساجون الشرقيون",
    "JUFO.CA": "جهينة",
    "EFID.CA": "إيديتا",
    "CCAP.CA": "القلعة",
    "ADIB.CA": "مصرف أبوظبي الإسلامي",
}

@st.cache_data(ttl=1800)
def fetch_data(ticker, period="1y"):
    df = yf.download(ticker, period=period, interval="1d", progress=False)
    if df.empty:
        return df
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)

    # EMA 20 & 50
    df["EMA_20"] = df["Close"].ewm(span=20, adjust=False).mean()
    df["EMA_50"] = df["Close"].ewm(span=50, adjust=False).mean()

    # RSI 14
    delta = df["Close"].diff()
    gain = delta.clip(lower=0).ewm(com=13, adjust=False).mean()
    loss = (-delta.clip(upper=0)).ewm(com=13, adjust=False).mean()
    rs = gain / loss.replace(0, float("nan"))
    df["RSI_14"] = 100 - (100 / (1 + rs))

    # MACD (12, 26, 9)
    ema12 = df["Close"].ewm(span=12, adjust=False).mean()
    ema26 = df["Close"].ewm(span=26, adjust=False).mean()
    df["MACD_12_26_9"] = ema12 - ema26
    df["MACDs_12_26_9"] = df["MACD_12_26_9"].ewm(span=9, adjust=False).mean()

    # Bollinger Bands (20, 2)
    bb_mid = df["Close"].rolling(20).mean()
    bb_std = df["Close"].rolling(20).std()
    df["BBM_20_2.0"] = bb_mid
    df["BBU_20_2.0"] = bb_mid + 2 * bb_std
    df["BBL_20_2.0"] = bb_mid - 2 * bb_std

    # Volume MA20
    df["Vol_MA20"] = df["Volume"].rolling(20).mean()
    return df

def evaluate_strategy(df, strategy):
    last = df.iloc[-1]
    prev = df.iloc[-2]
    signals = []
    score = 0

    if strategy == "الاتجاه (EMA + MACD)":
        if last["EMA_20"] > last["EMA_50"]:
            score += 50
            signals.append("✅ EMA20 فوق EMA50 (اتجاه صاعد واضح)")
        if last["MACD_12_26_9"] > last["MACDs_12_26_9"]:
            score += 50
            signals.append("✅ تقاطع MACD إيجابي أعلى من خط الإشارة")

    elif strategy == "الزخم والارتداد (RSI + Bollinger)":
        if 30 <= last["RSI_14"] <= 55 and last["RSI_14"] > prev["RSI_14"]:
            score += 50
            signals.append(f"✅ مؤشر RSI ({last['RSI_14']:.1f}) يبدأ في الارتداد والصعود")
        if last["Close"] <= last["BBL_20_2.0"] * 1.03:
            score += 50
            signals.append("✅ السعر قريب من الحد السفلي لبولينجر (منطقة ارتداد)")

    elif strategy == "انفجار السيولة (Volume Breakout)":
        if last["Volume"] > last["Vol_MA20"] * 1.5:
            score += 60
            signals.append("✅ حجم تداول أعلى من المتوسط بـ 50% (دخول سيولة)")
        if last["Close"] > prev["High"]:
            score += 40
            signals.append("✅ اختراق وإغلاق أعلى من قمة جلسة أمس")

    else:  # التحليل الشامل
        if last["EMA_20"] > last["EMA_50"]:
            score += 25
            signals.append("✅ اتجاه صاعد (EMA 20 > EMA 50)")
        if last["MACD_12_26_9"] > last["MACDs_12_26_9"]:
            score += 25
            signals.append("✅ زخم إيجابي (MACD صاعد)")
        if 40 <= last["RSI_14"] <= 70:
            score += 25
            signals.append(f"✅ مؤشر RSI في منطقة صحية ({last['RSI_14']:.1f})")
        if last["Volume"] > last["Vol_MA20"]:
            score += 25
            signals.append("✅ سيولة أعلى من متوسط 20 جلسة")

    return score, signals

# 5. القائمة الجانبية
st.sidebar.markdown("## ⚙️ لوحة التحكم")
st.sidebar.caption("تحكم في الاستراتيجية والسهم والفترة الزمنية")
st.sidebar.markdown("---")

selected_strategy = st.sidebar.selectbox(
    "🎯 استراتيجية الفحص الفني",
    [
        "التحليل الشامل",
        "الاتجاه (EMA + MACD)",
        "الزخم والارتداد (RSI + Bollinger)",
        "انفجار السيولة (Volume Breakout)",
    ],
)
selected_ticker = st.sidebar.selectbox(
    "📌 السهم المختار للتحليل",
    list(EGX_STOCKS.keys()),
    format_func=lambda x: f"{EGX_STOCKS[x]} ({x.replace('.CA', '')})",
)
chart_period = st.sidebar.select_slider(
    "⏱️ الفترة الزمنية للشارت",
    options=["3mo", "6mo", "1y", "2y"],
    value="6mo",
)
show_bb = st.sidebar.checkbox("إظهار Bollinger Bands على الشارت", value=True)

st.sidebar.markdown("---")
col_btn1, col_btn2 = st.sidebar.columns(2)
if col_btn1.button("🔄 تحديث", use_container_width=True):
    st.cache_data.clear()
    st.rerun()
if col_btn2.button("🚪 خروج", use_container_width=True):
    st.session_state["authenticated"] = False
    st.rerun()

# 6. الهيدر العلوي
st.markdown(f"""
<div class="hero-header">
    <div>
        <div class="hero-title">📈 منصة تحليل البورصة المصرية (EGX Pro)</div>
        <div class="hero-sub">الاستراتيجية المفعلة: <b style="color:#00e676;">{selected_strategy}</b> &nbsp;|&nbsp; عدد الأسهم المفحوصة: <b>{len(EGX_STOCKS)} سهم</b></div>
    </div>
</div>
""", unsafe_allow_html=True)

# 7. تجميع بيانات الفحص السريع للسوق
results = []
for ticker, name in EGX_STOCKS.items():
    d = fetch_data(ticker, period="6mo")
    if not d.empty and len(d) > 50:
        sc, _ = evaluate_strategy(d, selected_strategy)
        last_close = float(d["Close"].iloc[-1])
        prev_close = float(d["Close"].iloc[-2])
        chg = ((last_close - prev_close) / prev_close) * 100
        rsi_val = float(d["RSI_14"].iloc[-1])
        results.append({
            "الرمز": ticker.replace(".CA", ""),
            "اسم السهم": name,
            "السعر (ج.م)": round(last_close, 2),
            "التغير %": round(chg, 2),
            "RSI": round(rsi_val, 1),
            "التقييم": sc,
            "الحالة": "🟢 إيجابي" if sc >= 75 else ("🟡 متابعة" if sc >= 50 else "⚪ حيادي"),
        })

# 8. ملخص سريع للسوق في الأعلى
if results:
    res_df = pd.DataFrame(results).sort_values(by=["التقييم", "التغير %"], ascending=False)
    pos_count = len(res_df[res_df["التقييم"] >= 50])
    top_stock = res_df.iloc[0]
    gainers = len(res_df[res_df["التغير %"] > 0])

    k1, k2, k3, k4 = st.columns(4)
    k1.metric("إجمالي الأسهم", f"{len(res_df)}")
    k2.metric("أسهم إيجابية (≥50)", f"{pos_count}", f"{gainers} صاعد اليوم")
    k3.metric("أعلى تقييم", f"{top_stock['الرمز']}", f"{top_stock['التقييم']} / 100")
    k4.metric("أفضل أداء يومي", f"{res_df.loc[res_df['التغير %'].idxmax(), 'الرمز']}", f"{res_df['التغير %'].max():.2f}%")

st.markdown("<br>", unsafe_allow_html=True)

# 9. التبويبات الرئيسية
tab1, tab2, tab3 = st.tabs(["📊 فحص السوق (Screener)", "📈 الشارت التفصيلي", "⚡ إشارات السهم المختار"])

# --- التبويب 1: جدول الفحص ---
with tab1:
    if results:
        st.dataframe(
            res_df,
            use_container_width=True,
            hide_index=True,
            column_config={
                "التقييم": st.column_config.ProgressColumn(
                    "التقييم (من 100)",
                    min_value=0,
                    max_value=100,
                    format="%d%%",
                ),
                "التغير %": st.column_config.NumberColumn(
                    "التغير اليومي %",
                    format="%.2f%%",
                ),
                "السعر (ج.م)": st.column_config.NumberColumn(
                    "السعر (ج.م)",
                    format="%.2f",
                ),
            },
            height=520,
        )
    else:
        st.warning("تعذر جلب بيانات السوق حالياً.")

# --- جلب بيانات السهم المختار للتبويب 2 و 3 ---
df = fetch_data(selected_ticker, period=chart_period)

# --- التبويب 2: الشارت التفصيلي ---
with tab2:
    if not df.empty and len(df) > 50:
        last = df.iloc[-1]
        prev = df.iloc[-2]
        pct_change = ((last["Close"] - prev["Close"]) / prev["Close"]) * 100
        score, signals = evaluate_strategy(df, selected_strategy)

        c1, c2, c3, c4 = st.columns(4)
        c1.metric("السهم المختار", selected_ticker.replace(".CA", ""), EGX_STOCKS[selected_ticker])
        c2.metric("آخر سعر", f"{last['Close']:.2f} ج.م", f"{pct_change:.2f}%")
        c3.metric("تقييم الاستراتيجية", f"{score} / 100")
        c4.metric("مؤشر RSI (14)", f"{last['RSI_14']:.1f}")

        # ألوان أعمدة حجم التداول حسب اتجاه الشمعة
        vol_colors = ["#00e676" if c >= o else "#ff5252" for c, o in zip(df["Close"], df["Open"])]

        fig = make_subplots(
            rows=3, cols=1, shared_xaxes=True,
            vertical_spacing=0.04,
            row_heights=[0.60, 0.20, 0.20],
        )

        # الشموع اليابانية
        fig.add_trace(go.Candlestick(
            x=df.index, open=df["Open"], high=df["High"],
            low=df["Low"], close=df["Close"],
            increasing_line_color="#00e676", decreasing_line_color="#ff5252",
            name="السعر"
        ), row=1, col=1)

        # المتوسطات المتحركة
        fig.add_trace(go.Scatter(x=df.index, y=df["EMA_20"], name="EMA 20", line=dict(color="#2979ff", width=1.6)), row=1, col=1)
        fig.add_trace(go.Scatter(x=df.index, y=df["EMA_50"], name="EMA 50", line=dict(color="#ff9100", width=1.6)), row=1, col=1)

        # بولينجر باند
        if show_bb:
            fig.add_trace(go.Scatter(x=df.index, y=df["BBU_20_2.0"], name="BB Upper", line=dict(color="rgba(148,163,184,0.45)", width=1, dash="dot")), row=1, col=1)
            fig.add_trace(go.Scatter(x=df.index, y=df["BBL_20_2.0"], name="BB Lower", line=dict(color="rgba(148,163,184,0.45)", width=1, dash="dot"), fill="tonexty", fillcolor="rgba(148,163,184,0.06)"), row=1, col=1)

        # حجم التداول
        fig.add_trace(go.Bar(x=df.index, y=df["Volume"], name="السيولة", marker_color=vol_colors, opacity=0.8), row=2, col=1)

        # مؤشر RSI
        fig.add_trace(go.Scatter(x=df.index, y=df["RSI_14"], name="RSI 14", line=dict(color="#a855f7", width=1.8)), row=3, col=1)
        fig.add_hline(y=70, line_dash="dash", line_color="#ff5252", line_width=1, row=3, col=1)
        fig.add_hline(y=30, line_dash="dash", line_color="#00e676", line_width=1, row=3, col=1)

        fig.update_layout(
            template="plotly_dark",
            paper_bgcolor="#0b0e14",
            plot_bgcolor="#111620",
            height=680,
            xaxis_rangeslider_visible=False,
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
            margin=dict(l=15, r=15, t=40, b=15),
        )
        fig.update_xaxes(showgrid=True, gridcolor="#1f2937")
        fig.update_yaxes(showgrid=True, gridcolor="#1f2937")
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.error("تعذر سحب بيانات هذا السهم حالياً من Yahoo Finance.")

# --- التبويب 3: الإشارات ---
with tab3:
    if not df.empty and len(df) > 50:
        score, signals = evaluate_strategy(df, selected_strategy)
        st.subheader(f"📌 تحليل سهم {EGX_STOCKS[selected_ticker]} ({selected_ticker.replace('.CA', '')})")
        st.progress(score / 100, text=f"قوة الإشارة حسب استراتيجية {selected_strategy}: {score} / 100")

        if signals:
            for sig in signals:
                st.markdown(f'<div class="signal-box">{sig}</div>', unsafe_allow_html=True)
        else:
            st.markdown('<div class="signal-empty">⚠️ لا توجد إشارات شراء واضحة لهذا السهم حسب الاستراتيجية المختارة حالياً.</div>', unsafe_allow_html=True)
