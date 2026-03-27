# Bot Noticias — Monitor Económico-Financiero Argentina

Bot de monitoreo de noticias económico-financieras para Argentina.
Combina scraping de RSS con monitoreo de Twitter/X y muestra todo en un dashboard web local.

## Stack

- **Python 3.11+** — APScheduler, SQLAlchemy, feedparser, Loguru
- **Base de datos** — SQLite local (`data/bot_noticias.db`)
- **Notificaciones** — Dashboard web + Telegram (opcional)
- **Twitter/X** — Nitter RSS (sin credenciales de API)

---

## Arranque rápido

**Terminal 1 — el bot (recolecta noticias):**
```bash
cd G:\Federico\Purebas\Bot_noticias
venv\Scripts\activate
python main.py
```

**Terminal 2 — el dashboard (para verlas):**
```bash
venv\Scripts\activate
python dashboard.py
```

Luego abrir el browser en: **http://localhost:5000**

---

## Dashboard

Dos paneles en tiempo real (auto-refresh cada 30 segundos):

| Panel izquierdo | Panel derecho |
|---|---|
| 🐦 Twitter/X | 📰 Noticias |
| Solo tweets ALTA/MEDIA relevancia | Solo noticias ALTA/MEDIA + alertas |
| Cuentas prioritarias primero (⭐) | Sin cotización diaria rutinaria |
| Milei, Caputo, Bausili destacados | Prioriza entrevistas y análisis |

- **Horario mostrado:** Argentina (UTC-3), con etiqueta `(AR)`
- **Score:** se muestra como **X/5** (5 = más alto / URGENTE)

---

## Cuentas monitoreadas (Twitter)

### Cuentas prioritarias ⭐ (boost automático de score)
| Cuenta | Rol |
|---|---|
| @jmilei | Presidente |
| @LuisCaputoAR | Ministro de Economía |
| @Kicker0024 | Presidente BCRA (Santiago Bausili) |
| @SecScottBessent | Secretario del Tesoro EEUU |
| @realDonaldTrump | Presidente EEUU |
| @KGeorgieva | Directora FMI |
| @IMFNews | FMI institucional |

### Filtros especiales por cuenta
| Cuenta | Filtro |
|---|---|
| @KGeorgieva | Solo si menciona: argentina, milei, caputo, buenos aires |
| @IMFNews | Igual + acepta: weo, world economic outlook |

### Periodistas y analistas
@flordonovanok (Donovan/La Nación), @SebastianMaril, @MartinGRozada,
@franaldaya, @pablowende (Infobae), @robcachanosky, @mtetaz

### Otros funcionarios
@Felii_N, @JoseLuisDazaAR, @pabloquirno, @FedericoFuriase,
@MinEconomia_AR, @BancoCentral_AR, @fedesturze, @VauthierMartin,
@TrumpDailyPosts, @WorldBank

---

## Fuentes de noticias

| Fuente | Estado | Método |
|---|---|---|
| Ámbito Financiero | ✅ Activo | RSS directo |
| Clarín | ✅ Activo | RSS directo |
| WSJ | ✅ Activo | RSS directo |
| NYT | ✅ Activo | RSS directo |
| Bloomberg | ✅ Activo | RSS directo (markets, economics, politics) |
| Reuters | ✅ Activo | Yahoo Finance RSS |
| Financial Times | ❌ Requiere suscripción | — |
| El Cronista | ⚠️ URLs RSS rotas | pendiente fix |
| La Nación | ⚠️ URLs RSS rotas | pendiente fix |

---

## Sistema de scoring (interno 0-10, display 1-5)

| Display | Score interno | Relevancia | Acción |
|---|---|---|---|
| 5/5 | 8-10 | URGENTE | Badge rojo parpadeante, notificación inmediata |
| 4/5 | 6-7 | ALTA | Naranja, aparece en dashboard |
| 3/5 | 4-5 | MEDIA | Amarillo, aparece en dashboard |
| 2/5 | 2-3 | MEDIA | Aparece en dashboard |
| 1/5 | 0-1 | BAJA | Descartado (no aparece) |

### Qué sube el score
- Keywords económicos por categoría (Dólar, Bonos, Acciones, Tasas, BCRA, Gobierno, Inflación, Commodities)
- Keywords de EEUU: Fed, rate hike/cut, tariffs, GDP, jobs report, trade war, etc.
- Declaraciones/entrevistas de funcionarios (+2 pts)
- Mención de periodistas relevantes (Donovan, Wende, etc.) (+2 pts)
- Keywords de alto impacto: default, devaluación, crash, recession, government shutdown (+1.5 pts c/u)
- Cuenta Twitter prioritaria con contenido económico (+3 pts)

### Qué se filtra (score = 0)
- Cotización diaria rutinaria ("A cuánto está el dólar hoy", etc.)
- Deportes, farándula, entretenimiento, horóscopo
- Finanzas personales / consumo / lifestyle

---

## Configuración opcional (`.env`)

```env
# Telegram (opcional — si no se configura, solo usa el dashboard)
TELEGRAM_BOT_TOKEN=tu_token_aqui
TELEGRAM_CHAT_ID=tu_chat_id_aqui

# Base de datos (por defecto SQLite local)
# DATABASE_URL=postgresql://user:pass@host/dbname

# Logging
LOG_LEVEL=INFO
```

---

## Estructura del proyecto

```
Bot_noticias/
├── main.py                        # Scheduler principal
├── dashboard.py                   # Dashboard web local (puerto 5000)
├── config/
│   ├── settings.py                # Configuración central
│   └── accounts_config.yaml       # Cuentas Twitter monitoreadas
├── src/
│   ├── scrapers/
│   │   ├── base_scraper.py        # Rate limiting, UA rotation, dedup
│   │   ├── national.py            # Ámbito, Clarín
│   │   └── international.py       # WSJ, NYT, Bloomberg, Reuters, FT
│   ├── scoring/
│   │   └── relevance_scorer.py    # Score 0-10, filtros, categorías
│   ├── twitter/
│   │   └── monitor.py             # Nitter RSS, filtros por cuenta
│   ├── formatters/
│   │   └── news_formatter.py      # Formato de salida
│   ├── notifications/
│   │   └── notifier.py            # Consola + Telegram
│   ├── scheduler/
│   │   └── jobs.py                # Definición de jobs
│   └── database/
│       ├── models.py              # Modelos SQLAlchemy (Relevancia: URGENTE/ALTA/MEDIA/BAJA)
│       └── db.py                  # Sesiones y init_db
├── data/
│   └── bot_noticias.db            # Base de datos SQLite
├── logs/                          # Logs diarios (rotación automática)
└── requirements.txt
```

---

## Pendientes

1. **Telegram** — configurar `TELEGRAM_BOT_TOKEN` + `TELEGRAM_CHAT_ID` en `.env`
2. **Cronista / La Nación** — buscar URLs RSS actualizadas
3. **Liliana Franco Twitter** — verificar handle correcto y agregar a `accounts_config.yaml`
4. **Calibrar umbrales** — ajustar `SCORE_UMBRAL_PRINCIPAL` con datos reales
5. **Instancias Nitter** — verificar que sigan activas (pueden caerse)

---

## Changelog

### 2026-03-27
- Bloomberg agregado: RSS directo (markets, economics, politics) — 90 artículos/ciclo
- Reuters reactivado: via Yahoo Finance RSS (feeds oficiales de Reuters deprecados)
- Horario en dashboard cambiado a Argentina UTC-3 (header + fechas de cada card)
- Score rediseñado: display 1-5 (internamente sigue siendo 0-10)
- Nivel URGENTE agregado al enum Relevancia (badge rojo parpadeante para score ≥ 8)
- Filtros por cuenta Twitter: KGeorgieva y IMFNews solo muestran posts sobre Argentina/Milei/Caputo + WEO para IMFNews
- Keywords de EEUU ampliados en scorer y monitor: Fed, tariffs, GDP, jobs report, trade war, etc.
- Trump y Bessent: ahora capturan noticias de EEUU además de Argentina

### 2026-03-26
- Dashboard rediseñado: dos paneles (Twitter | Noticias), tema oscuro, responsive
- Twitter: cuentas prioritarias (Milei, Caputo, Bausili) con boost automático de score +3
- Scorer: filtro de noticias de cotización diaria rutinaria (30+ patrones)
- Scorer: boost +2 para artículos con periodistas relevantes (Donovan, Wende, etc.)
- Scorer: boost +2 para declaraciones/entrevistas de funcionarios
- accounts_config.yaml: nuevos periodistas (@pablowende, @robcachanosky, @mtetaz)
- Dashboard muestra solo tweets/noticias ALTA o MEDIA relevancia
