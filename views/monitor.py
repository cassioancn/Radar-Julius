"""Vista 5 — Produtos & Links Monitorados, Histórico Top 3 e Motor de Varredura."""

from __future__ import annotations

import html
import os

import pandas as pd
import streamlit as st

from components.state import get_active_context, get_monitor, get_scraper_manager
from components.ui import (
    fmt_brl,
    render_kpi_card,
    render_page_header,
    render_section_heading,
)
from database.db import get_db
from database.models import HistoricalTopPrice, NotificationLog, PriceCapture, TrackedProduct
from scrapers.url_scraper import check_and_persist_tracked_url, track_specific_url

ctx = get_active_context()
scraper_manager = get_scraper_manager()
monitor = get_monitor()

render_page_header(
    eyebrow="Radar & Alertas · Histórico de Menores Preços & Agendador",
    title="Monitorados & Links Diretos",
    subtitle="Acompanhe produtos e URLs específicas, consulte o pódio dos 3 menores preços históricos gravados e controle o ciclo automático de varredura.",
    location_chip=ctx["loc_chip"],
)

products_data = []
with get_db() as db:
    tracked_list = db.query(TrackedProduct).order_by(TrackedProduct.created_at.desc()).all()
    for p in tracked_list:
        historical_tops = (
            db.query(HistoricalTopPrice)
            .filter(HistoricalTopPrice.product_id == p.id)
            .order_by(HistoricalTopPrice.rank)
            .all()
        )
        captures = (
            db.query(PriceCapture)
            .filter(PriceCapture.product_id == p.id)
            .order_by(PriceCapture.captured_at.desc())
            .limit(15)
            .all()
        )
        products_data.append(
            {
                "id": p.id,
                "name": p.name,
                "niche": p.niche or "Geral",
                "target_drop_pct": p.target_drop_pct or 10.0,
                "last_best_price": p.last_best_price or 0.0,
                "user_cep": p.user_cep or "",
                "user_city": p.user_city or ctx["city"],
                "user_state": p.user_state or ctx["state"],
                "last_checked_at": p.last_checked_at,
                "active": p.active,
                "is_url_specific": getattr(p, "is_url_specific", False),
                "target_url": getattr(p, "target_url", None),
                "store_name": getattr(p, "store_name", None),
                "historical_tops": [
                    {
                        "rank": h.rank,
                        "price": h.price,
                        "store_name": h.store_name,
                        "captured_at": h.captured_at,
                    }
                    for h in historical_tops
                ],
                "captures": [
                    {
                        "captured_at": c.captured_at.strftime("%d/%m %H:%M") if c.captured_at else "",
                        "store_name": c.store_name,
                        "price": c.price,
                    }
                    for c in captures
                ],
            }
        )

n_total = len(products_data)
n_urls = sum(1 for p in products_data if p.get("is_url_specific"))
n_active = sum(1 for p in products_data if p.get("active"))

k1, k2, k3, k4 = st.columns(4)
with k1:
    render_kpi_card("Itens no radar", str(n_total), pill_text=f"{n_active} ativos", pill_tone="pos" if n_active else "neutral")
with k2:
    render_kpi_card("Links diretos (URL)", str(n_urls), subtext="rastreio exato de página")
with k3:
    render_kpi_card(
        "Motor de varredura",
        "Ativo" if monitor.is_running else "Pausado",
        pill_text=f"a cada {monitor.interval_minutes} min",
        pill_tone="pos" if monitor.is_running else "warn",
    )
with k4:
    last_run_str = monitor.last_run_time.strftime("%H:%M:%S") if monitor.last_run_time else "Nenhuma"
    render_kpi_card("Último ciclo", last_run_str, subtext="APScheduler em segundo plano")

st.markdown("<div style='height: 10px;'></div>", unsafe_allow_html=True)

tab_items, tab_engine = st.tabs([
    f"Produtos & Links ({n_total})",
    "Motor de Varredura Automática",
])

with tab_items:
    # Clean top action bar: add direct URL + clear all
    col_u_url, col_u_drop, col_u_btn, col_u_clr = st.columns([2.5, 0.95, 1.15, 0.85])
    with col_u_url:
        specific_url_input = st.text_input(
            "Monitorar link direto (URL)",
            placeholder="Cole a URL do produto (ML, Amazon, Shopee, Magalu, Atacadão...)",
            key="input_specific_url",
        )
    with col_u_drop:
        specific_url_drop = st.number_input("Queda ≥ (%)", min_value=1.0, max_value=80.0, value=10.0, step=1.0, key="input_specific_url_drop")
    with col_u_btn:
        st.markdown("<div style='height: 1.72rem;'></div>", unsafe_allow_html=True)
        btn_add_url = st.button("Adicionar Link", type="primary", icon=":material/add_link:", width="stretch", key="btn_add_url_track")
    with col_u_clr:
        st.markdown("<div style='height: 1.72rem;'></div>", unsafe_allow_html=True)
        if products_data:
            with st.popover("Limpar", icon=":material/delete:", width="stretch"):
                st.warning(f"Remover permanentemente todos os {n_total} monitoramentos e históricos?")
                if st.button("Confirmar exclusão", type="primary", width="stretch", key="btn_confirm_clear_all_tracked"):
                    with get_db() as db:
                        db.query(PriceCapture).delete()
                        db.query(HistoricalTopPrice).delete()
                        db.query(NotificationLog).delete()
                        db.query(TrackedProduct).delete()
                        db.commit()
                    st.success("Todos os monitoramentos foram removidos.")
                    st.rerun()

    if btn_add_url and specific_url_input.strip():
        with st.spinner("Acessando URL e capturando preço atual..."):
            try:
                url_res = track_specific_url(
                    target_url=specific_url_input.strip(),
                    target_drop_pct=specific_url_drop,
                    user_cep=ctx["cep"],
                    user_city=ctx["city"],
                    user_state=ctx["state"],
                )
                if url_res and url_res.get("success"):
                    st.success(f"Link monitorado com sucesso ({url_res.get('store')} · {fmt_brl(url_res.get('price', 0))}).")
                    st.rerun()
                else:
                    st.error(f"Não foi possível monitorar o link: {url_res.get('error') if url_res else 'Falha ao acessar URL'}")
            except Exception as ex:
                st.error(f"Erro ao monitorar link: {ex}")

    st.markdown("<div style='height: 8px;'></div>", unsafe_allow_html=True)

    if not products_data:
        st.info("Nenhum produto monitorado ainda. Pesquise em Supermercado ou Bens de Consumo, ou cole um link direto acima.")
    else:
        for p in products_data:
            prefix = f"[{p['store_name']}] " if p.get("is_url_specific") and p.get("store_name") else ""
            header_lbl = f"{prefix}{p['name']} · Menor preço: {fmt_brl(p['last_best_price'])} · Meta -{p['target_drop_pct']:.0f}%"
            with st.expander(header_lbl, expanded=(len(products_data) <= 3)):
                c1, c2, c3 = st.columns([2.0, 1.8, 1.4])
                with c1:
                    st.markdown(f"**Categoria:** {p['niche']}")
                    cep_sfx = f" (CEP {p['user_cep']})" if p.get("user_cep") else ""
                    st.markdown(f"**Região:** {p['user_city']} - {p['user_state']}{cep_sfx}")
                    if p.get("is_url_specific") and p.get("target_url"):
                        st.link_button("Abrir página monitorada", p["target_url"], icon=":material/open_in_new:", width="stretch")
                with c2:
                    dt_str = p["last_checked_at"].strftime("%d/%m/%Y %H:%M") if p["last_checked_at"] else "Pendente"
                    st.markdown(f"**Última checagem:** {dt_str}")
                    st.markdown(f"**Status:** {'Ativo' if p['active'] else 'Inativo'}")
                with c3:
                    if st.button("Rechecar agora", icon=":material/refresh:", key=f"recheck_{p['id']}", width="stretch"):
                        with st.spinner(f"Atualizando {p['name']}..."):
                            try:
                                if p.get("is_url_specific"):
                                    check_and_persist_tracked_url(p["id"])
                                else:
                                    s_res = scraper_manager.search_all(
                                        query=p["name"],
                                        city=p["user_city"],
                                        uf=p["user_state"],
                                        cep=p.get("user_cep") or ctx["cep"],
                                    )
                                    scraper_manager.process_and_persist_tracked_product(p["id"], s_res)
                                st.success("Atualizado com sucesso.")
                                st.rerun()
                            except Exception as ex:
                                st.error(f"Erro ao rechecar: {ex}")

                    if st.button("Remover", icon=":material/delete:", key=f"del_track_{p['id']}", width="stretch"):
                        with get_db() as db:
                            db.query(PriceCapture).filter(PriceCapture.product_id == p["id"]).delete()
                            db.query(HistoricalTopPrice).filter(HistoricalTopPrice.product_id == p["id"]).delete()
                            db.query(NotificationLog).filter(NotificationLog.product_id == p["id"]).delete()
                            db.query(TrackedProduct).filter(TrackedProduct.id == p["id"]).delete()
                            db.commit()
                        st.rerun()

                render_section_heading("Top 3 Menores Preços Históricos")
                if p["historical_tops"]:
                    h_cols = st.columns(3)
                    rank_names = ["1º Menor Histórico", "2º Menor Histórico", "3º Menor Histórico"]
                    for idx, h in enumerate(p["historical_tops"][:3]):
                        with h_cols[idx]:
                            cap_date = h["captured_at"].strftime("%d/%m/%Y %H:%M") if h["captured_at"] else "—"
                            cls_extra = " podium-1" if idx == 0 else ""
                            st.markdown(
                                f'<div class="podium-card{cls_extra}">'
                                f'<div class="podium-rank">{rank_names[idx]}</div>'
                                f'<div class="podium-price">{fmt_brl(h["price"])}</div>'
                                f'<div class="podium-store">{html.escape(str(h["store_name"]))}</div>'
                                f'<div class="podium-date">{cap_date}</div>'
                                f'</div>',
                                unsafe_allow_html=True,
                            )
                else:
                    st.caption("Ainda não há histórico consolidado para este item.")

                if p["captures"]:
                    st.markdown("<div style='height: 8px;'></div>", unsafe_allow_html=True)
                    df_caps = pd.DataFrame(
                        [{"Data/Hora": c["captured_at"], "Loja": c["store_name"], "Preço": fmt_brl(c["price"])} for c in p["captures"]]
                    )
                    st.dataframe(df_caps, width="stretch", hide_index=True)

with tab_engine:
    render_section_heading(
        "Controle do Agendador (APScheduler)",
        "Varre periodicamente todos os produtos ativos, grava o histórico no banco e dispara alertas quando a queda atingir a meta.",
    )
    e1, e2 = st.columns([1.2, 1.0])
    with e1:
        if st.button("Executar Ciclo de Varredura Agora", type="primary", icon=":material/play_arrow:", width="stretch"):
            with st.spinner("Executando varredura em todos os produtos monitorados..."):
                cycle_results = monitor.run_cycle(
                    phone=st.session_state.get("whatsapp_phone") or os.getenv("WHATSAPP_PHONE"),
                    apikey=st.session_state.get("whatsapp_apikey") or os.getenv("WHATSAPP_APIKEY"),
                    provider=st.session_state.get("whatsapp_provider") or os.getenv("WHATSAPP_PROVIDER", "callmebot"),
                    custom_url=st.session_state.get("whatsapp_api_url") or os.getenv("WHATSAPP_API_URL"),
                )
                st.success(f"Ciclo concluído: {len(cycle_results)} produto(s) verificados.")
                if cycle_results:
                    st.json(cycle_results)
    with e2:
        new_interval = st.number_input(
            "Intervalo entre varreduras (minutos)",
            min_value=5,
            max_value=1440,
            value=int(monitor.interval_minutes),
        )
        if st.button("Salvar intervalo", icon=":material/schedule:", width="stretch"):
            monitor.interval_minutes = int(new_interval)
            if monitor.is_running:
                monitor.stop()
                monitor.start(int(new_interval))
            st.success(f"Intervalo atualizado para {int(new_interval)} minutos.")
