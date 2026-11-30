import re
import unicodedata
from statistics import median
from typing import Any, Dict, List, Optional, Set, Tuple


STOPWORDS: Set[str] = {
    "de", "da", "do", "das", "dos", "e", "em", "na", "no", "nas", "nos",
    "com", "sem", "para", "por", "a", "o", "as", "os", "um", "uma", "uns",
    "umas", "ou", "ao", "aos", "pelo", "pela", "que", "cor", "modelo",
    "novo", "nova", "original", "oficial", "produto", "oferta", "promocao",
    "br", "brasil", "nacional", "bivolt", "eletrico", "eletrica", "alimentos",
    "velocidades", "velocidade", "preto", "preta", "branco", "branca",
    "inox", "prata", "cinza", "vermelho", "vermelha", "azul", "rosa"
}

ACCESSORY_TERMS: Set[str] = {
    "capa", "capinha", "pelicula", "suporte", "tampa", "tampas", "parafuso",
    "parafusos", "cabo", "cabos", "adaptador", "carregador", "fonte",
    "prateleira", "gaveta", "borracha", "vedacao", "gaxeta", "filtro",
    "peca", "pecas", "reposicao", "cooler", "ventoinha", "luminaria",
    "adesivo", "skin", "case", "estojo", "bolsa", "mochila", "maleta",
    "protetor", "protetora", "trava", "dobradica", "puxador", "puxadores",
    "sensor", "termostato", "compressor", "placa", "modulo", "lamina",
    "laminas", "copo reposicao", "jarra reposicao", "tigela reposicao",
    "valvula", "mangueira", "tubo", "caneca", "camiseta", "chaveiro",
    "boneco", "poster", "quadro", "manual", "controle remoto", "joystick",
    "analogico", "botao", "botoes", "silicone", "grip", "headset",
    "base carregadora", "base apoio", "base vertical", "base horizontal",
    "dock", "hub", "leitor de disco", "drive de disco", "disco optico",
    "kit instalacao", "suporte parede", "suporte articulado", "suporte triplo",
    "painel", "rack", "estante", "cesto", "cesta", "forma", "papel",
    "tapete", "grade", "grelha", "alca", "haste", "helice", "batedor",
    "engrenagem", "acoplamento", "arrastador", "ponteira", "bico",
    "tampa de", "capa para", "pelicula para", "suporte para", "controle para",
    "bateria para", "carregador para", "cabo para", "fonte para", "leitor para",
    "peca para", "filtro para", "borracha para", "prateleira para", "lamina para",
    "copo para", "jarra para", "tigela para", "acessorio para"
}

USED_TERMS: Set[str] = {
    "usado", "usada", "seminovo", "seminova", "recondicionado", "recondicionada",
    "refurbished", "vitrine", "mostruario", "open box", "openbox", "avaria",
    "avariado", "defeito", "sucata", "retirada de pecas", "para pecas", "saldo"
}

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
    "cadence", "blackdecker", "polishop", "nespresso", "dolce", "hamilton",
    "cuisinart", "kitchenaid", "garmin", "amazfit", "huawei", "oppo", "infinix",
    "tecno", "multilaser", "hq", "aiwa", "toshiba", "semp", "gradiente",
    "ortobom", "castor", "continental", "colormaq", "elgin", "agratto", "ventisol"
}

# Categorias / tipos de produto (núcleo obrigatório da busca)
PRODUCT_CATEGORIES: Set[str] = {
    "multiprocessador", "processador", "liquidificador", "batedeira", "mixer",
    "espumador", "cafeteira", "moedor", "airfryer", "fritadeira", "geladeira",
    "refrigerador", "freezer", "frigobar", "cervejeira", "adega", "fogao",
    "cooktop", "forno", "microondas", "depurador", "coifa", "lavadora",
    "secadora", "tanquinho", "lava", "tv", "televisor", "monitor", "notebook",
    "laptop", "tablet", "celular", "smartphone", "iphone", "galaxy", "console",
    "playstation", "ps5", "ps4", "xbox", "nintendo", "switch", "sofa", "poltrona",
    "colchao", "cama", "mesa", "cadeira", "armario", "guarda", "ventilador",
    "circulador", "climatizador", "aquecedor", "umidificador", "purificador",
    "bebedouro", "aspirador", "robo", "ferro", "passadeira", "panela", "chaleira",
    "sanduicheira", "grill", "torradeira", "waffle", "espremedor", "extrator",
    "churrasqueira", "furadeira", "parafusadeira", "serra", "esmerilhadeira",
    "impressora", "multifuncional", "roteador", "ssd", "hd", "memoria", "teclado",
    "mouse", "fone", "caixa", "soundbar", "smartwatch", "relogio", "bicicleta",
    "esteira", "pneu", "camera", "projetor", "condicionado", "split"
}

# Sinônimos bidirecionais de categorias / termos de varejo
TERM_SYNONYMS: Dict[str, List[str]] = {
    "ps5": ["playstation 5", "playstation5", "ps5"],
    "ps4": ["playstation 4", "playstation4", "ps4"],
    "playstation": ["playstation", "ps5", "ps4"],
    "airfryer": ["airfryer", "air fryer", "fritadeira sem oleo", "fritadeira eletrica", "fritadeira"],
    "fritadeira": ["fritadeira", "airfryer", "air fryer"],
    "multiprocessador": ["multiprocessador", "multi processador", "processador de alimentos"],
    "geladeira": ["geladeira", "refrigerador"],
    "refrigerador": ["refrigerador", "geladeira"],
    "tv": ["tv", "smart tv", "televisor"],
    "televisor": ["televisor", "tv", "smart tv"],
    "notebook": ["notebook", "laptop"],
    "celular": ["celular", "smartphone"],
    "smartphone": ["smartphone", "celular"],
    "microondas": ["microondas", "micro-ondas", "micro ondas"],
    "lavadora": ["lavadora", "maquina de lavar", "lava e seca", "lava roupas"],
    "lava": ["lava", "lavadora", "maquina de lavar"],
    "sofa": ["sofa", "estofado"],
    "fogao": ["fogao", "cooktop"],
    "ssd": ["ssd", "nvme"],
    "4k": ["4k", "uhd", "ultra hd"],
    "condicionado": ["ar condicionado", "ar-condicionado", "split"],
    "split": ["split", "ar condicionado", "ar-condicionado"],
    "batedeira": ["batedeira", "planetaria"],
    "liquidificador": ["liquidificador"],
    "cafeteira": ["cafeteira", "espresso", "expresso"],
    "aspirador": ["aspirador"],
}

SPEC_PATTERNS = {
    "storage": re.compile(r"\b(\d+(?:[\.,]\d+)?)\s*(gb|tb)\b"),
    "inches": re.compile(r'\b(24|27|28|32|39|40|42|43|48|49|50|55|58|60|65|70|75|77|82|85|86|98)\s*(?:pol(?:egadas?)?|"|\'\')\b'),
    "liters": re.compile(r"\b(\d+(?:[\.,]\d+)?)\s*(l|lt|lts|litros?)\b"),
    "btu": re.compile(r"\b(\d{4,5})\s*btus?\b"),
    "voltage": re.compile(r"\b(110|127|220)\s*v\b"),
}

# Expressões como "3 em 1", "4 em 1", "7 em 1" que não devem gerar tokens numéricos isolados
COMBO_PHRASE_RE = re.compile(r"\b\d+\s+em\s+\d+\b")

# Códigos de modelo alfanuméricos reais (ex: OMPR680, BRM44HK, QN55Q60D, AFN40, BMP900C, S24, RTX4060)
MODEL_CODE_RE = re.compile(r"\b(?=[a-z0-9\-]*[a-z])(?=[a-z0-9\-]*\d)[a-z0-9][a-z0-9\-]{2,18}\b")
SPEC_TOKEN_RE = re.compile(r"^\d+(?:gb|tb|l|lt|lts|w|v|hz|kg|ml|g|mm|cm|k|p|pol|btu|btus)$")
NON_MODEL_ALNUM: Set[str] = {
    "ps5", "ps4", "5g", "4g", "3g", "4k", "8k", "3d", "i3", "i5", "i7", "i9",
    "110v", "127v", "220v", "3em1", "2em1", "4em1", "5em1", "6em1", "7em1", "9em1"
}


def normalize_text(text: str) -> str:
    """Remove acentos, converte para minúsculas e limpa pontuação (inclusive vírgulas)."""
    if not text:
        return ""
    nfkd = unicodedata.normalize("NFKD", str(text))
    no_accent = "".join(c for c in nfkd if not unicodedata.combining(c))
    cleaned = no_accent.lower()
    cleaned = re.sub(r'(\d)"', r'\1 pol ', cleaned)
    # Normaliza "micro-ondas" / "ar-condicionado" sem perder códigos como "ompr680-220"
    cleaned = re.sub(r"[^a-z0-9\s\.\-\/]", " ", cleaned)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    return cleaned


def tokenize(text: str, strip_combo_phrases: bool = False) -> List[str]:
    norm = normalize_text(text)
    if not norm:
        return []
    if strip_combo_phrases:
        norm = COMBO_PHRASE_RE.sub(" ", norm)
    raw_tokens = re.findall(r"[a-z0-9]+", norm)
    return [t for t in raw_tokens if t not in STOPWORDS and len(t) >= 1]


def extract_model_codes(text: str) -> List[str]:
    """Extrai códigos de modelo alfanuméricos específicos (ex: ompr680, brm44hk, afn40)."""
    norm = normalize_text(text)
    codes: List[str] = []
    for m in MODEL_CODE_RE.finditer(norm):
        raw = m.group(0).strip("-")
        compact = raw.replace("-", "")
        if not raw or len(compact) < 3:
            continue
        if SPEC_TOKEN_RE.match(compact) or compact in NON_MODEL_ALNUM:
            continue
        # Ignora padrões de potência/voltagem tipo "127v", "300w", "500ml", "1000w"
        if re.match(r"^\d+[a-z]{1,2}$", compact):
            continue
        # Se for código com sufixo de voltagem (ex: ompr680-220 ou ompr680-127), extrai a raiz ompr680
        base = re.sub(r"-(110|127|220)v?$", "", raw)
        if base and base not in codes:
            codes.append(base)
    return codes


def extract_brands(text: str) -> List[str]:
    toks = tokenize(text)
    return [t for t in toks if t in KNOWN_BRANDS]


def extract_core_categories(text: str) -> List[str]:
    """Extrai o tipo/categoria principal do produto buscado (ex: multiprocessador, geladeira, tv)."""
    toks = tokenize(text, strip_combo_phrases=True)
    cats = [t for t in toks if t in PRODUCT_CATEGORIES]
    if cats:
        return cats
    # Fallback: primeira palavra alfabética (>= 3 letras) que não seja marca nem código nem unidade
    brands = set(extract_brands(text))
    codes = set(extract_model_codes(text))
    for t in toks:
        if t.isalpha() and len(t) >= 3 and t not in brands and t not in codes and t not in ("slim", "pro", "max", "plus", "mini", "smart", "frost", "free", "inverter", "duplex", "digital"):
            return [t]
    return []


def build_search_queries(raw_query: str) -> List[str]:
    """
    Converte uma busca detalhada do usuário (ex: 'multiprocessador oster 3 em 1, ompr680, 220v')
    em 1 ou 2 queries limpas e otimizadas para as APIs dos varejistas.

    As APIs VTEX/KaBuM frequentemente falham com vírgulas, voltagem ou 6+ palavras.
    Aqui enviamos queries limpas às lojas e aplicamos o filtro completo (inclusive 220v/modelo) localmente.
    """
    if not raw_query:
        return []

    # Remove vírgulas e pontuação que quebram buscas em APIs
    clean = re.sub(r"[,;|()]+", " ", raw_query)
    clean = re.sub(r"\s+", " ", clean).strip()

    norm = normalize_text(clean)
    codes = extract_model_codes(norm)
    brands = extract_brands(norm)
    cats = extract_core_categories(norm)

    queries: List[str] = []

    def _add(q: str):
        q = re.sub(r"\s+", " ", q).strip()
        if q and q.lower() not in [x.lower() for x in queries]:
            queries.append(q)

    # Caso 1: Usuário informou código de modelo específico (ex: ompr680, brm44hk, qn55q60d)
    # Buscar pelo código exato (e por categoria + marca + código) encontra o produto até quando a loja usa outro título!
    strong_codes = [c for c in codes if len(c.replace("-", "")) >= 4]
    if strong_codes:
        code = strong_codes[0]
        parts = []
        if cats:
            parts.append(cats[0])
        if brands:
            parts.append(brands[0])
        parts.append(code)
        _add(" ".join(parts))
        _add(code)
        return queries[:2]

    # Caso 2: Busca descritiva sem código forte (ex: "Playstation 5 Slim", "Smart TV 55 4K Samsung", "Airfryer Mondial 4L")
    # Remove voltagem e expressões "3 em 1" apenas na query secundária se a primária for longa
    clean_no_punct = re.sub(r"[^\w\s\-\.]", " ", clean, flags=re.UNICODE)
    clean_no_punct = re.sub(r"\s+", " ", clean_no_punct).strip()
    words = clean_no_punct.split()

    if len(words) <= 4:
        _add(clean_no_punct)
    else:
        # Query compacta removendo "3 em 1", voltagem ("220v"/"110v"/"127v") e palavras excessivas
        compact = COMBO_PHRASE_RE.sub(" ", clean_no_punct)
        compact = re.sub(r"\b(110|127|220)\s*v\b", " ", compact, flags=re.IGNORECASE)
        compact = re.sub(r"\s+", " ", compact).strip()
        _add(compact)
        # Fallback mais enxuto (categoria + marca + até 2 palavras)
        if len(compact.split()) > 4:
            _add(" ".join(compact.split()[:4]))

    return queries[:2]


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
                v = m.group(1)
                found.add("110v" if v in ("110", "127") else f"{v}v")
        if found:
            specs[key] = found

    if "inches" not in specs and re.search(r"\b(tv|televisor|monitor)\b", norm_text):
        m_tv = re.search(r"\b(24|27|28|32|39|40|42|43|48|49|50|55|58|60|65|70|75|77|82|85|86|98)\b", norm_text)
        if m_tv:
            specs["inches"] = {f"{m_tv.group(1)}pol"}

    return specs


def _is_accessory_mismatch(query_norm: str, title_norm: str) -> bool:
    for term in ACCESSORY_TERMS:
        if term in query_norm:
            continue
        if " " in term:
            if term in title_norm:
                return True
        else:
            if re.search(rf"\b{re.escape(term)}\b", title_norm):
                if term in ("controle", "cabo", "suporte", "base", "filtro", "tampa", "cesto", "cesta", "grade", "grelha", "prateleira", "gaveta", "cooler", "fonte", "headset", "placa", "lamina", "laminas"):
                    first_words = title_norm.split()[:5]
                    if term in first_words:
                        return True
                    if re.search(rf"\b{re.escape(term)}\b\s+(?:de\s+\w+\s+)?para\b", title_norm):
                        return True
                else:
                    return True

    if " para " not in f" {query_norm} ":
        if re.search(r"^(?:kit\s+)?(?:capa|capinha|pelicula|suporte|base|cabo|fonte|tampa|tampas|controle|leitor|cooler|protetor|adesivo|skin|case|bolsa|mochila|borracha|filtro|peca|gaveta|prateleira|parafuso|analogico|botao|lamina|copo|jarra|tigela|haste|helice)\b", title_norm):
            return True

    return False


def _is_unwanted_bundle(query_norm: str, title_norm: str) -> bool:
    """Bloqueia combos/kits de vários aparelhos (ex: 'Kit Forno e Multiprocessador') quando o usuário não pediu kit."""
    if re.search(r"\b(kit|combo|conjunto)\b", query_norm):
        return False
    if re.match(r"^(?:kit|combo|conjunto)\b", title_norm):
        return True
    return False


def _is_used_product(query_norm: str, title_norm: str) -> bool:
    for term in USED_TERMS:
        if term in query_norm:
            continue
        if re.search(rf"\b{re.escape(term)}\b", title_norm):
            return True
    return False


def _token_matches_text(token: str, text_norm: str, text_tokens: Set[str]) -> bool:
    if token in text_tokens:
        return True

    if token in TERM_SYNONYMS:
        for syn in TERM_SYNONYMS[token]:
            if syn in text_norm:
                return True

    if len(token) >= 4 and token.isalpha():
        stem = token[:-1] if token.endswith("s") else token
        for tt in text_tokens:
            if tt.startswith(stem) or (len(tt) >= 4 and stem.startswith(tt)):
                return True

    m_num_unit = re.match(r"^(\d+)(gb|tb|l|lt|w|v|hz|kg|ml|g|mm|cm|pol|btu|btus)$", token)
    if m_num_unit:
        num, unit = m_num_unit.group(1), m_num_unit.group(2)
        if re.search(rf"\b{num}\s*{unit}\b", text_norm):
            return True

    return False


def _code_matches_text(code: str, full_norm: str) -> bool:
    code_compact = code.replace("-", "")
    full_compact = full_norm.replace("-", "").replace(" ", "")
    return (code in full_norm) or (code_compact in full_compact)


def score_retail_item(
    query: str,
    title: str,
    strict: bool = True,
    exclude_terms: Optional[List[str]] = None,
    exclude_used: bool = True,
    metadata: str = ""
) -> Tuple[bool, float, str]:
    """
    Avalia aderência de um produto à busca do usuário, usando título + metadados (SKU, productReference, marca).
    Regras garantidas mesmo na Busca Ampla:
      - Categoria/núcleo do produto obrigatório (nunca retorna espumador para multiprocessador!)
      - Marca obrigatória quando digitada (nunca retorna Britânia para Oster!)
      - Conflito de voltagem bloqueado (nunca retorna 110V quando pediu 220V!)
      - Acessórios, peças e kits não solicitados bloqueados!
    """
    query_norm = normalize_text(query)
    title_norm = normalize_text(title)
    meta_norm = normalize_text(metadata) if metadata else ""
    full_norm = f"{title_norm} {meta_norm}".strip() if meta_norm else title_norm

    if not query_norm or not title_norm:
        return False, 0.0, "empty"

    # 1. Exclusões manuais do usuário
    if exclude_terms:
        for ex in exclude_terms:
            ex_norm = normalize_text(ex)
            if ex_norm and re.search(rf"\b{re.escape(ex_norm)}\b", full_norm):
                return False, 0.0, f"excluded_term:{ex_norm}"

    # 2. Usados / recondicionados
    if exclude_used and _is_used_product(query_norm, title_norm):
        return False, 0.0, "used_or_refurbished"

    # 3. Acessórios / peças / kits não solicitados
    if _is_accessory_mismatch(query_norm, title_norm):
        return False, 0.0, "accessory_mismatch"
    if _is_unwanted_bundle(query_norm, title_norm):
        return False, 0.0, "bundle_mismatch"

    full_tokens = set(tokenize(full_norm))

    # 4. Verificação de especificações críticas (voltagem, polegadas, storage, BTU, litragem)
    q_specs = _extract_specs(query_norm)
    t_specs = _extract_specs(full_norm)
    spec_penalty = 0.0
    is_bivolt = "bivolt" in full_norm

    for spec_key, q_vals in q_specs.items():
        t_vals = t_specs.get(spec_key, set())
        if spec_key == "voltage":
            # Se o anúncio especifica voltagem e NÃO é bivolt e NÃO bate com a pedida -> rejeita SEMPRE!
            if t_vals and not is_bivolt and not (q_vals & t_vals):
                return False, 0.05, "spec_conflict:voltage"
            continue

        if t_vals:
            if not (q_vals & t_vals):
                if strict:
                    return False, 0.15, f"spec_conflict:{spec_key}"
                else:
                    spec_penalty += 0.30
        else:
            if spec_key in ("inches", "storage", "btu") and strict:
                nums = [re.sub(r"[^0-9\.]", "", v) for v in q_vals]
                if not any(n and re.search(rf"\b{re.escape(n)}\b", full_norm) for n in nums):
                    spec_penalty += 0.25

    # 5. Núcleo/Categoria do produto SEMPRE OBRIGATÓRIO (tanto em Precisão Alta quanto em Busca Ampla!)
    core_cats = extract_core_categories(query_norm)
    if core_cats:
        if not any(_token_matches_text(cat, full_norm, full_tokens) for cat in core_cats):
            return False, 0.05, f"category_mismatch:{core_cats[0]}"

    # 6. Marca SEMPRE OBRIGATÓRIA quando o usuário digitou uma marca conhecida!
    query_brands = extract_brands(query_norm)
    if query_brands:
        for brand in query_brands:
            if not _token_matches_text(brand, full_norm, full_tokens):
                return False, 0.10, f"brand_mismatch:{brand}"

    # 7. Verificação de Código de Modelo Alfanumérico (ex: OMPR680, BRM44HK, QN55Q60D)
    model_codes = extract_model_codes(query_norm)
    if model_codes:
        all_codes_match = all(_code_matches_text(code, full_norm) for code in model_codes)
        if all_codes_match:
            # BATEU CÓDIGO DE MODELO EXATO + CATEGORIA + MARCA + SEM CONFLITO DE VOLTAGEM/ACESSÓRIO!
            # Não penalizamos se o lojista não escreveu "3 em 1" ou adjetivos extras no título!
            voltage_bonus = 0.0
            if "voltage" in q_specs:
                t_volts = t_specs.get("voltage", set())
                if (q_specs["voltage"] & t_volts) or is_bivolt:
                    voltage_bonus = 0.05
                else:
                    voltage_bonus = -0.05  # Voltagem não informada no título, mas modelo é exato
            final_score = max(0.85, min(1.0, 0.95 + voltage_bonus - spec_penalty))
            return True, round(final_score, 2), "exact_model_match"
        else:
            if strict:
                return False, 0.10, f"model_code_mismatch:{model_codes[0]}"
            # Na Busca Ampla, como já garantimos CATEGORIA + MARCA + VOLTAGEM,
            # permitimos outros modelos da MESMA marca e MESMA categoria (ex: outro Multiprocessador Oster),
            # com score capped em 0.72 para ficar claramente abaixo de um match exato!
            return True, round(max(0.55, 0.72 - spec_penalty), 2), "broad_same_brand_category"

    # 8. Busca descritiva sem código de modelo (ex: "Playstation 5 Slim", "Smart TV 55 4K", "Airfryer Mondial 4L")
    query_tokens = tokenize(query_norm, strip_combo_phrases=True)
    informative_tokens = [
        t for t in query_tokens
        if t not in ("polegadas", "polegada", "pol", "110v", "127v", "220v")
    ]
    if not informative_tokens:
        return True, 1.0, "ok"

    total_weight = 0.0
    matched_weight = 0.0
    for tok in informative_tokens:
        # Só dá peso maior para números significativos (ex: 55, 128gb, 4k, 5 em PS5), não dígitos soltos de frases
        weight = 1.4 if (any(c.isdigit() for c in tok) and (len(tok) >= 2 or tok in ("5", "4"))) else 1.0
        total_weight += weight
        if _token_matches_text(tok, full_norm, full_tokens):
            matched_weight += weight

    token_ratio = matched_weight / total_weight if total_weight > 0 else 1.0
    score = max(0.0, min(1.0, token_ratio - spec_penalty))

    n_toks = len(informative_tokens)
    if strict:
        min_score = 0.85 if n_toks <= 2 else (0.78 if n_toks <= 4 else 0.70)
    else:
        min_score = 0.55 if n_toks <= 3 else 0.50

    if score < min_score:
        return False, round(score, 2), f"low_match:{score:.2f}"

    if query_norm in title_norm:
        score = min(1.0, score + 0.05)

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
    Filtra ofertas irrelevantes, acessórios, outliers (inferiores e superiores) e duplicatas.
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
            exclude_used=exclude_used,
            metadata=getattr(item, "search_metadata", "") or ""
        )
        if ok:
            item.relevance_score = score
            accepted.append(item)
        else:
            base_reason = reason.split(":")[0]
            rejected_reasons[base_reason] = rejected_reasons.get(base_reason, 0) + 1

    # Filtro anti-outlier inferior E superior (evita iscas baratas e kits/anomalias absurdas de R$ 5.748)
    outliers_removed = 0
    if len(accepted) >= 3:
        prices = [it.price for it in accepted]
        med_price = median(prices)
        if med_price >= 100.0:
            floor_price = med_price * 0.28
            ceil_price = med_price * 4.5
            clean_accepted = []
            for it in accepted:
                if it.price < floor_price or it.price > ceil_price:
                    outliers_removed += 1
                else:
                    clean_accepted.append(it)
            if clean_accepted:
                accepted = clean_accepted

    # Deduplicação por (loja normalizada, título normalizado curto, preço arredondado)
    deduped: List[Any] = []
    seen_keys: Set[tuple] = set()
    for it in sorted(accepted, key=lambda x: (x.price, -(getattr(x, "relevance_score", 0.0)))):
        store_key = normalize_text(getattr(it, "store", ""))
        title_key = " ".join(tokenize(getattr(it, "title", ""))[:7])
        price_key = round(it.price, 0)
        key = (store_key, title_key, price_key)
        if key not in seen_keys:
            seen_keys.add(key)
            deduped.append(it)

    diagnostics = {
        "raw_count": len(items),
        "accepted_count": len(deduped),
        "rejected_count": len(items) - len(accepted),
        "outliers_removed": outliers_removed,
        "rejected_reasons": rejected_reasons,
    }
    return deduped, diagnostics
