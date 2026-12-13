"""Vista 1 — Supermercado & Atacarejo (Comparação normalizada por kg, L ou unidade)."""

from __future__ import annotations

import streamlit as st

from components.state import get_active_context, get_scraper_manager
from components.ui import (
    fmt_brl,
    render_kpi_card,
    render_offer_card,
    render_page_header,
    render_section_heading,
)
from database.db import get_db
from database.models import TrackedProduct

ctx = get_active_context()
scraper_manager = get_scraper_manager()

render_page_header(
    eyebrow="Caçar Preços · Supermercados & Atacarejos",
    title="Supermercado por Custo-Benefício",
    subtitle="Normaliza automaticamente o preço por quilo (R$/kg), litro (R$/L) ou unidade (R$/un) nos mercados da sua região para eliminar a pegadinha das embalagens menores.",
    location_chip=ctx["loc_chip"],
)

SUGESTOES = {
    "Personalizado": "",
    "Queijo Mussarela": "Queijo mussarela",
    "Arroz 5kg Tipo 1": "Arroz 5kg",
    "Picanha Bovina kg": "Picanha bovina",
    "Cerveja Heineken Lata": "Cerveja Heineken lata",
    "Azeite de Oliva Extra Virgem": "Azeite de oliva extra virgem",
    "Leite Integral 1L": "Leite integral",
    "Sabão Líquido Omo": "Sabao liquido",
    "Café em Pó 500g": "Cafe em po",
}

# Streamlined search row
col_q, col_sug = st.columns([2.6, 1.2])
with col_q:
    mercado_query = st.text_input(
        "Produto de mercado",
        placeholder="Ex.: Queijo mussarela, Arroz 5kg, Cerveja lata 350ml, Azeite...",
        key="mercado_search_input",
    )
with col_sug:
    mercado_niche = st.selectbox("Sugestão rápida", options=list(SUGESTOES.keys()), key="mercado_niche_select")

if mercado_niche != "Personalizado" and not mercado_query:
    mercado_query = SUGESTOES[mercado_niche]

# Clean controls bar + popover for unit overrides
c_sort, c_opt, c_go = st.columns([2.1, 1.0, 1.3])
with c_sort:
    sort_mode = st.segmented_control(
        "Ordenação",
        options=["unit", "pack"],
        default="unit",
        format_func=lambda k: "Custo-Benefício (kg / L / un)" if k == "unit" else "Menor Preço da Embalagem",
        label_visibility="collapsed",
        key="mercado_sort_seg",
    )
    if not sort_mode:
        sort_mode = "unit"
    sort_by_unit = sort_mode == "unit"

with c_opt:
    with st.popover("Unidade", icon=":material/tune:", width="stretch"):
        unit_select = st.selectbox(
            "Base de comparação",
            options=["auto", "kg", "L", "un"],
            format_func=lambda u: {
                "auto": "Automático (kg, L ou un)",
                "kg": "Preço por Quilo (R$ / kg)",
                "L": "Preço por Litro (R$ / L)",
                "un": "Preço por Unidade (R$ / un)",
            }[u],
            key="mercado_unit_base",
        )
        filter_unit_match = st.checkbox(
            "Exigir unidade detectada",
            value=False,
            help="Desconsidera ofertas sem peso/volume identificável.",
            key="mercado_filter_unit",
        )

with c_go:
    btn_search = st.button(
        "Buscar nos Mercados",
        type="primary",
        icon=":material/search:",
        width="stretch",
        key="btn_mercado_search",
    )

if btn_search and mercado_query:
    with st.spinner(
        f"Consultando mercados para '{mercado_query}' (CEP {ctx['cep']} · {ctx['city']} - {ctx['state']})..."
    ):
        res_m = scraper_manager.search_all(
            query=mercado_query,
            include_retail=False,
            include_supermarkets=True,
            city=ctx["city"],
            uf=ctx["state"],
            cep=ctx["cep"],
            top_n=8,
            target_unit=unit_select,
            sort_by_unit=sort_by_unit,
            filter_unit_match=filter_unit_match,
        )
        st.session_state["mercado_results"] = res_m
        st.session_state["mercado_last_query"] = mercado_query

if "mercado_results" in st.session_state:
    res = st.session_state["mercado_results"]
    stats = res.get("stats", {})
    top_prices = res.get("top_prices", [])

    if not top_prices:
        st.warning(
            f"Nenhuma oferta de mercado encontrada para \"{res.get('query')}\". "
            "Tente simplificar a busca (ex.: 'queijo', 'cerveja', 'arroz')."
        )
    else:
        st.markdown("<div style='height: 8px;'></div>", unsafe_allow_html=True)
        k1, k2, k3, k4 = st.columns(4)
        if res.get("sort_by_unit") and stats.get("min_unit_price", 0) > 0:
            unit_diff = stats["max_unit_price"] - stats["min_unit_price"]
            with k1:
                render_kpi_card("Melhor preço / unidade", fmt_brl(stats["min_unit_price"]), pill_text="Campeão", pill_tone="pos")
            with k2:
                render_kpi_card("Maior preço / unidade", fmt_brl(stats["max_unit_price"]), subtext="mesma base comparável")
            with k3:
                render_kpi_card("Economia / unidade", fmt_brl(unit_diff), pill_text="Diferença real", pill_tone="pos" if unit_diff > 0 else "neutral")
            with k4:
                render_kpi_card("Embalagem mais barata", fmt_brl(stats.get("min_price", 0.0)), subtext=f"{len(top_prices)} ofertas ranqueadas")
        else:
            with k1:
                render_kpi_card("Menor preço encontrado", fmt_brl(stats.get("min_price", 0.0)), pill_text="Campeão", pill_tone="pos")
            with k2:
                render_kpi_card("Maior preço", fmt_brl(stats.get("max_price", 0.0)))
            with k3:
                render_kpi_card("Preço médio", fmt_brl(stats.get("avg_price", 0.0)))
            with k4:
                pot = stats.get("potential_savings", 0.0)
                render_kpi_card("Economia potencial", fmt_brl(pot), pill_text="No comparativo", pill_tone="pos" if pot > 0 else "neutral")

        st.markdown("<div style='height: 12px;'></div>", unsafe_allow_html=True)
        order_sub = (
            "Ordenadas pelo menor preço normalizado (kg / L / un)."
            if res.get("sort_by_unit")
            else "Ordenadas pelo menor preço total da embalagem."
        )
        render_section_heading(f"Melhores Ofertas para \"{res.get('query')}\"", order_sub)

        for idx, item in enumerate(top_prices, start=1):
            is_top1 = idx == 1
            rank_lbl = (
                "1º Custo-Benefício"
                if (is_top1 and res.get("sort_by_unit"))
                else ("1º Menor Preço" if is_top1 else f"#{idx} Oferta")
            )
            chips: list[tuple[str, str]] = []
            if item.has_unit_price and item.unit_label:
                chips.append((item.unit_label, "cyan"))
            if item.detected_size:
                chips.append((item.detected_size, "muted"))
            reg_flag = getattr(item, "regional_confirmed", None)
            if reg_flag is True:
                chips.append(("Preço Regional CEP", "mint"))
            elif reg_flag is False:
                chips.append(("Catálogo Online", "muted"))

            render_offer_card(
                rank=idx,
                rank_label=rank_lbl,
                store=item.store,
                location_suffix=item.location or f"{ctx['city']} - {ctx['state']}",
                title=item.title,
                price=item.price,
                price_caption="Preço da embalagem",
                url=item.url,
                cta_label=f"Ver no {item.store}",
                original_price=item.original_price,
                discount_pct=item.discount_pct,
                chips=chips,
            )

        st.markdown("<div style='height: 8px;'></div>", unsafe_allow_html=True)
        with st.expander("Adicionar este produto ao radar de queda de preços", icon=":material/notifications_active:"):
            t1, t2, t3 = st.columns([2.6, 1.2, 1.4])
            with t1:
                prod_m_name = st.text_input("Nome do produto alvo", value=res.get("query"), key="track_m_name_input")
            with t2:
                drop_m_target = st.number_input("Alertar queda ≥ (%)", min_value=1.0, max_value=80.0, value=10.0, step=1.0, key="track_m_drop")
            with t3:
                st.markdown("<div style='height: 1.72rem;'></div>", unsafe_allow_html=True)
                if st.button("Monitorar no Radar", type="primary", icon=":material/add_alert:", width="stretch", key="btn_track_m"):
                    with get_db() as db:
                        existing = db.query(TrackedProduct).filter(TrackedProduct.name.ilike(prod_m_name)).first()
                        if existing:
                            st.info(f"'{prod_m_name}' já está cadastrado no monitoramento.")
                        else:
                            new_prod = TrackedProduct(
                                name=prod_m_name,
                                niche="Mercado & Alimentos",
                                target_drop_pct=drop_m_target,
                                last_best_price=top_prices[0].price if top_prices else 0.0,
                                user_cep=ctx["cep"],
                                user_city=ctx["city"],
                                user_state=ctx["state"],
                                active=True,
                            )
                            db.add(new_prod)
                            db.commit()
                            scraper_manager.process_and_persist_tracked_product(new_prod.id, res)
                            st.success(f"'{prod_m_name}' adicionado ao monitoramento ativo.")
