from datetime import datetime
import json
import textwrap
import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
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
    MACD Buy Signal على اليومي + تأكيد أسبوعي + RSI & Stochastic في أوضاع شراء
    وتنفيذ/رسم الإشارة على الفريم الأسبوعي.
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
    w["rsi_w"] = calc_rsi(w["Close"], 14)
    w["stoch_k"], w["stoch_d"] = calc_stochastic(w, 14, 3)

    w["macd_bull_w"] = w["macd_w"] > w["sig_w"]
    w["rsi_bull"] = (w["rsi_w"] > 40) & (w["rsi_w"] < 75)
    w["stoch_bull"] = w["stoch_k"] > w["stoch_d"]

    w["buy_signal"] = w["daily_buy_cross"] & w["macd_bull_w"] & w["rsi_bull"] & w["stoch_bull"]
    return w


def render_weekly_signal_chart(symbol: str, w_df: pd.DataFrame):
    fig = make_subplots(
        rows=3, cols=1, shared_xaxes=True,
        row_heights=[0.55, 0.22, 0.23],
        vertical_spacing=0.04,
        subplot_titles=(f"{symbol} — الأسبوعي (إشارات BUY)", "MACD الأسبوعي (12, 26, 9)", "RSI (14) & Stochastic (14, 3, 3)"),
    )

    fig.add_trace(
        go.Candlestick(
            x=w_df.index, open=w_df["Open"], high=w_df["High"], low=w_df["Low"], close=w_df["Close"],
            name="أسبوعي", increasing_line_color="#16a34a", decreasing_line_color="#dc2626"
        ),
        row=1, col=1
    )

    buys = w_df[w_df["buy_signal"]]
    if not buys.empty:
        fig.add_trace(
            go.Scatter(
                x=buys.index, y=buys["Low"] * 0.97,
                mode="markers+text", text=["BUY"] * len(buys), textposition="bottom center",
                marker=dict(symbol="triangle-up", size=14, color="#15803d"),
                name="BUY Signal"
            ),
            row=1, col=1
        )

    fig.add_trace(go.Scatter(x=w_df.index, y=w_df["macd_w"], name="MACD W", line=dict(color="#1d6fd6", width=2)), row=2, col=1)
    fig.add_trace(go.Scatter(x=w_df.index, y=w_df["sig_w"], name="Signal W", line=dict(color="#f97316", width=1.5)), row=2, col=1)

    fig.add_trace(go.Scatter(x=w_df.index, y=w_df["rsi_w"], name="RSI 14", line=dict(color="#7c3aed", width=1.8)), row=3, col=1)
    fig.add_trace(go.Scatter(x=w_df.index, y=w_df["stoch_k"], name="%K", line=dict(color="#0ea5e9", width=1.5)), row=3, col=1)
    fig.add_trace(go.Scatter(x=w_df.index, y=w_df["stoch_d"], name="%D", line=dict(color="#f59e0b", width=1.2, dash="dot")), row=3, col=1)

    fig.update_layout(height=700, xaxis_rangeslider_visible=False, template="plotly_white", legend=dict(orientation="h"))
    st.plotly_chart(fig, use_container_width=True)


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
    tpl = textwrap.dedent("""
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
    """)
    html = tpl.replace("__H__", str(height)).replace("__SYM__", sym_js).replace("__INT__", int_js)
    components.html(html, height=height + 10, scrolling=False)


st.session_state.setdefault("selected_tv_symbol", "EGX:COMI")
st.session_state.setdefault("selected_symbol", "COMI")
st.session_state.setdefault("tv_interval", "D")
st.session_state.setdefault("sort_col", "turnover")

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

# ───────── تبديل العرض: الشارت / إشارات MACD (يومي/أسبوعي) / محرك الاختيار ─────────
mode = st.radio("العرض", ["الشارت", "إشارات MACD (يومي/أسبوعي)", "محرك الاختيار"], horizontal=True, label_visibility="collapsed")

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

if mode == "إشارات MACD (يومي/أسبوعي)":
    sym_choice = st.selectbox(
        "اختر السهم",
        options=df_egx["symbol"].tolist() if not df_egx.empty else ["COMI"],
        index=(df_egx["symbol"].tolist().index(st.session_state["selected_symbol"])
               if not df_egx.empty and st.session_state["selected_symbol"] in df_egx["symbol"].tolist() else 0),
    )
    daily_df = fetch_daily_history(sym_choice)
    if daily_df.empty:
        st.warning("تعذر جلب البيانات التاريخية اليومية لهذا السهم حالياً.")
        st.stop()

    w_signals = build_weekly_macd_signals(daily_df)
    render_weekly_signal_chart(sym_choice, w_signals)

    buy_rows = w_signals[w_signals["buy_signal"]].tail(15)
    st.subheader("آخر إشارات BUY الأسبوعية")
    if buy_rows.empty:
        st.info("لا توجد إشارات BUY محققة لهذه الشروط في الفترة المتاحة.")
    else:
        st.dataframe(
            buy_rows[["Close", "macd_w", "sig_w", "rsi_w", "stoch_k", "stoch_d"]].round(2),
            use_container_width=True,
        )
    st.stop()

if df_egx.empty:
    st.warning("مفيش بيانات راجعة حالياً. جرّب زر التحديث أو تأكد من اتصال السيرفر بـ scanner.tradingview.com.")
    st.stop()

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
    if search_q.strip():
        ql = search_q.strip().lower()
        view_df = view_df[
            view_df["symbol"].str.lower().str.contains(ql, regex=False)
            | view_df["company"].str.lower().str.contains(ql, regex=False)
        ]

    asc = st.session_state["sort_col"] == "symbol"
    view_df = view_df.sort_values(st_col := st.session_state["sort_col"], ascending=asc)
    st.caption(f"عرض {len(view_df)} من {total_stocks} سهم")

    with st.container(height=640, border=False):
        for _, r in view_df.iterrows():
            sym = r["symbol"]
            tv_sym = r["tv_symbol"]
            chg = r["chg_pct"]
            sign = "+" if chg >= 0 else ""
            is_sel = st.session_state["selected_tv_symbol"] == tv_sym

            label = f"{'◀ ' if is_sel else ''}{sym}  |  {r['price']:.2f}  |  {sign}{chg:.2f}%"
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
    tf_cols = st.columns([1, 1, 1, 1, 1, 3])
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

    render_tradingview_chart(sel_tv, interval=st.session_state["tv_interval"], height=710)
