import urllib.parse
from typing import List, Optional
from bs4 import BeautifulSoup
from ..base import BaseScraper, ProductItem, parse_price_brl
from utils.relevance import build_search_queries


class BuscapeScraper(BaseScraper):
    """
    Scraper complementar do Buscapé (agregador opcional).
    Usa query limpa para evitar zero resultados com vírgulas/termos longos.
    """

    def __init__(self):
        super().__init__(store_name="Buscapé", store_type="retail")
        self.source_group = "aggregators"
        self.session.headers.update({
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "pt-BR,pt;q=0.9"
        })

    def search(self, query: str, limit: int = 20, search_queries: Optional[List[str]] = None, **kwargs) -> List[ProductItem]:
        items: List[ProductItem] = []
        clean_qs = search_queries or build_search_queries(query)
        q_use = (clean_qs[0] if clean_qs else query) or query
        encoded = urllib.parse.quote(q_use)
        url = f"https://www.buscape.com.br/search?q={encoded}"

        try:
            resp = self.session.get(url, timeout=8)
            if resp.status_code == 200:
                soup = BeautifulSoup(resp.text, "lxml")
                cards = soup.select("[data-testid='product-card']")
                for card in cards[:max(limit * 2, 24)]:
                    title_el = card.select_one("[data-testid='product-card::name']")
                    price_el = card.select_one("[data-testid='product-card::price']")
                    merchant_el = card.select_one("[class*='BestOfferMerchant']")
                    link_el = card.select_one("a")
                    img_el = card.select_one("img")

                    if not title_el or not price_el or not link_el:
                        continue

                    title = title_el.get_text(strip=True)
                    price = parse_price_brl(price_el.get_text(strip=True))
                    if not price or price <= 0:
                        continue

                    raw_merchant = merchant_el.get_text(strip=True) if merchant_el else ""
                    store_display = raw_merchant.replace("Via ", "").strip() if raw_merchant else "Varejo Online"

                    href = link_el.get("href", "")
                    link_url = f"https://www.buscape.com.br{href}" if href.startswith("/") else href

                    img_url = img_el.get("src") if img_el else ""

                    items.append(ProductItem(
                        title=title,
                        price=price,
                        original_price=None,
                        discount_pct=None,
                        store=store_display,
                        store_type=self.store_type,
                        url=link_url,
                        image_url=img_url,
                        source="Buscapé (Agregador)"
                    ))

                    if len(items) >= limit:
                        break
        except Exception:
            pass

        return items
