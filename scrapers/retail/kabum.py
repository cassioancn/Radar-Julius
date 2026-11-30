import urllib.parse
from typing import List, Optional, Set
from ..base import BaseScraper, ProductItem
from utils.relevance import build_search_queries


class KabumScraper(BaseScraper):
    """
    Scraper direto via API JSON oficial do catálogo KaBuM! (Grupo Magalu).
    Retorna preços reais à vista (PIX) com disponibilidade verificada em tempo real.
    """

    def __init__(self):
        super().__init__(store_name="KaBuM!", store_type="retail")
        self.source_group = "direct_retail"
        self.session.headers.update({
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
            "Accept": "application/json, text/plain, */*",
            "Accept-Language": "pt-BR,pt;q=0.9",
        })

    def _search_once(self, q: str, page_size: int) -> List[dict]:
        encoded = urllib.parse.quote(q)
        url = (
            f"https://servicespub.prod.api.aws.grupokabum.com.br/catalog/v2/products"
            f"?query={encoded}&page_number=1&page_size={page_size}"
        )
        try:
            resp = self.session.get(url, timeout=7)
            if resp.status_code != 200:
                return []
            return (resp.json() or {}).get("data", []) or []
        except Exception:
            return []

    def search(self, query: str, limit: int = 20, search_queries: Optional[List[str]] = None, **kwargs) -> List[ProductItem]:
        items: List[ProductItem] = []
        queries_to_run = [q for q in (search_queries or build_search_queries(query) or [query]) if q]
        page_size = min(max(limit, 15), 30)

        raw_entries: List[dict] = []
        seen_ids: Set[str] = set()
        for q in queries_to_run[:2]:
            for entry in self._search_once(q, page_size):
                eid = str(entry.get("id") or "")
                if eid and eid not in seen_ids:
                    seen_ids.add(eid)
                    raw_entries.append(entry)
            if len(raw_entries) >= limit:
                break

        for entry in raw_entries:
            attrs = entry.get("attributes") or {}
            if not attrs.get("available"):
                continue

            title = (attrs.get("title") or "").strip()
            if not title:
                continue

            pix_price = attrs.get("price_with_discount")
            normal_price = attrs.get("price")
            old_price = attrs.get("old_price")

            price = pix_price if (pix_price and float(pix_price) > 0) else normal_price
            if not price or float(price) <= 0:
                continue
            price = round(float(price), 2)

            ref_orig = None
            for cand in (old_price, normal_price):
                if cand and float(cand) > price:
                    ref_orig = round(float(cand), 2)
                    break

            discount_pct = None
            if ref_orig and ref_orig > price:
                discount_pct = round(((ref_orig - price) / ref_orig) * 100, 1)

            prod_id = entry.get("id") or attrs.get("code")
            friendly = attrs.get("friendly_name") or ""
            if prod_id and friendly:
                prod_url = f"https://www.kabum.com.br/produto/{prod_id}/{friendly}"
            elif prod_id:
                prod_url = f"https://www.kabum.com.br/produto/{prod_id}"
            else:
                prod_url = f"https://www.kabum.com.br/busca/{urllib.parse.quote(query)}"

            photos = attrs.get("photos") or {}
            img_url = ""
            if isinstance(photos, dict):
                for size_key in ("m", "g", "p"):
                    arr = photos.get(size_key)
                    if isinstance(arr, list) and arr:
                        img_url = arr[0]
                        break

            seller_name = (attrs.get("seller_name") or "").strip()
            store_label = "KaBuM!" if (not seller_name or "kabum" in seller_name.lower()) else f"KaBuM! ({seller_name})"
            manufacturer = attrs.get("manufacturer")
            mfr_name = manufacturer.get("name", "") if isinstance(manufacturer, dict) else ""
            meta = f"{mfr_name} {friendly} {attrs.get('code') or ''}".strip()

            items.append(ProductItem(
                title=title,
                price=price,
                original_price=ref_orig,
                discount_pct=discount_pct,
                store=store_label,
                store_type=self.store_type,
                url=prod_url,
                image_url=img_url,
                rating=attrs.get("score_of_ratings"),
                source="KaBuM! Direto (PIX)",
                search_metadata=meta
            ))
            if len(items) >= limit:
                break

        return items
