"""
Formateadores de salida para artículos y tweets.
Produce el texto final que se envía por Telegram o se imprime en consola.
"""
import json
from datetime import datetime
import pytz

from src.database.models import Articulo, Tweet, Seccion, Categoria

AR_TZ = pytz.timezone("America/Argentina/Buenos_Aires")

EMOJI_CATEGORIA = {
    "Dólar":       "💵",
    "Bonos":       "📊",
    "Acciones":    "📈",
    "Tasas":       "📋",
    "BCRA":        "🏦",
    "Gobierno":    "🏛️",
    "Inflación":   "📉",
    "Commodities": "🌾",
    "General":     "📰",
}

NOMBRE_FUENTE = {
    "ambito":   "Ámbito Financiero",
    "cronista": "El Cronista",
    "clarin":   "Clarín",
    "lanacion": "La Nación",
    "reuters":  "Reuters",
    "ft":       "Financial Times",
    "wsj":      "Wall Street Journal",
    "nyt":      "New York Times",
    "bloomberg": "Bloomberg",
}


def _hora_ar(dt: datetime) -> str:
    if dt.tzinfo is None:
        dt = pytz.utc.localize(dt)
    return dt.astimezone(AR_TZ).strftime("%H:%M")


def formatear_alerta(art: Articulo) -> str:
    fuente  = NOMBRE_FUENTE.get(art.fuente, art.fuente.upper())
    hora    = _hora_ar(art.publicado_en or art.detectado_en)
    activos = json.loads(art.activos_afectados or "[]")
    activos_str = " | ".join(activos) if activos else "—"
    titulo  = art.titulo.upper()[:120]

    return (
        f"🚨 [ALERTA] — {fuente} — {hora}\n"
        f"━━━━━━━━━━━━━━━━━━━━━━━━\n"
        f"📌 TÍTULO: {titulo}\n"
        f"📋 RESUMEN: {art.resumen or 'Sin resumen disponible.'}\n"
        f"📊 ACTIVOS AFECTADOS: {activos_str}\n"
        f"🔗 FUENTE: {art.url}"
    )


def formatear_noticia_nacional(art: Articulo) -> str:
    fuente   = NOMBRE_FUENTE.get(art.fuente, art.fuente.upper())
    hora     = _hora_ar(art.publicado_en or art.detectado_en)
    emoji    = EMOJI_CATEGORIA.get(art.categoria, "📰")
    titulo   = art.titulo[:140]
    rel_str  = art.relevancia or "—"

    return (
        f"📰 {emoji} — {fuente} — {hora}\n"
        f"━━━━━━━━━━━━━━━━━━━━━━━━\n"
        f"📌 TÍTULO: {titulo}\n"
        f"📋 RESUMEN: {art.resumen or 'Sin resumen disponible.'}\n"
        f"📊 RELEVANCIA PARA MERCADOS: {rel_str}\n"
        f"🏷️ CATEGORÍA: {art.categoria or '—'}\n"
        f"🔗 FUENTE: {art.url}"
    )


def formatear_noticia_internacional(art: Articulo) -> str:
    fuente  = NOMBRE_FUENTE.get(art.fuente, art.fuente.upper())
    hora    = _hora_ar(art.publicado_en or art.detectado_en)
    titulo  = art.titulo[:140]

    # impacto local basado en activos_afectados
    activos = json.loads(art.activos_afectados or "[]")
    impacto = ", ".join(activos) if activos else "Sin impacto local directo identificado"

    return (
        f"🌍 {fuente} — {hora}\n"
        f"━━━━━━━━━━━━━━━━━━━━━━━━\n"
        f"📌 TÍTULO: {titulo}\n"
        f"📋 RESUMEN: {art.resumen or 'Sin resumen disponible.'}\n"
        f"📊 IMPACTO LOCAL ESTIMADO: {impacto}\n"
        f"🔗 FUENTE: {art.url}"
    )


def formatear_tweet(tweet: Tweet) -> str:
    hora    = _hora_ar(tweet.publicado_en or tweet.detectado_en)
    rel_str = tweet.relevancia or "—"

    return (
        f"🐦 @{tweet.usuario} — {hora}\n"
        f"━━━━━━━━━━━━━━━━━━━━━━━━\n"
        f"💬 TWEET: {tweet.texto}\n"
        f"📋 CONTEXTO: {tweet.contexto or '—'}\n"
        f"📊 RELEVANCIA MERCADOS: {rel_str}\n"
        f"🔗 LINK: {tweet.url or '—'}"
    )


def formatear_articulo(art: Articulo) -> str:
    """Router: elige el formateador correcto según la sección"""
    if art.es_alerta:
        return formatear_alerta(art)
    elif art.seccion == Seccion.INTERNACIONAL:
        return formatear_noticia_internacional(art)
    else:
        return formatear_noticia_nacional(art)
