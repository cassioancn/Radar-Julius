"""Vista 2 — Cesto de Compras Inteligente (Otimizador Multi-Mercados)."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from components.state import get_active_context
from components.ui import (
    fmt_brl,
    render_kpi_card,
    render_page_header,
    render_section_heading,
)
from services.basket_service import basket_service

ctx = get_active_context()

render_page_header(
    eyebrow="Caçar Preços · Otimização de Lista de Compras",
    title="Cesto de Compras Inteligente",
    subtitle="Compara sua lista item a item nos mercados da região e mostra quanto você economiza comprando tudo em uma única loja versus fracionando no Modo Julius.",
    location_chip=ctx["loc_chip"],
)

DEFAULT_BASKET_TEXT = (
    "Arroz 5kg\nFeijão Preto 1kg\nLeite Integral 1L\nAzeite de Oliva Extra Virgem\nCafé em Pó 500g"
)
if "basket_input_area" not in st.session_state:
    st.session_state["basket_input_area"] = DEFAULT_BASKET_TEXT


def _set_basket_preset(preset_text: str) -> None:
    st.session_state["basket_input_area"] = preset_text
    st.session_state["basket_last_result"] = None


def _clear_basket_text() -> None:
    st.session_state["basket_input_area"] = ""
    st.session_state["basket_last_result"] = None


render_section_heading("Listas Prontas", "Carregue um modelo rápido ou edite sua própria lista abaixo (um item por linha).")
p1, p2, p3, p4 = st.columns(4)
with p1:
    st.button(
        "Cesta Básica",
        icon=":material/shopping_cart:",
        width="stretch",
        key="btn_preset_basica",
        on_click=_set_basket_preset,
        args=("Arroz 5kg\nFeijão Preto 1kg\nÓleo de Soja 900ml\nAçúcar Refinado 1kg\nLeite Integral 1L\nCafé em Pó 500g\nFarinha de Trigo 1kg\nSal Refinado 1kg",),
    )
with p2:
    st.button(
        "Churrasco",
        icon=":material/outdoor_grill:",
        width="stretch",
        key="btn_preset_churras",
        on_click=_set_basket_preset,
        args=("Picanha Bovina kg\nCerveja Heineken Lata\nCarvão Vegetal 3kg\nLinguiça Toscana kg\nPão de Alho",),
    )
with p3:
    st.button(
        "Limpeza",
        icon=":material/cleaning_services:",
        width="stretch",
        key="btn_preset_limpeza",
        on_click=_set_basket_preset,
        args=("Sabão Líquido Omo\nDetergente Ypê 500ml\nÁgua Sanitária 2L\nAmaciante Comfort 1.5L\nDesinfetante Pinho Sol 1L",),
    )
with p4:
    st.button(
        "Café & Lanche",
        icon=":material/bakery_dining:",
        width="stretch",
        key="btn_preset_lanche",
        on_click=_set_basket_preset,
        args=("Pão de Forma Tradicional\nQueijo Mussarela fatiado\nPresunto Cozido fatiado\nManteiga com sal 200g\nCafé em Pó 500g",),
    )

basket_text = st.text_area(
    "Itens da lista (um produto por linha)",
    height=136,
    key="basket_input_area",
)

b_go, b_clr = st.columns([3.0, 1.0])
with b_go:
    btn_optimize = st.button(
        "Otimizar Cesto de Compras",
        type="primary",
        icon=":material/bolt:",
        width="stretch",
        key="btn_optimize_basket",
    )
with b_clr:
    st.button("Limpar lista", icon=":material/delete_sweep:", width="stretch", key="btn_clear_basket", on_click=_clear_basket_text)

if btn_optimize and basket_text.strip():
    items_list = [line.strip() for line in basket_text.splitlines() if line.strip()]
    if not items_list:
        st.warning("Insira pelo menos um item na lista de compras.")
    else:
        with st.spinner(f"Varrendo mercados para {len(items_list)} itens (CEP {ctx['cep']} · {ctx['city']} - {ctx['state']})..."):
            opt_res = basket_service.optimize_basket(
                item_queries=items_list,
                city=ctx["city"],
                uf=ctx["state"],
                cep=ctx["cep"],
                include_retail=False,
            )
            st.session_state["basket_last_result"] = opt_res

opt_res = st.session_state.get("basket_last_result")
if opt_res and opt_res.get("success"):
    b_single = opt_res.get("best_single_store")
    b_divided = opt_res.get("divided_basket", {})
    b_savings = opt_res.get("savings", {})
    req_count = int(opt_res.get("total_requested_items", 0))
    found_div = sum(1 for i in b_divided.get("items", []) if i.get("price", 0) > 0)

    st.markdown("<div style='height: 12px;'></div>", unsafe_allow_html=True)
    k1, k2, k3, k4 = st.columns(4)
    with k1:
        if b_single:
            render_kpi_card(
                label="Melhor loja única",
                value=fmt_brl(b_single["total_price"]),
                pill_text=b_single["store"],
                pill_tone="info",
                subtext=f"{b_single['found_count']}/{req_count} itens",
            )
        else:
            render_kpi_card("Melhor loja única", "N/D")
    with k2:
        sav_pct = float(b_savings.get("percentage", 0.0) or 0.0)
        render_kpi_card(
            label="Modo Julius (fracionado)",
            value=fmt_brl(b_divided.get("total_price", 0.0)),
            pill_text=f"-{sav_pct:.1f}%" if sav_pct > 0 else "Mínimo",
            pill_tone="pos",
            subtext="melhor loja por item",
        )
    with k3:
        sav_brl = float(b_savings.get("amount_brl", 0.0) or 0.0)
        render_kpi_card(
            label="Economia extra",
            value=fmt_brl(sav_brl),
            pill_text="vs. loja única",
            pill_tone="pos" if sav_brl > 0 else "neutral",
        )
    with k4:
        render_kpi_card(
            label="Cobertura da lista",
            value=f"{found_div}/{req_count}",
            pill_text=f"{len(b_divided.get('grouped_by_store', {}))} mercados",
            pill_tone="neutral",
            subtext="itens precificados",
        )

    if opt_res.get("whatsapp_link"):
        st.markdown("<div style='height: 8px;'></div>", unsafe_allow_html=True)
        st.link_button(
            "Enviar lista otimizada para o WhatsApp",
            opt_res["whatsapp_link"],
            icon=":material/share:",
            width="stretch",
        )

    st.markdown("<div style='height: 10px;'></div>", unsafe_allow_html=True)
    tab_div, tab_single, tab_tbl = st.tabs([
        "Modo Julius (Por Mercado)",
        "Comparativo Loja Única",
        "Tabela Completa",
    ])

    with tab_div:
        grouped = b_divided.get("grouped_by_store", {})
        if not grouped:
            st.info("Nenhum item com preço disponível nos mercados locais.")
        else:
            for store_name, s_items in grouped.items():
                store_sub = sum(i["price"] for i in s_items)
                with st.expander(f"{store_name} · {len(s_items)} itens · Subtotal {fmt_brl(store_sub)}", expanded=True):
                    for it in s_items:
                        c1, c2, c3 = st.columns([2.4, 0.9, 1.1])
                        with c1:
                            st.markdown(f"**{it['item_name']}**")
                            st.caption(it["title"])
                        with c2:
                            st.markdown(f"**{fmt_brl(it['price'])}**")
                        with c3:
                            if it.get("url"):
                                st.link_button("Ver item", it["url"], icon=":material/open_in_new:", width="stretch")

    with tab_single:
        all_single = opt_res.get("all_single_stores", [])
        if not all_single:
            st.info("Sem comparativo por loja única disponível.")
        else:
            for idx, s in enumerate(all_single, start=1):
                with st.expander(
                    f"#{idx} · {s['store']} — Total {fmt_brl(s['total_price'])} ({s['found_count']}/{s['total_items']} itens)",
                    expanded=(idx == 1),
                ):
                    rows_s = [
                        {"Item": it_name, "Produto": p_obj.title[:65], "Preço": fmt_brl(p_obj.price)}
                        for it_name, p_obj in s["items"].items()
                    ]
                    st.dataframe(pd.DataFrame(rows_s), width="stretch", hide_index=True)

    with tab_tbl:
        table_data = [
            {
                "Item Procurado": it["item_name"],
                "Produto Encontrado": it["title"],
                "Melhor Loja": it["store"],
                "Melhor Preço": fmt_brl(it["price"]) if it["price"] > 0 else "Indisponível",
            }
            for it in b_divided.get("items", [])
        ]
        if table_data:
            st.dataframe(pd.DataFrame(table_data), width="stretch", hide_index=True)
