"""
Jobs del scheduler APScheduler.
Define qué se ejecuta, con qué frecuencia y en qué horario.
"""
import json
from datetime import datetime

import pytz
from loguru import logger

from config.settings import (
    INTERVAL_ALERTAS_SEG, INTERVAL_NOTICIAS_MIN, INTERVAL_TWITTER_SEG,
    SCORE_UMBRAL_ALERTA, SCORE_UMBRAL_PRINCIPAL, SCORE_UMBRAL_SECUNDARIO,
    HORARIO_COMPLETO_INICIO, HORARIO_COMPLETO_FIN, DIAS_ACTIVOS, TIMEZONE,
)
from src.scrapers.national import get_scrapers_nacionales
from src.scrapers.international import get_scrapers_internacionales
from src.scoring.relevance_scorer import (
    calcular_score, categorizar, score_a_relevancia, calcular_activos_afectados
)
from src.formatters.news_formatter import formatear_articulo, formatear_tweet
from src.notifications.notifier import notificar, marcar_notificado, marcar_tweet_notificado
from src.database.db import get_session
from src.database.models import Articulo, Seccion, Tweet

AR_TZ = pytz.timezone(TIMEZONE)


def _es_horario_completo() -> bool:
    now = datetime.now(AR_TZ)
    return (
        now.weekday() in DIAS_ACTIVOS
        and HORARIO_COMPLETO_INICIO <= now.hour < HORARIO_COMPLETO_FIN
    )


def _guardar_articulo(art_data, seccion: Seccion) -> Articulo | None:
    """Persiste un ArticuloData en la DB con scoring y categorización"""
    score     = calcular_score(art_data.titulo, art_data.resumen, art_data.fuente, art_data.es_alerta)
    categoria = categorizar(art_data.titulo, art_data.resumen)
    relevancia = score_a_relevancia(score)
    activos   = calcular_activos_afectados(art_data.titulo, art_data.resumen)

    # Verificar duplicado antes de insertar (evita error en DB)
    with get_session() as db:
        existe = db.query(Articulo).filter(Articulo.hash_id == art_data.hash_id).first()
        if existe:
            return None

    art = Articulo(
        hash_id           = art_data.hash_id,
        titulo            = art_data.titulo,
        resumen           = art_data.resumen,
        url               = art_data.url,
        fuente            = art_data.fuente,
        seccion           = seccion,
        categoria         = categoria,
        relevancia        = relevancia,
        score             = score,
        activos_afectados = json.dumps(activos, ensure_ascii=False),
        es_alerta         = art_data.es_alerta or score >= SCORE_UMBRAL_ALERTA,
        publicado_en      = art_data.publicado_en,
    )

    with get_session() as db:
        db.add(art)
        db.flush()
        db.expunge(art)

    return art


# ── Job: Alertas (cada 60 segundos) ──────────────────────────────────────

def job_alertas():
    """Busca artículos marcados como alerta en todos los portales"""
    logger.debug("Ejecutando job_alertas")

    scrapers = get_scrapers_nacionales() + get_scrapers_internacionales()
    for scraper in scrapers:
        articulos = scraper.ejecutar()
        for art_data in articulos:
            if not (art_data.es_alerta):
                continue
            seccion = Seccion.NACIONAL if art_data.fuente in (
                "ambito", "cronista", "clarin", "lanacion"
            ) else Seccion.INTERNACIONAL

            art = _guardar_articulo(art_data, seccion)
            if art and art.score >= SCORE_UMBRAL_ALERTA:
                art.es_alerta = True
                texto = formatear_articulo(art)
                notificar(texto, referencia=f"articulo:{art.hash_id}")
                marcar_notificado(art)


# ── Job: Noticias regulares (cada 5 minutos) ──────────────────────────────

def job_noticias_nacionales():
    if not _es_horario_completo():
        return
    logger.debug("Ejecutando job_noticias_nacionales")

    for scraper in get_scrapers_nacionales():
        for art_data in scraper.ejecutar():
            if art_data.es_alerta:
                continue  # ya manejado por job_alertas
            art = _guardar_articulo(art_data, Seccion.NACIONAL)
            if art and art.score >= SCORE_UMBRAL_PRINCIPAL:
                texto = formatear_articulo(art)
                notificar(texto, referencia=f"articulo:{art.hash_id}")
                marcar_notificado(art)


def job_noticias_internacionales():
    if not _es_horario_completo():
        return
    logger.debug("Ejecutando job_noticias_internacionales")

    for scraper in get_scrapers_internacionales():
        for art_data in scraper.ejecutar():
            art = _guardar_articulo(art_data, Seccion.INTERNACIONAL)
            if art and art.score >= SCORE_UMBRAL_PRINCIPAL:
                texto = formatear_articulo(art)
                notificar(texto, referencia=f"articulo:{art.hash_id}")
                marcar_notificado(art)


# ── Job: Twitter (cada 2 minutos) ─────────────────────────────────────────

def job_twitter():
    logger.debug("Ejecutando job_twitter")

    from src.twitter.monitor import obtener_tweets_nuevos
    tweets = obtener_tweets_nuevos()
    for tweet in tweets:
        texto = formatear_tweet(tweet)
        notificar(texto, referencia=f"tweet:{tweet.tweet_id}")
        marcar_tweet_notificado(tweet)
