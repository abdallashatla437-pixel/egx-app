from datetime import datetime
import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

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
.block-container { padding-top: 0.7rem; padding-bottom: 1rem; max-width: 100%; padding-left: 1rem; padding-right: 1rem; }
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
div[data-testid="stVerticalBlockBorderWrapper"] { border-radius: 12px; }
</style>
"""
st.markdown(CSS, unsafe_allow_html=True)

# --- تسجيل الدخول (نفس نظام الحماية السابق) ---
if not st.session_state.get("authenticated", False):
    _, col, _ = st.columns([1, 1.2, 1])
    with col:
        st.markdown('<div class="card" style="margin-top:80px;text-align:center;"><h3>🔐 تسجيل الدخول — منصة EGX</h3></div>', unsafe_allow_html=True)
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
    st.stop()


# --- جلب كل أسهم البورصة المصرية من TradingView ---
@st.cache_data(ttl=900)  # تحديث كل 15 دقيقة
def fetch_egx_from_tradingview():
    try:
        from tradingview_screener import Query
        _, df = (
            Query()
            .set_markets("egypt")
            .select(
                "name",          # رمز السهم
                "description",   # اسم الشركة
                "close",         # السعر الحالي
                "open",          # سعر الفتح
                "change",        # نسبة التغيير %
                "volume",        # حجم التداول
                "Value.Traded",  # قيمة التداول اليومي بالجنيه
            )
            .limit(300)
            .get_scanner_data()
        )
        if df is None or df.empty:
            return pd.DataFrame()
        df = df.rename(columns={
            "name": "symbol",
            "description": "company",
            "close": "price",
            "open": "open_price",
            "change": "chg_pct",
            "volume": "volume",
            "Value.Traded": "turnover",
        })
        df["price"] = pd.to_numeric(df["price"], errors="coerce").fillna(0.0)
        df["open_price"] = pd.to_numeric(df["open_price"], errors="coerce").fillna(0.0)
        df["chg_pct"] = pd.to_numeric(df["chg_pct"], errors="coerce").fillna(0.0)
        df["turnover"] = pd.to_numeric(df["turnover"], errors="coerce").fillna(0.0)
        df["company"] = df["company"].fillna(df["symbol"])
        df = df.sort_values("turnover", ascending=False).reset_index(drop=True)
        return df
    except Exception as e:
        st.error(f"حصل خطأ أثناء جلب بيانات TradingView: {e}")
        return pd.DataFrame()


def format_turnover(val):
    if val >= 1e9:
        return f"{val/1e9:.2f} مليار"
    if val >= 1e6:
        return f"{val/1e6:.2f} م"
    if val >= 1e3:
        return f"{val/1e3:.0f} ألف"
    return f"{val:.0f}"


def render_tradingview_chart(symbol, interval="D", height=720):
    """
    يدمج شارت TradingView الرسمي بكل أدوات الرسم والمؤشرات والفريمات.
    interval options: '15' (ربع ساعة), '240' (4 ساعات), 'D' (يومي), 'W' (أسبوعي), 'M' (شهري)
    """
    tv_symbol = f"EGX:{symbol}"
    html = f"""
    <div class="tradingview-widget-container" style="height:{height}px;width:100%;">
      <div id="tv_chart_container" style="height:{height}px;width:100%;"></div>
      <script type="text/javascript" src="https://s3.tradingview.com/tv.js"></script>
      <script type="text/javascript">
      new TradingView.widget({{
        "autosize": true,
        "symbol": "{tv_symbol}",
        "interval": "{interval}",
        "timezone": "Africa/Cairo",
        "theme": "light",
        "style": "1",
        "locale": "ar_AE",
        "enable_publishing": false,
        "withdateranges": true,
        "hide_side_toolbar": false,
        "allow_symbol_change": true,
        "save_image": true,
        "studies": [
          "MASimple@tv-basicstudies",
          "RSI@tv-basicstudies",
          "MACD@tv-basicstudies"
        ],
        "show_popup_button": true,
        "popup_width": "1200",
        "popup_height": "750",
        "container_id": "tv_chart_container"
      }});
      </script>
    </div>
    """
    components.html(html, height=height + 10, scrolling=False)


# --- الحالة الابتدائية ---
st.session_state.setdefault("selected_symbol", "COMI")
st.session_state.setdefault("tv_interval", "D")
st.session_state.setdefault("sort_col", "turnover")

df_egx = fetch_egx_from_tradingview()

# --- الشريط العلوي ---
total_stocks = len(df_egx)
top_h, btn_h = st.columns([6, 1])
with top_h:
    st.markdown(
        f'<div class="top-bar">'
        f'<div style="display:flex;align-items:center;gap:10px;">'
        f'<span class="badge">EGX</span>'
        f'<div><b>منصة البورصة المصرية — TradingView</b>'
        f'<div style="font-size:0.75rem;color:#cbd5e1;">إجمالي الأسهم: {total_stocks} سهم | بيانات TradingView (تأخير 15 دقيقة)</div></div></div>'
        f'<div style="font-size:0.8rem;color:#e2e8f0;">آخر تحديث: {datetime.now().strftime("%I:%M %p")}</div>'
        f'</div>',
        unsafe_allow_html=True,
    )
with btn_h:
    if st.button("↻ تحديث البيانات", use_container_width=True, type="primary"):
        st.cache_data.clear()
        st.rerun()

if df_egx.empty:
    st.warning("مفيش بيانات راجعة من TradingView حالياً. تأكد من تثبيت tradingview-screener وحاول التحديث.")
    st.stop()

# --- التخطيط الرئيسي: الأسهم على اليمين والشارت على الشمال (بسبب RTL العمود الأول يمين والتاني شمال) ---
right_list_col, left_chart_col = st.columns([1.25, 3.75], gap="small")

with right_list_col:
    st.markdown('<div class="card">', unsafe_allow_html=True)
    search_q = st.text_input("ابحث", placeholder="ابحث باسم أو رمز السهم...", label_visibility="collapsed")

    s1, s2, s3 = st.columns(3)
    if s1.button("السيولة", use_container_width=True, type="primary" if st.session_state["sort_col"] == "turnover" else "secondary"):
        st.session_state["sort_col"] = "turnover"
        st.rerun()
    if s2.button("التغيير", use_container_width=True, type="primary" if st.session_state["sort_col"] == "chg_pct" else "secondary"):
        st.session_state["sort_col"] = "chg_pct"
        st.rerun()
    if s3.button("أبجدي", use_container_width=True, type="primary" if st.session_state["sort_col"] == "symbol" else "secondary"):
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
    view_df = view_df.sort_values(st.session_state["sort_col"], ascending=asc)

    st.caption(f"عرض {len(view_df)} من {total_stocks} سهم")

    # حاوية قابلة للتمرير لعرض كل الأسهم الـ 234+ بسلاسة
    with st.container(height=640, border=False):
        for _, r in view_df.iterrows():
            sym = r["symbol"]
            chg = r["chg_pct"]
            sign = "+" if chg >= 0 else ""
            chg_color = "#15803d" if chg >= 0 else "#dc2626"
            is_sel = st.session_state["selected_symbol"] == sym

            label = f"{'◀ ' if is_sel else ''}{sym}  |  {r['price']:.2f}  |  {sign}{chg:.2f}%"
            if st.button(label, key=f"stk_{sym}", use_container_width=True, type="primary" if is_sel else "secondary"):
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
    # أزرار الفريمات الزمنية المطلوبة: ربع ساعة، 4 ساعات، يومي، أسبوعي، شهري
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
            if st.button(label, key=f"tf_{code}", use_container_width=True, type="primary" if act else "secondary"):
                st.session_state["tv_interval"] = code
                st.rerun()

    sel = st.session_state["selected_symbol"]
    row_sel = df_egx[df_egx["symbol"] == sel]
    with tf_cols[5]:
        if not row_sel.empty:
            rs = row_sel.iloc[0]
            sign = "+" if rs["chg_pct"] >= 0 else ""
            c_hex = "#15803d" if rs["chg_pct"] >= 0 else "#dc2626"
            st.markdown(
                f'<div style="text-align:left;padding:4px 8px;font-size:0.9rem;">'
                f'<b>{sel}</b> — {rs["company"]} | '
                f'سعر: <b>{rs["price"]:.2f}</b> | فتح: <b>{rs["open_price"]:.2f}</b> | '
                f'<span style="color:{c_hex};font-weight:800;">{sign}{rs["chg_pct"]:.2f}%</span> | '
                f'تداول: <b>{format_turnover(rs["turnover"])}</b>'
                f'</div>',
                unsafe_allow_html=True,
            )

    # عرض شارت TradingView الرسمي
    render_tradingview_chart(sel, interval=st.session_state["tv_interval"], height=710)
