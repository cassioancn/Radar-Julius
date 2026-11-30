import re
import urllib.parse
from typing import Any, Dict, List, Optional, Set
from ..base import BaseScraper, ProductItem
from utils.relevance import build_search_queries


class VTEXRetailScraper(BaseScraper):
    """
    Scraper genérico de alta performance para grandes varejistas e lojas oficiais de fábrica
    em plataforma VTEX Intelligent Search (/api/io/_v/api/intelligent-search/product_search/).

    Diferenciais:
      - Usa queries limpas (sem vírgulas/ruído) e fallback por código de modelo (ex: OMPR680)
      - Emite SKUs distintos em estoque (ex: 127V vs 220V) preservando a voltagem real
      - Extrai productReference, brand, sku.nameComplete, referenceId e linkText em search_metadata
      - Encontra sempre a menor oferta com estoque real entre todos os sellers/lojistas do marketplace
    """

    def __init__(
        self,
        store_name: str,
        base_url: str,
        source_group: str = "direct_retail",
        source_label: Optional[str] = None,
        brand_keywords: Optional[List[str]] = None
    ):
        super().__init__(store_name=store_name, store_type="retail")
        self.base_url = base_url.rstrip("/")
        self.source_group = source_group
        self.source_label = source_label or f"{store_name} Direto"
        self.brand_keywords = [b.lower() for b in (brand_keywords or [])]
        self.session.headers.update({
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
            "Accept": "application/json, text/plain, */*",
            "Accept-Language": "pt-BR,pt;q=0.9",
        })

    def _normalize_url(self, product: Dict[str, Any]) -> str:
        raw_link = (product.get("link") or "").strip()
        if raw_link.startswith("http"):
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

    @staticmethod
    def _is_human_model_ref(ref: str) -> bool:
        """Retorna True se productReference parece um código real de fabricante (ex: OMPR680, BRM44HK) e não um ID interno."""
        r = (ref or "").strip()
        if not r or len(r) < 4 or len(r) > 16:
            return False
        if re.match(r"^MP\d{6,}$", r, flags=re.IGNORECASE):
            return False
        if r.isdigit():
            return False
        return bool(re.search(r"[A-Za-z]", r) and re.search(r"\d", r))

    def _fetch_for_query(self, sq: str, count: int) -> List[Dict[str, Any]]:
        encoded = urllib.parse.quote(sq)
        url = f"{self.base_url}/api/io/_v/api/intelligent-search/product_search/?query={encoded}&count={count}"
        try:
            resp = self.session.get(url, timeout=7)
            if resp.status_code not in (200, 206):
                return []
            if "json" not in (resp.headers.get("content-type") or "").lower():
                return []
            data = resp.json() or {}
            return data.get("products", []) or []
        except Exception:
            return []

    def search(self, query: str, limit: int = 18, **kwargs) -> List[ProductItem]:
        search_queries = build_search_queries(query)
        if not search_queries:
            return []

        items: List[ProductItem] = []
        seen_sku_keys: Set[tuple] = set()
        count = min(max(limit, 12), 25)

        for q_idx, sq in enumerate(search_queries):
            products = self._fetch_for_query(sq, count)
            for prod in products:
                prod_name = (prod.get("productName") or prod.get("productTitle") or "").strip()
                if not prod_name:
                    continue

                prod_ref = (prod.get("productReference") or "").strip()
                brand = (prod.get("brand") or "").strip()
                link_text = (prod.get("linkText") or "").strip()
                prod_url = self._normalize_url(prod)

                skus = prod.get("items", []) or []
                for sku in skus:
                    sku_id = str(sku.get("itemId") or "")
                    sku_complete = (sku.get("nameComplete") or sku.get("name") or "").strip()
                    ref_vals = [
                        str(r.get("Value") or "").strip()
                        for r in (sku.get("referenceId") or [])
                        if isinstance(r, dict) and r.get("Value")
                    ]

                    img_url = ""
                    imgs = sku.get("images") or []
                    if imgs and isinstance(imgs[0], dict):
                        img_url = imgs[0].get("imageUrl") or ""

                    best_price: Optional[float] = None
                    best_list_price: Optional[float] = None
                    best_seller_name: str = ""

                    for seller in sku.get("sellers", []) or []:
                        co = seller.get("commertialOffer") or {}
                        avail = co.get("AvailableQuantity", 0) or 0
                        is_avail = co.get("IsAvailable")
                        if avail <= 0 and is_avail is not True:
                            continue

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

                    # Escolhe título mais completo (com 127V/220V quando presente no SKU)
                    display_title = sku_complete if (len(sku_complete) > len(prod_name)) else prod_name
                    if self._is_human_model_ref(prod_ref) and prod_ref.lower() not in display_title.lower():
                        display_title = f"{display_title} ({prod_ref})"

                    dedup_key = (prod_url, sku_id or display_title.lower(), best_price)
                    if dedup_key in seen_sku_keys:
                        continue
                    seen_sku_keys.add(dedup_key)

                    discount_pct = None
                    if best_list_price and best_list_price > best_price:
                        discount_pct = round(((best_list_price - best_price) / best_list_price) * 100, 1)

                    store_display = self.store_name
                    s_low = self.store_name.lower()
                    bs_low = best_seller_name.lower()
                    if (
                        self.source_group != "brand_official"
                        and best_seller_name
                        and bs_low not in (s_low, "1")
                        and bs_low not in s_low
                        and s_low not in bs_low
                        and not any(w in bs_low for w in s_low.split() if len(w) >= 4)
                    ):
                        store_display = f"{self.store_name} ({best_seller_name})"

                    metadata_parts = [prod_name, sku_complete, prod_ref, brand, link_text] + ref_vals
                    search_metadata = " ".join(p for p in metadata_parts if p).strip()

                    items.append(ProductItem(
                        title=display_title,
                        price=best_price,
                        original_price=best_list_price,
                        discount_pct=discount_pct,
                        store=store_display,
                        store_type=self.store_type,
                        url=prod_url,
                        image_url=img_url,
                        source=self.source_label,
                        search_metadata=search_metadata
                    ))

                    if len(items) >= limit:
                        break
                if len(items) >= limit:
                    break

            # Se a 1ª query já trouxe bons resultados e não estamos buscando código curto, encerra
            if len(items) >= 10:
                break

        return items


# ---- Grandes Varejistas Diretos ----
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


class FujiokaScraper(VTEXRetailScraper):
    def __init__(self):
        super().__init__("Fujioka", "https://www.fujioka.com.br", source_group="direct_retail")


# ---- Lojas Oficiais de Fábrica ----
class OsterOficialScraper(VTEXRetailScraper):
    def __init__(self):
        super().__init__("Oster Oficial", "https://www.oster.com.br", source_group="brand_official", source_label="Loja Oficial de Fábrica", brand_keywords=["oster"])


class ElectroluxOficialScraper(VTEXRetailScraper):
    def __init__(self):
        super().__init__("Electrolux Oficial", "https://loja.electrolux.com.br", source_group="brand_official", source_label="Loja Oficial de Fábrica", brand_keywords=["electrolux"])


class ShopclubScraper(VTEXRetailScraper):
    def __init__(self):
        super().__init__("Shopclub (Electrolux)", "https://www.shopclub.com.br", source_group="brand_official", source_label="Loja Oficial de Fábrica", brand_keywords=["electrolux", "continental"])


class BrastempOficialScraper(VTEXRetailScraper):
    def __init__(self):
        super().__init__("Brastemp Oficial", "https://www.brastemp.com.br", source_group="brand_official", source_label="Loja Oficial de Fábrica", brand_keywords=["brastemp"])


class ConsulOficialScraper(VTEXRetailScraper):
    def __init__(self):
        super().__init__("Consul Oficial", "https://www.consul.com.br", source_group="brand_official", source_label="Loja Oficial de Fábrica", brand_keywords=["consul"])


class BritaniaOficialScraper(VTEXRetailScraper):
    def __init__(self):
        super().__init__("Britânia Oficial", "https://www.britania.com.br", source_group="brand_official", source_label="Loja Oficial de Fábrica", brand_keywords=["britania"])


class PhilcoOficialScraper(VTEXRetailScraper):
    def __init__(self):
        super().__init__("Philco Oficial", "https://www.philco.com.br", source_group="brand_official", source_label="Loja Oficial de Fábrica", brand_keywords=["philco"])


class ArnoOficialScraper(VTEXRetailScraper):
    def __init__(self):
        super().__init__("Arno Oficial", "https://www.arno.com.br", source_group="brand_official", source_label="Loja Oficial de Fábrica", brand_keywords=["arno"])


class MideaOficialScraper(VTEXRetailScraper):
    def __init__(self):
        super().__init__("Midea Oficial", "https://www.mideastore.com.br", source_group="brand_official", source_label="Loja Oficial de Fábrica", brand_keywords=["midea", "springer", "carrier"])


class SamsungOficialScraper(VTEXRetailScraper):
    def __init__(self):
        super().__init__("Samsung Oficial", "https://shop.samsung.com/br", source_group="brand_official", source_label="Loja Oficial de Fábrica", brand_keywords=["samsung", "galaxy"])


class PolishopScraper(VTEXRetailScraper):
    def __init__(self):
        super().__init__("Polishop", "https://www.polishop.com.br", source_group="brand_official", source_label="Loja Oficial", brand_keywords=["polishop"])
