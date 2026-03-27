"""
Scrapers para portales internacionales: WSJ, NYT.
"""
from datetime import datetime
from email.utils import parsedate_to_datetime
from typing import Optional

from src.scrapers.base_scraper import BaseScraper, ArticuloData
from src.scrapers.national import _parsear_fecha, _limpiar_html, _es_alerta


# ─── Wall Street Journal ────────────────────────────────────────────────────

class WSJScraper(BaseScraper):
    RSS_FEEDS = [
        "https://feeds.a.dj.com/rss/RSSMarketsMain.xml",
        "https://feeds.a.dj.com/rss/RSSWorldNews.xml",
    ]

    def __init__(self):
        super().__init__("Wall Street Journal", "wsj.com")

    def obtener_articulos(self) -> list[ArticuloData]:
        articulos = []
        for feed_url in self.RSS_FEEDS:
            for e in self._parse_rss(feed_url):
                titulo  = getattr(e, "title", "").strip()
                url     = getattr(e, "link", "").strip()
                resumen = _limpiar_html(getattr(e, "summary", ""))
                fecha   = _parsear_fecha(e)
                if not titulo or not url:
                    continue
                articulos.append(ArticuloData(
                    titulo=titulo, url=url, fuente="wsj",
                    resumen=resumen, publicado_en=fecha,
                ))
        return articulos


# ─── NYT ────────────────────────────────────────────────────────────────────

class NYTScraper(BaseScraper):
    RSS_FEEDS = [
        "https://rss.nytimes.com/services/xml/rss/nyt/Business.xml",
        "https://rss.nytimes.com/services/xml/rss/nyt/Economy.xml",
    ]

    def __init__(self):
        super().__init__("New York Times", "nytimes.com")

    def obtener_articulos(self) -> list[ArticuloData]:
        articulos = []
        for feed_url in self.RSS_FEEDS:
            for e in self._parse_rss(feed_url):
                titulo  = getattr(e, "title", "").strip()
                url     = getattr(e, "link", "").strip()
                resumen = _limpiar_html(getattr(e, "summary", ""))
                fecha   = _parsear_fecha(e)
                if not titulo or not url:
                    continue
                articulos.append(ArticuloData(
                    titulo=titulo, url=url, fuente="nyt",
                    resumen=resumen, publicado_en=fecha,
                ))
        return articulos


# ─── Reuters ────────────────────────────────────────────────────────────────

class ReutersScraper(BaseScraper):
    # Reuters eliminó sus RSS públicos — se usa Yahoo Finance que republica Reuters
    RSS_FEEDS = [
        "https://finance.yahoo.com/rss/topfinstories",
        "https://finance.yahoo.com/rss/2.0/headline?s=^GSPC&region=US&lang=en-US",
    ]

    def __init__(self):
        super().__init__("Reuters", "reuters.com")

    def obtener_articulos(self) -> list[ArticuloData]:
        articulos = []
        for feed_url in self.RSS_FEEDS:
            for e in self._parse_rss(feed_url):
                titulo  = getattr(e, "title", "").strip()
                url     = getattr(e, "link", "").strip()
                resumen = _limpiar_html(getattr(e, "summary", ""))
                fecha   = _parsear_fecha(e)
                if not titulo or not url:
                    continue
                articulos.append(ArticuloData(
                    titulo=titulo, url=url, fuente="reuters",
                    resumen=resumen, publicado_en=fecha,
                ))
        return articulos


# ─── Bloomberg ───────────────────────────────────────────────────────────────

class BloombergScraper(BaseScraper):
    RSS_FEEDS = [
        "https://feeds.bloomberg.com/markets/news.rss",
        "https://feeds.bloomberg.com/economics/news.rss",
        "https://feeds.bloomberg.com/politics/news.rss",
    ]

    def __init__(self):
        super().__init__("Bloomberg", "bloomberg.com")

    def obtener_articulos(self) -> list[ArticuloData]:
        articulos = []
        for feed_url in self.RSS_FEEDS:
            for e in self._parse_rss(feed_url):
                titulo  = getattr(e, "title", "").strip()
                url     = getattr(e, "link", "").strip()
                resumen = _limpiar_html(getattr(e, "summary", ""))
                fecha   = _parsear_fecha(e)
                if not titulo or not url:
                    continue
                articulos.append(ArticuloData(
                    titulo=titulo, url=url, fuente="bloomberg",
                    resumen=resumen, publicado_en=fecha,
                ))
        return articulos


# ─── Factory ────────────────────────────────────────────────────────────────

def get_scrapers_internacionales() -> list[BaseScraper]:
    return [
        WSJScraper(),
        NYTScraper(),
        ReutersScraper(),
        BloombergScraper(),
    ]
