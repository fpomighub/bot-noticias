"""
Clase base para todos los scrapers.
Incluye: rate limiting, rotación de User-Agent, reintentos con backoff,
deduplicación por hash MD5.
"""
import time
import hashlib
import random
from datetime import datetime, timedelta
from abc import ABC, abstractmethod
from typing import Optional

import requests
import feedparser
from loguru import logger

from config.settings import (
    USER_AGENTS, RATE_LIMIT_SEG_POR_DOMINIO, REQUEST_TIMEOUT_SEG,
    RETRY_MAX, RETRY_BACKOFF_SEG, DEDUP_WINDOW_HORAS
)
from src.database.db import get_session
from src.database.models import Articulo


class ArticuloData:
    """DTO simple para transportar datos de un artículo antes de guardarlo"""
    def __init__(
        self,
        titulo: str,
        url: str,
        fuente: str,
        resumen: str = "",
        publicado_en: Optional[datetime] = None,
        es_alerta: bool = False,
    ):
        self.titulo       = titulo.strip()
        self.url          = url.strip()
        self.fuente       = fuente
        self.resumen      = resumen.strip()
        self.publicado_en = publicado_en or datetime.utcnow()
        self.es_alerta    = es_alerta
        self.hash_id      = self._calcular_hash()

    def _calcular_hash(self) -> str:
        contenido = f"{self.titulo.lower()}{self.publicado_en.strftime('%Y-%m-%d')}"
        return hashlib.md5(contenido.encode()).hexdigest()


class BaseScraper(ABC):
    """
    Clase base abstracta para scrapers de portales de noticias.
    Subclases deben implementar `obtener_articulos()`.
    """

    # Tiempo del último request por dominio (compartido entre instancias)
    _ultimo_request: dict[str, float] = {}

    def __init__(self, nombre: str, dominio: str):
        self.nombre  = nombre
        self.dominio = dominio
        self.session = requests.Session()

    # ── HTTP helpers ──────────────────────────────────────────────────────

    def _get(self, url: str) -> Optional[requests.Response]:
        """GET con rate limiting, rotación de UA y reintentos"""
        self._aplicar_rate_limit()
        headers = {"User-Agent": random.choice(USER_AGENTS)}

        for intento in range(RETRY_MAX):
            try:
                resp = self.session.get(
                    url, headers=headers, timeout=REQUEST_TIMEOUT_SEG
                )
                resp.raise_for_status()
                self._ultimo_request[self.dominio] = time.time()
                return resp
            except requests.RequestException as e:
                wait = RETRY_BACKOFF_SEG[min(intento, len(RETRY_BACKOFF_SEG) - 1)]
                logger.warning(
                    f"[{self.nombre}] Error en intento {intento+1}/{RETRY_MAX}: {e} "
                    f"— reintentando en {wait}s"
                )
                time.sleep(wait)

        logger.error(f"[{self.nombre}] Falló después de {RETRY_MAX} intentos: {url}")
        return None

    def _parse_rss(self, url: str) -> list:
        """Parsea un feed RSS usando feedparser (no hace request propio)"""
        try:
            feed = feedparser.parse(url)
            return feed.entries
        except Exception as e:
            logger.error(f"[{self.nombre}] Error parseando RSS {url}: {e}")
            return []

    def _aplicar_rate_limit(self):
        ultimo = self._ultimo_request.get(self.dominio, 0)
        transcurrido = time.time() - ultimo
        if transcurrido < RATE_LIMIT_SEG_POR_DOMINIO:
            time.sleep(RATE_LIMIT_SEG_POR_DOMINIO - transcurrido)

    # ── Deduplicación ─────────────────────────────────────────────────────

    def es_duplicado(self, hash_id: str) -> bool:
        """Verifica si el artículo ya fue procesado en la ventana de deduplicación"""
        ventana = datetime.utcnow() - timedelta(hours=DEDUP_WINDOW_HORAS)
        with get_session() as db:
            existe = db.query(Articulo).filter(
                Articulo.hash_id == hash_id,
                Articulo.detectado_en >= ventana
            ).first()
            return existe is not None

    # ── Interface ─────────────────────────────────────────────────────────

    @abstractmethod
    def obtener_articulos(self) -> list[ArticuloData]:
        """
        Implementar en cada subclase.
        Debe retornar una lista de ArticuloData con las últimas noticias.
        """
        ...

    def ejecutar(self) -> list[ArticuloData]:
        """Llama a obtener_articulos() y filtra duplicados"""
        try:
            articulos = self.obtener_articulos()

            # Deduplicar dentro del mismo batch (mismo artículo en múltiples feeds)
            seen: set[str] = set()
            unicos: list[ArticuloData] = []
            for a in articulos:
                if a.hash_id not in seen:
                    seen.add(a.hash_id)
                    unicos.append(a)

            # Filtrar los que ya están en DB
            nuevos = [a for a in unicos if not self.es_duplicado(a.hash_id)]
            logger.info(
                f"[{self.nombre}] {len(articulos)} artículos obtenidos, "
                f"{len(nuevos)} nuevos"
            )
            return nuevos
        except Exception as e:
            logger.error(f"[{self.nombre}] Error en ejecutar(): {e}")
            return []
