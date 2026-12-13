"""Vista 3 — Bens de Consumo (APIs Diretas, Lojas de Fábrica & Google Shopping)."""

from __future__ import annotations

import urllib.parse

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
    eyebrow="Caçar Preços · Varejo Direto, Fábricas & Google Shopping",
    title="Bens de Consumo & Eletrônicos",
    subtitle="Varredura direta em APIs de varejistas e lojas oficiais de fábrica com filtro rigoroso anti-ruído de categoria, marca, modelo e voltagem.",
)

SUGESTOES_V = {
    "Personalizado": "",
    "Smart TV 55 Polegadas 4K": "Smart TV 55 4K",
    "Geladeira Frost Free Brastemp": "Geladeira Frost Free Brastemp",
    "Playstation 5 Slim": "Playstation 5 Slim",
    "Fritadeira Airfryer Mondial 4L": "Airfryer Mondial 4L",
    "Ar Condicionado Split Inverter 12000 BTU": "Ar Condicionado Split Inverter 12000 BTU",
    "Notebook i5 16GB SSD": "Notebook i5 16GB",
    "Sofá Retrátil 3 Lugares": "Sofa Retratil 3 Lugares",
}

col_vs, col_vn = st.columns([2.6, 1.2])
with col_vs:
    varejo_query = st.text_input(
        "Produto ou modelo exato",
        placeholder="Ex.: Multiprocessador Oster 3 em 1 OMPR680 220v, PS5 Slim 1TB, TV 55 4K Samsung...",
        key="varejo_search_input",
    )
with col_vn:
    varejo_niche = st.selectbox("Sugestão rápida", options=list(SUGESTOES_V.keys()), key="varejo_niche_select")

if varejo_niche != "Personalizado" and not varejo_query:
    varejo_query = SUGESTOES_V[varejo_niche]

google_configured = scraper_manager.is_google_shopping_configured(
    serper_api_key=st.session_state.get("custom_serper_key"),
    serpapi_api_key=st.session_state.get("custom_serpapi_key"),
)

# Clean single toolbar row + popover for advanced filters & API keys
t1, t2, t3, t4 = st.columns([1.85, 1.05, 1.35, 1.15])
with t1:
    prec_key = st.segmented_control(
        "Rigor da busca",
        options=["strict", "broad"],
        default="strict",
        format_func=lambda k: "Precisão Alta (Exato)" if k == "strict" else "Busca Ampla",
        label_visibility="collapsed",
        key="varejo_prec_seg",
    )
    if not prec_key:
        prec_key = "strict"
    strict_match = prec_key == "strict"

with t2:
    pop_lbl = "Fontes · Google ON" if google_configured else "Fontes & Filtros"
    with st.popover(pop_lbl, icon=":material/tune:", width="stretch"):
        exclude_used_v = st.checkbox("Ignorar usados / vitrine", value=True, key="varejo_exclude_used")
        include_buscape_v = st.checkbox("Incluir Buscapé (opcional)", value=False, key="varejo_include_buscape")
        st.divider()
        use_direct_retail = st.checkbox("Varejistas Diretos (API)", value=True, key="varejo_src_direct")
        use_brand_official = st.checkbox("Lojas Oficiais de Fábrica", value=True, key="varejo_src_brand")
        use_google_shopping = st.checkbox("Google Shopping Brasil", value=True, key="varejo_src_google")
        st.divider()
        c_p1, c_p2 = st.columns(2)
        with c_p1:
            min_price_v = st.number_input("Preço mín. (R$)", min_value=0.0, value=0.0, step=50.0, key="varejo_min_price")
        with c_p2:
            max_price_v = st.number_input("Preço máx. (R$)", min_value=0.0, value=0.0, step=100.0, key="varejo_max_price")
        exclude_terms_raw = st.text_input(
            "Excluir palavras (vírgula)",
            placeholder="Ex.: 110v, mini, seminovo",
            key="varejo_exclude_terms",
        )
        st.divider()
        st.caption("Chave opcional para ampliar busca via Google Shopping (Amazon, ML, Magalu, Shopee):")
        custom_serper_key = st.text_input(
            "Serper.dev API Key",
            value=st.session_state.get("custom_serper_key", ""),
            type="password",
            key="input_serper_key",
        )
        st.session_state["custom_serper_key"] = custom_serper_key
        custom_serpapi_key = st.text_input(
            "SerpApi Key (alternativa)",
            value=st.session_state.get("custom_serpapi_key", ""),
            type="password",
            key="input_serpapi_key",
        )
        st.session_state["custom_serpapi_key"] = custom_serpapi_key

with t3:
    btn_search_v = st.button(
        "Caçar Menores Preços",
        type="primary",
        icon=":material/search:",
        width="stretch",
        key="btn_varejo_search",
    )

with t4:
    if varejo_query:
        gshop_url = f"https://www.google.com.br/search?tbm=shop&hl=pt-BR&gl=BR&q={urllib.parse.quote(varejo_query)}"
        st.link_button("Google Shopping", gshop_url, icon=":material/open_in_new:", width="stretch")

selected_groups = []
if use_google_shopping:
    selected_groups.append("google_shopping")
if use_direct_retail:
    selected_groups.append("direct_retail")
if use_brand_official:
    selected_groups.append("brand_official")
if include_buscape_v:
    selected_groups.append("aggregators")
if not selected_groups:
    selected_groups = ["google_shopping", "direct_retail", "brand_official"]

exclude_terms_list = [t.strip() for t in exclude_terms_raw.split(",") if t.strip()] if exclude_terms_raw else None


def _run_retail_search(query_str: str, is_strict: bool):
    return scraper_manager.search_all(
        query=query_str,
        include_retail=True,
        include_supermarkets=False,
        top_n=10,
        sort_by_unit=False,
        strict_match=is_strict,
        min_price=min_price_v if min_price_v > 0 else None,
        max_price=max_price_v if max_price_v > 0 else None,
        exclude_terms=exclude_terms_list,
        exclude_used=exclude_used_v,
        retail_source_groups=selected_groups,
        serper_api_key=st.session_state.get("custom_serper_key") or None,
        serpapi_api_key=st.session_state.get("custom_serpapi_key") or None,
    )


if btn_search_v and varejo_query:
    with st.spinner(f"Consultando APIs diretas, lojas oficiais de fábrica e Google Shopping para '{varejo_query}'..."):
        st.session_state["varejo_results"] = _run_retail_search(varejo_query, strict_match)
        st.session_state["varejo_last_query"] = varejo_query

if "varejo_results" in st.session_state:
    res_v = st.session_state["varejo_results"]
    stats_v = res_v.get("stats", {})
    top_v = res_v.get("top_prices", [])
    diag_v = res_v.get("retail_diagnostics", {}) or {}
    sources_accepted = res_v.get("active_sources_accepted", {}) or {}
    gshop_active = res_v.get("google_shopping_active", False)

    raw_total = diag_v.get("raw_count", 0)
    rejected_total = diag_v.get("rejected_count", 0) + diag_v.get("outliers_removed", 0)

    if not top_v:
        st.warning(
            f"Nenhuma oferta com alta correspondência encontrada para \"{res_v.get('query')}\" "
            f"({raw_total} anúncios coletados, {rejected_total} descartados por serem acessórios ou modelos divergentes)."
        )
        if res_v.get("strict_match") and raw_total > 0:
            if st.button("Tentar novamente em Busca Ampla", icon=":material/search:", key="btn_retry_broad_varejo"):
                with st.spinner("Refazendo busca em modo amplo..."):
                    st.session_state["varejo_results"] = _run_retail_search(res_v.get("query", ""), False)
                    st.rerun()
    else:
        st.markdown("<div style='height: 8px;'></div>", unsafe_allow_html=True)
        k1, k2, k3, k4 = st.columns(4)
        with k1:
            render_kpi_card("Menor preço real", fmt_brl(stats_v.get("min_price", 0.0)), pill_text="Campeão", pill_tone="pos")
        with k2:
            render_kpi_card("Maior preço", fmt_brl(stats_v.get("max_price", 0.0)), subtext="mesmo produto")
        with k3:
            render_kpi_card("Preço médio", fmt_brl(stats_v.get("avg_price", 0.0)), subtext=f"{len(top_v)} ofertas exatas")
        with k4:
            pot_v = stats_v.get("potential_savings", 0.0)
            render_kpi_card(
                "Economia potencial",
                fmt_brl(pot_v),
                pill_text=f"{raw_total} analisados",
                pill_tone="pos" if pot_v > 0 else "neutral",
            )

        src_summary = " · ".join(f"{src} ({cnt})" for src, cnt in sources_accepted.items()) if sources_accepted else ""
        filter_caption = f"Filtro anti-ruído: {raw_total} ofertas analisadas → {res_v.get('total_found', 0)} aprovadas ({rejected_total} descartadas)."
        if src_summary:
            filter_caption += f" Fontes: {src_summary}."
        if not gshop_active:
            filter_caption += " Dica: ative Serper.dev em 'Fontes & Filtros' para somar Google Shopping Brasil."

        st.markdown("<div style='height: 12px;'></div>", unsafe_allow_html=True)
        render_section_heading(f"Top {len(top_v)} Menores Preços para \"{res_v.get('query')}\"", filter_caption)

        for idx, item in enumerate(top_v, start=1):
            is_top1 = idx == 1
            match_pct = int(round((getattr(item, "relevance_score", 1.0) or 1.0) * 100))
            source_lbl = getattr(item, "source", "") or "Varejo Direto"
            chips: list[tuple[str, str]] = [
                (f"{match_pct}% match exato" if match_pct >= 85 else f"{match_pct}% similar", "mint" if match_pct >= 85 else "cyan"),
                (source_lbl, "muted"),
            ]
            render_offer_card(
                rank=idx,
                rank_label="1º Menor Preço" if is_top1 else f"#{idx} Oferta",
                store=item.store,
                title=item.title,
                price=item.price,
                price_caption="À vista / Oferta",
                url=item.url,
                cta_label="Ir para oferta",
                original_price=item.original_price,
                discount_pct=item.discount_pct,
                chips=chips,
            )

        st.markdown("<div style='height: 8px;'></div>", unsafe_allow_html=True)
        with st.expander("Adicionar este produto ao radar de queda de preços", icon=":material/notifications_active:"):
            t1, t2, t3 = st.columns([2.6, 1.2, 1.4])
            with t1:
                prod_v_name = st.text_input("Nome do produto alvo", value=res_v.get("query"), key="track_v_name_input")
            with t2:
                drop_v_target = st.number_input("Alertar queda ≥ (%)", min_value=1.0, max_value=80.0, value=10.0, step=1.0, key="track_v_drop")
            with t3:
                st.markdown("<div style='height: 1.72rem;'></div>", unsafe_allow_html=True)
                if st.button("Monitorar no Radar", type="primary", icon=":material/add_alert:", width="stretch", key="btn_track_v"):
                    with get_db() as db:
                        existing = db.query(TrackedProduct).filter(TrackedProduct.name.ilike(prod_v_name)).first()
                        if existing:
                            st.info(f"'{prod_v_name}' já está cadastrado no monitoramento.")
                        else:
                            new_prod = TrackedProduct(
                                name=prod_v_name,
                                niche="Bens de Consumo",
                                target_drop_pct=drop_v_target,
                                last_best_price=top_v[0].price if top_v else 0.0,
                                user_cep=ctx["cep"],
                                user_city=ctx["city"],
                                user_state=ctx["state"],
                                active=True,
                            )
                            db.add(new_prod)
                            db.commit()
                            scraper_manager.process_and_persist_tracked_product(new_prod.id, res_v)
                            st.success(f"'{prod_v_name}' adicionado ao monitoramento ativo.")
