"""Vista 7 — Geolocalização & Descoberta de Mercados Próximos por Raio de CEP."""

from __future__ import annotations

import html

import pandas as pd
import streamlit as st

from components.state import cached_discover_nearby_markets, get_active_context
from components.ui import (
    render_kpi_card,
    render_page_header,
    render_section_heading,
)
from geo.locator import get_available_supermarkets_for_location

ctx = get_active_context()

render_page_header(
    eyebrow=f"Território · Raio de {ctx['radius_km']} km ao redor do CEP {ctx['cep']}",
    title="Mercados Próximos",
    subtitle="Mapeamento geográfico de supermercados e atacarejos no seu raio (incluindo cidades vizinhas), distinguindo redes com preço online integrado de lojas apenas físicas.",
    location_chip=ctx["loc_chip"],
)

with st.spinner(f"Mapeando mercados num raio de {ctx['radius_km']} km ao redor do CEP {ctx['cep']}..."):
    geo_data = cached_discover_nearby_markets(
        cep=ctx["cep"],
        lat=ctx["lat"],
        lon=ctx["lon"],
        city=ctx["city"],
        uf=ctx["state"],
        radius_km=float(ctx["radius_km"]),
    )

geo_markets = geo_data.get("markets", [])
geo_summary = geo_data.get("summary", {})
geo_center = geo_data.get("center", {})
cities_covered = geo_summary.get("cities_covered", [])

k1, k2, k3, k4 = st.columns(4)
with k1:
    render_kpi_card("Mercados no raio", str(geo_summary.get("total", 0)), pill_text=f"{ctx['radius_km']} km", pill_tone="neutral")
with k2:
    render_kpi_card("Com busca online", str(geo_summary.get("online_integrated", 0)), pill_text="Integrados", pill_tone="pos")
with k3:
    render_kpi_card("Apenas loja física", str(geo_summary.get("physical_only", 0)), subtext="sem e-commerce aberto")
with k4:
    render_kpi_card(
        "Cidades abrangidas",
        str(len(cities_covered)),
        subtext=", ".join(cities_covered[:3]) if cities_covered else ctx["city"],
    )

st.markdown("<div style='height: 12px;'></div>", unsafe_allow_html=True)

tab_map, tab_uf = st.tabs([
    f"Mapa & Unidades ({len(geo_markets)})",
    f"Redes Mapeadas em {ctx['state']}",
])

with tab_map:
    if not geo_markets:
        st.warning(
            f"Não foi possível obter estabelecimentos num raio de {ctx['radius_km']} km neste momento. "
            "Aumente o raio na barra lateral ou verifique o CEP."
        )
    else:
        map_rows = [
            {
                "lat": m["lat"],
                "lon": m["lon"],
                "nome": m["name"],
                "cor": "#10B981" if m["has_online_scraper"] else "#38BDF8",
            }
            for m in geo_markets
            if m.get("lat") is not None and m.get("lon") is not None
        ]
        if geo_center.get("lat") is not None and geo_center.get("lon") is not None:
            map_rows.append(
                {
                    "lat": geo_center["lat"],
                    "lon": geo_center["lon"],
                    "nome": f"Seu CEP ({ctx['cep']})",
                    "cor": "#F43F5E",
                }
            )
        if map_rows:
            st.map(pd.DataFrame(map_rows), latitude="lat", longitude="lon", color="cor", zoom=12)
            st.caption("Vermelho = seu CEP · Verde = mercado com preço online integrado · Azul = loja física no raio.")

        st.markdown("<div style='height: 8px;'></div>", unsafe_allow_html=True)
        geo_filter = st.segmented_control(
            "Filtrar unidades",
            options=["all", "online", "physical"],
            default="all",
            format_func=lambda k: {
                "all": "Todos os Mercados",
                "online": "Com Busca Online",
                "physical": "Apenas Lojas Físicas",
            }[k],
            label_visibility="collapsed",
            key="geo_market_filter",
        )
        if not geo_filter:
            geo_filter = "all"

        filtered_markets = geo_markets
        if geo_filter == "online":
            filtered_markets = [m for m in geo_markets if m["has_online_scraper"]]
        elif geo_filter == "physical":
            filtered_markets = [m for m in geo_markets if not m["has_online_scraper"]]

        for idx, m in enumerate(filtered_markets, start=1):
            is_online = bool(m["has_online_scraper"])
            addr_parts = [p for p in [m.get("street"), m.get("neighborhood"), m.get("city")] if p]
            addr_str = " · ".join(addr_parts) if addr_parts else f"{ctx['city']} - {ctx['state']}"
            badge_cls = "chip-mint" if is_online else "chip-muted"
            badge_txt = "Online no Radar" if is_online else "Loja Física"
            maps_url = m.get("maps_url") or ""
            cta_html = (
                f'<a class="offer-cta" style="margin-top:0;" href="{html.escape(maps_url, quote=True)}" target="_blank" rel="noopener noreferrer">Abrir no Maps ↗</a>'
                if maps_url
                else ""
            )
            st.markdown(
                f'<div class="offer-card">'
                f'<div class="offer-left">'
                f'<div class="offer-meta-row">'
                f'<span class="offer-rank offer-rank-std">#{idx} · {m["distance_km"]:.2f} km</span>'
                f'<span class="chip {badge_cls}">{badge_txt}</span>'
                f'</div>'
                f'<div class="offer-title" style="margin-bottom:4px;">{html.escape(str(m["name"]))}</div>'
                f'<div style="font-size:0.81rem;color:#8CA199;">{html.escape(addr_str)}</div>'
                f'<div style="font-size:0.75rem;color:#7DD3FC;margin-top:3px;">{html.escape(str(m.get("online_status", "")))}</div>'
                f'</div>'
                f'<div class="offer-right" style="min-width:130px;">{cta_html}</div>'
                f'</div>',
                unsafe_allow_html=True,
            )

with tab_uf:
    render_section_heading(
        f"Redes Mapeadas em {ctx['state']}",
        "Cobertura de supermercados e atacarejos com integradores ativos para sua UF.",
    )
    available_markets = get_available_supermarkets_for_location(ctx["state"], ctx["city"])
    for m in available_markets:
        is_direct = bool(m.get("is_direct_city_match"))
        badge_cls = "chip-mint" if is_direct else "chip-muted"
        badge_txt = "Unidade na Cidade" if is_direct else "Atende a Região"
        st.markdown(
            f'<div class="offer-card">'
            f'<div class="offer-left">'
            f'<div class="offer-meta-row"><span class="chip {badge_cls}">{badge_txt}</span></div>'
            f'<div class="offer-title" style="margin-bottom:4px;">{html.escape(str(m["name"]))}</div>'
            f'<div style="font-size:0.82rem;color:#8CA199;">{html.escape(str(m.get("description", "")))}</div>'
            f'<div style="font-size:0.76rem;color:#7DD3FC;margin-top:4px;">Cobertura: {html.escape(str(m.get("coverage", "")))}</div>'
            f'</div>'
            f'</div>',
            unsafe_allow_html=True,
        )
