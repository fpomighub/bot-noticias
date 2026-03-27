"""
Dashboard web para Bot Noticias.
Sin dependencias extras — usa solo librerías built-in de Python.

Dos paneles:
  - Izquierda: Tweets relevantes (Milei, Caputo, Bausili + periodistas)
  - Derecha:   Noticias (sin cotización diaria rutinaria, priorizando entrevistas y análisis)

Ejecutar con: python dashboard.py
Luego abrir:  http://localhost:5000
"""
import sqlite3
import sys
import io
from pathlib import Path
from http.server import HTTPServer, BaseHTTPRequestHandler
from datetime import datetime, timedelta

# Argentina = UTC-3 (sin DST)
AR_OFFSET = timedelta(hours=-3)

def _utc_to_ar(dt: datetime) -> datetime:
    return dt + AR_OFFSET

# Fix encoding en Windows
if hasattr(sys.stdout, 'buffer'):
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

ROOT_DIR = Path(__file__).parent
DB_PATH  = ROOT_DIR / "data" / "bot_noticias.db"

PORT        = 5000
REFRESH_SEG = 30

# Cuentas que van primero en el panel de Twitter
CUENTAS_PRIORITARIAS = {
    "jmilei", "LuisCaputoAR", "Kicker0024",
    "SecScottBessent", "realDonaldTrump", "KGeorgieva", "IMFNews",
}

RELEVANCIA_STYLE = {
    "URGENTE": "rel-urgente",
    "ALTA":    "rel-alta",
    "MEDIA":   "rel-media",
    "BAJA":    "rel-baja",
}

SECCION_LABEL = {
    "nacional":      ("🇦🇷", "Nacional"),
    "internacional": ("🌎", "Internacional"),
    "alerta":        ("🚨", "Alerta"),
}

FUENTE_NOMBRE = {
    "ambito":    "Ámbito",
    "cronista":  "Cronista",
    "clarin":    "Clarín",
    "lanacion":  "La Nación",
    "reuters":   "Reuters",
    "ft":        "Fin. Times",
    "wsj":       "WSJ",
    "nyt":       "NYT",
    "bloomberg": "Bloomberg",
}


# ── DB helpers ────────────────────────────────────────────────────────────

def get_db():
    if not DB_PATH.exists():
        return None
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def get_tweets(limite=150):
    conn = get_db()
    if not conn:
        return []

    # Obtener el tweet más reciente de cada cuenta (independiente del score)
    # + todos los tweets ALTA/MEDIA de las últimas horas
    cur = conn.execute("""
        SELECT usuario, texto, url, relevancia, score, publicado_en, detectado_en
        FROM tweets
        WHERE id IN (
            SELECT MAX(id) FROM tweets GROUP BY usuario
        )
        OR relevancia IN ('ALTA', 'MEDIA')
        ORDER BY detectado_en DESC
        LIMIT ?
    """, (limite,))
    rows = [dict(r) for r in cur.fetchall()]
    conn.close()

    # Deduplicar (un tweet puede aparecer dos veces si es el más reciente Y es ALTA)
    seen = set()
    deduped = []
    for t in rows:
        key = (t["usuario"], t.get("url") or t["texto"][:50])
        if key not in seen:
            seen.add(key)
            deduped.append(t)

    # Prioritarias primero, luego resto por fecha
    prioritarias = [t for t in deduped if t["usuario"] in CUENTAS_PRIORITARIAS]
    resto        = [t for t in deduped if t["usuario"] not in CUENTAS_PRIORITARIAS]
    return prioritarias + resto


def get_articulos(limite=150):
    conn = get_db()
    if not conn:
        return []
    cur = conn.execute("""
        SELECT titulo, url, fuente, seccion, categoria, relevancia, score,
               es_alerta, publicado_en, detectado_en, resumen
        FROM articulos
        WHERE score > 0 AND (relevancia IN ('ALTA', 'MEDIA') OR es_alerta = 1)
        ORDER BY score DESC, detectado_en DESC
        LIMIT ?
    """, (limite,))
    rows = [dict(r) for r in cur.fetchall()]
    conn.close()
    return rows


def get_stats():
    conn = get_db()
    if not conn:
        return {}
    s = {}
    s["total_art"]    = conn.execute("SELECT COUNT(*) FROM articulos").fetchone()[0]
    s["total_tweets"] = conn.execute("SELECT COUNT(*) FROM tweets").fetchone()[0]
    s["alertas_hoy"]  = conn.execute(
        "SELECT COUNT(*) FROM articulos WHERE es_alerta=1 AND DATE(detectado_en)=DATE('now')"
    ).fetchone()[0]
    s["tweets_hoy"]   = conn.execute(
        "SELECT COUNT(*) FROM tweets WHERE DATE(detectado_en)=DATE('now')"
    ).fetchone()[0]
    s["noticias_hoy"] = conn.execute(
        "SELECT COUNT(*) FROM articulos WHERE DATE(detectado_en)=DATE('now')"
    ).fetchone()[0]
    conn.close()
    return s


# ── Formateo ──────────────────────────────────────────────────────────────

def fmt_fecha(s):
    """Convierte timestamp UTC de la DB a horario Argentina (UTC-3)"""
    if not s:
        return "—"
    try:
        dt = datetime.fromisoformat(str(s).split(".")[0])
        return _utc_to_ar(dt).strftime("%d/%m %H:%M")
    except Exception:
        return str(s)[:16]


def score_to_nivel(score) -> int:
    """Mapea score interno 0-10 a nivel de display 1-5"""
    s = float(score or 0)
    if s >= 8: return 5
    if s >= 6: return 4
    if s >= 4: return 3
    if s >= 2: return 2
    return 1


def rel_badge(rel):
    cls = RELEVANCIA_STYLE.get(rel, "rel-baja")
    return f'<span class="badge {cls}">{rel or "?"}</span>'


def card_tweet(t):
    usuario   = t.get("usuario", "")
    texto     = t.get("texto", "")[:280]
    url       = t.get("url") or "#"
    rel       = t.get("relevancia") or "BAJA"
    score     = t.get("score") or 0
    nivel     = score_to_nivel(score)
    fecha     = fmt_fecha(t.get("detectado_en"))
    es_prio   = usuario in CUENTAS_PRIORITARIAS
    prio_cls  = " card-prio" if es_prio else ""
    prio_tag  = '<span class="prio-tag">⭐ Prioritaria</span>' if es_prio else ""

    return f"""
<div class="card{prio_cls}">
  <div class="card-header">
    <span class="cuenta">@{usuario}</span>
    {prio_tag}
    <span class="meta">{fecha} · <b>{nivel}/5</b></span>
    {rel_badge(rel)}
  </div>
  <div class="card-body">
    <a href="{url}" target="_blank" class="tweet-texto">{texto}</a>
  </div>
</div>"""


def card_noticia(a):
    titulo  = a.get("titulo", "")
    url     = a.get("url") or "#"
    fuente  = FUENTE_NOMBRE.get(a.get("fuente", ""), a.get("fuente", "").upper())
    rel     = a.get("relevancia") or "BAJA"
    score   = a.get("score") or 0
    nivel   = score_to_nivel(score)
    fecha   = fmt_fecha(a.get("detectado_en"))
    seccion = a.get("seccion", "")
    cat     = a.get("categoria") or ""
    alerta  = a.get("es_alerta")
    emoji, label = SECCION_LABEL.get(seccion, ("📰", seccion.capitalize()))
    alerta_cls = " card-alerta" if alerta else ""
    alerta_tag = '<span class="alerta-tag">🚨 URGENTE</span>' if alerta else ""

    return f"""
<div class="card{alerta_cls}">
  <div class="card-header">
    <span class="fuente">{emoji} {fuente}</span>
    {alerta_tag}
    <span class="meta">{fecha} · <b>{nivel}/5</b></span>
    {rel_badge(rel)}
  </div>
  <div class="card-body">
    <a href="{url}" target="_blank" class="noticia-titulo">{titulo}</a>
    {f'<div class="cat-tag">{cat}</div>' if cat and cat != "General" else ""}
  </div>
</div>"""


# ── HTML ──────────────────────────────────────────────────────────────────

CSS = """
* { box-sizing: border-box; margin: 0; padding: 0; }
body { font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
       background: #0f1117; color: #e0e0e0; height: 100vh; display: flex; flex-direction: column; }
header { background: #1a1d27; border-bottom: 1px solid #2a2d3e;
         padding: 12px 20px; display: flex; justify-content: space-between; align-items: center; flex-shrink: 0; }
header h1 { font-size: 1rem; font-weight: 600; color: #fff; }
header .meta { font-size: 0.75rem; color: #888; }
.stats { display: flex; gap: 12px; padding: 12px 20px; background: #13151f;
         border-bottom: 1px solid #2a2d3e; flex-shrink: 0; }
.stat { background: #1e2130; border-radius: 6px; padding: 8px 16px; text-align: center; }
.stat .num { font-size: 1.4rem; font-weight: 700; color: #fff; }
.stat .lbl { font-size: 0.7rem; color: #888; margin-top: 1px; }
.stat.alerta .num { color: #e74c3c; }
.stat.tweets .num { color: #1da1f2; }
.panels { display: flex; flex: 1; overflow: hidden; gap: 0; }
.panel { flex: 1; display: flex; flex-direction: column; overflow: hidden; border-right: 1px solid #2a2d3e; }
.panel:last-child { border-right: none; }
.panel-header { padding: 10px 16px; background: #1a1d27; border-bottom: 1px solid #2a2d3e;
                font-size: 0.85rem; font-weight: 600; color: #ccc; flex-shrink: 0; }
.panel-header .count { color: #888; font-weight: 400; font-size: 0.75rem; margin-left: 6px; }
.panel-body { overflow-y: auto; padding: 10px; flex: 1; }
.panel-body::-webkit-scrollbar { width: 6px; }
.panel-body::-webkit-scrollbar-track { background: #0f1117; }
.panel-body::-webkit-scrollbar-thumb { background: #2a2d3e; border-radius: 3px; }
.card { background: #1e2130; border: 1px solid #2a2d3e; border-radius: 8px;
        margin-bottom: 8px; overflow: hidden; }
.card-prio { border-color: #f39c12; }
.card-alerta { border-color: #e74c3c; }
.card-header { display: flex; align-items: center; gap: 6px; padding: 7px 10px;
               background: #242740; flex-wrap: wrap; }
.cuenta { font-weight: 700; color: #1da1f2; font-size: 0.8rem; }
.fuente { font-weight: 700; color: #aaa; font-size: 0.8rem; }
.meta { font-size: 0.7rem; color: #666; margin-left: auto; }
.prio-tag { font-size: 0.65rem; background: #f39c12; color: #000;
            padding: 1px 5px; border-radius: 3px; font-weight: 700; }
.alerta-tag { font-size: 0.65rem; background: #e74c3c; color: #fff;
              padding: 1px 5px; border-radius: 3px; font-weight: 700; }
.badge { font-size: 0.65rem; padding: 2px 6px; border-radius: 3px; font-weight: 700; }
.rel-urgente { background: #c0392b; color: #fff; animation: pulse 1.5s infinite; }
.rel-alta    { background: #e67e22; color: #fff; }
.rel-media   { background: #d4ac0d; color: #000; }
.rel-baja    { background: #444; color: #aaa; }
@keyframes pulse { 0%,100% { opacity:1; } 50% { opacity:0.7; } }
.card-body { padding: 8px 10px 10px; }
.tweet-texto, .noticia-titulo { color: #ddd; text-decoration: none; font-size: 0.83rem; line-height: 1.4; }
.tweet-texto:hover, .noticia-titulo:hover { color: #fff; text-decoration: underline; }
.cat-tag { display: inline-block; margin-top: 4px; font-size: 0.7rem; color: #888;
           background: #1a1d27; padding: 1px 6px; border-radius: 3px; }
.empty { color: #555; text-align: center; padding: 40px 20px; font-size: 0.85rem; }
.refresh-note { text-align: center; font-size: 0.7rem; color: #555;
                padding: 4px; background: #13151f; flex-shrink: 0; }
"""


def render_html() -> str:
    tweets    = get_tweets()
    articulos = get_articulos()
    stats     = get_stats()
    ahora     = _utc_to_ar(datetime.utcnow()).strftime("%d/%m/%Y %H:%M:%S") + " (AR)"
    db_ok     = DB_PATH.exists()
    db_status = "✅ DB conectada" if db_ok else "❌ DB no encontrada — corrí main.py primero"

    cards_tweets    = "".join(card_tweet(t) for t in tweets) or '<div class="empty">Sin tweets relevantes aún.<br>El bot los irá cargando...</div>'
    cards_noticias  = "".join(card_noticia(a) for a in articulos) or '<div class="empty">Sin noticias relevantes aún.<br>El bot las irá cargando...</div>'

    return f"""<!DOCTYPE html>
<html lang="es">
<head>
  <meta charset="UTF-8">
  <meta http-equiv="refresh" content="{REFRESH_SEG}">
  <title>Bot Noticias</title>
  <style>{CSS}</style>
</head>
<body>
  <header>
    <h1>📊 Bot Noticias — Dashboard</h1>
    <div class="meta">{ahora} &nbsp;|&nbsp; {db_status}</div>
  </header>

  <div class="stats">
    <div class="stat alerta">
      <div class="num">{stats.get('alertas_hoy', 0)}</div>
      <div class="lbl">Alertas hoy</div>
    </div>
    <div class="stat">
      <div class="num">{stats.get('noticias_hoy', 0)}</div>
      <div class="lbl">Noticias hoy</div>
    </div>
    <div class="stat tweets">
      <div class="num">{stats.get('tweets_hoy', 0)}</div>
      <div class="lbl">Tweets hoy</div>
    </div>
    <div class="stat">
      <div class="num">{stats.get('total_art', 0)}</div>
      <div class="lbl">Total artículos</div>
    </div>
    <div class="stat">
      <div class="num">{stats.get('total_tweets', 0)}</div>
      <div class="lbl">Total tweets</div>
    </div>
  </div>

  <div class="panels">

    <div class="panel">
      <div class="panel-header">
        🐦 Twitter / X
        <span class="count">{len(tweets)} relevantes · ⭐ prioritarias primero</span>
      </div>
      <div class="panel-body">
        {cards_tweets}
      </div>
    </div>

    <div class="panel">
      <div class="panel-header">
        📰 Noticias
        <span class="count">{len(articulos)} relevantes · sin cotización diaria</span>
      </div>
      <div class="panel-body">
        {cards_noticias}
      </div>
    </div>

  </div>

  <div class="refresh-note">Se actualiza automáticamente cada {REFRESH_SEG} segundos</div>
</body>
</html>"""


# ── HTTP Handler ──────────────────────────────────────────────────────────

class DashboardHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        html = render_html().encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(html)))
        self.end_headers()
        self.wfile.write(html)

    def log_message(self, fmt, *args):
        pass


if __name__ == "__main__":
    server = HTTPServer(("localhost", PORT), DashboardHandler)
    print(f"Dashboard corriendo en  http://localhost:{PORT}")
    print(f"Auto-refresh cada {REFRESH_SEG} segundos. Ctrl+C para detener.\n")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("Dashboard detenido.")
