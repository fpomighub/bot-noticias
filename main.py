"""
Bot Noticias — Punto de entrada principal
Ejecutar con: python main.py
"""
import sys
import io
from pathlib import Path

# Fix encoding en consola Windows (cp1252 no soporta emojis/UTF-8)
if hasattr(sys.stdout, 'buffer'):
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
if hasattr(sys.stderr, 'buffer'):
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

# Asegurar que el root del proyecto esté en el PYTHONPATH
sys.path.insert(0, str(Path(__file__).parent))

from loguru import logger
from apscheduler.schedulers.blocking import BlockingScheduler
from apscheduler.triggers.interval import IntervalTrigger

from config.settings import (
    LOGS_DIR, LOG_LEVEL,
    INTERVAL_ALERTAS_SEG, INTERVAL_NOTICIAS_MIN, INTERVAL_TWITTER_SEG,
    TWITTER_ENABLED, TELEGRAM_ENABLED,
)
from src.database.db import init_db
from src.scheduler.jobs import (
    job_alertas,
    job_noticias_nacionales,
    job_noticias_internacionales,
    job_twitter,
)


def configurar_logging():
    LOGS_DIR.mkdir(exist_ok=True)
    logger.remove()
    logger.add(sys.stdout, level=LOG_LEVEL, colorize=True,
               format="<green>{time:HH:mm:ss}</green> | <level>{level: <8}</level> | {message}")
    logger.add(
        LOGS_DIR / "bot_{time:YYYY-MM-DD}.log",
        rotation="00:00",    # nuevo archivo cada día
        retention="30 days",
        level="DEBUG",
        encoding="utf-8",
    )


def mostrar_estado_inicio():
    logger.info("=" * 50)
    logger.info("  BOT NOTICIAS — Iniciando...")
    logger.info("=" * 50)
    logger.info("  Twitter/X:  ✅ Activo (Nitter RSS — sin credenciales)")
    logger.info(f"  Telegram:   {'✅ Activo' if TELEGRAM_ENABLED else '⚠️  Sin credenciales (solo consola)'}")
    logger.info(f"  Alertas:    cada {INTERVAL_ALERTAS_SEG}s")
    logger.info(f"  Noticias:   cada {INTERVAL_NOTICIAS_MIN} min")
    if TWITTER_ENABLED:
        logger.info(f"  Twitter:    cada {INTERVAL_TWITTER_SEG}s")
    logger.info("=" * 50)


def main():
    configurar_logging()
    init_db()
    mostrar_estado_inicio()

    scheduler = BlockingScheduler(timezone="America/Argentina/Buenos_Aires")

    # Job alertas: cada 60 segundos (siempre activo, 24/7)
    scheduler.add_job(
        job_alertas,
        trigger=IntervalTrigger(seconds=INTERVAL_ALERTAS_SEG),
        id="alertas",
        name="Monitoreo de Alertas",
        replace_existing=True,
        misfire_grace_time=30,
    )

    # Job noticias nacionales: cada 5 minutos
    scheduler.add_job(
        job_noticias_nacionales,
        trigger=IntervalTrigger(minutes=INTERVAL_NOTICIAS_MIN),
        id="nacionales",
        name="Noticias Nacionales",
        replace_existing=True,
        misfire_grace_time=60,
    )

    # Job noticias internacionales: cada 5 minutos (offset 2.5 min para no solapar)
    scheduler.add_job(
        job_noticias_internacionales,
        trigger=IntervalTrigger(minutes=INTERVAL_NOTICIAS_MIN, start_date="2000-01-01 00:02:30"),
        id="internacionales",
        name="Noticias Internacionales",
        replace_existing=True,
        misfire_grace_time=60,
    )

    # Job Twitter: cada 2 minutos via Nitter RSS (sin credenciales)
    scheduler.add_job(
        job_twitter,
        trigger=IntervalTrigger(seconds=INTERVAL_TWITTER_SEG),
        id="twitter",
        name="Monitor Twitter/X (Nitter)",
        replace_existing=True,
        misfire_grace_time=30,
    )

    logger.info("Scheduler iniciado. Presionar Ctrl+C para detener.\n")

    try:
        # Ejecutar los jobs inmediatamente al iniciar (no esperar el primer intervalo)
        job_alertas()
        job_noticias_nacionales()
        job_noticias_internacionales()

        scheduler.start()
    except (KeyboardInterrupt, SystemExit):
        logger.info("Bot detenido por el usuario.")
        scheduler.shutdown(wait=False)


if __name__ == "__main__":
    main()
