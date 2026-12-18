import streamlit as st
import yfinance as yf
import pandas as pd
import pandas_ta as ta
import plotly.graph_objects as go
from plotly.subplots import make_subplots

# 1. إعدادات الصفحة
st.set_page_config(page_title="EGX Pro Screener", page_icon="📈", layout="wide")

st.markdown("""
<style>
    .block-container { padding-top: 1.5rem; padding-bottom: 1.5rem; }
    div[data-testid="stMetric"] {
        background-color: #1e222d;
        padding: 15px;
        border-radius: 10px;
        border-left: 4px solid #00c853;
    }
</style>
""", unsafe_allow_html=True)

# 2. نظام الحماية بـ Username و Password (من Streamlit Secrets)
def check_login():
    if "authenticated" not in st.session_state:
        st.session_state["authenticated"] = False

    if not st.session_state["authenticated"]:
        col1, col2, col3 = st.columns([1, 2, 1])
        with col2:
            st.title("🔐 منصة تحليل البورصة المصرية")
            user = st.text_input("اسم المستخدم (Username)")
            pwd = st.text_input("كلمة المرور (Password)", type="password")
            if st.button("تسجيل الدخول", use_container_width=True):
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

# 3. قائمة أسهم البورصة المصرية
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
    df.ta.ema(length=20, append=True)
    df.ta.ema(length=50, append=True)
    df.ta.rsi(length=14, append=True)
    df.ta.macd(fast=12, slow=26, signal=9, append=True)
    df.ta.bbands(length=20, std=2, append=True)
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
            signals.append("✅ EMA20 فوق EMA50 (اتجاه صاعد)")
        if last["MACD_12_26_9"] > last["MACDs_12_26_9"]:
            score += 50
            signals.append("✅ تقاطع MACD إيجابي")

    elif strategy == "الزخم والارتداد (RSI + Bollinger)":
        if 30 <= last["RSI_14"] <= 55 and last["RSI_14"] > prev["RSI_14"]:
            score += 50
            signals.append(f"✅ RSI ({last['RSI_14']:.1f}) يبدأ في الصعود")
        if last["Close"] <= last["BBL_20_2.0"] * 1.03:
            score += 50
            signals.append("✅ السعر قريب من الحد السفلي لبولينجر")

    elif strategy == "انفجار السيولة (Volume Breakout)":
        if last["Volume"] > last["Vol_MA20"] * 1.5:
            score += 60
            signals.append("✅ حجم تداول أعلى من المتوسط بـ 50%")
        if last["Close"] > prev["High"]:
            score += 40
            signals.append("✅ اختراق قمة جلسة أمس")

    else:  # التحليل الشامل
        if last["EMA_20"] > last["EMA_50"]:
            score += 25
            signals.append("✅ اتجاه صاعد (EMA)")
        if last["MACD_12_26_9"] > last["MACDs_12_26_9"]:
            score += 25
            signals.append("✅ زخم إيجابي (MACD)")
        if 40 <= last["RSI_14"] <= 70:
            score += 25
            signals.append(f"✅ RSI صحي ({last['RSI_14']:.1f})")
        if last["Volume"] > last["Vol_MA20"]:
            score += 25
            signals.append("✅ سيولة أعلى من المتوسط")

    return score, signals

# 4. القائمة الجانبية
st.sidebar.title("⚙️ إعدادات التحليل")
selected_strategy = st.sidebar.selectbox(
    "اختر طريقة التحليل الفني:",
    [
        "التحليل الشامل",
        "الاتجاه (EMA + MACD)",
        "الزخم والارتداد (RSI + Bollinger)",
        "انفجار السيولة (Volume Breakout)",
    ],
)
selected_ticker = st.sidebar.selectbox(
    "اختر السهم للعرض التفصيلي:",
    list(EGX_STOCKS.keys()),
    format_func=lambda x: f"{EGX_STOCKS[x]} ({x})",
)

if st.sidebar.button("🔄 تحديث البيانات", use_container_width=True):
    st.cache_data.clear()
    st.rerun()

if st.sidebar.button("🚪 تسجيل الخروج", use_container_width=True):
    st.session_state["authenticated"] = False
    st.rerun()

# 5. الصفحة الرئيسية
st.title("📊 منصة تحليل البورصة المصرية (EGX Pro)")
st.caption(f"الاستراتيجية المفعلة حالياً: **{selected_strategy}**")

with st.expander("🔍 جدول فحص جميع الأسهم حسب الاستراتيجية المختارة", expanded=True):
    results = []
    for ticker, name in EGX_STOCKS.items():
        d = fetch_data(ticker, period="6mo")
        if not d.empty and len(d) > 50:
            sc, _ = evaluate_strategy(d, selected_strategy)
            last_close = d["Close"].iloc[-1]
            chg = ((last_close - d["Close"].iloc[-2]) / d["Close"].iloc[-2]) * 100
            results.append({
                "الرمز": ticker,
                "الاسم": name,
                "السعر": round(last_close, 2),
                "التغير %": round(chg, 2),
                "التقييم": sc,
                "الحالة": "🟢 إيجابي" if sc >= 50 else "🟡 حيادي",
            })
    if results:
        res_df = pd.DataFrame(results).sort_values(by="التقييم", ascending=False)
        st.dataframe(res_df, use_container_width=True, hide_index=True)

# 6. تحليل السهم المختار والرسم البياني
st.markdown("---")
df = fetch_data(selected_ticker, period="1y")
if not df.empty and len(df) > 50:
    score, signals = evaluate_strategy(df, selected_strategy)
    last = df.iloc[-1]
    prev = df.iloc[-2]
    pct_change = ((last["Close"] - prev["Close"]) / prev["Close"]) * 100

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("السهم", selected_ticker, EGX_STOCKS[selected_ticker])
    c2.metric("آخر سعر", f"{last['Close']:.2f} ج.م", f"{pct_change:.2f}%")
    c3.metric("تقييم الاستراتيجية", f"{score} / 100")
    c4.metric("مؤشر RSI (14)", f"{last['RSI_14']:.1f}")

    if signals:
        st.success(" | ".join(signals))
    else:
        st.warning("لا توجد إشارات شراء قوية حسب هذه الاستراتيجية حالياً.")

    fig = make_subplots(
        rows=2, cols=1, shared_xaxes=True,
        vertical_spacing=0.05, row_heights=[0.7, 0.3]
    )
    fig.add_trace(go.Candlestick(
        x=df.index, open=df["Open"], high=df["High"],
        low=df["Low"], close=df["Close"], name="السعر"
    ), row=1, col=1)
    fig.add_trace(go.Scatter(x=df.index, y=df["EMA_20"], name="EMA 20", line=dict(color="#2962ff", width=1.5)), row=1, col=1)
    fig.add_trace(go.Scatter(x=df.index, y=df["EMA_50"], name="EMA 50", line=dict(color="#ff6d00", width=1.5)), row=1, col=1)
    fig.add_trace(go.Bar(x=df.index, y=df["Volume"], name="السيولة", marker_color="#455a64"), row=2, col=1)

    fig.update_layout(
        template="plotly_dark", height=600,
        xaxis_rangeslider_visible=False,
        margin=dict(l=20, r=20, t=30, b=20)
    )
    st.plotly_chart(fig, use_container_width=True)
else:
    st.error("تعذر سحب بيانات هذا السهم حالياً من Yahoo Finance.")