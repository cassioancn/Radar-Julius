import urllib.parse
from typing import Any, Dict, List, Optional
from ..base import BaseScraper, ProductItem


class VTEXRetailScraper(BaseScraper):
    """
    Scraper genérico de alta performance para grandes varejistas brasileiros
    em plataforma VTEX Intelligent Search (/api/io/_v/api/intelligent-search/product_search/).

    Diferencial: percorre TODOS os SKUs e TODOS os sellers/lojistas de marketplace
    para extrair sempre a menor oferta com estoque real disponível (AvailableQuantity > 0).
    """

    def __init__(
        self,
        store_name: str,
        base_url: str,
        source_group: str = "direct_retail",
        source_label: Optional[str] = None
    ):
        super().__init__(store_name=store_name, store_type="retail")
        self.base_url = base_url.rstrip("/")
        self.source_group = source_group
        self.source_label = source_label or f"{store_name} Direto"
        self.session.headers.update({
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
            "Accept": "application/json, text/plain, */*",
            "Accept-Language": "pt-BR,pt;q=0.9",
        })

    def _normalize_url(self, product: Dict[str, Any]) -> str:
        raw_link = (product.get("link") or "").strip()
        if raw_link.startswith("http"):
            # Corrige hosts internos vtexcommercestable quando presentes
            if "vtexcommercestable.com.br" in raw_link:
                parsed = urllib.parse.urlparse(raw_link)
                return f"{self.base_url}{parsed.path}"
            return raw_link
        if raw_link.startswith("/"):
            return f"{self.base_url}{raw_link}"
        link_text = (product.get("linkText") or "").strip()
        if link_text:
            return f"{self.base_url}/{link_text}/p"
        return self.base_url

    def search(self, query: str, limit: int = 18, **kwargs) -> List[ProductItem]:
        items: List[ProductItem] = []
        encoded = urllib.parse.quote(query)
        count = min(max(limit, 12), 25)
        url = f"{self.base_url}/api/io/_v/api/intelligent-search/product_search/?query={encoded}&count={count}"

        try:
            resp = self.session.get(url, timeout=8)
            if resp.status_code not in (200, 206):
                return []
            data = resp.json() or {}
            products = data.get("products", []) or []

            for prod in products:
                title = (prod.get("productName") or prod.get("productTitle") or "").strip()
                if not title:
                    continue

                best_price: Optional[float] = None
                best_list_price: Optional[float] = None
                best_seller_name: str = ""
                img_url: str = ""

                for sku in prod.get("items", []) or []:
                    if not img_url:
                        imgs = sku.get("images") or []
                        if imgs and isinstance(imgs[0], dict):
                            img_url = imgs[0].get("imageUrl") or ""

                    for seller in sku.get("sellers", []) or []:
                        co = seller.get("commertialOffer") or {}
                        avail = co.get("AvailableQuantity", 0) or 0
                        # Algumas lojas VTEX usam IsAvailable quando AvailableQuantity é omitido
                        is_avail = co.get("IsAvailable")
                        if avail <= 0 and is_avail is not True:
                            continue

                        # Verifica preço à vista / PIX quando disponível em PaymentOptions ou spotPrice
                        spot = co.get("spotPrice")
                        price_val = co.get("Price")
                        chosen = None
                        if spot and float(spot) > 0 and (not price_val or float(spot) <= float(price_val)):
                            chosen = float(spot)
                        elif price_val and float(price_val) > 0:
                            chosen = float(price_val)

                        if not chosen or chosen <= 0:
                            continue

                        if best_price is None or chosen < best_price:
                            best_price = round(chosen, 2)
                            lp = co.get("ListPrice")
                            best_list_price = round(float(lp), 2) if (lp and float(lp) > best_price) else None
                            best_seller_name = (seller.get("sellerName") or "").strip()

                if not best_price or best_price <= 0:
                    continue

                discount_pct = None
                if best_list_price and best_list_price > best_price:
                    discount_pct = round(((best_list_price - best_price) / best_list_price) * 100, 1)

                # Identifica se é vendido pela própria loja ou por lojista parceiro no marketplace
                store_display = self.store_name
                s_low = self.store_name.lower()
                bs_low = best_seller_name.lower()
                if (
                    best_seller_name
                    and bs_low not in (s_low, "1")
                    and bs_low not in s_low
                    and s_low not in bs_low
                    and not any(w in bs_low for w in s_low.split() if len(w) >= 4)
                ):
                    store_display = f"{self.store_name} ({best_seller_name})"

                items.append(ProductItem(
                    title=title,
                    price=best_price,
                    original_price=best_list_price,
                    discount_pct=discount_pct,
                    store=store_display,
                    store_type=self.store_type,
                    url=self._normalize_url(prod),
                    image_url=img_url,
                    source=self.source_label
                ))

                if len(items) >= limit:
                    break
        except Exception:
            pass

        return items


class CarrefourRetailScraper(VTEXRetailScraper):
    def __init__(self):
        super().__init__("Carrefour", "https://www.carrefour.com.br", source_group="direct_retail")


class WebcontinentalScraper(VTEXRetailScraper):
    def __init__(self):
        super().__init__("Webcontinental", "https://www.webcontinental.com.br", source_group="direct_retail")


class QueroQueroScraper(VTEXRetailScraper):
    def __init__(self):
        super().__init__("Lojas Quero-Quero", "https://www.queroquero.com.br", source_group="direct_retail")


class BenoitScraper(VTEXRetailScraper):
    def __init__(self):
        super().__init__("Lojas Benoit", "https://www.benoit.com.br", source_group="direct_retail")


class LojasMMScraper(VTEXRetailScraper):
    def __init__(self):
        super().__init__("Lojas MM", "https://www.lojasmm.com", source_group="direct_retail")


class AngeloniEletroScraper(VTEXRetailScraper):
    def __init__(self):
        super().__init__("Angeloni Eletro", "https://eletro.angeloni.com.br", source_group="direct_retail")


class BemolScraper(VTEXRetailScraper):
    def __init__(self):
        super().__init__("Bemol", "https://www.bemol.com.br", source_group="direct_retail")


class ElectroluxOficialScraper(VTEXRetailScraper):
    def __init__(self):
        super().__init__("Electrolux Oficial", "https://loja.electrolux.com.br", source_group="brand_official", source_label="Loja Oficial de Fábrica")


class BrastempOficialScraper(VTEXRetailScraper):
    def __init__(self):
        super().__init__("Brastemp Oficial", "https://www.brastemp.com.br", source_group="brand_official", source_label="Loja Oficial de Fábrica")


class ConsulOficialScraper(VTEXRetailScraper):
    def __init__(self):
        super().__init__("Consul Oficial", "https://www.consul.com.br", source_group="brand_official", source_label="Loja Oficial de Fábrica")


class PolishopScraper(VTEXRetailScraper):
    def __init__(self):
        super().__init__("Polishop", "https://www.polishop.com.br", source_group="brand_official", source_label="Loja Oficial")
