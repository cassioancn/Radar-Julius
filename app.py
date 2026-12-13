"""Entrypoint & Modular Navigation Router for Radar Julius — Inteligência de Preços."""

from __future__ import annotations

import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

import streamlit as st
from dotenv import load_dotenv

load_dotenv()

from components.state import render_sidebar_controls
from components.ui import LOGO_SVG, PWA_ICON, inject_editorial_css, inject_pwa_meta_tags
from database.db import init_db

st.set_page_config(
    page_title="Radar Julius — Inteligência de Preços",
    page_icon=str(PWA_ICON) if PWA_ICON.exists() else None,
    layout="wide",
    initial_sidebar_state="expanded",
)

init_db()
inject_editorial_css()
inject_pwa_meta_tags("Radar Julius")

if LOGO_SVG.exists():
    st.logo(str(LOGO_SVG), size="large")

pages = {
    "Caçar Preços": [
        st.Page("views/mercado.py", title="Supermercado", icon=":material/shopping_cart:", default=True),
        st.Page("views/cesto.py", title="Cesto de Compras", icon=":material/shopping_basket:"),
        st.Page("views/varejo.py", title="Bens de Consumo", icon=":material/devices:"),
        st.Page("views/cupons.py", title="Cupons Ativos", icon=":material/confirmation_number:"),
    ],
    "Radar & Alertas": [
        st.Page("views/monitor.py", title="Monitorados & Links", icon=":material/notifications_active:"),
        st.Page("views/whatsapp.py", title="Alertas WhatsApp", icon=":material/chat:"),
    ],
    "Território": [
        st.Page("views/mercados_proximos.py", title="Mercados Próximos", icon=":material/location_on:"),
    ],
}

pg = st.navigation(pages, position="sidebar")
render_sidebar_controls()
pg.run()
