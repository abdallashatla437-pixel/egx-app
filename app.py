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
    .stApp {
        background-color: #0b0e14;
        color: #e6edf3;
    }
    .block-container {
        padding-top: 1.2rem;
        padding-bottom: 2rem;
        max-width: 1400px;
    }
    section[data-testid="stSidebar"] {
        background-color: #111620;
        border-right: 1px solid #1f2937;
    }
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
        font-size: 1.55rem !important;
        font-weight: 700;
    }
    .hero-header {
        background: linear-gradient(90deg, #131b2c 0%, #0f2922 100%);
        border: 1px solid #1f3a34;
        border-radius: 14px;
        padding: 18px 24px;
        margin-bottom: 20px;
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
    .login-card {
        background: #131926;
        border: 1px solid #243044;
        border-radius: 16px;
        padding: 32px;
        box-shadow: 0 10px 30px rgba(0, 0, 0, 0.45);
        margin-top: 60px;
        text-align: center;
    }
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
    .reason-card {
        background: linear-gradient(145deg, #13221d, #0f172a);
        border: 1px solid #1f4d3d;
        border-right: 5px solid #00e676;
        border-radius: 12px;
        padding: 18px 22px;
        margin: 15px 0;
    }
    .reason-title {
        color: #00e676;
        font-size: 1.1rem;
        font-weight: 700;
        margin-bottom: 8px;
    }
    .basis-badge {
        display: inline-block;
        background-color: #1e3a8a;
        color: #bfdbfe;
        padding: 4px 12px;
        border-radius: 20px;
        font-size: 0.85rem;
        font-weight: 600;
        margin-bottom: 10px;
    }
    .signal-box {
        background-color: #12211d;
        border-right: 4px solid #00e676;
        border-radius: 8px;
        padding: 10px 14px;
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
def fetch_data(ticker, period="5y"):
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
        basis = "تحليل كلاسيكي (اتجاهي + متوسطات متحركة)"
        if last["EMA_20"] > last["EMA_50"]:
            score += 50
            signals.append("✅ المتوسط الأسي EMA20 يتداول أعلى من EMA50 (تأكيد اتجاه صاعد)")
        if last["MACD_12_26_9"] > last["MACDs_12_26_9"]:
            score += 50
            signals.append("✅ تقاطع MACD إيجابي أعلى من خط الإشارة (زخم شرائي)")

    elif strategy == "الزخم والارتداد (RSI + Bollinger)":
        basis = "تحليل زخم وتشبع سعري (ارتداد من دعوم)"
        if 30 <= last["RSI_14"] <= 55 and last["RSI_14"] > prev["RSI_14"]:
            score += 50
            signals.append(f"✅ مؤشر القوة النسبية RSI ({last['RSI_14']:.1f}) يبدأ في الارتداد والصعود")
        if last["Close"] <= last["BBL_20_2.0"] * 1.03:
            score += 50
            signals.append("✅ السعر قريب من الحد السفلي لبولينجر باند (منطقة دعم وارتداد محتمل)")

    elif strategy == "انفجار السيولة (Volume Breakout)":
        basis = "تحليل سيولة وحجم تداول (اختراق سعري)"
        if last["Volume"] > last["Vol_MA20"] * 1.5:
            score += 60
            signals.append("✅ حجم التداول أعلى من متوسط 20 جلسة بأكثر من 50% (دخول سيولة عالية)")
        if last["Close"] > prev["High"]:
            score += 40
            signals.append("✅ الشمعة أغلقت أعلى من قمة جلسة أمس (اختراق إيجابي)")

    else:  # التحليل الشامل
        basis = "تحليل شامل مدمج (كلاسيكي اتجاهي + زخم + سيولة)"
        if last["EMA_20"] > last["EMA_50"]:
            score += 25
            signals.append("✅ تحليل كلاسيكي: اتجاه صاعد (EMA 20 > EMA 50)")
        if last["MACD_12_26_9"] > last["MACDs_12_26_9"]:
            score += 25
            signals.append("✅ تحليل زخم: تقاطع MACD إيجابي")
        if 40 <= last["RSI_14"] <= 70:
            score += 25
            signals.append(f"✅ تحليل زخم: مؤشر RSI في منطقة صحية ({last['RSI_14']:.1f})")
        if last["Volume"] > last["Vol_MA20"]:
            score += 25
            signals.append("✅ تحليل سيولة: حجم تداول أعلى من متوسط 20 جلسة")

    return score, signals, basis


# حفظ السهم المختار في الـ Session State
if "active_ticker" not in st.session_state:
    st.session_state["active_ticker"] = "COMI.CA"

# 5. القائمة الجانبية
st.sidebar.markdown("## ⚙️ لوحة التحكم")
st.sidebar.caption("تحكم في الاستراتيجية والفترة الزمنية")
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

chart_period = st.sidebar.select_slider(
    "⏱️ الفترة الزمنية للشارت",
    options=["1y", "2y", "5y", "max"],
    value="5y",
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
        <div class="hero-sub">الاستراتيجية المفعلة: <b style="color:#00e676;">{selected_strategy}</b> &nbsp;|&nbsp; اضغط على أي سهم في الجدول لعرض شارت 5 سنين وسبب الاختيار</div>
    </div>
</div>
""", unsafe_allow_html=True)

# 7. تجميع بيانات الفحص السريع للسوق
results = []
for ticker, name in EGX_STOCKS.items():
    d = fetch_data(ticker, period="6mo")
    if not d.empty and len(d) > 50:
        sc, _, basis = evaluate_strategy(d, selected_strategy)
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
            "الأساس": basis.split("(")[0].strip(),
            "الحالة": "🟢 إيجابي" if sc >= 75 else ("🟡 متابعة" if sc >= 50 else "⚪ حيادي"),
        })

# 8. ملخص سريع للسوق في الأعلى
if results:
    res_df = pd.DataFrame(results).sort_values(by=["التقييم", "التغير %"], ascending=False).reset_index(drop=True)
    pos_count = len(res_df[res_df["التقييم"] >= 50])
    top_stock = res_df.iloc[0]
    gainers = len(res_df[res_df["التغير %"] > 0])

    k1, k2, k3, k4 = st.columns(4)
    k1.metric("إجمالي الأسهم", f"{len(res_df)}")
    k2.metric("أسهم إيجابية (≥50)", f"{pos_count}", f"{gainers} صاعد اليوم")
    k3.metric("أعلى تقييم", f"{top_stock['الرمز']}", f"{top_stock['التقييم']} / 100")
    k4.metric("أفضل أداء يومي", f"{res_df.loc[res_df['التغير %'].idxmax(), 'الرمز']}", f"{res_df['التغير %'].max():.2f}%")

st.markdown("<br>", unsafe_allow_html=True)

# 9. جدول فحص السوق التفاعلي (اضغط على أي سهم لاختياره!)
st.subheader("📊 جدول فحص السوق — اضغط على أي صف لعرض تحليله والشارت")
if results:
    selection = st.dataframe(
        res_df,
        use_container_width=True,
        hide_index=True,
        on_select="rerun",
        selection_mode="single-row",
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
        height=380,
    )
    if selection and selection.selection and selection.selection.rows:
        idx = selection.selection.rows[0]
        picked_symbol = res_df.iloc[idx]["الرمز"] + ".CA"
        st.session_state["active_ticker"] = picked_symbol
else:
    st.warning("تعذر جلب بيانات السوق حالياً.")

# 10. عرض السهم المختار (أسباب الاختيار + شارت 5 سنين + شمعة الإشارة)
st.markdown("---")
active_ticker = st.session_state["active_ticker"]
df = fetch_data(active
