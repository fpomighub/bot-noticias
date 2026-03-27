"""
Configuración central del bot. Lee variables de entorno desde .env
"""
import os
from pathlib import Path
from dotenv import load_dotenv

# Cargar .env desde la raíz del proyecto
ROOT_DIR = Path(__file__).parent.parent
load_dotenv(ROOT_DIR / ".env")

# ── Paths ──────────────────────────────────────────────────────────────────
DATA_DIR = ROOT_DIR / "data"
LOGS_DIR = ROOT_DIR / "logs"
CONFIG_DIR = ROOT_DIR / "config"
ACCOUNTS_CONFIG = CONFIG_DIR / "accounts_config.yaml"

# ── Base de datos ──────────────────────────────────────────────────────────
DATABASE_URL = os.getenv("DATABASE_URL") or f"sqlite:///{DATA_DIR / 'bot_noticias.db'}"

# ── Twitter / X ────────────────────────────────────────────────────────────
TWITTER_BEARER_TOKEN       = os.getenv("TWITTER_BEARER_TOKEN", "")
TWITTER_API_KEY            = os.getenv("TWITTER_API_KEY", "")
TWITTER_API_SECRET         = os.getenv("TWITTER_API_SECRET", "")
TWITTER_ACCESS_TOKEN       = os.getenv("TWITTER_ACCESS_TOKEN", "")
TWITTER_ACCESS_TOKEN_SECRET = os.getenv("TWITTER_ACCESS_TOKEN_SECRET", "")
# Twitter siempre habilitado: usa Nitter RSS (sin credenciales) para cuentas públicas.
# Si en el futuro se agrega TWITTER_BEARER_TOKEN, se puede migrar a la API oficial.
TWITTER_ENABLED = True

# ── Telegram ───────────────────────────────────────────────────────────────
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")
TELEGRAM_CHAT_ID   = os.getenv("TELEGRAM_CHAT_ID", "")
TELEGRAM_ENABLED   = bool(TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID)

# ── General ────────────────────────────────────────────────────────────────
ENV       = os.getenv("ENV", "development")
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
TIMEZONE  = os.getenv("TIMEZONE", "America/Argentina/Buenos_Aires")

# ── Scheduler ─────────────────────────────────────────────────────────────
INTERVAL_ALERTAS_SEG    = 60     # chequeo de alertas: cada 60 segundos
INTERVAL_NOTICIAS_MIN   = 5      # noticias regulares: cada 5 minutos
INTERVAL_TWITTER_SEG    = 120    # twitter polling: cada 2 minutos

# ── Deduplicación ─────────────────────────────────────────────────────────
DEDUP_WINDOW_HORAS = 6           # ventana de deduplicación en horas

# ── Scraping ───────────────────────────────────────────────────────────────
RATE_LIMIT_SEG_POR_DOMINIO = 3   # mínimo segundos entre requests al mismo dominio
MAX_REQUESTS_POR_HORA      = 100
REQUEST_TIMEOUT_SEG        = 15
RETRY_MAX                  = 3
RETRY_BACKOFF_SEG          = [1, 2, 4]  # backoff exponencial

USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
    "Mozilla/5.0 (X11; Linux x86_64; rv:124.0) Gecko/20100101 Firefox/124.0",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:124.0) Gecko/20100101 Firefox/124.0",
]

# ── Horario activo ─────────────────────────────────────────────────────────
HORARIO_COMPLETO_INICIO = 7   # hora (Argentina)
HORARIO_COMPLETO_FIN    = 23  # hora (Argentina)
DIAS_ACTIVOS            = [0, 1, 2, 3, 4, 5, 6]  # todos los días

# ── Scoring ────────────────────────────────────────────────────────────────
SCORE_UMBRAL_ALERTA     = 8
SCORE_UMBRAL_PRINCIPAL  = 6
SCORE_UMBRAL_SECUNDARIO = 4
