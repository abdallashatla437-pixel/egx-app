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

st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Cairo:wght@400;600;700;800&display=swap');
    html, body, [class*="css"] {
        font-family: 'Cairo', sans-serif;
        direction: rtl;
    }
    .stApp {
        background-color: #f3f5f8 !important;
        color: #0f172a !important;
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
        color: #0f172a;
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
    .kpi-label { font-size: 0.78rem; color: #475569; font-weight: 600; margin-bottom: 4px; }
    .kpi-val { font-size: 1.05rem; color: #0f172a; font-weight: 800; }
    .kpi-val.green { color: #15803d; }
    .notice-amber {
        background: #fef3c7; border: 1px solid #f59e0b; color: #78350f;
        border-radius: 10px; padding: 10px 16px; font-size: 0.85rem; font-weight: 600; margin-bottom: 12px;
    }
    .frame-card {
        background: #ffffff; border: 1px solid #dbe2ea; border-radius: 14px;
        padding: 16px 18px; margin-bottom: 12px;
    }
    .frame-title { font-size: 1.05rem; font-weight: 800; color: #0f2942; margin-bottom: 8px; }
    .stock-chip {
        display: inline-block; background: #
