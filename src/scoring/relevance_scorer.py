"""
Motor de scoring de relevancia para artículos y tweets.
Score 0-10: 7+=ALTA, 4-6=MEDIA, 1-3=BAJA, 0=descartado
"""
from src.database.models import Relevancia, Categoria

# ── Mapeo de categorías ────────────────────────────────────────────────────

KEYWORDS_CATEGORIA: dict[Categoria, list[str]] = {
    Categoria.DOLAR: [
        "dólar", "dollar", "tipo de cambio", "cotización", "blue", "ccl",
        "contado con liqui", "cepo", "devaluación", "brecha cambiaria",
        "reservas", "divisas", "moneda", "peso", "exchange rate", "currency",
        "fx ", "forex",
    ],
    Categoria.BONOS: [
        "bono", "bond", "al30", "gd30", "soberano", "deuda", "riesgo país",
        "spread", "yield", "cupón", "vencimiento", "reestructuración",
        "default", "swap", "embi", "treasury", "sovereign debt", "debt",
        "country risk",
    ],
    Categoria.ACCIONES: [
        "merval", "acción", "acciones", "bolsa", "cedear", "adr",
        "ypf", "ggal", "bma", "pamp", "supv", "loma negra", "telecom",
        "inversión", "mercado de capitales", "byma", "stock", "stocks",
        "equity", "shares", "market cap", "wall street", "nasdaq", "s&p",
        "dow jones",
    ],
    Categoria.TASAS: [
        "tasa", "rate", "leliq", "pase", "política monetaria", "tasa de interés",
        "rendimiento", "fed funds", "bce", "tasa de referencia", "interest rate",
        "federal reserve", "fed ", "ecb ", "central bank rate", "overnight",
        "fomc", "rate hike", "rate cut", "rate decision", "interest rates",
        "monetary policy", "rate hold", "dot plot",
    ],
    Categoria.BCRA: [
        "bcra", "banco central", "leliq", "reservas", "emisión monetaria",
        "base monetaria", "encajes", "comunicación a", "redescuentos",
        "central bank of argentina",
    ],
    Categoria.GOBIERNO: [
        "milei", "caputo", "ministerio de economía", "presupuesto", "déficit",
        "superávit", "ajuste fiscal", "reforma", "decreto", "jefatura de gabinete",
        "secretaría de hacienda", "trump", "bessent", "imf", "fmi", "acuerdo",
        "fiscal", "budget", "government", "treasury department", "white house",
        "tariff", "tariffs", "arancel", "sanctions", "trade war", "g7", "g20",
        "executive order", "congress", "senate", "legislation", "spending bill",
        "debt ceiling", "continuing resolution", "federal budget",
        "trade deal", "trade policy", "import tax", "export control",
    ],
    Categoria.INFLACION: [
        "inflación", "inflation", "ipc", "cpi", "indec", "canasta básica",
        "precios", "congelamiento", "tarifas", "servicios públicos",
        "costo de vida", "deflación", "deflation", "price index",
        "consumer prices", "ppi", "stagflation",
        "jobs report", "nonfarm payroll", "payrolls", "unemployment rate",
        "gdp", "gdp growth", "economic growth", "recession", "soft landing",
        "pce", "core inflation", "consumer sentiment",
    ],
    Categoria.COMMODITIES: [
        "soja", "soybean", "maíz", "corn", "trigo", "wheat", "petróleo",
        "oil", "oro", "gold", "cobre", "copper", "commodities", "exportaciones",
        "liquidación", "campo", "agro", "retenciones", "crude", "brent",
        "wti", "natural gas", "energy", "lithium", "litio",
    ],
}

# Keywords que por sí solos elevan el score significativamente
KEYWORDS_ALTO_IMPACTO = [
    # Argentina
    "crisis", "default", "devaluación", "cepo", "corralito", "emergencia",
    "acuerdo fmi", "corrida cambiaria", "colapso", "devaluation", "bank run",
    "reservas mínimas",
    # EEUU / global
    "imf deal", "fed rate", "rate hike", "rate cut", "war", "guerra",
    "sanctions", "sanciones", "recession", "recesión", "crash",
    "market crash", "trade war", "tariff war", "bank failure",
    "debt default", "government shutdown", "fed emergency",
]

# Temas completamente irrelevantes
KEYWORDS_DESCARTAR = [
    "fútbol", "deportes", "espectáculos", "farándula", "horóscopo",
    "recetas", "moda", "entretenimiento", "cine", "netflix",
    "música", "videojuegos", "cocineros", "chimentos", "reality",
    "celebridad", "famosos", "novela", "serie", "pelicula",
]

# Finanzas personales / consumo / estilo de vida — no aportan visión de mercado
KEYWORDS_FINANZAS_PERSONALES = [
    "tus dólares", "tu dinero", "tu sueldo", "tu salario", "tu bolsillo",
    "tu viaje", "viaje a estados unidos", "viaje al exterior", "vacaciones",
    "cómo ahorrar", "tips para ahorrar", "consejos para",
    "compras en el exterior", "cuotas sin interés",
    "qué hacer con tus", "cómo invertir tus",
    "billetes falsos", "billetes válidos", "no son válidos",
    "tarjeta de crédito para viajes",
    "cuánto puedo llevar", "cuanto puedo llevar",
    "dólar tarjeta hoy", "recargo del 30",
    "cómo comprar dólares paso a paso",
    "dónde comprar dólares", "donde comprar dolares",
    "mejor precio del dólar", "conviene comprar dólares",
    "plazo fijo conviene", "conviene el plazo fijo",
]

# Cotización diaria rutinaria — no aporta análisis
PATRONES_COTIZACION_DIARIA = [
    "a cuánto está el dólar",
    "a cuanto esta el dolar",
    "a cuánto cotiza el dólar hoy",
    "a cuanto cotiza el dolar hoy",
    "cotización del dólar hoy",
    "cotizacion del dolar hoy",
    "precio del dólar hoy",
    "precio del dolar hoy",
    "dólar hoy:",
    "dolar hoy:",
    "cuánto vale el dólar hoy",
    "cuanto vale el dolar hoy",
    "tipos de cambio hoy",
    "dólar blue hoy",
    "dolar blue hoy",
    "cierre del dólar",
    "cierre del dolar",
    "apertura del dólar",
    "apertura del dolar",
    "a cuánto abre el dólar",
    "a cuanto abre el dolar",
    "dólar mep hoy",
    "dolar mep hoy",
    "apertura de mercados",
    "cierre de mercados",
    "apertura bursátil",
    "plazo fijo hoy:",
    "plazo fijo: cuánto",
    "cómo operan los principales bancos hoy",
    "como operan los principales bancos",
]

# Periodistas y analistas económicos relevantes — boost a sus artículos
PERIODISTAS_BOOST = [
    "donovan", "florencia donovan",
    "liliana franco",
    "pablo wende", "wende",
    "sebastián maril", "maril",
    "martín rozada", "rozada",
    "diego cabot", "cabot",
    "ismael bermúdez", "bermúdez",
    "carolina amoroso",
    "mariano obarrio",
    "alfredo zaiat", "zaiat",
    "roberto cachanosky", "cachanosky",
    "carlos melconian", "melconian",
    "orlando ferreres", "ferreres",
    "martin tetaz", "tetaz",
]

# Keywords de entrevistas/declaraciones a funcionarios — boost
KEYWORDS_ENTREVISTA = [
    "entrevista", "dijo", "afirmó", "señaló", "aseguró",
    "declaró", "explicó", "anunció", "reveló", "advirtió",
    "sostuvo", "destacó", "aclaró", "confirmó", "negó",
    "said", "announced", "warned", "stated", "confirmed",
]

# Fuentes con mayor peso editorial
PESO_FUENTE: dict[str, float] = {
    "ambito":    1.0,
    "cronista":  1.0,
    "lanacion":  0.9,
    "clarin":    0.85,
    "reuters":   1.1,
    "ft":        1.1,
    "wsj":       1.05,
    "nyt":       0.95,
    "bloomberg": 1.1,
}


def categorizar(titulo: str, resumen: str) -> Categoria:
    texto = (titulo + " " + resumen).lower()
    mejores = []
    for cat, keywords in KEYWORDS_CATEGORIA.items():
        hits = sum(1 for kw in keywords if kw in texto)
        if hits > 0:
            mejores.append((hits, cat))
    if not mejores:
        return Categoria.GENERAL
    mejores.sort(key=lambda x: x[0], reverse=True)
    return mejores[0][1]


def es_cotizacion_diaria(titulo: str) -> bool:
    """Detecta noticias de cotización rutinaria sin valor analítico."""
    titulo_lower = titulo.lower()
    return any(patron in titulo_lower for patron in PATRONES_COTIZACION_DIARIA)


def es_finanza_personal(titulo: str, resumen: str) -> bool:
    """Detecta notas de consumo/lifestyle sin valor para análisis de mercado."""
    texto = (titulo + " " + resumen).lower()
    return any(p in texto for p in KEYWORDS_FINANZAS_PERSONALES)


def calcular_score(
    titulo: str,
    resumen: str,
    fuente: str,
    es_alerta: bool = False,
) -> float:
    """Retorna un score 0.0–10.0."""
    texto = (titulo + " " + resumen).lower()

    # Descartar temas irrelevantes
    if any(kw in texto for kw in KEYWORDS_DESCARTAR):
        return 0.0

    # Descartar cotización diaria rutinaria
    if es_cotizacion_diaria(titulo):
        return 0.0

    # Descartar finanzas personales / estilo de vida
    if es_finanza_personal(titulo, resumen):
        return 0.0

    score = 0.0

    # Puntos por categorías encontradas
    for cat, keywords in KEYWORDS_CATEGORIA.items():
        hits = sum(1 for kw in keywords if kw in texto)
        if hits > 0:
            score += min(hits * 0.6, 2.5)  # máx 2.5 puntos por categoría

    # Bonus por keywords de alto impacto
    alto_impacto_hits = sum(1 for kw in KEYWORDS_ALTO_IMPACTO if kw in texto)
    score += alto_impacto_hits * 1.5

    # Bonus si el portal lo marcó como alerta
    if es_alerta:
        score += 3.0

    # Bonus si menciona un periodista/analista relevante
    if any(p in texto for p in PERIODISTAS_BOOST):
        score += 2.0

    # Bonus si es declaración/entrevista de funcionario
    funcionarios = ["caputo", "milei", "bausili", "bcra", "mecon", "ministerio",
                    "trump", "bessent", "fed", "imf", "fmi", "georgieva"]
    es_funcionario = any(f in texto for f in funcionarios)
    es_declaracion = any(kw in texto for kw in KEYWORDS_ENTREVISTA)
    if es_funcionario and es_declaracion:
        score += 2.0

    # Peso de la fuente
    peso = PESO_FUENTE.get(fuente, 0.8)
    score *= peso

    return round(min(score, 10.0), 2)


def score_a_relevancia(score: float) -> Relevancia:
    if score >= 8:
        return Relevancia.URGENTE
    elif score >= 5:
        return Relevancia.ALTA
    elif score >= 2:
        return Relevancia.MEDIA
    else:
        return Relevancia.BAJA


def calcular_activos_afectados(titulo: str, resumen: str) -> list[str]:
    """Retorna lista de activos/segmentos potencialmente afectados"""
    texto = (titulo + " " + resumen).lower()
    activos = []
    mapa = {
        "Tipo de cambio / Dólar": ["dólar", "tipo de cambio", "ccl", "blue", "mep", "dollar", "exchange rate"],
        "Bonos soberanos":        ["bono", "deuda", "al30", "gd30", "soberano", "embi", "bond", "yield"],
        "Acciones Merval":        ["merval", "bolsa", "acciones", "byma", "cedear", "stock", "equity"],
        "Tasas de interés":       ["tasa", "leliq", "política monetaria", "rate", "fed", "federal reserve"],
        "Reservas BCRA":          ["reservas", "bcra", "reserves"],
        "Commodities":            ["soja", "maíz", "trigo", "petróleo", "oro", "oil", "gold", "soybean"],
    }
    for activo, keywords in mapa.items():
        if any(kw in texto for kw in keywords):
            activos.append(activo)
    return activos
