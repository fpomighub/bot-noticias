"""
Modelos SQLAlchemy — tablas de la base de datos
"""
from datetime import datetime
from sqlalchemy import Column, Integer, String, Text, Float, DateTime, Boolean, Enum
from sqlalchemy.orm import DeclarativeBase
import enum


class Base(DeclarativeBase):
    pass


class Seccion(str, enum.Enum):
    ALERTA      = "alerta"
    NACIONAL    = "nacional"
    INTERNACIONAL = "internacional"
    TWITTER     = "twitter"


class Relevancia(str, enum.Enum):
    URGENTE = "URGENTE"
    ALTA    = "ALTA"
    MEDIA   = "MEDIA"
    BAJA    = "BAJA"


class Categoria(str, enum.Enum):
    DOLAR      = "Dólar"
    BONOS      = "Bonos"
    ACCIONES   = "Acciones"
    TASAS      = "Tasas"
    BCRA       = "BCRA"
    GOBIERNO   = "Gobierno"
    INFLACION  = "Inflación"
    COMMODITIES = "Commodities"
    GENERAL    = "General"


class Articulo(Base):
    """Artículos de portales de noticias (nacionales e internacionales)"""
    __tablename__ = "articulos"

    id              = Column(Integer, primary_key=True, autoincrement=True)
    hash_id         = Column(String(32), unique=True, nullable=False, index=True)  # MD5(titulo+fecha)
    titulo          = Column(String(500), nullable=False)
    resumen         = Column(Text)
    url             = Column(String(1000), nullable=False)
    fuente          = Column(String(100), nullable=False)          # "ambito", "cronista", etc.
    seccion         = Column(Enum(Seccion), nullable=False)
    categoria       = Column(Enum(Categoria), default=Categoria.GENERAL)
    relevancia      = Column(Enum(Relevancia))
    score           = Column(Float, default=0.0)
    activos_afectados = Column(Text)                               # JSON list como string
    es_alerta       = Column(Boolean, default=False)
    publicado_en    = Column(DateTime)                             # fecha del artículo original
    detectado_en    = Column(DateTime, default=datetime.utcnow)    # cuando lo detectó el bot
    notificado      = Column(Boolean, default=False)
    notificado_en   = Column(DateTime)


class Tweet(Base):
    """Tweets de las cuentas monitoreadas"""
    __tablename__ = "tweets"

    id              = Column(Integer, primary_key=True, autoincrement=True)
    tweet_id        = Column(String(50), unique=True, nullable=False, index=True)
    usuario         = Column(String(100), nullable=False)
    texto           = Column(Text, nullable=False)
    url             = Column(String(500))
    score           = Column(Float, default=0.0)
    relevancia      = Column(Enum(Relevancia))
    contexto        = Column(Text)                                 # explicación generada por el bot
    publicado_en    = Column(DateTime)
    detectado_en    = Column(DateTime, default=datetime.utcnow)
    notificado      = Column(Boolean, default=False)
    notificado_en   = Column(DateTime)


class LogNotificacion(Base):
    """Registro de auditoría de notificaciones enviadas"""
    __tablename__ = "log_notificaciones"

    id          = Column(Integer, primary_key=True, autoincrement=True)
    tipo        = Column(String(50))           # "telegram", "console", "log"
    referencia  = Column(String(100))          # articulo_id o tweet_id
    exito       = Column(Boolean, default=True)
    error_msg   = Column(Text)
    enviado_en  = Column(DateTime, default=datetime.utcnow)
