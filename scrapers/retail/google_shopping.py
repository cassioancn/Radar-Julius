import os
import urllib.parse
from typing import List, Optional
from ..base import BaseScraper, ProductItem, parse_price_brl


class GoogleShoppingScraper(BaseScraper):
    """
    Motor Google Shopping Brasil (gl=br, hl=pt-br).
    Suporta duas APIs oficiais de alta velocidade com camada gratuita:
      1. Serper.dev (SERPER_API_KEY) — 2.500 buscas gratuitas, sem cartão, ~400ms
      2. SerpApi (SERPAPI_API_KEY) — 100 buscas/mês gratuitas

    Traz ofertas reais de Amazon, Mercado Livre, Magalu, Shopee, Casas Bahia,
    KaBuM, Pichau, Fast Shop e centenas de lojas brasileiras indexadas no Google.
    """

    def __init__(self, serper_api_key: Optional[str] = None, serpapi_api_key: Optional[str] = None):
        super().__init__(store_name="Google Shopping", store_type="retail")
        self.source_group = "google_shopping"
        self.serper_api_key = (serper_api_key or "").strip()
        self.serpapi_api_key = (serpapi_api_key or "").strip()

    @staticmethod
    def _resolve_secret(env_name: str, explicit_val: Optional[str] = None) -> str:
        if explicit_val and explicit_val.strip():
            return explicit_val.strip()
        env_val = os.getenv(env_name, "").strip()
        if env_val:
            return env_val
        try:
            import streamlit as st
            if env_name in st.secrets:
                return str(st.secrets[env_name]).strip()
        except Exception:
            pass
        return ""

    def is_configured(self, serper_api_key: Optional[str] = None, serpapi_api_key: Optional[str] = None) -> bool:
        return bool(
            self._resolve_secret("SERPER_API_KEY", serper_api_key or self.serper_api_key)
            or self._resolve_secret("SERPAPI_API_KEY", serpapi_api_key or self.serpapi_api_key)
        )

    def _search_serper(self, query: str, api_key: str, limit: int = 30) -> List[ProductItem]:
        items: List[ProductItem] = []
        url = "https://google.serper.dev/shopping"
        payload = {
            "q": query,
            "gl": "br",
            "hl": "pt-br",
            "num": min(max(limit, 20), 40),
        }
        headers = {
            "X-API-KEY": api_key,
            "Content-Type": "application/json",
        }
        try:
            resp = self.session.post(url, json=payload, headers=headers, timeout=9)
            if resp.status_code != 200:
                return []
            data = resp.json() or {}
            shopping_results = data.get("shopping", []) or []
            for entry in shopping_results:
                title = (entry.get("title") or "").strip()
                price = parse_price_brl(entry.get("price"))
                if not title or not price or price <= 0:
                    continue

                store = (entry.get("source") or "Google Shopping").strip()
                link = (entry.get("link") or "").strip()
                if not link:
                    link = f"https://www.google.com.br/search?tbm=shop&q={urllib.parse.quote(title)}"

                orig_price = parse_price_brl(entry.get("originalPrice"))
                discount_pct = None
                if orig_price and orig_price > price:
                    discount_pct = round(((orig_price - price) / orig_price) * 100, 1)

                rating = None
                if entry.get("rating") is not None:
                    try:
                        rating = float(entry["rating"])
                    except (ValueError, TypeError):
                        rating = None

                items.append(ProductItem(
                    title=title,
                    price=price,
                    original_price=orig_price if (orig_price and orig_price > price) else None,
                    discount_pct=discount_pct,
                    store=store,
                    store_type=self.store_type,
                    url=link,
                    image_url=entry.get("imageUrl") or "",
                    rating=rating,
                    source="Google Shopping"
                ))
                if len(items) >= limit:
                    break
        except Exception:
            pass
        return items

    def _search_serpapi(self, query: str, api_key: str, limit: int = 30) -> List[ProductItem]:
        items: List[ProductItem] = []
        url = "https://serpapi.com/search.json"
        params = {
            "engine": "google_shopping",
            "q": query,
            "gl": "br",
            "hl": "pt",
            "location": "Brazil",
            "num": min(max(limit, 20), 40),
            "api_key": api_key,
        }
        try:
            resp = self.session.get(url, params=params, timeout=10)
            if resp.status_code != 200:
                return []
            data = resp.json() or {}
            shopping_results = data.get("shopping_results", []) or []
            for entry in shopping_results:
                title = (entry.get("title") or "").strip()
                price = entry.get("extracted_price") or parse_price_brl(entry.get("price"))
                if not title or not price or float(price) <= 0:
                    continue
                price = round(float(price), 2)

                store = (entry.get("source") or "Google Shopping").strip()
                link = (entry.get("product_link") or entry.get("link") or "").strip()
                if not link:
                    link = f"https://www.google.com.br/search?tbm=shop&q={urllib.parse.quote(title)}"

                orig_price = entry.get("extracted_old_price") or parse_price_brl(entry.get("old_price"))
                if orig_price:
                    orig_price = round(float(orig_price), 2)
                discount_pct = None
                if orig_price and orig_price > price:
                    discount_pct = round(((orig_price - price) / orig_price) * 100, 1)

                items.append(ProductItem(
                    title=title,
                    price=price,
                    original_price=orig_price if (orig_price and orig_price > price) else None,
                    discount_pct=discount_pct,
                    store=store,
                    store_type=self.store_type,
                    url=link,
                    image_url=entry.get("thumbnail") or "",
                    rating=entry.get("rating"),
                    source="Google Shopping"
                ))
                if len(items) >= limit:
                    break
        except Exception:
            pass
        return items

    def search(
        self,
        query: str,
        limit: int = 30,
        serper_api_key: Optional[str] = None,
        serpapi_api_key: Optional[str] = None,
        **kwargs
    ) -> List[ProductItem]:
        serper_key = self._resolve_secret("SERPER_API_KEY", serper_api_key or self.serper_api_key)
        if serper_key:
            res = self._search_serper(query=query, api_key=serper_key, limit=limit)
            if res:
                return res

        serpapi_key = self._resolve_secret("SERPAPI_API_KEY", serpapi_api_key or self.serpapi_api_key)
        if serpapi_key:
            return self._search_serpapi(query=query, api_key=serpapi_key, limit=limit)

        return []
