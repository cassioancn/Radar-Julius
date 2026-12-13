"""Shared session state, CEP geolocation controls, cached market discovery, and singleton services."""

from __future__ import annotations

from typing import Optional

import streamlit as st

from components.ui import render_julius_sidebar_card
from geo.locator import clean_cep, discover_nearby_supermarkets, get_location_from_cep
from notifications.whatsapp_dispatcher import get_julius_quote
from scrapers.manager import ScraperManager
from services.monitor_service import get_monitor_instance


@st.cache_resource
def get_scraper_manager() -> ScraperManager:
    return ScraperManager()


def get_monitor():
    return get_monitor_instance()


@st.cache_data(ttl=1800, show_spinner=False)
def cached_discover_nearby_markets(
    cep: str,
    lat: Optional[float],
    lon: Optional[float],
    city: str,
    uf: str,
    radius_km: float,
):
    return discover_nearby_supermarkets(
        cep=cep,
        lat=lat,
        lon=lon,
        city=city,
        uf=uf,
        radius_km=radius_km,
    )


def ensure_location_defaults() -> None:
    defaults = {
        "user_cep": "93280475",
        "user_city": "Esteio",
        "user_state": "RS",
        "user_neighborhood": "Olímpica",
        "user_lat": -29.86139,
        "user_lon": -51.17917,
        "user_radius_km": 5,
    }
    for k, v in defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v


def handle_cep_update(novo_cep: str) -> None:
    if not novo_cep:
        return
    loc_res = get_location_from_cep(novo_cep)
    if loc_res and loc_res.get("localidade"):
        st.session_state["user_cep"] = loc_res["cep"]
        st.session_state["user_city"] = loc_res["localidade"]
        st.session_state["user_state"] = loc_res["uf"]
        st.session_state["user_neighborhood"] = loc_res.get("bairro", "")
        st.session_state["user_lat"] = loc_res.get("lat")
        st.session_state["user_lon"] = loc_res.get("lon")
        st.session_state["cep_msg"] = (
            "success",
            f"{loc_res['localidade']} - {loc_res['uf']}" + (f" ({loc_res['bairro']})" if loc_res.get("bairro") else ""),
        )
    else:
        st.session_state["cep_msg"] = ("error", "CEP não localizado na base dos Correios.")


def render_sidebar_controls() -> dict:
    """Render concise location, radius, monitor toggle, and Julius card below st.navigation."""
    ensure_location_defaults()
    monitor = get_monitor()

    with st.sidebar:
        st.markdown('<div class="sb-section-label">Região & CEP</div>', unsafe_allow_html=True)

        c_cep, c_go = st.columns([2.2, 1.0])
        with c_cep:
            input_cep = st.text_input(
                "CEP",
                value=st.session_state["user_cep"],
                key="input_cep_field",
                label_visibility="collapsed",
                placeholder="CEP (ex.: 93280475)",
            )
        with c_go:
            if st.button("Ir", icon=":material/search:", width="stretch", key="btn_cep_go"):
                handle_cep_update(input_cep)
                st.rerun()

        if input_cep and clean_cep(input_cep) != clean_cep(st.session_state["user_cep"]):
            handle_cep_update(input_cep)
            st.rerun()

        user_city = st.session_state["user_city"]
        user_state = st.session_state["user_state"]
        user_neighborhood = st.session_state.get("user_neighborhood", "")
        user_cep = st.session_state["user_cep"]

        loc_extra = f" · {user_neighborhood}" if user_neighborhood else ""
        st.markdown(
            f'<div class="sb-loc-pill">'
            f'<div><b>{user_city} - {user_state}</b>{loc_extra}</div>'
            f'<div style="color:#8CA199;font-size:0.73rem;">CEP {user_cep}</div>'
            f'</div>',
            unsafe_allow_html=True,
        )

        if "cep_msg" in st.session_state and st.session_state["cep_msg"][0] == "error":
            st.warning(st.session_state["cep_msg"][1])

        user_radius_km = st.slider(
            "Raio de busca (km)",
            min_value=2,
            max_value=20,
            value=int(st.session_state.get("user_radius_km", 5)),
            step=1,
            key="sidebar_radius_km",
        )
        st.session_state["user_radius_km"] = user_radius_km

        with st.popover("Ajustar cidade manualmente", icon=":material/edit_location_alt:", width="stretch"):
            m_city = st.text_input("Cidade", value=user_city, key="m_city_key")
            m_state = st.text_input("UF", value=user_state, key="m_state_key")
            if st.button("Aplicar local", type="primary", width="stretch", key="btn_manual_loc"):
                st.session_state["user_city"] = m_city.strip()
                st.session_state["user_state"] = m_state.strip().upper()
                st.session_state["user_lat"] = None
                st.session_state["user_lon"] = None
                st.session_state["cep_msg"] = ("success", f"{m_city.strip()} - {m_state.strip().upper()}")
                st.rerun()

        st.markdown('<div class="sb-section-label">Monitor Contínuo</div>', unsafe_allow_html=True)
        if monitor.is_running:
            if st.button("Monitor Ativo · Pausar", icon=":material/pause_circle:", width="stretch", key="sb_mon_stop"):
                monitor.stop()
                st.rerun()
        else:
            if st.button("Iniciar Monitor (60m)", icon=":material/play_circle:", width="stretch", key="sb_mon_start"):
                monitor.start(interval_minutes=60)
                st.rerun()

        render_julius_sidebar_card(get_julius_quote(25.0))

    ctx = {
        "cep": st.session_state["user_cep"],
        "city": st.session_state["user_city"],
        "state": st.session_state["user_state"],
        "neighborhood": st.session_state.get("user_neighborhood", ""),
        "lat": st.session_state.get("user_lat"),
        "lon": st.session_state.get("user_lon"),
        "radius_km": int(st.session_state.get("user_radius_km", 5)),
        "loc_chip": f"{st.session_state['user_city']} - {st.session_state['user_state']} · CEP {st.session_state['user_cep']}",
    }
    st.session_state["julius_ctx"] = ctx
    return ctx


def get_active_context() -> dict:
    if "julius_ctx" in st.session_state:
        return st.session_state["julius_ctx"]
    return render_sidebar_controls()
