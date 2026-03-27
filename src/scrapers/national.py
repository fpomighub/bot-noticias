"""
Scrapers para portales nacionales: Ámbito, Clarín.
Método primario: RSS feeds (más confiable y respetuoso con los portales).
"""
from datetime import datetime
from email.utils import parsedate_to_datetime
from typing import Optional

from loguru import logger

from src.scrapers.base_scraper import BaseScraper, ArticuloData

# Palabras clave que identifican ALERTAS dentro de los feeds
PALABRAS_ALERTA = [
    "alerta", "breaking", "urgente", "último momento", "ultimas noticias",
    "⚡", "🚨", "exclusivo", "atención"
]


def _parsear_fecha(entry) -> Optional[datetime]:
    """Intenta parsear la fecha de un entry RSS en varios formatos"""
    for attr in ("published", "updated", "created"):
        val = getattr(entry, attr, None)
        if val:
            try:
                return parsedate_to_datetime(val).replace(tzinfo=None)
            except Exception:
                try:
                    return datetime.strptime(val[:19], "%Y-%m-%dT%H:%M:%S")
                except Exception:
                    pass
    return datetime.utcnow()


def _es_alerta(titulo: str, summary: str) -> bool:
    texto = (titulo + " " + summary).lower()
    return any(p in texto for p in PALABRAS_ALERTA)


def _limpiar_html(texto: str) -> str:
    """Remueve tags HTML básicos de un resumen RSS"""
    import re
    return re.sub(r"<[^>]+>", "", texto or "").strip()


# ─── Ámbito Financiero ──────────────────────────────────────────────────────

class AmbitoScraper(BaseScraper):
    RSS_FEEDS = [
        "https://www.ambito.com/rss/economia.xml",
        "https://www.ambito.com/rss/finanzas.xml",
        "https://www.ambito.com/rss/mercados.xml",
    ]

    def __init__(self):
        super().__init__("Ámbito Financiero", "ambito.com")

    def obtener_articulos(self) -> list[ArticuloData]:
        articulos = []
        for feed_url in self.RSS_FEEDS:
            entries = self._parse_rss(feed_url)
            for e in entries:
                titulo  = getattr(e, "title", "").strip()
                url     = getattr(e, "link", "").strip()
                resumen = _limpiar_html(getattr(e, "summary", ""))
                fecha   = _parsear_fecha(e)
                if not titulo or not url:
                    continue
                articulos.append(ArticuloData(
                    titulo=titulo, url=url, fuente="ambito",
                    resumen=resumen, publicado_en=fecha,
                    es_alerta=_es_alerta(titulo, resumen),
                ))
        return articulos


# ─── Clarín ─────────────────────────────────────────────────────────────────

class ClarinScraper(BaseScraper):
    RSS_FEEDS = [
        "https://www.clarin.com/rss/economia/",
        "https://www.clarin.com/rss/economia/negocios/",
    ]

    def __init__(self):
        super().__init__("Clarín", "clarin.com")

    def obtener_articulos(self) -> list[ArticuloData]:
        articulos = []
        for feed_url in self.RSS_FEEDS:
            entries = self._parse_rss(feed_url)
            for e in entries:
                titulo  = getattr(e, "title", "").strip()
                url     = getattr(e, "link", "").strip()
                resumen = _limpiar_html(getattr(e, "summary", ""))
                fecha   = _parsear_fecha(e)
                if not titulo or not url:
                    continue
                articulos.append(ArticuloData(
                    titulo=titulo, url=url, fuente="clarin",
                    resumen=resumen, publicado_en=fecha,
                    es_alerta=_es_alerta(titulo, resumen),
                ))
        return articulos


# ─── Factory ────────────────────────────────────────────────────────────────

def get_scrapers_nacionales() -> list[BaseScraper]:
    return [
        AmbitoScraper(),
        ClarinScraper(),
    ]
