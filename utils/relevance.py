import re
import unicodedata
from statistics import median
from typing import Any, Dict, List, Optional, Set, Tuple


# Stopwords comuns em português / e-commerce que não definem o produto
STOPWORDS: Set[str] = {
    "de", "da", "do", "das", "dos", "e", "em", "na", "no", "nas", "nos",
    "com", "sem", "para", "por", "a", "o", "as", "os", "um", "uma", "uns",
    "umas", "ou", "ao", "aos", "pelo", "pela", "que", "cor", "modelo",
    "novo", "nova", "original", "oficial", "produto", "oferta", "promocao",
    "br", "brasil", "nacional", "bivolt"
}

# Termos que indicam acessórios, peças de reposição ou itens derivados.
# São bloqueados automaticamente SE o usuário NÃO os digitou na busca.
ACCESSORY_TERMS: Set[str] = {
    "capa", "capinha", "pelicula", "suporte", "tampa", "tampas", "parafuso",
    "parafusos", "cabo", "cabos", "adaptador", "carregador", "fonte",
    "prateleira", "gaveta", "borracha", "vedacao", "gaxeta", "filtro",
    "peca", "pecas", "reposicao", "cooler", "ventoinha", "luminaria",
    "adesivo", "skin", "case", "estojo", "bolsa", "mochila", "maleta",
    "protetor", "protetora", "trava", "dobradica", "puxador", "puxadores",
    "sensor", "termostato", "compressor", "placa", "placa-mae", "modulo",
    "valvula", "mangueira", "tubo", "caneca", "camiseta", "chaveiro",
    "boneco", "poster", "quadro", "manual", "controle remoto", "joystick",
    "analogico", "botao", "botoes", "silicone", "grip", "headset",
    "base carregadora", "base apoio", "base vertical", "base horizontal",
    "dock", "hub", "leitor de disco", "drive de disco", "disco optico",
    "kit instalacao", "suporte parede", "suporte articulado", "suporte triplo",
    "painel", "rack", "estante", "cesto", "cesta", "forma", "papel",
    "tapete", "grade", "grelha", "alca", "tampa de", "capa para",
    "pelicula para", "suporte para", "controle para", "bateria para",
    "carregador para", "cabo para", "fonte para", "leitor para",
    "peca para", "filtro para", "borracha para", "prateleira para"
}

# Termos que indicam produto usado / recondicionado / avariado
USED_TERMS: Set[str] = {
    "usado", "usada", "seminovo", "seminova", "recondicionado", "recondicionada",
    "refurbished", "vitrine", "mostruario", "open box", "openbox", "avaria",
    "avariado", "defeito", "sucata", "retirada de pecas", "para pecas", "saldo"
}

# Marcas conhecidas de bens de consumo no Brasil.
# Se o usuário especificar uma marca na busca, no modo rigoroso ela é OBRIGATÓRIA no título!
KNOWN_BRANDS: Set[str] = {
    "brastemp", "consul", "electrolux", "samsung", "lg", "philco", "britania",
    "mondial", "arno", "oster", "walita", "philips", "midea", "gree", "daikin",
    "fujitsu", "springer", "carrier", "panasonic", "tcl", "hisense", "aoc",
    "sony", "playstation", "xbox", "microsoft", "nintendo", "apple", "iphone",
    "ipad", "macbook", "motorola", "xiaomi", "redmi", "poco", "realme", "asus",
    "acer", "dell", "lenovo", "hp", "positivo", "vaio", "avell", "gigabyte",
    "msi", "nvidia", "amd", "intel", "kingston", "corsair", "logitech", "razer",
    "hyperx", "jbl", "bose", "marshall", "edifier", "anker", "gopro", "canon",
    "nikon", "epson", "brother", "wap", "karcher", "bosch", "makita", "dewalt",
    "tramontina", "dako", "atlas", "esmaltec", "mueller", "suggar", "fischer",
    "cadence", "black+decker", "blackdecker", "polishop", "nespresso", "dolce",
    "garmin", "amazfit", "huawei", "oppo", "infinix", "tecno", "multilaser",
    "hq", "aiwa", "toshiba", "semp", "gradiente", "colchoes", "ortobom", "castor"
}

# Padrões de especificações críticas (se o usuário pedir uma, outra diferente no título é conflito)
SPEC_PATTERNS = {
    "storage": re.compile(r"\b(\d+(?:[\.,]\d+)?)\s*(gb|tb)\b"),
    "inches": re.compile(r'\b(24|27|28|32|39|40|42|43|48|49|50|55|58|60|65|70|75|77|82|85|86|98)\s*(?:pol(?:egadas?)?|"|\'\')\b'),
    "liters": re.compile(r"\b(\d+(?:[\.,]\d+)?)\s*(l|lt|lts|litros?)\b"),
    "btu": re.compile(r"\b(\d{4,5})\s*btus?\b"),
    "voltage": re.compile(r"\b(110v|127v|220v)\b"),
}

# Padrão de códigos de modelo alfanuméricos (ex: BRM44HK, QN55Q60D, S24, RTX4060, G15, A55)
MODEL_CODE_RE = re.compile(r"\b(?=[a-z0-9\-]*[a-z])(?=[a-z0-9\-]*\d)[a-z0-9][a-z0-9\-]{1,18}\b")


def normalize_text(text: str) -> str:
    """Remove acentos, converte para minúsculas e limpa pontuação excessiva."""
    if not text:
        return ""
    nfkd = unicodedata.normalize("NFKD", str(text))
    no_accent = "".join(c for c in nfkd if not unicodedata.combining(c))
    cleaned = no_accent.lower()
    # Preserva aspas duplas após número para polegadas (ex: 50") antes de limpar
    cleaned = re.sub(r'(\d)"', r'\1 pol ', cleaned)
    cleaned = re.sub(r"[^a-z0-9\s\.\-\/]", " ", cleaned)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    return cleaned


def tokenize(text: str) -> List[str]:
    norm = normalize_text(text)
    if not norm:
        return []
    raw_tokens = re.findall(r"[a-z0-9]+", norm)
    return [t for t in raw_tokens if t not in STOPWORDS and len(t) >= 1]


def _extract_specs(norm_text: str) -> Dict[str, Set[str]]:
    specs: Dict[str, Set[str]] = {}
    for key, pattern in SPEC_PATTERNS.items():
        found: Set[str] = set()
        for m in pattern.finditer(norm_text):
            if key == "storage":
                num = m.group(1).replace(",", ".")
                unit = m.group(2)
                found.add(f"{num}{unit}")
            elif key == "liters":
                num = m.group(1).replace(",", ".")
                # Evita confundir "1l" com "10l" mas normaliza "4.0" == "4"
                try:
                    val = float(num)
                    found.add(f"{val:g}l")
                except ValueError:
                    found.add(f"{num}l")
            elif key == "inches":
                found.add(f"{m.group(1)}pol")
            elif key == "btu":
                found.add(f"{m.group(1)}btu")
            elif key == "voltage":
                # 110v e 127v são equivalentes no Brasil
                v = m.group(1)
                found.add("110v" if v in ("110v", "127v") else v)
        if found:
            specs[key] = found

    # Detecção extra de polegadas implícitas em busca de TV (ex: "smart tv 50 4k" ou "tv 55 samsung")
    if "inches" not in specs and re.search(r"\b(tv|televisor|monitor)\b", norm_text):
        m_tv = re.search(r"\b(24|27|28|32|39|40|42|43|48|49|50|55|58|60|65|70|75|77|82|85|86|98)\b", norm_text)
        if m_tv:
            specs["inches"] = {f"{m_tv.group(1)}pol"}

    return specs


def _is_accessory_mismatch(query_norm: str, title_norm: str) -> bool:
    """Retorna True se o título aparenta ser acessório/peça que o usuário NÃO pediu."""
    # Verifica frases compostas primeiro (ex: "controle remoto", "leitor de disco", "para ps5")
    for term in ACCESSORY_TERMS:
        if term in query_norm:
            continue
        if " " in term:
            if term in title_norm:
                return True
        else:
            # Palavra isolada no título
            if re.search(rf"\b{re.escape(term)}\b", title_norm):
                # Exceção segura: "com filtro", "com base", "sem fio", "com controle", "com 2 controles"
                if term in ("controle", "cabo", "suporte", "base", "filtro", "tampa", "cesto", "cesta", "grade", "grelha", "prateleira", "gaveta", "cooler", "fonte", "headset", "placa"):
                    # Se aparecer no início do título (primeiras 4 palavras), é quase certo que o produto É o acessório!
                    first_words = title_norm.split()[:4]
                    if term in first_words:
                        return True
                    # Se aparecer padrão "<acessorio> para <produto>"
                    if re.search(rf"\b{re.escape(term)}\b\s+(?:de\s+\w+\s+)?para\b", title_norm):
                        return True
                else:
                    return True

    # Padrão clássico de acessório: "<algo> para <query>" quando a query não contém "para"
    if " para " not in f" {query_norm} ":
        if re.search(r"^(?:kit\s+)?(?:capa|capinha|pelicula|suporte|base|cabo|fonte|tampa|tampas|controle|leitor|cooler|protetor|adesivo|skin|case|bolsa|mochila|borracha|filtro|peca|gaveta|prateleira|parafuso|analogico|botao)\b", title_norm):
            return True

    return False


def _is_used_product(query_norm: str, title_norm: str) -> bool:
    for term in USED_TERMS:
        if term in query_norm:
            continue
        if re.search(rf"\b{re.escape(term)}\b", title_norm):
            return True
    return False


def _token_matches_title(token: str, title_norm: str, title_tokens: Set[str]) -> bool:
    """Verifica correspondência inteligente de um token da busca no título."""
    if token in title_tokens:
        return True

    # Sinônimos comuns no varejo brasileiro
    synonyms = {
        "ps5": ["playstation 5", "playstation5", "ps5"],
        "ps4": ["playstation 4", "playstation4", "ps4"],
        "playstation": ["playstation", "ps5", "ps4"],
        "airfryer": ["airfryer", "air fryer", "fritadeira sem oleo", "fritadeira eletrica"],
        "geladeira": ["geladeira", "refrigerador"],
        "refrigerador": ["refrigerador", "geladeira"],
        "tv": ["tv", "smart tv", "televisor"],
        "polegadas": ["polegadas", "pol"],
        "pol": ["pol", "polegadas"],
        "notebook": ["notebook", "laptop"],
        "celular": ["celular", "smartphone"],
        "smartphone": ["smartphone", "celular"],
        "ar": ["ar", "ar-condicionado", "condicionado"],
        "microondas": ["microondas", "micro-ondas", "micro ondas"],
        "lava": ["lava", "lavadora", "maquina de lavar"],
        "lavadora": ["lavadora", "maquina de lavar", "lava"],
        "sofa": ["sofa", "estofado"],
        "fogao": ["fogao", "cooktop"],
        "ssd": ["ssd", "nvme"],
        "4k": ["4k", "uhd", "ultra hd"],
        "iphone": ["iphone"],
        "galaxy": ["galaxy"],
        "slim": ["slim"],
        "pro": ["pro"],
        "max": ["max"],
        "plus": ["plus", "+"],
        "inverter": ["inverter"],
    }
    if token in synonyms:
        for syn in synonyms[token]:
            if syn in title_norm:
                return True

    # Prefixo/plural simples para palavras >= 4 letras (ex: fritadeira/fritadeiras, retratil/retrateis)
    if len(token) >= 4:
        stem = token[:-1] if token.endswith("s") else token
        for tt in title_tokens:
            if tt.startswith(stem) or (len(tt) >= 4 and stem.startswith(tt)):
                return True

    # Números colados com unidade: ex "128gb" vs "128 gb" ou "50pol" vs "50"
    m_num_unit = re.match(r"^(\d+)(gb|tb|l|lt|w|v|hz|kg|ml|g|mm|cm|pol|btu|btus)$", token)
    if m_num_unit:
        num, unit = m_num_unit.group(1), m_num_unit.group(2)
        if re.search(rf"\b{num}\s*{unit}\b", title_norm):
            return True

    return False


def score_retail_item(
    query: str,
    title: str,
    strict: bool = True,
    exclude_terms: Optional[List[str]] = None,
    exclude_used: bool = True
) -> Tuple[bool, float, str]:
    """
    Avalia aderência de um produto retornado à busca do usuário.
    Retorna (accepted, score_0_to_1, reason).
    """
    query_norm = normalize_text(query)
    title_norm = normalize_text(title)
    if not query_norm or not title_norm:
        return False, 0.0, "empty"

    # 1. Exclusões manuais do usuário
    if exclude_terms:
        for ex in exclude_terms:
            ex_norm = normalize_text(ex)
            if ex_norm and re.search(rf"\b{re.escape(ex_norm)}\b", title_norm):
                return False, 0.0, f"excluded_term:{ex_norm}"

    # 2. Usados / recondicionados
    if exclude_used and _is_used_product(query_norm, title_norm):
        return False, 0.0, "used_or_refurbished"

    # 3. Acessórios / peças de reposição não solicitados
    if _is_accessory_mismatch(query_norm, title_norm):
        return False, 0.0, "accessory_mismatch"

    query_tokens = tokenize(query)
    title_tokens = set(tokenize(title))
    if not query_tokens:
        return True, 1.0, "ok"

    # Remove termos genéricos de unidade que já são validados via spec
    informative_tokens = [t for t in query_tokens if t not in ("polegadas", "polegada", "pol")]
    if not informative_tokens:
        informative_tokens = query_tokens

    # 3.5. Marca obrigatória: se o usuário digitou uma marca conhecida (ex: Brastemp, Samsung, Mondial),
    # no modo rigoroso o título PRECISA conter essa marca!
    query_brands = [t for t in informative_tokens if t in KNOWN_BRANDS]
    if strict and query_brands:
        for brand in query_brands:
            if not _token_matches_title(brand, title_norm, title_tokens):
                return False, 0.1, f"brand_mismatch:{brand}"

    # 4. Verificação de códigos de modelo alfanuméricos específicos (ex: BRM44HK, QN55Q60D, A55, S24, M3)
    # Ignora specs como 128gb, 4k, 5g, 1tb, 220v, 4l, 500g
    spec_token_re = re.compile(r"^\d+(?:gb|tb|l|lt|w|v|hz|kg|ml|g|k|p|pol|btu|btus)$")
    model_codes = [
        m.group(0) for m in MODEL_CODE_RE.finditer(query_norm)
        if not spec_token_re.match(m.group(0))
        and m.group(0) not in ("ps5", "ps4", "5g", "4g", "4k", "8k", "3d", "i3", "i5", "i7", "i9")
        and len(m.group(0)) >= 3
    ]
    for code in model_codes:
        code_compact = code.replace("-", "")
        title_compact = title_norm.replace("-", "").replace(" ", "")
        if code not in title_norm and code_compact not in title_compact:
            if strict:
                return False, 0.1, f"model_code_mismatch:{code}"

    # 5. Verificação de especificações numéricas críticas (polegadas, storage, BTU, litragem, voltagem)
    q_specs = _extract_specs(query_norm)
    t_specs = _extract_specs(title_norm)
    spec_penalty = 0.0

    for spec_key, q_vals in q_specs.items():
        t_vals = t_specs.get(spec_key, set())
        if t_vals:
            # Se o título especifica essa característica e NENHUMA bate com o que o usuário pediu -> conflito!
            if not (q_vals & t_vals):
                # Tolerância pequena de litragem em geladeiras/airfryers apenas no modo amplo
                if strict:
                    return False, 0.15, f"spec_conflict:{spec_key}"
                else:
                    spec_penalty += 0.35
        else:
            # Usuário pediu uma spec (ex: 128gb ou 50pol), mas título omitiu
            if spec_key in ("inches", "storage", "btu") and strict:
                # Verifica se pelo menos o número aparece no título
                nums = [re.sub(r"[^0-9\.]", "", v) for v in q_vals]
                if not any(n and re.search(rf"\b{re.escape(n)}\b", title_norm) for n in nums):
                    spec_penalty += 0.25

    # 6. Contagem de tokens atendidos (com peso maior para números e termos longos)
    total_weight = 0.0
    matched_weight = 0.0
    matched_count = 0

    for tok in informative_tokens:
        # Números puros ou códigos pesam mais (ex: "5", "15", "50", "128gb", "slim")
        weight = 1.5 if (tok.isdigit() or any(c.isdigit() for c in tok)) else 1.0
        total_weight += weight
        if _token_matches_title(tok, title_norm, title_tokens):
            matched_weight += weight
            matched_count += 1

    token_ratio = matched_weight / total_weight if total_weight > 0 else 1.0
    score = max(0.0, min(1.0, token_ratio - spec_penalty))

    # Threshold adaptativo conforme tamanho da query
    n_toks = len(informative_tokens)
    if strict:
        if n_toks <= 2:
            min_score = 0.85
        elif n_toks <= 4:
            min_score = 0.72
        else:
            min_score = 0.65
    else:
        min_score = 0.45 if n_toks <= 3 else 0.40

    if score < min_score:
        return False, round(score, 2), f"low_match:{score:.2f}"

    # Bônus leve quando a frase exata aparece contígua
    if query_norm in title_norm:
        score = min(1.0, score + 0.08)

    return True, round(score, 2), "ok"


def filter_and_deduplicate_retail(
    query: str,
    items: List[Any],
    strict: bool = True,
    min_price: Optional[float] = None,
    max_price: Optional[float] = None,
    exclude_terms: Optional[List[str]] = None,
    exclude_used: bool = True
) -> Tuple[List[Any], Dict[str, Any]]:
    """
    Filtra ofertas irrelevantes, acessórios, outliers de preço e duplicatas.
    Retorna (filtered_items, diagnostics).
    """
    accepted: List[Any] = []
    rejected_reasons: Dict[str, int] = {}

    for item in items:
        price = getattr(item, "price", 0.0) or 0.0
        if price <= 0:
            rejected_reasons["invalid_price"] = rejected_reasons.get("invalid_price", 0) + 1
            continue
        if min_price is not None and min_price > 0 and price < min_price:
            rejected_reasons["below_min_price"] = rejected_reasons.get("below_min_price", 0) + 1
            continue
        if max_price is not None and max_price > 0 and price > max_price:
            rejected_reasons["above_max_price"] = rejected_reasons.get("above_max_price", 0) + 1
            continue

        ok, score, reason = score_retail_item(
            query=query,
            title=getattr(item, "title", ""),
            strict=strict,
            exclude_terms=exclude_terms,
            exclude_used=exclude_used
        )
        if ok:
            item.relevance_score = score
            accepted.append(item)
        else:
            base_reason = reason.split(":")[0]
            rejected_reasons[base_reason] = rejected_reasons.get(base_reason, 0) + 1

    # Filtro anti-outlier de preço (remove acessórios/iscas que escaparam do filtro lexical)
    # Ex: se a mediana das ofertas relevantes é R$ 3.800, um item de R$ 95 (< 28% da mediana) é isca/acessório.
    outliers_removed = 0
    if len(accepted) >= 3:
        prices = [it.price for it in accepted]
        med_price = median(prices)
        if med_price >= 150.0:
            floor_price = med_price * 0.28
            clean_accepted = []
            for it in accepted:
                if it.price < floor_price:
                    outliers_removed += 1
                else:
                    clean_accepted.append(it)
            if clean_accepted:
                accepted = clean_accepted

    # Deduplicação por (loja normalizada, título normalizado curto, preço arredondado)
    # Preserva a oferta com maior relevância ou melhor fonte direta
    deduped: List[Any] = []
    seen_keys: Dict[tuple, int] = {}
    for it in sorted(accepted, key=lambda x: (x.price, -(getattr(x, "relevance_score", 0.0)))):
        store_key = normalize_text(getattr(it, "store", ""))
        title_key = " ".join(tokenize(getattr(it, "title", ""))[:7])
        price_key = round(it.price, 0)
        key = (store_key, title_key, price_key)
        if key not in seen_keys:
            seen_keys[key] = len(deduped)
            deduped.append(it)

    diagnostics = {
        "raw_count": len(items),
        "accepted_count": len(deduped),
        "rejected_count": len(items) - len(accepted),
        "outliers_removed": outliers_removed,
        "rejected_reasons": rejected_reasons,
    }
    return deduped, diagnostics
