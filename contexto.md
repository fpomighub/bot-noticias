# Bot Noticias — Contexto del Proyecto

## Descripción general

Bot de monitoreo de noticias financieras y económicas para Argentina.
Agrega noticias de portales nacionales e internacionales, monitorea Twitter/X,
aplica scoring de relevancia y muestra todo en un dashboard web local.

---

## Estado actual del proyecto (2026-03-27)

| Componente | Estado |
|---|---|
| Estructura base del proyecto | ✅ Completa |
| Base de datos (SQLite) | ✅ Implementada con SQLAlchemy |
| Scrapers nacionales (RSS) | ⚠️ Ámbito ✅, Clarín ✅ — Cronista ❌, La Nación ❌ (URLs RSS caídas) |
| Scrapers internacionales (RSS) | ✅ WSJ ✅, NYT ✅, Bloomberg ✅, Reuters ✅ (Yahoo Finance) — FT ❌ (suscripción) |
| Motor de scoring de relevancia | ✅ Score interno 0-10, display 1-5, nivel URGENTE |
| Formateadores de output | ✅ Alertas / Nacional / Internacional / Twitter |
| Sistema de notificaciones | ✅ Consola activa + Telegram (si configurado) |
| Scheduler (APScheduler) | ✅ Alertas 60s / Noticias 5min / Twitter 2min |
| Monitor Twitter/X | ✅ Nitter RSS (sin credenciales) + filtros por cuenta |
| Dashboard web | ✅ Puerto 5000, tema oscuro, auto-refresh 30s, horario AR |
| Notificaciones Telegram | ⏳ Pendiente — esperando BOT_TOKEN y CHAT_ID |

---

## Arquitectura

```
Bot_noticias/
├── main.py                         # Punto de entrada, scheduler
├── dashboard.py                    # Dashboard web (puerto 5000)
├── requirements.txt
├── contexto.md                     # Este archivo
├── config/
│   ├── settings.py                 # Config central (lee .env)
│   └── accounts_config.yaml        # Cuentas Twitter monitoreadas
├── src/
│   ├── database/
│   │   ├── models.py               # Tablas: Articulo, Tweet, LogNotificacion
│   │   └── db.py                   # Conexión SQLAlchemy + get_session()
│   ├── scrapers/
│   │   ├── base_scraper.py         # Base: rate limiting, UA rotation, dedup
│   │   ├── national.py             # Scrapers portales argentinos (RSS)
│   │   └── international.py        # WSJ, NYT, Bloomberg, Reuters, FT
│   ├── scoring/
│   │   └── relevance_scorer.py     # Score 0-10, categorización, activos afectados
│   ├── formatters/
│   │   └── news_formatter.py       # Formatos de output para cada sección
│   ├── notifications/
│   │   └── notifier.py             # Envío por consola + Telegram
│   ├── twitter/
│   │   └── monitor.py              # Monitor Twitter/X (Nitter RSS + filtros)
│   └── scheduler/
│       └── jobs.py                 # Definición de todos los jobs
├── data/
│   └── bot_noticias.db             # SQLite (se crea automáticamente)
└── logs/
    └── bot_YYYY-MM-DD.log          # Logs rotativos diarios
```

---

## Base de datos

**Motor:** SQLite (`data/bot_noticias.db`). Sin configuración extra. Migrable a PostgreSQL cambiando `DATABASE_URL` en `.env`.

**Tablas:**
- `articulos` — artículos de todos los portales con score, categoría, relevancia
- `tweets` — tweets de cuentas monitoreadas
- `log_notificaciones` — auditoría de notificaciones enviadas

**Enum Relevancia:** `URGENTE` / `ALTA` / `MEDIA` / `BAJA`

---

## Fuentes de noticias

| Fuente | Estado | Método RSS |
|---|---|---|
| Ámbito Financiero | ✅ | RSS directo (economia, finanzas, mercados) |
| Clarín | ✅ | RSS directo (economia, negocios) |
| WSJ | ✅ | RSS directo (markets, world news) |
| NYT | ✅ | RSS directo (business, economy) |
| Bloomberg | ✅ | RSS directo (markets, economics, politics) |
| Reuters | ✅ | Yahoo Finance RSS (feeds oficiales deprecados) |
| Financial Times | ❌ | Requiere suscripción |
| El Cronista | ❌ | URLs RSS caídas — pendiente fix |
| La Nación | ❌ | URLs RSS caídas — pendiente fix |

---

## Sistema de scoring

**Score interno:** 0.0 – 10.0
**Display en dashboard:** 1/5 a 5/5

| Score interno | Display | Relevancia | Acción |
|---|---|---|---|
| ≥ 8 | 5/5 | URGENTE | Badge rojo parpadeante, notificación inmediata |
| ≥ 6 | 4/5 | ALTA | Naranja, aparece en dashboard |
| ≥ 4 | 3/5 | MEDIA | Amarillo, aparece en dashboard |
| ≥ 2 | 2/5 | MEDIA | Aparece en dashboard |
| < 2 | 1/5 | BAJA | Descartado |

**Qué suma score:**
- Keywords por categoría: Dólar, Bonos, Acciones, Tasas, BCRA, Gobierno, Inflación, Commodities (hasta 2.5 pts c/u)
- Keywords EEUU ampliados: Fed/FOMC, rate hike/cut, tariffs, GDP, jobs report, trade war, nonfarm payroll, PCE, etc.
- Keywords de alto impacto: crisis, default, crash, recession, trade war, government shutdown, bank failure (+1.5 pts c/u)
- Portal marcó como alerta (+3 pts)
- Periodista relevante en el texto (+2 pts): Donovan, Wende, Maril, Rozada, Cachanosky, Tetaz, etc.
- Declaración/entrevista de funcionario (+2 pts)
- Cuenta prioritaria Twitter con contenido económico (+3 pts)
- Multiplicador por fuente: Bloomberg/Reuters/FT = ×1.1, WSJ = ×1.05, NYT = ×0.95, Clarín = ×0.85

**Qué filtra a score 0:**
- Cotización diaria rutinaria (30+ patrones: "a cuánto está el dólar hoy", etc.)
- Deportes, farándula, entretenimiento, horóscopo
- Finanzas personales / lifestyle / consumo

---

## Monitor Twitter/X

**Sin credenciales.** Usa Nitter RSS (frontend alternativo de Twitter/X).

**Cuentas prioritarias** (boost +3 si tienen contenido económico):
- @jmilei, @LuisCaputoAR, @Kicker0024
- @SecScottBessent, @realDonaldTrump
- @KGeorgieva, @IMFNews

**Filtros obligatorios por cuenta** (tweet descartado si no menciona ninguno):
- `KGeorgieva` → argentina, milei, caputo, buenos aires
- `IMFNews` → argentina, milei, caputo, buenos aires, weo, world economic outlook

**Keywords económicos mínimos** para pasar el filtro base (incluye términos de EEUU):
market, rate, tariff, trade, treasury, fed, federal reserve, gdp, economy, jobs, stocks, s&p, nasdaq, dow, recession, deficit, tax, debt ceiling, etc.

**Instancias Nitter** (con fallback automático):
- nitter.net (principal)
- nitter.poast.org
- nitter.privacydev.net
- nitter.catsarch.com
- nitter.rawbit.ninja

---

## Dashboard

- **URL:** http://localhost:5000
- **Auto-refresh:** cada 30 segundos
- **Horario:** Argentina UTC-3 (header y fechas de cada card)
- **Dos paneles:** Twitter/X (izquierda) | Noticias (derecha)
- **Score:** display 1-5 en cada card
- **Badges:** URGENTE (rojo parpadeante) / ALTA (naranja) / MEDIA (amarillo) / BAJA (gris)
- **Cuentas prioritarias:** aparecen primero con tag ⭐
- **Visualización alternativa:** extensión "SQLite Viewer" en VS Code para explorar la DB directamente

---

## Horario de operación

- **Modo completo** (noticias regulares): todos los días, 07:00–23:00 hora Argentina
- **Modo reducido** (solo alertas): fuera de ese horario
- Configurable en `config/settings.py`: `HORARIO_COMPLETO_INICIO`, `HORARIO_COMPLETO_FIN`, `DIAS_ACTIVOS`

---

## Configuración Telegram (pendiente)

1. Crear bot con @BotFather → obtener `TELEGRAM_BOT_TOKEN`
2. Iniciar conversación con el bot → usar @userinfobot para `TELEGRAM_CHAT_ID`
3. Completar ambos en `.env`
4. Sin configurar → notificaciones solo por consola y dashboard

---

## Pendientes (por impacto)

1. **Telegram** — configurar `TELEGRAM_BOT_TOKEN` + `TELEGRAM_CHAT_ID` en `.env`
2. **Cronista / La Nación** — buscar URLs RSS actualizadas
3. **Liliana Franco** — verificar handle de Twitter y agregar a `accounts_config.yaml`
4. **Calibrar umbrales** — ajustar `SCORE_UMBRAL_PRINCIPAL` en `config/settings.py` con datos reales
5. **Instancias Nitter** — verificar que sigan activas (pueden caerse)

---

## Decisiones técnicas

| Decisión | Razón |
|---|---|
| SQLite en lugar de PostgreSQL | Sin configuración extra. Migración trivial cambiando DATABASE_URL |
| RSS en lugar de scraping HTML | Más robusto, respeta ToS, menos frágil a cambios de UI |
| APScheduler blocking | Simple, sin dependencias de Redis/Celery para un bot single-instance |
| Nitter RSS en lugar de API Twitter | API oficial requiere pago; Nitter funciona sin credenciales |
| Score interno 0-10 + display 1-5 | Mantiene precisión interna con UX más legible |
| Yahoo Finance para Reuters | Feeds oficiales de Reuters completamente deprecados |
| Loguru en lugar de logging estándar | Output más claro, rotación automática, zero-config |

---

## Changelog

### 2026-03-27
- Bloomberg agregado (RSS directo: markets, economics, politics)
- Reuters reactivado via Yahoo Finance RSS
- Dashboard: horario Argentina UTC-3 en header y fechas
- Score: display 1-5 (internamente 0-10), nivel URGENTE con badge parpadeante
- Filtros Twitter: KGeorgieva y IMFNews solo muestran posts sobre Argentina/Milei/Caputo + WEO para IMFNews
- Keywords EEUU ampliados en scorer y monitor (Fed, tariffs, GDP, jobs, etc.)
- Trump y Bessent capturan noticias de EEUU además de Argentina

### 2026-03-26
- Dashboard rediseñado: dos paneles (Twitter | Noticias), tema oscuro, responsive
- Cuentas prioritarias con boost +3 de score
- Filtro de cotización diaria rutinaria (30+ patrones)
- Boost +2 para periodistas relevantes y declaraciones de funcionarios
- Nuevos periodistas en accounts_config.yaml: @pablowende, @robcachanosky, @mtetaz
