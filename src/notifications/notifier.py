"""
Sistema de notificaciones.
Canales disponibles: consola (siempre activo), Telegram (si está configurado).
Fácilmente extensible para agregar Slack, email, etc.
"""
import asyncio
from datetime import datetime
from loguru import logger

from config.settings import TELEGRAM_ENABLED, TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID
from src.database.db import get_session
from src.database.models import Articulo, Tweet, LogNotificacion


# ── Telegram ──────────────────────────────────────────────────────────────

async def _enviar_telegram(texto: str) -> bool:
    if not TELEGRAM_ENABLED:
        return False
    try:
        from telegram import Bot
        bot = Bot(token=TELEGRAM_BOT_TOKEN)
        # Telegram tiene límite de 4096 chars por mensaje
        for chunk in [texto[i:i+4096] for i in range(0, len(texto), 4096)]:
            await bot.send_message(
                chat_id=TELEGRAM_CHAT_ID,
                text=chunk,
                parse_mode="HTML",
                disable_web_page_preview=True,
            )
        return True
    except Exception as e:
        logger.error(f"Error enviando Telegram: {e}")
        return False


# ── Consola ───────────────────────────────────────────────────────────────

def _imprimir_consola(texto: str):
    separador = "=" * 50
    print(f"\n{separador}\n{texto}\n{separador}")


# ── Registro de auditoría ─────────────────────────────────────────────────

def _registrar_log(tipo: str, referencia: str, exito: bool, error: str = ""):
    with get_session() as db:
        db.add(LogNotificacion(
            tipo=tipo,
            referencia=referencia,
            exito=exito,
            error_msg=error,
        ))


# ── Interfaz pública ──────────────────────────────────────────────────────

def notificar(texto: str, referencia: str = ""):
    """
    Envía la notificación por todos los canales configurados.
    Siempre imprime en consola. Telegram es opcional.
    """
    _imprimir_consola(texto)
    _registrar_log("console", referencia, True)

    if TELEGRAM_ENABLED:
        try:
            loop = asyncio.get_event_loop()
            if loop.is_closed():
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)
            exito = loop.run_until_complete(_enviar_telegram(texto))
            _registrar_log("telegram", referencia, exito)
        except Exception as e:
            logger.error(f"Error en canal Telegram: {e}")
            _registrar_log("telegram", referencia, False, str(e))


def marcar_notificado(articulo: Articulo):
    with get_session() as db:
        art = db.get(Articulo, articulo.id)
        if art:
            art.notificado    = True
            art.notificado_en = datetime.utcnow()


def marcar_tweet_notificado(tweet: Tweet):
    with get_session() as db:
        tw = db.get(Tweet, tweet.id)
        if tw:
            tw.notificado    = True
            tw.notificado_en = datetime.utcnow()
