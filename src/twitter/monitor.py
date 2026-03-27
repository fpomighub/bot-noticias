"""
Monitor de Twitter/X via Nitter RSS.

No requiere credenciales de API. Funciona con cuentas públicas usando
instancias de Nitter (frontend alternativo de Twitter con RSS).

Formato RSS: https://{instancia_nitter}/{usuario}/rss
"""
import hashlib
import random
import time
from datetime import datetime
from email.utils import parsedate_to_datetime
from typing import Optional

import feedparser
from loguru import logger
from sqlalchemy.exc import IntegrityError

from config.settings import ACCOUNTS_CONFIG, RATE_LIMIT_SEG_POR_DOMINIO
from src.database.db import get_session
from src.database.models import Tweet, Relevancia
from src.scoring.relevance_scorer import score_a_relevancia

# ── Instancias Nitter públicas ────────────────────────────────────────────
# Si una falla, el bot prueba la siguiente automáticamente.
# Lista actualizada: https://github.com/zedeus/nitter/wiki/Instances
NITTER_INSTANCIAS = [
    "https://nitter.net",          # principal — verificado activo
    "https://nitter.poast.org",
    "https://nitter.privacydev.net",
    "https://nitter.catsarch.com",
    "https://nitter.rawbit.ninja",
]

# Caché de instancia que funciona para evitar reintentar las malas en cada ciclo
_instancia_activa: Optional[str] = None
_ultimo_request_nitter: float = 0.0

# Cuentas prioritarias: sus tweets reciben un boost de score (+3)
# Son los que más impactan en mercados argentinos
CUENTAS_PRIORITARIAS = {
    "jmilei",         # Presidente
    "LuisCaputoAR",   # Ministro de Economía
    "Kicker0024",     # Presidente BCRA (Santiago Bausili)
    "SecScottBessent", # Secretario del Tesoro EEUU
    "realDonaldTrump", # Presidente EEUU
    "KGeorgieva",     # Directora FMI
    "IMFNews",        # FMI
}

# Filtros obligatorios por cuenta: el tweet DEBE mencionar al menos uno de estos
# keywords para ser guardado/notificado. None = sin filtro.
FILTROS_CUENTA: dict[str, list[str]] = {
    "KGeorgieva": [
        "argentina", "milei", "caputo", "buenos aires",
    ],
    "IMFNews": [
        "argentina", "milei", "caputo", "buenos aires",
        "weo", "world economic outlook",
    ],
}


def _pasa_filtro_cuenta(usuario: str, texto: str) -> bool:
    """Retorna False si el tweet no cumple el filtro obligatorio de la cuenta."""
    filtro = FILTROS_CUENTA.get(usuario)
    if filtro is None:
        return True
    texto_lower = texto.lower()
    return any(kw in texto_lower for kw in filtro)


# Keywords económicos mínimos para que un tweet de cuenta prioritaria valga
KEYWORDS_ECONOMIA_MINIMOS = [
    # Argentina
    "dólar", "dollar", "peso", "economia", "economía", "mercado",
    "fmi", "imf", "deuda", "debt", "inflación", "bcra",
    "bono", "bond", "reservas", "cepo", "acuerdo",
    "déficit", "superávit", "fiscal", "presupuesto", "arancel",
    "soja", "commodit", "petróleo", "merval", "bolsa", "acciones", "ypf",
    "reforma", "desregulación", "privatización", "subsidio",
    "trabajo", "empleo", "salario", "paritaria",
    # EEUU / global
    "market", "markets", "rate", "rates", "tariff", "tariffs",
    "trade", "treasury", "fed", "federal reserve", "interest",
    "inflation", "gdp", "growth", "economy", "economic",
    "jobs", "unemployment", "stocks", "stock market", "s&p",
    "nasdaq", "dow", "wall street", "budget", "deal", "export",
    "import", "oil", "gold", "energy", "sanctions", "recession",
    "spending", "tax", "debt ceiling", "deficit", "surplus",
]


def _cargar_config() -> tuple[list[str], list[str]]:
    """Lee accounts_config.yaml y retorna (lista_handles, keywords)"""
    import yaml
    if not ACCOUNTS_CONFIG.exists():
        return [], []
    with open(ACCOUNTS_CONFIG, encoding="utf-8") as f:
        cfg = yaml.safe_load(f)

    handles = []
    for grupo in cfg.get("cuentas_monitoreo", {}).values():
        for handle in grupo:
            clean = handle.lstrip("@").strip()
            if clean:
                handles.append(clean)

    keywords = cfg.get("keywords_alta_relevancia", [])
    return handles, keywords


def _get_instancia_activa() -> Optional[str]:
    """Devuelve una instancia Nitter funcional, probando la lista en orden"""
    global _instancia_activa

    candidatas = ([_instancia_activa] if _instancia_activa else []) + [
        i for i in NITTER_INSTANCIAS if i != _instancia_activa
    ]

    for instancia in candidatas:
        try:
            test_url = f"{instancia}/jmilei/rss"
            feed = feedparser.parse(test_url)
            if len(feed.entries) > 0:
                _instancia_activa = instancia
                return instancia
        except Exception:
            pass

    logger.warning("Ninguna instancia Nitter disponible en este momento.")
    return None


def _rss_url(instancia: str, usuario: str) -> str:
    return f"{instancia}/{usuario}/rss"


def _parsear_fecha_entry(entry) -> Optional[datetime]:
    for attr in ("published", "updated"):
        val = getattr(entry, attr, None)
        if val:
            try:
                return parsedate_to_datetime(val).replace(tzinfo=None)
            except Exception:
                pass
    return datetime.utcnow()


def _calcular_id(usuario: str, texto: str, fecha: datetime) -> str:
    """Genera un ID único para el tweet basado en usuario + texto + fecha"""
    contenido = f"{usuario}:{texto[:100]}:{fecha.strftime('%Y-%m-%dT%H:%M')}"
    return hashlib.md5(contenido.encode()).hexdigest()


def _extraer_url_tweet(entry, usuario: str) -> str:
    """Extrae la URL original de Twitter/X desde el entry RSS de Nitter"""
    link = getattr(entry, "link", "") or ""
    # Nitter links son del tipo: https://nitter.xxx/usuario/status/ID
    # Convertir a https://x.com/usuario/status/ID
    for instancia in NITTER_INSTANCIAS:
        if instancia in link:
            return link.replace(instancia, "https://x.com")
    # Si no matchea ninguna instancia, devolver el link tal cual
    return link


def _tiene_contenido_economico(texto: str) -> bool:
    """Verifica que el tweet tenga al menos un keyword económico."""
    texto_lower = texto.lower()
    return any(kw.lower() in texto_lower for kw in KEYWORDS_ECONOMIA_MINIMOS)


def _score_tweet(texto: str, keywords: list[str], usuario: str = "") -> float:
    texto_lower = texto.lower()
    hits = sum(1 for kw in keywords if kw.lower() in texto_lower)
    score = min(hits * 1.5, 7.0)

    # Boost para cuentas prioritarias con contenido económico
    if usuario in CUENTAS_PRIORITARIAS and _tiene_contenido_economico(texto):
        score += 3.0

    return min(score, 10.0)


def _ya_procesado(tweet_id: str) -> bool:
    with get_session() as db:
        return db.query(Tweet).filter(Tweet.tweet_id == tweet_id).first() is not None


def _guardar_tweet(
    tweet_id: str,
    usuario: str,
    texto: str,
    url: str,
    publicado_en: Optional[datetime],
    score: float,
) -> Tweet:
    relevancia = score_a_relevancia(score)
    tw = Tweet(
        tweet_id=tweet_id,
        usuario=usuario,
        texto=texto,
        url=url,
        score=score,
        relevancia=relevancia,
        publicado_en=publicado_en,
    )
    with get_session() as db:
        db.add(tw)
        db.flush()
        db.expunge(tw)
    return tw


def _respetar_rate_limit():
    global _ultimo_request_nitter
    transcurrido = time.time() - _ultimo_request_nitter
    if transcurrido < RATE_LIMIT_SEG_POR_DOMINIO:
        time.sleep(RATE_LIMIT_SEG_POR_DOMINIO - transcurrido)
    _ultimo_request_nitter = time.time()


def obtener_tweets_nuevos() -> list[Tweet]:
    """
    Polling via Nitter RSS. Sin credenciales. Solo cuentas públicas.
    Retorna tweets con relevancia ALTA o MEDIA no procesados aún.
    """
    instancia = _get_instancia_activa()
    if not instancia:
        return []

    handles, keywords = _cargar_config()
    if not handles:
        logger.warning("No hay cuentas configuradas en accounts_config.yaml")
        return []

    nuevos: list[Tweet] = []

    for handle in handles:
        _respetar_rate_limit()
        rss_url = _rss_url(instancia, handle)

        try:
            feed = feedparser.parse(rss_url)

            if not feed.entries:
                logger.debug(f"Sin entradas RSS para @{handle} en {instancia}")
                continue

            for entry in feed.entries[:20]:  # últimos 20 tweets
                texto = getattr(entry, "title", "") or getattr(entry, "summary", "")
                if not texto:
                    continue

                fecha = _parsear_fecha_entry(entry)
                tweet_id = _calcular_id(handle, texto, fecha)

                if _ya_procesado(tweet_id):
                    continue

                # Filtro obligatorio por cuenta (ej: KGeorgieva solo si habla de Argentina)
                if not _pasa_filtro_cuenta(handle, texto):
                    continue

                url = _extraer_url_tweet(entry, handle)
                score = _score_tweet(texto, keywords, usuario=handle)
                relevancia = score_a_relevancia(score)

                # Guardar siempre (para log y deduplicación)
                guardado = _guardar_tweet(
                    tweet_id=tweet_id,
                    usuario=handle,
                    texto=texto,
                    url=url,
                    publicado_en=fecha,
                    score=score,
                )

                # Notificar solo ALTA y MEDIA (si se guardó correctamente)
                if guardado and relevancia in (Relevancia.ALTA, Relevancia.MEDIA):
                    nuevos.append(guardado)

        except Exception as e:
            logger.error(f"Error leyendo RSS de @{handle}: {e}")
            # Si falla, resetear instancia activa para probar otra en el próximo ciclo
            _instancia_activa = None

    return nuevos
