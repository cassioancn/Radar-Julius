"""Carbon Emerald & Vault Mint — Editorial Design System for Radar Julius."""

from __future__ import annotations

import base64
import html
from pathlib import Path

import streamlit as st
import streamlit.components.v1 as components

ROOT_DIR = Path(__file__).resolve().parents[1]
ASSETS_DIR = ROOT_DIR / "assets"
LOGO_SVG = ASSETS_DIR / "radar_julius_logo.svg"
PWA_ICON = ASSETS_DIR / "apple-touch-icon.png"
JULIUS_AVATAR = ASSETS_DIR / "julius.jpg"
JULIUS_FALLBACK = ROOT_DIR / "julius.png"


def _file_data_uri(path: Path, mime: str) -> str:
    if not path.exists():
        return ""
    b64 = base64.b64encode(path.read_bytes()).decode("ascii")
    return f"data:{mime};base64,{b64}"


def _julius_avatar_uri() -> str:
    if JULIUS_AVATAR.exists():
        return _file_data_uri(JULIUS_AVATAR, "image/jpeg")
    if JULIUS_FALLBACK.exists():
        return _file_data_uri(JULIUS_FALLBACK, "image/png")
    return ""


def inject_pwa_meta_tags(app_title: str = "Radar Julius") -> None:
    """Injeta Apple Touch Icon e meta tags PWA no head do navegador (preservando suporte iOS)."""
    if not PWA_ICON.exists():
        return
    try:
        data_uri = _file_data_uri(PWA_ICON, "image/png")
        html_snippet = f"""
            <script>
            (function() {{
                try {{
                    const doc = window.parent.document;
                    const head = doc.head;
                    head.querySelectorAll("link[rel*='apple-touch-icon']").forEach(el => el.remove());
                    const link = doc.createElement("link");
                    link.rel = "apple-touch-icon";
                    link.sizes = "180x180";
                    link.href = "{data_uri}";
                    head.appendChild(link);
                    head.querySelectorAll("link[rel*='icon']").forEach(el => el.href = "{data_uri}");
                    const ensureMeta = (name, content) => {{
                        let m = doc.querySelector("meta[name='" + name + "']");
                        if (!m) {{ m = doc.createElement("meta"); m.name = name; head.appendChild(m); }}
                        m.content = content;
                    }};
                    ensureMeta("apple-mobile-web-app-capable", "yes");
                    ensureMeta("apple-mobile-web-app-title", "{app_title}");
                    ensureMeta("apple-mobile-web-app-status-bar-style", "black-translucent");
                }} catch(e) {{}}
            }})();
            </script>
            """
        if hasattr(st, "iframe"):
            st.iframe(html_snippet, height=1, width=1)
        else:
            components.html(html_snippet, height=0, width=0)
    except Exception:
        pass


def inject_editorial_css() -> None:
    st.markdown(
        """
        <style>
            @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=Plus+Jakarta+Sans:wght@600;700;800&display=swap');

            html, body, [class*="css"] {
                font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
            }
            h1, h2, h3, .page-title, .kpi-value, .offer-price {
                font-family: 'Plus Jakarta Sans', 'Inter', sans-serif !important;
                letter-spacing: -0.02em;
            }
            .block-container {
                padding-top: 1.35rem !important;
                padding-bottom: 3rem !important;
                max-width: 1360px;
            }

            /* Glassmorphic Top Chrome, hide Deploy noise */
            header[data-testid="stHeader"] {
                background: rgba(9, 13, 12, 0.84) !important;
                backdrop-filter: blur(8px);
                border-bottom: 1px solid rgba(148, 163, 184, 0.10);
            }
            [data-testid="stAppDeployButton"] {
                display: none !important;
            }

            /* Sidebar Rail — Deep Forest Carbon */
            section[data-testid="stSidebar"] {
                background-color: #0C1110 !important;
                border-right: 1px solid rgba(148, 163, 184, 0.12);
            }
            section[data-testid="stSidebar"] [data-testid="stSidebarHeader"] {
                padding: 0.9rem 1rem 0.75rem 1rem !important;
                border-bottom: 1px solid rgba(148, 163, 184, 0.10);
                margin-bottom: 0.2rem;
            }
            section[data-testid="stSidebar"] [data-testid="stLogo"] {
                height: 2.3rem !important;
                width: auto !important;
            }
            section[data-testid="stSidebar"] [data-testid="stSidebarNav"] {
                padding-top: 0.3rem;
            }
            section[data-testid="stSidebar"] [data-testid="stSidebarNavSeparator"] {
                border-color: rgba(148, 163, 184, 0.10) !important;
            }
            section[data-testid="stSidebar"] [data-testid="stNavSectionHeader"] {
                font-size: 0.67rem !important;
                font-weight: 700 !important;
                letter-spacing: 0.11em !important;
                text-transform: uppercase !important;
                color: #6B7E78 !important;
                padding-top: 0.72rem !important;
                padding-bottom: 0.22rem !important;
            }
            section[data-testid="stSidebar"] a[data-testid="stSidebarNavLink"] {
                border-radius: 8px !important;
                margin: 2px 6px !important;
                padding: 0.43rem 0.66rem !important;
                font-size: 0.88rem !important;
                font-weight: 500 !important;
                color: #C7D4CF !important;
                transition: background-color 0.15s ease, color 0.15s ease;
            }
            section[data-testid="stSidebar"] a[data-testid="stSidebarNavLink"]:hover {
                background-color: rgba(16, 185, 129, 0.10) !important;
                color: #F1F5F3 !important;
            }
            section[data-testid="stSidebar"] a[data-testid="stSidebarNavLink"][aria-current="page"] {
                background: linear-gradient(90deg, rgba(16, 185, 129, 0.22) 0%, rgba(16, 185, 129, 0.05) 100%) !important;
                border-left: 2.5px solid #10B981 !important;
                color: #F1F5F3 !important;
                font-weight: 600 !important;
            }

            .sb-section-label {
                font-size: 0.67rem;
                font-weight: 700;
                letter-spacing: 0.11em;
                text-transform: uppercase;
                color: #6B7E78;
                margin: 14px 0 8px 0;
            }
            .sb-loc-pill {
                background: rgba(16, 22, 20, 0.88);
                border: 1px solid rgba(16, 185, 129, 0.26);
                border-radius: 10px;
                padding: 10px 12px;
                margin: 6px 0 10px 0;
                font-size: 0.79rem;
                color: #D7E2DE;
                line-height: 1.45;
            }
            .sb-loc-pill b {
                color: #34D399;
            }
            .sb-julius-card {
                display: flex;
                align-items: center;
                gap: 11px;
                background: rgba(16, 22, 20, 0.85);
                border: 1px solid rgba(148, 163, 184, 0.13);
                border-radius: 12px;
                padding: 10px 12px;
                margin-top: 12px;
            }
            .sb-julius-avatar {
                width: 42px;
                height: 42px;
                border-radius: 50%;
                object-fit: cover;
                border: 2px solid #10B981;
                flex-shrink: 0;
            }
            .sb-julius-quote {
                font-size: 0.74rem;
                color: #9FB0A9;
                font-style: italic;
                line-height: 1.4;
            }
            .sb-julius-name {
                font-size: 0.68rem;
                color: #F59E0B;
                font-weight: 700;
                letter-spacing: 0.06em;
                text-transform: uppercase;
                margin-top: 3px;
            }

            /* Editorial Page Header */
            .page-header {
                display: flex;
                justify-content: space-between;
                align-items: flex-end;
                gap: 18px;
                padding-bottom: 15px;
                margin-bottom: 18px;
                border-bottom: 1px solid rgba(148, 163, 184, 0.14);
            }
            .page-eyebrow {
                font-size: 0.71rem;
                font-weight: 700;
                letter-spacing: 0.11em;
                text-transform: uppercase;
                color: #10B981;
                margin-bottom: 5px;
            }
            .page-title {
                font-size: 1.72rem;
                font-weight: 700;
                color: #F1F5F3;
                margin: 0;
                line-height: 1.2;
            }
            .page-subtitle {
                font-size: 0.88rem;
                color: #94A8A0;
                margin: 5px 0 0 0;
                max-width: 820px;
                line-height: 1.45;
            }
            .header-loc-chip {
                display: inline-flex;
                align-items: center;
                gap: 7px;
                background: rgba(16, 185, 129, 0.12);
                border: 1px solid rgba(16, 185, 129, 0.28);
                color: #6EE7B7;
                padding: 6px 12px;
                border-radius: 999px;
                font-size: 0.76rem;
                font-weight: 600;
                white-space: nowrap;
                flex-shrink: 0;
            }
            .header-loc-dot {
                width: 7px;
                height: 7px;
                border-radius: 50%;
                background: #10B981;
            }

            /* Uniform Height KPI Cards */
            .kpi-card {
                background: linear-gradient(180deg, rgba(18, 26, 23, 0.94) 0%, rgba(12, 18, 16, 0.96) 100%);
                border: 1px solid rgba(148, 163, 184, 0.14);
                border-radius: 12px;
                padding: 15px 17px;
                min-height: 112px;
                display: flex;
                flex-direction: column;
                justify-content: space-between;
                box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.04), 0 4px 18px rgba(0, 0, 0, 0.26);
                transition: border-color 0.2s ease;
            }
            .kpi-card:hover {
                border-color: rgba(16, 185, 129, 0.42);
            }
            .kpi-label {
                font-size: 0.70rem;
                font-weight: 600;
                letter-spacing: 0.07em;
                text-transform: uppercase;
                color: #8CA199;
                margin-bottom: 6px;
            }
            .kpi-value {
                font-size: 1.50rem;
                font-weight: 700;
                color: #F1F5F3;
                font-variant-numeric: tabular-nums;
                line-height: 1.18;
                white-space: nowrap;
                overflow: hidden;
                text-overflow: ellipsis;
            }
            .kpi-sub {
                margin-top: 7px;
                font-size: 0.77rem;
                color: #8CA199;
                display: flex;
                flex-wrap: wrap;
                align-items: center;
                gap: 6px;
                font-variant-numeric: tabular-nums;
            }
            .kpi-pill {
                display: inline-block;
                padding: 2px 8px;
                border-radius: 999px;
                font-size: 0.72rem;
                font-weight: 600;
            }
            .kpi-pill-pos {
                background: rgba(16, 185, 129, 0.16);
                color: #34D399;
                border: 1px solid rgba(16, 185, 129, 0.30);
            }
            .kpi-pill-neg {
                background: rgba(244, 63, 94, 0.15);
                color: #FDA4AF;
                border: 1px solid rgba(244, 63, 94, 0.30);
            }
            .kpi-pill-warn {
                background: rgba(245, 158, 11, 0.15);
                color: #FCD34D;
                border: 1px solid rgba(245, 158, 11, 0.30);
            }
            .kpi-pill-info {
                background: rgba(56, 189, 248, 0.14);
                color: #7DD3FC;
                border: 1px solid rgba(56, 189, 248, 0.28);
            }
            .kpi-pill-neutral {
                background: rgba(148, 163, 184, 0.12);
                color: #CBD5E1;
                border: 1px solid rgba(148, 163, 184, 0.22);
            }

            /* Unified Offer Card (Integrated CTA, Zero Detached Buttons) */
            .offer-card {
                background: linear-gradient(180deg, rgba(17, 24, 21, 0.94) 0%, rgba(13, 18, 16, 0.96) 100%);
                border: 1px solid rgba(148, 163, 184, 0.14);
                border-radius: 13px;
                padding: 16px 20px;
                margin-bottom: 11px;
                display: flex;
                justify-content: space-between;
                align-items: center;
                gap: 18px;
                transition: border-color 0.18s ease, transform 0.15s ease;
            }
            .offer-card:hover {
                border-color: rgba(16, 185, 129, 0.48);
                transform: translateY(-1px);
            }
            .offer-card.is-champ {
                border: 1.5px solid rgba(16, 185, 129, 0.65);
                background: linear-gradient(135deg, rgba(16, 185, 129, 0.11) 0%, rgba(13, 19, 17, 0.98) 55%);
                box-shadow: 0 6px 26px rgba(16, 185, 129, 0.09);
            }
            .offer-left {
                flex: 1;
                min-width: 0;
            }
            .offer-meta-row {
                display: flex;
                flex-wrap: wrap;
                align-items: center;
                gap: 8px;
                margin-bottom: 7px;
            }
            .offer-rank {
                display: inline-block;
                padding: 2px 9px;
                border-radius: 999px;
                font-size: 0.71rem;
                font-weight: 700;
                letter-spacing: 0.04em;
                text-transform: uppercase;
            }
            .offer-rank-champ {
                background: #10B981;
                color: #042117;
            }
            .offer-rank-std {
                background: rgba(148, 163, 184, 0.14);
                color: #CBD5E1;
            }
            .offer-store {
                font-size: 0.80rem;
                font-weight: 600;
                color: #A7BAB3;
            }
            .offer-title {
                font-size: 1.02rem;
                font-weight: 600;
                color: #F1F5F3;
                margin: 0 0 9px 0;
                line-height: 1.35;
            }
            .offer-chips {
                display: flex;
                flex-wrap: wrap;
                gap: 6px;
            }
            .chip {
                display: inline-block;
                padding: 2px 9px;
                border-radius: 999px;
                font-size: 0.73rem;
                font-weight: 600;
                font-variant-numeric: tabular-nums;
            }
            .chip-mint {
                background: rgba(16, 185, 129, 0.14);
                color: #6EE7B7;
                border: 1px solid rgba(16, 185, 129, 0.28);
            }
            .chip-cyan {
                background: rgba(56, 189, 248, 0.13);
                color: #7DD3FC;
                border: 1px solid rgba(56, 189, 248, 0.26);
            }
            .chip-amber {
                background: rgba(245, 158, 11, 0.14);
                color: #FCD34D;
                border: 1px solid rgba(245, 158, 11, 0.28);
            }
            .chip-muted {
                background: rgba(148, 163, 184, 0.10);
                color: #9FB0A9;
                border: 1px solid rgba(148, 163, 184, 0.18);
            }
            .offer-right {
                display: flex;
                flex-direction: column;
                align-items: flex-end;
                justify-content: center;
                flex-shrink: 0;
                min-width: 158px;
                gap: 4px;
            }
            .offer-price {
                font-size: 1.56rem;
                font-weight: 800;
                color: #34D399;
                font-variant-numeric: tabular-nums;
                line-height: 1.05;
            }
            .offer-price-sub {
                font-size: 0.72rem;
                color: #7D918A;
            }
            .offer-orig-row {
                display: flex;
                align-items: center;
                gap: 6px;
                margin-top: 2px;
            }
            .offer-orig {
                font-size: 0.77rem;
                color: #7D918A;
                text-decoration: line-through;
                font-variant-numeric: tabular-nums;
            }
            .offer-disc {
                background: rgba(244, 63, 94, 0.18);
                color: #FDA4AF;
                border: 1px solid rgba(244, 63, 94, 0.34);
                padding: 1px 7px;
                border-radius: 999px;
                font-size: 0.70rem;
                font-weight: 700;
            }
            a.offer-cta {
                display: inline-flex;
                align-items: center;
                justify-content: center;
                gap: 5px;
                margin-top: 7px;
                padding: 7px 14px;
                border-radius: 8px;
                background: rgba(16, 185, 129, 0.14);
                border: 1px solid rgba(16, 185, 129, 0.36);
                color: #6EE7B7 !important;
                text-decoration: none !important;
                font-size: 0.80rem;
                font-weight: 600;
                white-space: nowrap;
                transition: background-color 0.15s ease, color 0.15s ease;
            }
            a.offer-cta:hover {
                background: #10B981;
                color: #042117 !important;
            }
            .offer-card.is-champ a.offer-cta {
                background: #10B981;
                color: #042117 !important;
                border-color: #10B981;
            }
            .offer-card.is-champ a.offer-cta:hover {
                background: #34D399;
            }

            /* Coupon Card with Integrated Code + CTA */
            .coupon-card {
                background: linear-gradient(180deg, rgba(17, 24, 21, 0.94) 0%, rgba(12, 18, 16, 0.96) 100%);
                border: 1px solid rgba(148, 163, 184, 0.14);
                border-radius: 13px;
                padding: 16px 18px;
                margin-bottom: 12px;
                min-height: 172px;
                display: flex;
                flex-direction: column;
                justify-content: space-between;
            }
            .coupon-top {
                display: flex;
                justify-content: space-between;
                align-items: center;
                gap: 8px;
                margin-bottom: 8px;
            }
            .coupon-store {
                font-size: 0.83rem;
                font-weight: 700;
                color: #F1F5F3;
            }
            .coupon-title {
                font-size: 0.98rem;
                font-weight: 600;
                color: #F1F5F3;
                margin: 0 0 5px 0;
            }
            .coupon-rules {
                font-size: 0.79rem;
                color: #8CA199;
                margin: 0 0 12px 0;
                line-height: 1.4;
            }
            .coupon-bottom {
                display: flex;
                justify-content: space-between;
                align-items: center;
                flex-wrap: wrap;
                gap: 8px;
                padding-top: 10px;
                border-top: 1px dashed rgba(148, 163, 184, 0.14);
            }
            .coupon-code {
                background: rgba(9, 13, 12, 0.9);
                color: #34D399;
                border: 1px dashed rgba(16, 185, 129, 0.55);
                border-radius: 7px;
                padding: 5px 12px;
                font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
                font-weight: 700;
                font-size: 0.88rem;
                letter-spacing: 0.08em;
            }

            /* Podium Card (Top 3 Historical Prices) */
            .podium-card {
                background: rgba(13, 19, 17, 0.9);
                border: 1px solid rgba(148, 163, 184, 0.14);
                border-radius: 11px;
                padding: 14px 16px;
                text-align: center;
            }
            .podium-card.podium-1 {
                border-color: rgba(16, 185, 129, 0.45);
                background: rgba(16, 185, 129, 0.07);
            }
            .podium-rank {
                font-size: 0.70rem;
                font-weight: 700;
                text-transform: uppercase;
                letter-spacing: 0.08em;
                color: #8CA199;
            }
            .podium-card.podium-1 .podium-rank {
                color: #34D399;
            }
            .podium-price {
                font-family: 'Plus Jakarta Sans', sans-serif;
                font-size: 1.45rem;
                font-weight: 800;
                color: #F1F5F3;
                font-variant-numeric: tabular-nums;
                margin: 6px 0 4px 0;
            }
            .podium-store {
                font-size: 0.81rem;
                color: #C7D4CF;
                font-weight: 500;
            }
            .podium-date {
                font-size: 0.72rem;
                color: #6B7E78;
                margin-top: 3px;
            }

            /* Clean Underline Tabs */
            div[data-baseweb="tab-list"] {
                gap: 6px !important;
                border-bottom: 1px solid rgba(148, 163, 184, 0.14) !important;
                margin-bottom: 14px !important;
            }
            button[data-baseweb="tab"] {
                background: transparent !important;
                border: none !important;
                border-bottom: 2px solid transparent !important;
                border-radius: 0 !important;
                padding: 10px 15px !important;
                font-size: 0.87rem !important;
                font-weight: 500 !important;
                color: #8CA199 !important;
            }
            button[data-baseweb="tab"][aria-selected="true"] {
                color: #F1F5F3 !important;
                font-weight: 600 !important;
                border-bottom-color: #10B981 !important;
            }

            /* Section Headings */
            .section-heading {
                font-family: 'Plus Jakarta Sans', sans-serif;
                font-size: 1.03rem;
                font-weight: 600;
                color: #F1F5F3;
                margin: 6px 0 4px 0;
            }
            .section-caption {
                font-size: 0.83rem;
                color: #8CA199;
                margin: 0 0 12px 0;
            }

            /* Framed DataFrames */
            [data-testid="stDataFrame"] {
                border-radius: 10px;
                overflow: hidden;
                border: 1px solid rgba(148, 163, 184, 0.13);
            }

            /* Hide footer / status widget */
            footer, [data-testid="stStatusWidget"], [class*="viewerBadge"] {
                display: none !important;
                visibility: hidden !important;
            }

            /* Mobile Responsive Refinement */
            @media (max-width: 768px) {
                .block-container {
                    padding-top: 0.9rem !important;
                    padding-left: 0.75rem !important;
                    padding-right: 0.75rem !important;
                }
                input, select, textarea {
                    font-size: 16px !important;
                }
                .page-header {
                    flex-direction: column;
                    align-items: flex-start;
                    gap: 10px;
                }
                .page-title {
                    font-size: 1.38rem;
                }
                .offer-card {
                    flex-direction: column;
                    align-items: stretch;
                    padding: 14px 15px;
                    gap: 12px;
                }
                .offer-right {
                    flex-direction: row;
                    flex-wrap: wrap;
                    align-items: center;
                    justify-content: space-between;
                    padding-top: 10px;
                    border-top: 1px dashed rgba(148, 163, 184, 0.16);
                    min-width: 100%;
                }
            }
        </style>
        """,
        unsafe_allow_html=True,
    )


def fmt_brl(val: float) -> str:
    v = float(val or 0.0)
    return f"R$ {v:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def render_page_header(eyebrow: str, title: str, subtitle: str, location_chip: str = "") -> None:
    loc_html = (
        f'<div class="header-loc-chip"><span class="header-loc-dot"></span>{html.escape(location_chip)}</div>'
        if location_chip
        else ""
    )
    st.markdown(
        f'<div class="page-header">'
        f'<div>'
        f'<div class="page-eyebrow">{html.escape(eyebrow)}</div>'
        f'<h1 class="page-title">{html.escape(title)}</h1>'
        f'<p class="page-subtitle">{html.escape(subtitle)}</p>'
        f'</div>'
        f'{loc_html}'
        f'</div>',
        unsafe_allow_html=True,
    )


def render_kpi_card(
    label: str,
    value: str,
    subtext: str = "",
    pill_text: str = "",
    pill_tone: str = "neutral",
) -> None:
    pill_html = f'<span class="kpi-pill kpi-pill-{pill_tone}">{html.escape(pill_text)}</span>' if pill_text else ""
    sub_html = f'<span>{html.escape(subtext)}</span>' if subtext else ""
    footer_html = f'<div class="kpi-sub">{pill_html}{sub_html}</div>' if (pill_html or sub_html) else ""
    safe_val = html.escape(str(value))
    st.markdown(
        f'<div class="kpi-card">'
        f'<div>'
        f'<div class="kpi-label">{html.escape(label)}</div>'
        f'<div class="kpi-value" title="{safe_val}">{safe_val}</div>'
        f'</div>'
        f'{footer_html}'
        f'</div>',
        unsafe_allow_html=True,
    )


def render_section_heading(title: str, caption: str = "") -> None:
    cap_html = f'<p class="section-caption">{html.escape(caption)}</p>' if caption else ""
    st.markdown(f'<div class="section-heading">{html.escape(title)}</div>{cap_html}', unsafe_allow_html=True)


def render_offer_card(
    rank: int,
    rank_label: str,
    store: str,
    title: str,
    price: float,
    price_caption: str,
    url: str,
    cta_label: str = "Ver oferta",
    original_price: float | None = None,
    discount_pct: float | None = None,
    chips: list[tuple[str, str]] | None = None,
    location_suffix: str = "",
) -> None:
    """Render compact, high-clarity offer card with integrated external link button."""
    is_champ = rank == 1
    card_cls = "offer-card is-champ" if is_champ else "offer-card"
    rank_cls = "offer-rank offer-rank-champ" if is_champ else "offer-rank offer-rank-std"
    store_line = f"{store} · {location_suffix}" if location_suffix else store

    chips_html = ""
    if chips:
        chips_html = (
            '<div class="offer-chips">'
            + "".join(f'<span class="chip chip-{tone}">{html.escape(txt)}</span>' for txt, tone in chips)
            + "</div>"
        )

    orig_row = ""
    if original_price or discount_pct:
        orig_span = f'<span class="offer-orig">{fmt_brl(original_price)}</span>' if original_price else ""
        disc_span = f'<span class="offer-disc">-{discount_pct:.0f}%</span>' if discount_pct else ""
        orig_row = f'<div class="offer-orig-row">{orig_span}{disc_span}</div>'

    safe_url = html.escape(str(url or "#"), quote=True)
    cta_html = (
        f'<a class="offer-cta" href="{safe_url}" target="_blank" rel="noopener noreferrer">{html.escape(cta_label)} ↗</a>'
        if url
        else ""
    )

    st.markdown(
        f'<div class="{card_cls}">'
        f'<div class="offer-left">'
        f'<div class="offer-meta-row">'
        f'<span class="{rank_cls}">{html.escape(rank_label)}</span>'
        f'<span class="offer-store">{html.escape(store_line)}</span>'
        f'</div>'
        f'<div class="offer-title">{html.escape(str(title))}</div>'
        f'{chips_html}'
        f'</div>'
        f'<div class="offer-right">'
        f'<div class="offer-price">{fmt_brl(price)}</div>'
        f'<div class="offer-price-sub">{html.escape(price_caption)}</div>'
        f'{orig_row}'
        f'{cta_html}'
        f'</div>'
        f'</div>',
        unsafe_allow_html=True,
    )


def render_coupon_card(
    store: str,
    category: str,
    badge: str,
    title: str,
    rules: str,
    discount: str,
    code: str,
    url: str,
    accent_color: str = "#10B981",
) -> None:
    safe_url = html.escape(str(url or "https://www.google.com"), quote=True)
    st.markdown(
        f'<div class="coupon-card" style="border-left: 3.5px solid {html.escape(accent_color)};">'
        f'<div>'
        f'<div class="coupon-top">'
        f'<div><span class="coupon-store">{html.escape(store)}</span> '
        f'<span class="chip chip-muted" style="margin-left:6px;">{html.escape(category)}</span></div>'
        f'<span class="chip chip-mint">{html.escape(badge)}</span>'
        f'</div>'
        f'<div class="coupon-title">{html.escape(title)}</div>'
        f'<div class="coupon-rules">{html.escape(rules)}</div>'
        f'</div>'
        f'<div class="coupon-bottom">'
        f'<div style="display:flex;align-items:center;gap:8px;flex-wrap:wrap;">'
        f'<span class="offer-disc" style="font-size:0.78rem;padding:3px 9px;">{html.escape(discount)}</span>'
        f'<span class="coupon-code">{html.escape(code)}</span>'
        f'</div>'
        f'<a class="offer-cta" style="margin-top:0;" href="{safe_url}" target="_blank" rel="noopener noreferrer">Usar cupom ↗</a>'
        f'</div>'
        f'</div>',
        unsafe_allow_html=True,
    )


def render_julius_sidebar_card(quote: str) -> None:
    uri = _julius_avatar_uri()
    avatar_html = f'<img class="sb-julius-avatar" src="{uri}" alt="Julius">' if uri else ""
    st.markdown(
        f'<div class="sb-julius-card">'
        f'{avatar_html}'
        f'<div>'
        f'<div class="sb-julius-quote">"{html.escape(quote)}"</div>'
        f'<div class="sb-julius-name">Julius Rock</div>'
        f'</div>'
        f'</div>',
        unsafe_allow_html=True,
    )
