"""Vista 4 — Rastreador de Cupons de Desconto Ativos."""

from __future__ import annotations

import streamlit as st

from components.ui import (
    render_coupon_card,
    render_kpi_card,
    render_page_header,
)
from scrapers.coupons import coupon_manager

render_page_header(
    eyebrow="Caçar Preços · Códigos Verificados",
    title="Cupons Ativos",
    subtitle="Varredura de cupons ativos para Mercado Livre, Shopee, Amazon e Magazine Luiza — copie o código e aplique direto no carrinho.",
)

c_seg, c_q, c_ref = st.columns([2.4, 1.5, 0.8])
with c_seg:
    selected_store = st.segmented_control(
        "Loja",
        options=["Todas as Lojas", "Mercado Livre", "Shopee", "Amazon", "Magazine Luiza"],
        default="Todas as Lojas",
        label_visibility="collapsed",
        key="coupon_store_seg",
    )
    if not selected_store:
        selected_store = "Todas as Lojas"
with c_q:
    coupon_query = st.text_input(
        "Filtrar termo",
        placeholder="Ex.: frete, eletro, 20%...",
        label_visibility="collapsed",
        key="coupon_search_input",
    )
with c_ref:
    st.button("Atualizar", icon=":material/refresh:", width="stretch", key="btn_refresh_coupons")

with st.spinner("Consultando cupons ativos..."):
    coupons = coupon_manager.get_all_coupons(
        selected_store=selected_store,
        search_query=coupon_query,
    )

distinct_stores = len(set(c["store"] for c in coupons)) if coupons else 0

k1, k2, k3, k4 = st.columns(4)
with k1:
    render_kpi_card("Cupons encontrados", str(len(coupons)), pill_text=selected_store, pill_tone="pos" if coupons else "neutral")
with k2:
    render_kpi_card("Lojas com cupom", str(distinct_stores), subtext="marketplaces monitorados")
with k3:
    render_kpi_card("Verificação", "Tempo Real", pill_text="Online", pill_tone="pos")
with k4:
    render_kpi_card("Desconto potencial", "Até 30% OFF", pill_text="Empilhável c/ PIX", pill_tone="warn")

st.markdown("<div style='height: 14px;'></div>", unsafe_allow_html=True)

if not coupons:
    st.info("Nenhum cupom encontrado para os filtros selecionados.")
else:
    cols_c = st.columns(2)
    for idx, c in enumerate(coupons):
        with cols_c[idx % 2]:
            clean_badge = str(c.get("badge", "Verificado")).replace("⚡", "").replace("🔥", "").strip() or "Verificado"
            render_coupon_card(
                store=str(c.get("store", "Loja")),
                category=str(c.get("category", "Geral")),
                badge=clean_badge,
                title=str(c.get("title", "")),
                rules=str(c.get("rules", "Consulte as regras no site oficial.")),
                discount=str(c.get("discount", "Cupom")),
                code=str(c.get("code", "")),
                url=str(c.get("url", "https://www.google.com")),
                accent_color=str(c.get("color", "#10B981")),
            )
