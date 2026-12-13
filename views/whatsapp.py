"""Vista 6 — Alertas Diretos no WhatsApp & Log de Disparos."""

from __future__ import annotations

import os

import pandas as pd
import streamlit as st

from components.state import get_active_context
from components.ui import (
    fmt_brl,
    render_page_header,
    render_section_heading,
)
from database.db import get_db
from database.models import NotificationLog
from notifications.whatsapp_dispatcher import (
    format_whatsapp_message,
    generate_whatsapp_share_link,
    test_whatsapp_connection,
)

ctx = get_active_context()

render_page_header(
    eyebrow="Radar & Alertas · Notificações Instantâneas",
    title="Alertas no WhatsApp",
    subtitle="Receba avisos automáticos de queda de preço diretamente no seu WhatsApp pessoal ou via instância própria (Evolution / Z-API).",
    location_chip=ctx["loc_chip"],
)

if "whatsapp_phone" not in st.session_state:
    st.session_state["whatsapp_phone"] = os.getenv("WHATSAPP_PHONE", "")
if "whatsapp_apikey" not in st.session_state:
    st.session_state["whatsapp_apikey"] = os.getenv("WHATSAPP_APIKEY", "")
if "whatsapp_provider" not in st.session_state:
    st.session_state["whatsapp_provider"] = os.getenv("WHATSAPP_PROVIDER", "callmebot")
if "whatsapp_api_url" not in st.session_state:
    st.session_state["whatsapp_api_url"] = os.getenv("WHATSAPP_API_URL", "")

tab_cfg, tab_log = st.tabs(["Configuração & Prévia", "Histórico de Alertas"])

with tab_cfg:
    col_cfg, col_prev = st.columns([1.45, 1.0])

    with col_cfg:
        render_section_heading("Canal de Envio", "Escolha o provedor e informe seu número com DDI + DDD.")
        provider_labels = {
            "callmebot": "CallMeBot API (Gratuito — Pessoal)",
            "evolution": "Instância Própria (Evolution API / Z-API)",
            "link_only": "Link Direto (wa.me — 1 clique)",
        }
        cur_prov = st.session_state["whatsapp_provider"]
        prov_idx = 0 if cur_prov == "callmebot" else (1 if cur_prov in ("evolution", "zapi") else 2)
        selected_prov = st.selectbox(
            "Provedor WhatsApp",
            options=list(provider_labels.keys()),
            format_func=lambda k: provider_labels[k],
            index=prov_idx,
        )
        st.session_state["whatsapp_provider"] = selected_prov

        phone_input = st.text_input(
            "Número WhatsApp (55 + DDD + Número)",
            value=st.session_state["whatsapp_phone"],
            placeholder="Ex.: 5551999998888",
        )

        if selected_prov == "callmebot":
            with st.expander("Como obter sua chave gratuita do CallMeBot"):
                st.markdown(
                    "1. Inicie conversa com [+34 644 87 21 57](https://wa.me/34644872157?text=I%20allow%20callmebot%20to%20send%20me%20messages)\n"
                    "2. Envie: `I allow callmebot to send me messages`\n"
                    "3. Cole abaixo a **apikey** retornada pelo bot."
                )
            apikey_input = st.text_input(
                "CallMeBot API Key",
                value=st.session_state["whatsapp_apikey"],
                type="password",
                placeholder="Ex.: 1234567",
            )
        elif selected_prov == "evolution":
            custom_url_input = st.text_input(
                "Endpoint HTTP POST da Instância",
                value=st.session_state["whatsapp_api_url"],
                placeholder="https://sua-api.com/message/sendText",
            )
            apikey_input = st.text_input(
                "Token / API Key",
                value=st.session_state["whatsapp_apikey"],
                type="password",
            )
            st.session_state["whatsapp_api_url"] = custom_url_input
        else:
            apikey_input = ""
            st.caption("Modo link direto ativo: use o botão à direita para disparar mensagens em 1 clique.")

        b1, b2 = st.columns(2)
        with b1:
            if st.button("Salvar na sessão", icon=":material/save:", width="stretch"):
                st.session_state["whatsapp_phone"] = phone_input
                st.session_state["whatsapp_apikey"] = apikey_input
                st.success("Configurações salvas para a sessão atual.")
        with b2:
            if st.button("Disparar teste", type="primary", icon=":material/send:", width="stretch"):
                if not phone_input:
                    st.warning("Informe o número de WhatsApp antes de testar.")
                elif selected_prov == "callmebot" and not apikey_input:
                    st.warning("Informe a apikey do CallMeBot antes de testar.")
                else:
                    with st.spinner("Enviando mensagem de teste..."):
                        test_res = test_whatsapp_connection(
                            phone=phone_input,
                            apikey=apikey_input,
                            provider=selected_prov,
                            custom_url=st.session_state.get("whatsapp_api_url"),
                        )
                        if test_res.get("success"):
                            st.success(test_res.get("message", "Mensagem de teste enviada."))
                        else:
                            st.error(test_res.get("message", "Falha no envio."))

    with col_prev:
        render_section_heading("Prévia da Mensagem", "Modelo exato enviado quando um produto atinge a meta de queda.")
        mock_msg = format_whatsapp_message(
            product_name="Arroz Branco Tipo 1 5kg",
            store_name="Atacadão",
            old_price=34.90,
            new_price=24.90,
            drop_pct=28.7,
            savings=10.00,
            url="https://www.atacadao.com.br",
            location_city=ctx["city"],
        )
        st.text_area("Prévia", value=mock_msg, height=225, disabled=True, label_visibility="collapsed")
        share_url = generate_whatsapp_share_link(phone_input or st.session_state["whatsapp_phone"], mock_msg)
        st.link_button("Abrir no WhatsApp", share_url, icon=":material/open_in_new:", width="stretch")

with tab_log:
    render_section_heading("Log de Alertas Disparados", "Últimas 20 notificações registradas pelo monitor automático.")
    with get_db() as db:
        logs = db.query(NotificationLog).order_by(NotificationLog.sent_at.desc()).limit(20).all()
        if logs:
            df_logs = pd.DataFrame(
                [
                    {
                        "Data/Hora": l.sent_at.strftime("%d/%m/%Y %H:%M:%S") if l.sent_at else "",
                        "Produto ID": l.product_id,
                        "Loja": l.store_name,
                        "Antes": fmt_brl(l.old_price),
                        "Novo": fmt_brl(l.new_price),
                        "Queda": f"-{l.drop_pct:.1f}%",
                        "Canal": l.channel,
                        "Status": "Enviado" if l.status == "sent" else str(l.status),
                    }
                    for l in logs
                ]
            )
            st.dataframe(df_logs, width="stretch", hide_index=True)
        else:
            st.info("Nenhum alerta disparado ainda. Quando o monitor detectar quedas de preço, o histórico aparecerá aqui.")
