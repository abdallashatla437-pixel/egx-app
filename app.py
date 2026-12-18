import streamlit as st
import yfinance as yf
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

st.set_page_config(page_title="EGX Pro Terminal", page_icon="📈", layout="wide", initial_sidebar_state="expanded")

st.markdown("""
<style>
    .stApp { background-color: #0b0e14; color: #e6edf3; }
    .block-container { padding-top: 1.2rem; padding-bottom: 2rem; max-width: 1400px; }
    section[data-testid="stSidebar"] { background-color: #111620; border-right: 1px solid #1f2937; }
    div[data-testid="stMetric"] {
        background: linear-gradient(145deg, #161b26, #111620);
        border: 1px solid #242f40; border-radius: 12px; padding: 16px 20px;
    }
    div[data-testid="stMetricLabel"] { color: #94a3b8 !important; font-size: 0.9rem !important; }
    div[data-testid="stMetricValue"] { color: #f8fafc !important; font-size: 1.55rem !important; font-weight: 700; }
    .hero-header {
        background: linear-gradient(90deg, #131b2c 0%, #0f2922 100%);
        border: 1px solid #1f3a34; border-radius: 14px; padding: 18px 24px; margin-bottom: 20px;
    }
    .hero-title { font-size: 1.65rem; font-weight: 800; color: #ffffff; margin: 0; }
    .hero-sub { font-size: 0.92rem; color: #94a3b8; margin-top: 4px; }
    .login-card {
        background: #131926; border: 1px solid #243044; border-radius: 16px;
        padding: 32px; margin-top: 60px; text-align: center;
    }
    .reason-card {
        background: linear-gradient(145deg, #13221d, #0f172a);
        border: 1px solid #1f4d3d; border-right: 5px solid #00e676;
        border-radius: 12px; padding: 18px 22px; margin: 15px 0;
    }
    .reason-title { color: #00e676; font-size: 1.1rem; font-weight: 700; margin-bottom: 8px; }
    .basis-badge {
        display: inline-block; background-color: #1e3a8a; color: #bfdbfe;
        padding: 4px 12px; border-radius: 20px; font-size: 0.85rem; font-weight: 600; margin-bottom: 10px;
    }
    .signal-box {
        background-color: #12211d; border-right: 4px solid #00e676;
        border-radius: 8px; padding: 10px 14px; margin-bottom: 8px; font-size: 0.95rem; color: #d1fae5;
    }
    .signal-empty {
        background-color: #241b15; border-right: 4px solid #f59e0b;
        border-radius: 8px; padding: 12px 16px; color: #fde68a;
    }
</style>
""", unsafe_allow_html=True)

def check_login():
    if "authenticated" not in st.session_state:
        st.session_state["authenticated"] = False
    if not st.session_state["authenticated"]:
        _, col2, _ = st.columns([1.2, 1.6, 1.2])
        with col2:
            st.markdown('<div class="login-card"><h1>📈 EGX Pro Terminal</h1><p style="color:#94a3b8;">منصة التحليل الفني الذكي للبورصة المصرية</p></div>', unsafe_allow_html=True)
            with st.form("login_form"):
                user = st.text_input("اسم المستخدم (Username)")
                pwd = st.text_input("كلمة المرور (Password)", type="password")
                if st.form_submit_button("🔐 تسجيل الدخول", use_container_width=True, type="primary"):
                    try:
                        if user == st.secrets["auth"]["username"] and pwd == st.secrets["auth"]["password"]:
                            st.session_state["authenticated"] = True
                            st.rerun()
                        else:
                            st.error("اسم المستخدم أو كلمة المرور غير صحيحة")
                    except Exception:
                        st.error("تأكد من إضافة [auth] في Secrets.")
        return False
    return True

if not check_login():
    st.stop()

EGX_STOCKS = {
    "COMI.CA": "البنك التجاري الدولي (CIB)", "TMGH.CA": "مجموعة طلعت مصطفى", "SWDY.CA": "السويدي إليكتريك",
    "ETEL.CA": "المصرية للاتصالات", "FWRY.CA": "فوري لتكنولوجيا البنوك", "AMOC.CA": "أموك",
    "ABUK.CA": "أبو قير للأسمدة", "MFPC.CA": "موبكو", "SKPC.CA": "سيدي كرير",
    "HELI.CA": "مصر الجديدة للإسكان", "PHDC.CA": "بالم هيلز", "EMFD.CA": "إعمار مصر",
    "HRHO.CA": "إي إف جي القابضة (هيرميس)", "ESRS.CA": "حديد عز", "EAST.CA": "الشرقية للدخان",
    "ORWE.CA": "النساجون الشرقيون", "JUFO.CA": "جهينة", "EFID.CA": "إيديتا",
    "CCAP.CA": "القلعة", "ADIB.CA": "مصرف أبوظبي الإسلامي",
}

@st.cache_data(ttl=1800)
def fetch_data(ticker, period="5y"):
    df = yf.download(ticker, period=period, interval="1d", progress=False)
    if df.empty:
        return df
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)
    df["EMA_20"] = df["Close"].ewm(span=20, adjust=False).mean()
    df["EMA_50"] = df["Close"].ewm(span=50, adjust=False).mean()
    delta = df["Close"].diff()
    gain = delta.clip(lower=0).ewm(com=13, adjust=False).mean()
    loss = (-delta.clip(upper=0)).ewm(com=13, adjust=False).mean()
    df["RSI_14"] = 100 - (100 / (1 + (gain / loss.replace(0, float("nan")))))
    ema12 = df["Close"].ewm(span=12, adjust=False).mean()
    ema26 = df["Close"].ewm(span=26, adjust=False).mean()
    df["MACD_12_26_9"] = ema12 - ema26
    df["MACDs_12_26_9"] = df["MACD_12_26_9"].ewm(span=9, adjust=False).mean()
    bb_mid = df["Close"].rolling(20).mean()
    bb_std = df["Close"].rolling(20).std()
    df["BBU_20_2.0"] = bb_mid + 2 * bb_std
    df["BBL_20_2.0"] = bb_mid - 2 * bb_std
    df["Vol_MA20"] = df["Volume"].rolling(20).mean()
    return df

def evaluate_strategy(df, strategy):
    last, prev = df.iloc[-1], df.iloc[-2]
    signals, score = [], 0
    if strategy == "الاتجاه (EMA + MACD)":
        basis = "تحليل كلاسيكي (اتجاهي + متوسطات متحركة)"
        if last["EMA_20"] > last["EMA_50"]:
            score += 50; signals.append("✅ EMA20 أعلى من EMA50 (اتجاه صاعد)")
        if last["MACD_12_26_9"] > last["MACDs_12_26_9"]:
            score += 50; signals.append("✅ تقاطع MACD إيجابي أعلى من خط الإشارة")
    elif strategy == "الزخم والارتداد (RSI + Bollinger)":
        basis = "تحليل زخم وتشبع سعري (ارتداد من دعوم)"
        if 30 <= last["RSI_14"] <= 55 and last["RSI_14"] > prev["RSI_14"]:
            score += 50; signals.append(f"✅ مؤشر RSI ({last['RSI_14']:.1f}) يبدأ في الارتداد")
        if last["Close"] <= last["BBL_20_2.0"] * 1.03:
            score += 50; signals.append("✅ السعر قريب من الحد السفلي لبولينجر")
    elif strategy == "انفجار السيولة (Volume Breakout)":
        basis = "تحليل سيولة وحجم تداول (اختراق سعري)"
        if last["Volume"] > last["Vol_MA20"] * 1.5:
            score += 60; signals.append("✅ حجم التداول أعلى من المتوسط بـ 50%")
        if last["Close"] > prev["High"]:
            score += 40; signals.append("✅ اختراق قمة جلسة أمس")
    else:
        basis = "تحليل شامل مدمج (كلاسيكي + زخم + سيولة)"
        if last["EMA_20"] > last["EMA_50"]:
            score += 25; signals.append("✅ اتجاه صاعد (EMA 20 > EMA 50)")
        if last["MACD_12_26_9"] > last["MACDs_12_26_9"]:
            score += 25; signals.append("✅ زخم إيجابي (MACD صاعد)")
        if 40 <= last["RSI_14"] <= 70:
            score += 25; signals.append(f"✅ RSI صحي ({last['RSI_14']:.1f})")
        if last["Volume"] > last["Vol_MA20"]:
            score += 25; signals.append("✅ سيولة أعلى من المتوسط")
    return score, signals, basis

if "active_ticker" not in st.session_state:
    st.session_state["active_ticker"] = "COMI.CA"

st.sidebar.markdown("## ⚙️ لوحة التحكم")
selected_strategy = st.sidebar.selectbox("🎯 استراتيجية الفحص", ["التحليل الشامل", "الاتجاه (EMA + MACD)", "الزخم والارتداد (RSI + Bollinger)", "انفجار السيولة (Volume Breakout)"])
chart_period = st.sidebar.select_slider("⏱️ الفترة الزمنية", options=["1y", "2y", "5y", "max"], value="5y")
show_bb = st.sidebar.checkbox("إظهار Bollinger Bands", value=True)
c_b1, c_b2 = st.sidebar.columns(2)
if c_b1.button("🔄 تحديث", use_container_width=True):
    st.cache_data.clear(); st.rerun()
if c_b2.button("🚪 خروج", use_container_width=True):
    st.session_state["authenticated"] = False; st.rerun()

st.markdown(f'<div class="hero-header"><div class="hero-title">📈 منصة تحليل البورصة المصرية (EGX Pro)</div><div class="hero-sub">الاستراتيجية: <b style="color:#00e676;">{selected_strategy}</b> | اضغط على أي سهم في الجدول لعرض شارت 5 سنين وسبب الاختيار</div></div>', unsafe_allow_html=True)

results = []
for ticker, name in EGX_STOCKS.items():
    d = fetch_data(ticker, period="6mo")
    if not d.empty and len(d) > 50:
        sc, _, basis = evaluate_strategy(d, selected_strategy)
        lc, pc = float(d["Close"].iloc[-1]), float(d["Close"].iloc[-2])
        results.append({
            "الرمز": ticker.replace(".CA", ""), "اسم السهم": name,
            "السعر (ج.م)": round(lc, 2), "التغير %": round(((lc - pc) / pc) * 100, 2),
            "RSI": round(float(d["RSI_14"].iloc[-1]), 1), "التقييم": sc,
            "الأساس": basis.split("(")[0].strip(),
            "الحالة": "🟢 إيجابي" if sc >= 75 else ("🟡 متابعة" if sc >= 50 else "⚪ حيادي"),
        })

if results:
    res_df = pd.DataFrame(results).sort_values(by=["التقييم", "التغير %"], ascending=False).reset_index(drop=True)
    k1, k2, k3, k4 = st.columns(4)
    k1.metric("إجمالي الأسهم", f"{len(res_df)}")
    k2.metric("أسهم إيجابية (≥50)", f"{len(res_df[res_df['التقييم'] >= 50])}", f"{len(res_df[res_df['التغير %'] > 0])} صاعد اليوم")
    k3.metric("أعلى تقييم", f"{res_df.iloc[0]['الرمز']}", f"{res_df.iloc[0]['التقييم']} / 100")
    k4.metric("أفضل أداء يومي", f"{res_df.loc[res_df['التغير %'].idxmax(), 'الرمز']}", f"{res_df['التغير %'].max():.2f}%")

st.subheader("📊 جدول فحص السوق — اضغط على أي صف لعرض تحليله والشارت")
if results:
    sel = st.dataframe(
        res_df, use_container_width=True, hide_index=True, on_select="rerun", selection_mode="single-row",
        column_config={
            "التقييم": st.column_config.ProgressColumn("التقييم (من 100)", min_value=0, max_value=100, format="%d%%"),
            "التغير %": st.column_config.NumberColumn("التغير %", format="%.2f%%"),
            "السعر (ج.م)": st.column_config.NumberColumn("السعر (ج.م)", format="%.2f"),
        }, height=380,
    )
    if sel and sel.selection and sel.selection.rows:
        st.session_state["active_ticker"] = res_df.iloc[sel.selection.rows[0]]["الرمز"] + ".CA"

st.markdown("---")
active_ticker = st.session_state["active_ticker"]
df = fetch_data(active_ticker, period=chart_period)
if not df.empty and len(df) > 50:
    score, signals, basis = evaluate_strategy(df, selected_strategy)
    last, sig_date = df.iloc[-1], df.index[-1]
    sig_str = sig_date.strftime("%Y-%m-%d")
    sig_html = "".join([f'<div class="signal-box">{s}</div>' for s in signals]) if signals else '<div class="signal-empty">⚠️ لا توجد إشارات شراء قوية لهذا السهم على هذه الشمعة.</div>'
    st.markdown(f'<div class="reason-card"><div class="reason-title">🔍 لماذا تم اختيار سهم {EGX_STOCKS[active_ticker]} ({active_ticker.replace(".CA", "")})؟</div><span class="basis-badge">الأساس الفني: {basis}</span><p style="color:#cbd5e1;"><b>شمعة الإشارة:</b> <span style="color:#facc15;">{sig_str}</span> | <b>السعر:</b> {last["Close"]:.2f} ج.م | <b>التقييم:</b> <span style="color:#00e676;">{score}/100</span></p>{sig_html}</div>', unsafe_allow_html=True)

    vcol = ["#00e676" if c >= o else "#ff5252" for c, o in zip(df["Close"], df["Open"])]
    fig = make_subplots(rows=3, cols=1, shared_xaxes=True, vertical_spacing=0.04, row_heights=[0.60, 0.20, 0.20])
    fig.add_trace(go.Candlestick(x=df.index, open=df["Open"], high=df["High"], low=df["Low"], close=df["Close"], increasing_line_color="#00e676", decreasing_line_color="#ff5252", name="السعر"), row=1, col=1)
    fig.add_trace(go.Scatter(x=[sig_date], y=[last["High"] * 1.04], mode="markers+text", marker=dict(symbol="triangle-down", size=14, color="#facc15"), text=[f"شمعة الإشارة ({sig_str})"], textposition="top center", textfont=dict(color="#facc15", size=11), name="شمعة التصفية"), row=1, col=1)
    fig.add_trace(go.Scatter(x=df.index, y=df["EMA_20"], name="EMA 20", line=dict(color="#2979ff", width=1.4)), row=1, col=1)
    fig.add_trace(go.Scatter(x=df.index, y=df["EMA_50"], name="EMA 50", line=dict(color="#ff9100", width=1.4)), row=1, col=1)
    if show_bb:
        fig.add_trace(go.Scatter(x=df.index, y=df["BBU_20_2.0"], name="BB Upper", line=dict(color="rgba(148,163,184,0.35)", width=1, dash="dot")), row=1, col=1)
        fig.add_trace(go.Scatter(x=df.index, y=df["BBL_20_2.0"], name="BB Lower", line=dict(color="rgba(148,163,184,0.35)", width=1, dash="dot"), fill="tonexty", fillcolor="rgba(148,163,184,0.05)"), row=1, col=1)
    fig.add_trace(go.Bar(x=df.index, y=df["Volume"], name="السيولة", marker_color=vcol, opacity=0.8), row=2, col=1)
    fig.add_trace(go.Scatter(x=df.index, y=df["RSI_14"], name="RSI 14", line=dict(color="#a855f7", width=1.6)), row=3, col=1)
    fig.add_hline(y=70, line_dash="dash", line_color="#ff5252", line_width=1, row=3, col=1)
    fig.add_hline(y=30, line_dash="dash", line_color="#00e676", line_width=1, row=3, col=1)
    fig.update_layout(title=f"الشارت التاريخي لسهم {EGX_STOCKS[active_ticker]} ({chart_period})", template="plotly_dark", paper_bgcolor="#0b0e14", plot_bgcolor="#111620", height=700, xaxis_rangeslider_visible=False, legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1), margin=dict(l=15, r=15, t=60, b=15))
    fig.update_xaxes(showgrid=True, gridcolor="#1f2937"); fig.update_yaxes(showgrid=True, gridcolor="#1f2937")
    st.plotly_chart(fig, use_container_width=True)
else:
    st.error("تعذر سحب بيانات هذا السهم حالياً من Yahoo Finance.")
