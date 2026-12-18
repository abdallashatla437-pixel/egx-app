import streamlit as st
import yfinance as yf
import pandas as pd
import numpy as np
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
        border: 1px solid #242f40; border-radius: 12px; padding: 14px 18px;
    }
    div[data-testid="stMetricLabel"] { color: #94a3b8 !important; font-size: 0.85rem !important; }
    div[data-testid="stMetricValue"] { color: #f8fafc !important; font-size: 1.45rem !important; font-weight: 700; }
    .hero-header {
        background: linear-gradient(90deg, #131b2c 0%, #0f2922 100%);
        border: 1px solid #1f3a34; border-radius: 14px; padding: 18px 24px; margin-bottom: 18px;
    }
    .hero-title { font-size: 1.6rem; font-weight: 800; color: #ffffff; margin: 0; }
    .hero-sub { font-size: 0.9rem; color: #94a3b8; margin-top: 4px; }
    .login-card {
        background: #131926; border: 1px solid #243044; border-radius: 16px;
        padding: 32px; margin-top: 60px; text-align: center;
    }
    .reason-card {
        background: linear-gradient(145deg, #13221d, #0f172a);
        border: 1px solid #1f4d3d; border-right: 5px solid #00e676;
        border-radius: 12px; padding: 16px 20px; margin: 12px 0;
    }
    .risk-card {
        background: linear-gradient(145deg, #1e1b2e, #111827);
        border: 1px solid #374151; border-right: 5px solid #f59e0b;
        border-radius: 12px; padding: 16px 20px; margin: 12px 0;
    }
    .reason-title { color: #00e676; font-size: 1.05rem; font-weight: 700; margin-bottom: 6px; }
    .basis-badge {
        display: inline-block; background-color: #1e3a8a; color: #bfdbfe;
        padding: 3px 10px; border-radius: 16px; font-size: 0.8rem; font-weight: 600; margin: 2px 4px 6px 0;
    }
    .signal-box {
        background-color: #12211d; border-right: 4px solid #00e676;
        border-radius: 6px; padding: 8px 12px; margin-bottom: 6px; font-size: 0.9rem; color: #d1fae5;
    }
    .signal-warn {
        background-color: #2b1d14; border-right: 4px solid #f59e0b;
        border-radius: 6px; padding: 8px 12px; margin-bottom: 6px; font-size: 0.9rem; color: #fde68a;
    }
</style>
""", unsafe_allow_html=True)

def check_login():
    if "authenticated" not in st.session_state:
        st.session_state["authenticated"] = False
    if not st.session_state["authenticated"]:
        _, col2, _ = st.columns([1.2, 1.6, 1.2])
        with col2:
            st.markdown('<div class="login-card"><h1>📈 EGX Pro Terminal</h1><p style="color:#94a3b8;">منصة التحليل الشامل وإدارة المخاطر للبورصة المصرية</p></div>', unsafe_allow_html=True)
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
    df["MACD"] = ema12 - ema26
    df["MACDs"] = df["MACD"].ewm(span=9, adjust=False).mean()
    bb_mid = df["Close"].rolling(20).mean()
    bb_std = df["Close"].rolling(20).std()
    df["BBU"] = bb_mid + 2 * bb_std
    df["BBL"] = bb_mid - 2 * bb_std
    df["Vol_MA20"] = df["Volume"].rolling(20).mean()
    tr = pd.concat([
        df["High"] - df["Low"],
        (df["High"] - df["Close"].shift()).abs(),
        (df["Low"] - df["Close"].shift()).abs()
    ], axis=1).max(axis=1)
    df["ATR_14"] = tr.rolling(14).mean()
    return df

def analyze_stock_full(df, strategy):
    last, prev = df.iloc[-1], df.iloc[-2]
    close, open_p, high, low = float(last["Close"]), float(last["Open"]), float(last["High"]), float(last["Low"])
    recent = df.tail(60)
    support = float(recent["Low"].min())
    resistance = float(recent["High"].max())
    # 1) نماذج الشموع
    body = abs(close - open_p)
    rng = max(high - low, 0.0001)
    lower_wick = min(open_p, close) - low
    upper_wick = high - max(open_p, close)
    candle = "شمعة عادية"
    if lower_wick >= 2 * body and upper_wick <= body * 0.6:
        candle = "مطرقة انعكاسية (Hammer) 🟢"
    elif prev["Close"] < prev["Open"] and close > open_p and close > prev["Open"] and open_p < prev["Close"]:
        candle = "ابتلاعي شرائي (Bullish Engulfing) 🟢"
    elif body <= rng * 0.1:
        candle = "دوجي تردد (Doji) 🟡"
    elif upper_wick >= 2 * body and lower_wick <= body * 0.6:
        candle = "شهاب هابط (Shooting Star) 🔴"

    # 2) تحليل موجي / فيبوناتشي
    swing_high = float(recent["High"].max())
    swing_low = float(recent["Low"].min())
    wave_range = max(swing_high - swing_low, 0.0001)
    fib_pos = (swing_high - close) / wave_range  # 0 = عند القمة، 1 = عند القاع
    wave_state = "تصحيح ذهبي مثالي (0.38-0.62)" if 0.35 <= fib_pos <= 0.65 else ("قريب من قمة الموجة (ممتد)" if fib_pos < 0.25 else "قريب من قاع الموجة")

    # 3) تحليل زمني (عدد الجلسات من آخر قاع وقمة)
    bars_from_low = len(recent) - 1 - int(np.argmin(recent["Low"].values))
    bars_from_high = len(recent) - 1 - int(np.argmax(recent["High"].values))
    time_note = f"{bars_from_low} جلسة من القاع | {bars_from_high} جلسة من القمة"

    # 4) محرك الريسك والامتداد
    ema20 = float(last["EMA_20"])
    atr = float(last["ATR_14"]) if not np.isnan(last["ATR_14"]) else close * 0.03
    ext_pct = ((close - ema20) / ema20) * 100
    day_chg = ((close - float(prev["Close"])) / float(prev["Close"])) * 100
    stop_loss = max(support * 0.99, close - 1.5 * atr)
    if stop_loss >= close:
        stop_loss = close - 1.5 * atr
    target = resistance if resistance > close * 1.03 else close + 3.0 * atr
    risk = max(close - stop_loss, 0.01)
    reward = max(target - close, 0.01)
    rr_ratio = reward / risk
    risk_pct = (risk / close) * 100

    if ext_pct > 8 or day_chg > 7 or rr_ratio < 1.2:
        risk_label = "🔴 ريسك عالي (لا تطارد)"
        risk_ok = False
    elif rr_ratio >= 2.0 and ext_pct <= 5:
        risk_label = "🟢 ريسك منخفض (فرصة ممتازة)"
        risk_ok = True
    else:
        risk_label = "🟡 ريسك متوسط (دخول جزئي)"
        risk_ok = True

    # 5) التقييم حسب الاستراتيجية والمدارس
    signals, score = [], 0
    if last["EMA_20"] > last["EMA_50"]:
        score += 20; signals.append("✅ كلاسيكي: اتجاه صاعد (EMA20 > EMA50)")
    if close > float(prev["High"]):
        score += 15; signals.append("✅ نماذج: اختراق قمة جلسة أمس")
    if "🟢" in candle:
        score += 15; signals.append(f"✅ شموع: ظهور نموذج {candle}")
    if 0.35 <= fib_pos <= 0.70:
        score += 15; signals.append(f"✅ موجي/فيبوناتشي: السعر في منطقة تصحيح صحية ({fib_pos:.2f})")
    if bars_from_low <= 20:
        score += 10; signals.append(f"✅ زمني: الموجة الصاعدة لسه في بدايتها ({bars_from_low} جلسة من القاع)")
    if last["MACD"] > last["MACDs"]:
        score += 10; signals.append("✅ زخم: تقاطع MACD إيجابي")
    if last["Volume"] > last["Vol_MA20"]:
        score += 15; signals.append("✅ سيولة: حجم تداول أعلى من متوسط 20 جلسة")

    # خصم نقاط لو الريسك عالي أو السهم ممتد زيادة
    if not risk_ok:
        score = max(0, score - 20)
        signals.append(f"⚠️ تحذير ريسك: السهم ممتد عن EMA20 بنسبة {ext_pct:.1f}% أو العائد للمخاطرة ضعيف ({rr_ratio:.1f}:1)")

    return {
        "score": min(100, score), "signals": signals, "candle": candle,
        "wave_state": wave_state, "fib_pos": fib_pos, "time_note": time_note,
        "bars_low": bars_from_low, "ext_pct": ext_pct, "day_chg": day_chg,
        "stop_loss": stop_loss, "target": target, "rr": rr_ratio,
        "risk_pct": risk_pct, "risk_label": risk_label, "support": support, "resistance": resistance
    }

if "active_ticker" not in st.session_state:
    st.session_state["active_ticker"] = "COMI.CA"

st.sidebar.markdown("## ⚙️ لوحة التحكم")
selected_strategy = st.sidebar.selectbox("🎯 وضع الفحص", ["التحليل الشامل (الكل + الريسك)", "موجي وفيبوناتشي", "سيولة واختراق", "كلاسيكي ونماذج"])
chart_period = st.sidebar.select_slider("⏱️ الفترة الزمنية للشارت", options=["1y", "2y", "5y", "max"], value="5y")
hide_high_risk = st.sidebar.checkbox("🛡️ إخفاء أسهم الريسك العالي", value=False)
show_bb = st.sidebar.checkbox("إظهار Bollinger Bands", value=True)
c_b1, c_b2 = st.sidebar.columns(2)
if c_b1.button("🔄 تحديث", use_container_width=True):
    st.cache_data.clear(); st.rerun()
if c_b2.button("🚪 خروج", use_container_width=True):
    st.session_state["authenticated"] = False; st.rerun()

st.markdown(f'<div class="hero-header"><div class="hero-title">📈 منصة التحليل الشامل وإدارة المخاطر (EGX Pro)</div><div class="hero-sub">دمج: <b>كلاسيكي + موجي/فيبوناتشي + زمني + شموع + سيولة + محرك الريسك (R:R)</b></div></div>', unsafe_allow_html=True)

results = []
for ticker, name in EGX_STOCKS.items():
    d = fetch_data(ticker, period="6mo")
    if not d.empty and len(d) > 60:
        a = analyze_stock_full(d, selected_strategy)
        if hide_high_risk and "🔴" in a["risk_label"]:
            continue
        results.append({
            "الرمز": ticker.replace(".CA", ""), "اسم السهم": name,
            "السعر": round(float(d["Close"].iloc[-1]), 2), "اليوم %": round(a["day_chg"], 2),
            "التقييم": a["score"], "الامتداد %": round(a["ext_pct"], 1),
            "R:R": round(a["rr"], 2), "المخاطرة": a["risk_label"],
            "الشمعة": a["candle"].split(" ")[0], "الحالة الموجية": a["wave_state"],
        })

if results:
    res_df = pd.DataFrame(results).sort_values(by=["التقييم", "R:R"], ascending=False).reset_index(drop=True)
    k1, k2, k3, k4 = st.columns(4)
    k1.metric("إجمالي الأسهم المعروضة", f"{len(res_df)}")
    k2.metric("أسهم ريسك منخفض 🟢", f"{len(res_df[res_df['المخاطرة'].str.contains('🟢')])}")
    k3.metric("أعلى تقييم شامل", f"{res_df.iloc[0]['الرمز']}", f"{res_df.iloc[0]['التقييم']} / 100")
    k4.metric("أفضل عائد/مخاطرة", f"{res_df.loc[res_df['R:R'].idxmax(), 'الرمز']}", f"{res_df['R:R'].max():.2f} : 1")

st.subheader("📊 جدول فحص السوق — اضغط على أي سهم لعرض التحليل الشامل والريسك والشارت")
if results:
    sel = st.dataframe(
        res_df, use_container_width=True, hide_index=True, on_select="rerun", selection_mode="single-row",
        column_config={
            "التقييم": st.column_config.ProgressColumn("التقييم (100)", min_value=0, max_value=100, format="%d%%"),
            "اليوم %": st.column_config.NumberColumn("اليوم %", format="%.2f%%"),
            "الامتداد %": st.column_config.NumberColumn("امتداد عن EMA20 %", format="%.1f%%"),
            "R:R": st.column_config.NumberColumn("العائد/المخاطرة", format="%.2f"),
        }, height=360,
    )
    if sel and sel.selection and sel.selection.rows:
        st.session_state["active_ticker"] = res_df.iloc[sel.selection.rows[0]]["الرمز"] + ".CA"

st.markdown("---")
active_ticker = st.session_state["active_ticker"]
df = fetch_data(active_ticker, period=chart_period)
if not df.empty and len(df) > 60:
    a = analyze_stock_full(df, selected_strategy)
    last, sig_date = df.iloc[-1], df.index[-1]
    sig_str = sig_date.strftime("%Y-%m-%d")

    r1, r2, r3, r4, r5 = st.columns(5)
    r1.metric("تقييم المخاطرة", a["risk_label"].split(" ")[0], a["risk_label"].split(" ", 1)[1])
    r2.metric("نسبة العائد/المخاطرة", f"{a['rr']:.2f} : 1")
    r3.metric("الامتداد عن EMA20", f"{a['ext_pct']:.1f}%", f"اليوم: {a['day_chg']:.2f}%")
    r4.metric("وقف الخسارة المقترح", f"{a['stop_loss']:.2f} ج.م", f"-{a['risk_pct']:.1f}%")
    r5.metric("الهدف القادم", f"{a['target']:.2f} ج.م")

    sig_html = "".join([f'<div class="{"signal-warn" if s.startswith("⚠️") else "signal-box"}">{s}</div>' for s in a["signals"]])
    st.markdown(f"""
    <div class="reason-card">
        <div class="reason-title">🔍 التقرير الشامل لسهم {EGX_STOCKS[active_ticker]} ({active_ticker.replace(".CA", "")}) — شمعة {sig_str}</div>
        <span class="basis-badge">الشمعة: {a['candle']}</span>
        <span class="basis-badge">الموجة/فيبو: {a['wave_state']}</span>
        <span class="basis-badge">الزمن: {a['time_note']}</span>
        <span class="basis-badge">دعم: {a['support']:.2f} | مقاومة: {a['resistance']:.2f}</span>
        <div style="margin-top:8px;">{sig_html}</div>
    </div>
    """, unsafe_allow_html=True)

    vcol = ["#00e676" if c >= o else "#ff5252" for c, o in zip(df["Close"], df["Open"])]
    fig = make_subplots(rows=3, cols=1, shared_xaxes=True, vertical_spacing=0.04, row_heights=[0.60, 0.20, 0.20])
    fig.add_trace(go.Candlestick(x=df.index, open=df["Open"], high=df["High"], low=df["Low"], close=df["Close"], increasing_line_color="#00e676", decreasing_line_color="#ff5252", name="السعر"), row=1, col=1)
    fig.add_trace(go.Scatter(x=[sig_date], y=[float(last["High"]) * 1.04], mode="markers+text", marker=dict(symbol="triangle-down", size=14, color="#facc15"), text=[f"شمعة الإشارة ({sig_str})"], textposition="top center", textfont=dict(color="#facc15", size=11), name="شمعة التصفية"), row=1, col=1)
    fig.add_hline(y=a["stop_loss"], line_dash="dot", line_color="#ff5252", annotation_text=f"SL: {a['stop_loss']:.2f}", row=1, col=1)
    fig.add_hline(y=a["target"], line_dash="dot", line_color="#00e676", annotation_text=f"TP: {a['target']:.2f}", row=1, col=1)
    fig.add_trace(go.Scatter(x=df.index, y=df["EMA_20"], name="EMA 20", line=dict(color="#2979ff", width=1.4)), row=1, col=1)
    fig.add_trace(go.Scatter(x=df.index, y=df["EMA_50"], name="EMA 50", line=dict(color="#ff9100", width=1.4)), row=1, col=1)
    if show_bb:
        fig.add_trace(go.Scatter(x=df.index, y=df["BBU"], name="BB Upper", line=dict(color="rgba(148,163,184,0.35)", width=1, dash="dot")), row=1, col=1)
        fig.add_trace(go.Scatter(x=df.index, y=df["BBL"], name="BB Lower", line=dict(color="rgba(148,163,184,0.35)", width=1, dash="dot"), fill="tonexty", fillcolor="rgba(148,163,184,0.05)"), row=1, col=1)
    fig.add_trace(go.Bar(x=df.index, y=df["Volume"], name="السيولة", marker_color=vcol, opacity=0.8), row=2, col=1)
    fig.add_trace(go.Scatter(x=df.index, y=df["RSI_14"], name="RSI 14", line=dict(color="#a855f7", width=1.6)), row=3, col=1)
    fig.add_hline(y=70, line_dash="dash", line_color="#ff5252", line_width=1, row=3, col=1)
    fig.add_hline(y=30, line_dash="dash", line_color="#00e676", line_width=1, row=3, col=1)
    fig.update_layout(title=f"الشارت التاريخي لسهم {EGX_STOCKS[active_ticker]} ({chart_period})", template="plotly_dark", paper_bgcolor="#0b0e14", plot_bgcolor="#111620", height=700, xaxis_rangeslider_visible=False, legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1), margin=dict(l=15, r=15, t=60, b=15))
    fig.update_xaxes(showgrid=True, gridcolor="#1f2937"); fig.update_yaxes(showgrid=True, gridcolor="#1f2937")
    st.plotly_chart(fig, use_container_width=True)
else:
    st.error("تعذر سحب بيانات هذا السهم حالياً من Yahoo Finance.")
