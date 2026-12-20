"""egx_tab.py - تبويب محرك الاختيار داخل تطبيق Streamlit بتاعك."""
import json
from dataclasses import replace
from pathlib import Path

import streamlit as st

from egx_engine import Config, build_panel, daily_picks, load_data

DATA_PATH = "data"            # فولدر الداتا التاريخية (CSV لكل سهم) أو ملف واحد
PARAMS_FILE = "best_params.json"


@st.cache_data(ttl=3600, show_spinner="بحسب المؤشرات لكل الأسهم...")
def _panel(min_turnover: float):
    cfg = replace(Config(), min_avg_turnover=min_turnover)
    panel, _ = build_panel(load_data(DATA_PATH), cfg)
    return panel


def render_engine_tab():
    st.subheader("🎯 محرك اختيار الأسهم (4 عائلات)")
    c1, c2, c3, c4 = st.columns(4)
    min_to = c1.number_input("أقل متوسط سيولة يومية (جنيه)", value=2_000_000, step=500_000)
    thr = c2.slider("حد نجاح العائلة", 40, 90, 60)
    k = c3.slider("عدد العائلات الناجحة المطلوب", 1, 4, 3)
    top_n = c4.slider("أقصى عدد أسهم", 3, 30, 10)

    panel = _panel(float(min_to))
    cfg = replace(Config(), min_avg_turnover=float(min_to))
    params = None
    if Path(PARAMS_FILE).exists() and st.toggle("استخدم أحسن إعدادات من الـ Backtest", value=False):
        params = json.load(open(PARAMS_FILE))
    else:
        params = dict(fams=["structure", "momentum", "volume", "timing"], k=k, thr=thr,
                      weights={f: 1.0 for f in ["structure", "momentum", "volume", "timing"]},
                      top_n=top_n, require_candle=st.checkbox("الشمعة شرط دخول", value=False))

    picks = daily_picks(panel, cfg, params)
    if picks.empty:
        st.info("مفيش أسهم عدّت الشروط في آخر يوم تداول.")
        return
    picks = picks.rename(columns={
        "symbol": "السهم", "close": "الإغلاق", "combined": "الدرجة المجمعة", "n_pass": "عدد العائلات الناجحة",
        "s_structure": "البنية", "s_momentum": "الزخم", "s_volume": "الحجم", "s_timing": "التوقيت",
        "candle_ok": "شمعة تأكيد", "turnover": "متوسط السيولة"})
    st.dataframe(picks.round(1), width="stretch", hide_index=True)
