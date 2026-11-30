from datetime import datetime
from typing import List, Dict, Any, Optional
import concurrent.futures

from .base import ProductItem
from .retail import (
    GoogleShoppingScraper,
    KabumScraper,
    CarrefourRetailScraper,
    WebcontinentalScraper,
    QueroQueroScraper,
    BenoitScraper,
    LojasMMScraper,
    AngeloniEletroScraper,
    BemolScraper,
    FujiokaScraper,
    OsterOficialScraper,
    ElectroluxOficialScraper,
    ShopclubScraper,
    BrastempOficialScraper,
    ConsulOficialScraper,
    BritaniaOficialScraper,
    PhilcoOficialScraper,
    ArnoOficialScraper,
    MideaOficialScraper,
    SamsungOficialScraper,
    PolishopScraper,
    BuscapeScraper,
)
from .supermarkets import (
    AtacadaoScraper,
    MacromixScraper,
    RissulScraper,
    StockCenterScraper,
    ZaffariScraper,
    ViezzerScraper
)
from database.db import get_db
from database.models import TrackedProduct, PriceCapture, HistoricalTopPrice
from notifications.whatsapp_dispatcher import dispatch_price_drop_alert
from utils.unit_parser import calculate_normalized_price
from utils.relevance import (
    filter_and_deduplicate_retail,
    build_search_queries,
    extract_brands,
)


class ScraperManager:
    """Orquestrador central de busca, filtragem inteligente de relevância e atualização do Top 3 histórico."""

    def __init__(self):
        self.google_shopping_scraper = GoogleShoppingScraper()
        self.retail_scrapers = [
            # 1. Google Shopping Brasil (quando SERPER_API_KEY ou SERPAPI_API_KEY estiver configurada)
            self.google_shopping_scraper,
            # 2. Grandes varejistas diretos via API JSON / VTEX Intelligent Search (100% gratuitos e ao vivo)
            KabumScraper(),
            CarrefourRetailScraper(),
            WebcontinentalScraper(),
            QueroQueroScraper(),
            BenoitScraper(),
            LojasMMScraper(),
            AngeloniEletroScraper(),
            BemolScraper(),
            FujiokaScraper(),
            # 3. Lojas oficiais de fábrica (VTEX direto — acionadas de forma inteligente pela marca)
            OsterOficialScraper(),
            ElectroluxOficialScraper(),
            ShopclubScraper(),
            BrastempOficialScraper(),
            ConsulOficialScraper(),
            BritaniaOficialScraper(),
            PhilcoOficialScraper(),
            ArnoOficialScraper(),
            MideaOficialScraper(),
            SamsungOficialScraper(),
            PolishopScraper(),
            # 4. Agregador complementar (opcional)
            BuscapeScraper(),
        ]
        self.supermarket_scrapers = [
            AtacadaoScraper(),
            RissulScraper(),
            ZaffariScraper(),
            ViezzerScraper(),
            MacromixScraper(),
            StockCenterScraper()
        ]

    def is_google_shopping_configured(
        self,
        serper_api_key: Optional[str] = None,
        serpapi_api_key: Optional[str] = None
    ) -> bool:
        return self.google_shopping_scraper.is_configured(
            serper_api_key=serper_api_key,
            serpapi_api_key=serpapi_api_key
        )

    def search_all(
        self,
        query: str,
        include_retail: bool = True,
        include_supermarkets: bool = True,
        city: Optional[str] = None,
        uf: Optional[str] = None,
        cep: Optional[str] = None,
        top_n: int = 5,
        target_unit: Optional[str] = None,
        sort_by_unit: bool = False,
        filter_unit_match: bool = False,
        strict_match: bool = True,
        min_price: Optional[float] = None,
        max_price: Optional[float] = None,
        exclude_terms: Optional[List[str]] = None,
        exclude_used: bool = True,
        retail_source_groups: Optional[List[str]] = None,
        serper_api_key: Optional[str] = None,
        serpapi_api_key: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Executa busca concorrente em todas as fontes selecionadas.
        Para varejo, gera queries limpas (sem vírgulas/ruído), consulta APIs diretas + fábricas relevantes
        e aplica motor de precisão/relevância (categoria, marca, modelo, voltagem e anti-acessórios).
        """
        retail_search_queries = build_search_queries(query) if include_retail else []
        query_brands = set(extract_brands(query)) if include_retail else set()

        active_scrapers = []
        if include_retail:
            allowed_groups = set(retail_source_groups) if retail_source_groups is not None else None
            for s in self.retail_scrapers:
                s_group = getattr(s, "source_group", "direct_retail")
                if allowed_groups is not None and s_group not in allowed_groups:
                    continue
                # Otimização inteligente: se o usuário digitou uma marca específica (ex: "oster"),
                # só consulta lojas oficiais de fábrica compatíveis com aquela marca!
                if s_group == "brand_official" and query_brands:
                    brand_kws = set(getattr(s, "brand_keywords", set()) or ())
                    if brand_kws and not (query_brands & brand_kws):
                        continue
                active_scrapers.append(s)

        if include_supermarkets:
            active_scrapers.extend(self.supermarket_scrapers)

        retail_items: List[ProductItem] = []
        supermarket_items: List[ProductItem] = []
        source_raw_counts: Dict[str, int] = {}

        def _run_scraper(scraper):
            try:
                kwargs: Dict[str, Any] = {}
                if scraper.store_type == "supermarket":
                    if city:
                        kwargs["city"] = city
                    if uf:
                        kwargs["uf"] = uf
                    if cep:
                        kwargs["cep"] = cep
                    return scraper.store_name, scraper.store_type, scraper.search(query=query, limit=5, **kwargs)
                else:
                    s_group = getattr(scraper, "source_group", "")
                    if s_group == "google_shopping":
                        kwargs["serper_api_key"] = serper_api_key
                        kwargs["serpapi_api_key"] = serpapi_api_key
                        clean_g_query = " ".join(query.replace(",", " ").split())
                        return scraper.store_name, scraper.store_type, scraper.search(query=clean_g_query, limit=30, **kwargs)
                    else:
                        kwargs["search_queries"] = retail_search_queries
                        return scraper.store_name, scraper.store_type, scraper.search(query=query, limit=20, **kwargs)
            except Exception:
                return scraper.store_name, scraper.store_type, []

        max_workers = min(max(len(active_scrapers), 4), 18)
        with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as executor:
            futures = [executor.submit(_run_scraper, s) for s in active_scrapers]
            for future in concurrent.futures.as_completed(futures):
                s_name, s_type, res = future.result()
                source_raw_counts[s_name] = len(res) if res else 0
                if res:
                    if s_type == "supermarket":
                        supermarket_items.extend(res)
                    else:
                        retail_items.extend(res)

        # 1. Filtragem inteligente de relevância e anti-acessórios para Bens de Consumo (varejo)
        retail_diagnostics: Dict[str, Any] = {}
        if include_retail:
            retail_items, retail_diagnostics = filter_and_deduplicate_retail(
                query=query,
                items=retail_items,
                strict=strict_match,
                min_price=min_price,
                max_price=max_price,
                exclude_terms=exclude_terms,
                exclude_used=exclude_used
            )

        all_items: List[ProductItem] = retail_items + supermarket_items

        # 2. Normalização de Preço Unitário (kg, L, un)
        for item in all_items:
            norm = calculate_normalized_price(
                price=item.price,
                title=item.title,
                fallback_text=item.url,
                target_unit=target_unit
            )
            if norm.get("has_unit_price"):
                item.has_unit_price = True
                item.unit_price = norm["unit_price"]
                item.unit_label = norm["unit_label"]
                item.detected_size = norm["detected_size"]
            else:
                item.has_unit_price = False
                item.unit_price = item.price
                item.unit_label = None
                item.detected_size = norm.get("detected_size", "Embalagem Padrão")

        # 3. Filtragem opcional por unidade alvo
        if filter_unit_match and target_unit and target_unit != "auto":
            matched = [it for it in all_items if it.has_unit_price and (
                (target_unit == "kg" and "kg" in (it.unit_label or "").lower()) or
                (target_unit == "L" and "/ l" in (it.unit_label or "").lower()) or
                (target_unit == "un" and "/ un" in (it.unit_label or "").lower())
            )]
            if matched:
                all_items = matched

        # 4. Ordenação:
        #    - Supermercados: menor custo unitário ou menor preço da embalagem
        #    - Varejo: primeiro faixa de match exato (>= 0.85) sobre match amplo, depois menor preço
        if sort_by_unit:
            all_items.sort(key=lambda x: (0 if x.has_unit_price else 1, x.unit_price if x.has_unit_price else x.price))
        elif include_retail and not include_supermarkets:
            all_items.sort(key=lambda x: (0 if getattr(x, "relevance_score", 1.0) >= 0.85 else 1, x.price, -(getattr(x, "relevance_score", 1.0))))
        else:
            all_items.sort(key=lambda x: (x.price, -(getattr(x, "relevance_score", 1.0))))

        top_items = all_items[:top_n]

        # Estatísticas calculadas sobre os preços reais válidos
        stats_pool = all_items if all_items else []
        prices_only = [it.price for it in stats_pool]
        avg_price = sum(prices_only) / len(prices_only) if prices_only else 0.0
        min_price_val = min(prices_only) if prices_only else 0.0
        max_price_val = max(prices_only) if prices_only else 0.0
        potential_savings = max_price_val - min_price_val if prices_only else 0.0

        items_with_unit = [it for it in top_items if it.has_unit_price and it.unit_price]
        min_unit_price = min((it.unit_price for it in items_with_unit), default=0.0) if items_with_unit else 0.0
        max_unit_price = max((it.unit_price for it in items_with_unit), default=0.0) if items_with_unit else 0.0

        active_sources_accepted: Dict[str, int] = {}
        for it in all_items:
            src = it.source or it.store or "Varejo"
            active_sources_accepted[src] = active_sources_accepted.get(src, 0) + 1

        return {
            "query": query,
            "search_queries_used": retail_search_queries,
            "timestamp": datetime.utcnow().isoformat(),
            "total_found": len(all_items),
            "top_prices": top_items,
            "all_results": all_items,
            "sort_by_unit": sort_by_unit,
            "target_unit": target_unit,
            "strict_match": strict_match,
            "source_raw_counts": source_raw_counts,
            "active_sources_accepted": active_sources_accepted,
            "retail_diagnostics": retail_diagnostics,
            "google_shopping_active": self.is_google_shopping_configured(
                serper_api_key=serper_api_key,
                serpapi_api_key=serpapi_api_key
            ),
            "stats": {
                "min_price": round(min_price_val, 2),
                "max_price": round(max_price_val, 2),
                "avg_price": round(avg_price, 2),
                "potential_savings": round(potential_savings, 2),
                "min_unit_price": round(min_unit_price, 2),
                "max_unit_price": round(max_unit_price, 2)
            }
        }

    def process_and_persist_tracked_product(
        self,
        product_id: int,
        search_result: Dict[str, Any],
        phone: Optional[str] = None,
        apikey: Optional[str] = None,
        provider: Optional[str] = None,
        custom_url: Optional[str] = None,
        custom_webhook_url: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Grava capturas, atualiza os 3 melhores preços históricos e detecta queda >= X% para disparar alerta via WhatsApp.
        """
        top_items: List[ProductItem] = search_result.get("top_prices", [])
        if not top_items:
            return {"status": "no_items_found"}

        best_current = top_items[0]
        alert_dispatched = False
        alert_details = None

        with get_db() as db:
            product = db.query(TrackedProduct).filter(TrackedProduct.id == product_id).first()
            if not product:
                return {"status": "product_not_found"}

            now = datetime.utcnow()
            product.last_checked_at = now

            for item in top_items:
                capture = PriceCapture(
                    product_id=product.id,
                    store_name=item.store,
                    store_type=item.store_type,
                    product_title=item.title,
                    price=item.price,
                    original_price=item.original_price,
                    discount_pct=item.discount_pct,
                    url=item.url,
                    image_url=item.image_url,
                    location_city=item.location or product.user_city,
                    captured_at=now
                )
                db.add(capture)

            old_price = product.last_best_price
            if old_price and old_price > 0 and best_current.price < old_price:
                drop_pct = ((old_price - best_current.price) / old_price) * 100.0
                if drop_pct >= product.target_drop_pct:
                    alert_details = dispatch_price_drop_alert(
                        product_id=product.id,
                        product_name=product.name,
                        niche=product.niche,
                        store_name=best_current.store,
                        store_type=best_current.store_type,
                        old_price=old_price,
                        new_price=best_current.price,
                        drop_pct=drop_pct,
                        url=best_current.url,
                        location_city=best_current.location or product.user_city,
                        image_url=best_current.image_url,
                        phone=phone,
                        apikey=apikey,
                        provider=provider,
                        custom_url=custom_url or custom_webhook_url
                    )
                    alert_dispatched = True

            if not product.last_best_price or best_current.price < product.last_best_price:
                product.last_best_price = best_current.price

            existing_history = db.query(HistoricalTopPrice).filter(
                HistoricalTopPrice.product_id == product.id
            ).all()

            candidates = []
            for h in existing_history:
                candidates.append({
                    "store_name": h.store_name,
                    "product_title": h.product_title,
                    "price": h.price,
                    "url": h.url,
                    "captured_at": h.captured_at
                })

            for item in top_items:
                candidates.append({
                    "store_name": item.store,
                    "product_title": item.title,
                    "price": item.price,
                    "url": item.url,
                    "captured_at": now
                })

            seen = set()
            unique_candidates = []
            for c in sorted(candidates, key=lambda x: x["price"]):
                key = (c["store_name"], round(c["price"], 2))
                if key not in seen:
                    seen.add(key)
                    unique_candidates.append(c)

            top_3 = unique_candidates[:3]

            db.query(HistoricalTopPrice).filter(HistoricalTopPrice.product_id == product.id).delete()
            for idx, c in enumerate(top_3, start=1):
                db.add(HistoricalTopPrice(
                    product_id=product.id,
                    rank=idx,
                    store_name=c["store_name"],
                    product_title=c["product_title"],
                    price=c["price"],
                    url=c["url"],
                    captured_at=c["captured_at"]
                ))

        return {
            "status": "success",
            "best_price": best_current.price,
            "best_store": best_current.store,
            "alert_dispatched": alert_dispatched,
            "alert_details": alert_details
        }

    def track_specific_url(
        self,
        url: Optional[str] = None,
        target_drop_pct: float = 10.0,
        user_city: Optional[str] = None,
        user_state: Optional[str] = None,
        user_cep: Optional[str] = None,
        custom_name: Optional[str] = None,
        target_url: Optional[str] = None
    ) -> Dict[str, Any]:
        from .url_scraper import track_specific_url as _track
        return _track(
            url=url,
            target_drop_pct=target_drop_pct,
            user_city=user_city,
            user_state=user_state,
            user_cep=user_cep,
            custom_name=custom_name,
            target_url=target_url
        )

    def check_and_persist_tracked_url(
        self,
        product_id: int,
        phone: Optional[str] = None,
        apikey: Optional[str] = None,
        provider: Optional[str] = None,
        custom_url: Optional[str] = None
    ) -> Dict[str, Any]:
        from .url_scraper import check_and_persist_tracked_url as _check
        return _check(
            product_id=product_id,
            phone=phone,
            apikey=apikey,
            provider=provider,
            custom_url=custom_url
        )
