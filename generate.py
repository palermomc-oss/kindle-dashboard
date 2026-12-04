# -*- coding: utf-8 -*-
"""Genera la imagen del Kindle 4: 600x800, escala de grises, vertical.

Uso:
    python generate.py                 # datos reales de Open-Meteo
    python generate.py --demo          # datos de ejemplo (sin internet)
Salida: public/dashboard.png
"""
import email
import imaplib
import json
import math
import os
import re
import sys
import urllib.request
from datetime import datetime, timedelta
from email.header import decode_header, make_header
from email.utils import parsedate_to_datetime, parseaddr
from zoneinfo import ZoneInfo

from PIL import Image, ImageDraw, ImageFont

from contenido import contenido_del_dia

# ---------------------------------------------------------------- ajustes
LAT, LON = 19.43, -99.19          # Ciudad de México (clima)
LAT_AIRE, LON_AIRE = 19.433, -99.195   # Polanco (calidad del aire)
TZ = ZoneInfo("America/Mexico_City")
ANCHO, ALTO = 600, 800
MARGEN = 36
DESFASE_DIA = 0                   # solo para pruebas (--dia N)
# El nombre de la imagen viene de un secreto de GitHub (link imposible de adivinar)
SALIDA = os.path.join(os.path.dirname(__file__), "public",
                      os.environ.get("IMAGEN", "").strip() or "dashboard.png")
FUENTES = os.path.join(os.path.dirname(__file__), "fonts")

NEGRO, GRIS, GRIS_CLARO, BLANCO = 0, 85, 170, 255

DIAS = ["Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado", "Domingo"]
DIAS_CORTOS = ["Lun", "Mar", "Mié", "Jue", "Vie", "Sáb", "Dom"]
MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio",
         "agosto", "septiembre", "octubre", "noviembre", "diciembre"]


_CACHE_RUTAS = {}


def _ruta_fuente(nombre):
    """Busca Inter-<nombre>.otf en ./fonts o en las fuentes del sistema."""
    if nombre not in _CACHE_RUTAS:
        archivo = f"Inter-{nombre}.otf"
        candidatos = [os.path.join(FUENTES, archivo)]
        for raiz, _, archivos in os.walk("/usr/share/fonts"):
            if archivo in archivos:
                candidatos.append(os.path.join(raiz, archivo))
        _CACHE_RUTAS[nombre] = next((c for c in candidatos if os.path.exists(c)), None)
    return _CACHE_RUTAS[nombre]


def fuente(nombre, tam):
    ruta = _ruta_fuente(nombre)
    if ruta:
        return ImageFont.truetype(ruta, tam)
    # Respaldo: DejaVu (viene en casi todos los Linux)
    respaldo = "DejaVuSans-Bold.ttf" if nombre in ("Bold", "Black") else "DejaVuSans.ttf"
    return ImageFont.truetype(respaldo, tam)


# ---------------------------------------------------------------- clima
# Códigos WMO de Open-Meteo -> (texto, icono)
CODIGOS = {
    0: ("Despejado", "sol"),
    1: ("Mayormente despejado", "sol"),
    2: ("Parcialmente nublado", "sol_nube"),
    3: ("Nublado", "nube"),
    45: ("Niebla", "niebla"), 48: ("Niebla", "niebla"),
    51: ("Llovizna", "lluvia"), 53: ("Llovizna", "lluvia"), 55: ("Llovizna", "lluvia"),
    56: ("Llovizna helada", "lluvia"), 57: ("Llovizna helada", "lluvia"),
    61: ("Lluvia ligera", "lluvia"), 63: ("Lluvia", "lluvia"), 65: ("Lluvia fuerte", "lluvia"),
    66: ("Lluvia helada", "lluvia"), 67: ("Lluvia helada", "lluvia"),
    71: ("Nieve", "nube"), 73: ("Nieve", "nube"), 75: ("Nieve", "nube"), 77: ("Nieve", "nube"),
    80: ("Chubascos", "lluvia"), 81: ("Chubascos", "lluvia"), 82: ("Chubascos fuertes", "lluvia"),
    85: ("Nieve", "nube"), 86: ("Nieve", "nube"),
    95: ("Tormenta", "tormenta"), 96: ("Tormenta con granizo", "tormenta"),
    99: ("Tormenta con granizo", "tormenta"),
}


def obtener_clima():
    url = (
        "https://api.open-meteo.com/v1/forecast"
        f"?latitude={LAT}&longitude={LON}"
        "&current=temperature_2m,weather_code"
        "&daily=weather_code,temperature_2m_max,temperature_2m_min,"
        "precipitation_probability_max"
        "&timezone=America%2FMexico_City&forecast_days=4"
    )
    with urllib.request.urlopen(url, timeout=20) as r:
        return json.load(r)


def obtener_aire():
    url = (
        "https://air-quality-api.open-meteo.com/v1/air-quality"
        f"?latitude={LAT_AIRE}&longitude={LON_AIRE}"
        "&current=us_aqi,pm2_5"
        "&hourly=us_aqi"
        "&timezone=America%2FMexico_City&forecast_days=1"
    )
    with urllib.request.urlopen(url, timeout=20) as r:
        return json.load(r)


def aire_demo(hoy):
    horas = [f"{hoy:%Y-%m-%d}T{h:02d}:00" for h in range(24)]
    curva = [40, 38, 36, 35, 35, 38, 45, 55, 62, 70, 85, 98, 108, 115, 118, 112, 95, 80, 70, 62, 55, 50, 46, 42]
    return {"current": {"us_aqi": 62, "pm2_5": 18.4},
            "hourly": {"time": horas, "us_aqi": curva}}


# Índice AQI de EE. UU. -> categoría en español
def categoria_aire(aqi):
    if aqi is None:
        return "sin datos"
    for limite, nombre in ((50, "Buena"), (100, "Aceptable"), (150, "Mala para sensibles"),
                           (200, "Mala"), (300, "Muy mala")):
        if aqi <= limite:
            return nombre
    return "Peligrosa"


def pico_restante(aire, ahora):
    """Máximo AQI desde la hora actual hasta el fin del día: (valor, hora)."""
    try:
        horas, valores = aire["hourly"]["time"], aire["hourly"]["us_aqi"]
    except (KeyError, TypeError):
        return None, None
    hoy = f"{ahora:%Y-%m-%d}"
    mejor = (None, None)
    for t, v in zip(horas, valores):
        if v is None or not t.startswith(hoy) or int(t[11:13]) < ahora.hour:
            continue
        if mejor[0] is None or v > mejor[0]:
            mejor = (v, int(t[11:13]))
    return mejor


# ---------------------------------------------------------------- anotaciones (Gmail)
# Líneas que marcan el comienzo de una firma automática o de un correo citado
FIRMAS = (r"^(Enviado desde|Enviado con|Sent from|Sent with|Get Outlook|Obtener Outlook|Descargar Outlook|"
          r"Descarga Outlook|Download Outlook|El .* escribió:|On .* wrote:|De:|From:|-----)")


def _texto_plano(msg):
    """Primer bloque de texto plano del correo, sin respuestas citadas ni firmas."""
    cuerpo = ""
    partes = msg.walk() if msg.is_multipart() else [msg]
    for parte in partes:
        if parte.get_content_type() == "text/plain" and not parte.get_filename():
            try:
                cuerpo = parte.get_payload(decode=True).decode(parte.get_content_charset() or "utf-8", "replace")
            except Exception:
                cuerpo = ""
            break
    lineas = []
    for l in cuerpo.splitlines():
        l = l.strip()
        if l.startswith(">") or l in ("--", "-- ", "__", "___") or re.match(FIRMAS, l, re.I):
            break
        l = " ".join(re.sub(r"<?https?://\S+>?", "", l).split())   # sin links
        if l:
            lineas.append(l)
    return " ".join(lineas)


def leer_notas(ahora):
    """Lee la bandeja de entrada del Gmail de anotaciones (solo lectura).

    Cada correo en la bandeja = una anotación. Para borrarla, se archiva o elimina el correo.
    Devuelve (lista de notas, error). Nunca imprime el contenido (los logs de GitHub son públicos).
    """
    usuario = os.environ.get("GMAIL_USER", "").strip()
    clave = os.environ.get("GMAIL_APP_PASSWORD", "").replace(" ", "").strip()
    permitidos = {a.strip().lower() for a in os.environ.get("REMITENTES", "").split(",") if a.strip()}
    if not usuario or not clave:
        return None, None  # todavía sin configurar
    notas = []
    try:
        imap = imaplib.IMAP4_SSL("imap.gmail.com", timeout=30)
        imap.login(usuario, clave)
        imap.select("INBOX", readonly=True)
        _, datos = imap.search(None, "ALL")
        ids = datos[0].split()[-20:]
        for i in reversed(ids):
            _, partes = imap.fetch(i, "(BODY.PEEK[])")
            msg = email.message_from_bytes(partes[0][1])
            remitente = parseaddr(msg.get("From", ""))[1].lower()
            if permitidos and remitente not in permitidos:
                continue
            asunto = str(make_header(decode_header(msg.get("Subject", "") or ""))).strip()
            cuerpo = _texto_plano(msg)
            if asunto.lower().startswith(("re:", "fwd:", "rv:", "fw:")):
                asunto = asunto.split(":", 1)[1].strip()
            titulo, detalle = (asunto, cuerpo) if asunto else (cuerpo, "")
            if not titulo:
                continue
            try:
                fecha = parsedate_to_datetime(msg.get("Date")).astimezone(TZ)
            except Exception:
                fecha = None
            notas.append({"titulo": titulo[:120], "detalle": detalle[:160], "fecha": fecha})
        imap.logout()
        return notas, None
    except Exception as e:
        print("No se pudo leer el correo:", type(e).__name__, file=sys.stderr)
        return None, "No pude leer el correo de anotaciones"


def notas_demo(ahora):
    return [
        {"titulo": "Comprar leche y pan", "detalle": "", "fecha": ahora - timedelta(hours=2)},
        {"titulo": "Pagar la luz antes del 10", "detalle": "CFE · referencia en el correo de noviembre",
         "fecha": ahora - timedelta(days=1)},
        {"titulo": "Llamar al dentista para confirmar la cita del martes", "detalle": "",
         "fecha": ahora - timedelta(days=2)},
        {"titulo": "Sacar la basura reciclable", "detalle": "Pasan el miércoles temprano",
         "fecha": ahora - timedelta(days=3)},
    ]


def cuando(fecha, ahora):
    if not fecha:
        return ""
    dias = (ahora.date() - fecha.date()).days
    if dias <= 0:
        return "hoy"
    if dias == 1:
        return "ayer"
    if dias < 7:
        return DIAS_CORTOS[fecha.weekday()].lower()
    return f"{fecha.day}/{fecha.month}"


def clima_demo(hoy):
    fechas = [(hoy + timedelta(days=i)).strftime("%Y-%m-%d") for i in range(4)]
    return {
        "current": {"temperature_2m": 18.4, "weather_code": 2},
        "daily": {
            "time": fechas,
            "weather_code": [2, 61, 0, 3],
            "temperature_2m_max": [23.1, 21.0, 24.6, 22.2],
            "temperature_2m_min": [9.3, 10.1, 8.7, 9.9],
            "precipitation_probability_max": [10, 60, 0, 20],
        },
    }


# ---------------------------------------------------------------- iconos
def _sol(d, cx, cy, r, color=NEGRO):
    w = max(2, int(r // 6))
    d.ellipse([cx - r * .55, cy - r * .55, cx + r * .55, cy + r * .55], outline=color, width=w)
    for i in range(8):
        a = i * math.pi / 4
        d.line([cx + math.cos(a) * r * .75, cy + math.sin(a) * r * .75,
                cx + math.cos(a) * r, cy + math.sin(a) * r], fill=color, width=w)


def _nube(d, cx, cy, r, relleno=BLANCO):
    w = max(2, int(r // 6))
    partes = [(-.45, .1, .42), (.05, -.2, .55), (.5, .12, .4)]
    # contorno: dibujar círculos negros y luego rellenar adentro
    for dx, dy, rr in partes:
        d.ellipse([cx + (dx - rr) * r, cy + (dy - rr) * r, cx + (dx + rr) * r, cy + (dy + rr) * r], fill=NEGRO)
    d.rectangle([cx - .45 * r, cy + .1 * r, cx + .5 * r, cy + .52 * r], fill=NEGRO)
    for dx, dy, rr in partes:
        rr2 = rr * r - w
        d.ellipse([cx + dx * r - rr2, cy + dy * r - rr2, cx + dx * r + rr2, cy + dy * r + rr2], fill=relleno)
    d.rectangle([cx - .45 * r, cy + .1 * r, cx + .5 * r, cy + .52 * r - w], fill=relleno)


def icono(d, tipo, cx, cy, r):
    w = max(2, int(r // 6))
    if tipo == "sol":
        _sol(d, cx, cy, r)
    elif tipo == "sol_nube":
        _sol(d, cx - r * .3, cy - r * .3, r * .7)
        _nube(d, cx + r * .1, cy + r * .2, r * .8)
    elif tipo == "nube":
        _nube(d, cx, cy, r)
    elif tipo in ("lluvia", "tormenta"):
        _nube(d, cx, cy - r * .25, r * .9)
        if tipo == "lluvia":
            for dx in (-.4, 0, .4):
                d.line([cx + dx * r, cy + r * .45, cx + dx * r - r * .15, cy + r * .85], fill=NEGRO, width=w)
        else:
            pts = [(cx + .05 * r, cy + .3 * r), (cx - .2 * r, cy + .65 * r), (cx + .05 * r, cy + .65 * r),
                   (cx - .15 * r, cy + r)]
            d.line(pts, fill=NEGRO, width=w, joint="curve")
    elif tipo == "niebla":
        for i, dy in enumerate((-.4, 0, .4)):
            off = .15 * r if i % 2 else 0
            d.line([cx - r + off, cy + dy * r, cx + r - off, cy + dy * r], fill=NEGRO, width=w)


# ---------------------------------------------------------------- texto
def envolver(d, texto, fnt, ancho_max):
    palabras, lineas, actual = texto.split(), [], ""
    for p in palabras:
        prueba = (actual + " " + p).strip()
        if d.textlength(prueba, font=fnt) <= ancho_max:
            actual = prueba
        else:
            lineas.append(actual)
            actual = p
    if actual:
        lineas.append(actual)
    return lineas


def texto_que_entre(d, texto, nombre_fuente, tams, ancho_max, max_lineas):
    """Prueba tamaños de mayor a menor hasta que el texto entre."""
    for t in tams:
        fnt = fuente(nombre_fuente, t)
        lineas = envolver(d, texto, fnt, ancho_max)
        if len(lineas) <= max_lineas:
            return fnt, lineas
    return fnt, lineas[:max_lineas]


# ---------------------------------------------------------------- aire
def dibujar_aire(d, aire, ahora, y, util):
    """Franja: [AQI] Aire en Polanco: <categoría>  /  pico del resto del día."""
    alto = 58
    aqi = None
    pm25 = None
    if aire:
        aqi = aire.get("current", {}).get("us_aqi")
        pm25 = aire.get("current", {}).get("pm2_5")
    texto_aqi = str(round(aqi)) if aqi is not None else "–"
    f_num = fuente("Black", 32)
    ancho_caja = max(72, int(d.textlength(texto_aqi, font=f_num)) + 26)
    caja = [MARGEN, y, MARGEN + ancho_caja, y + alto - 6]
    malo = aqi is not None and aqi > 100
    # Aire malo: caja negra (llama la atención). Aire bueno/aceptable: solo contorno.
    d.rounded_rectangle(caja, radius=10, fill=NEGRO if malo else BLANCO, outline=NEGRO, width=3)
    tw = d.textlength(texto_aqi, font=f_num)
    d.text((MARGEN + (ancho_caja - tw) / 2, y + 6), texto_aqi, font=f_num,
           fill=BLANCO if malo else NEGRO)

    x = MARGEN + ancho_caja + 14
    disponible = util - ancho_caja - 14
    titulo = f"Aire en Polanco: {categoria_aire(aqi)}"
    f_t, _ = texto_que_entre(d, titulo, "Bold", [28, 26, 24, 22], disponible, 1)
    d.text((x, y - 2), titulo, font=f_t, fill=NEGRO)

    pico, hora = pico_restante(aire, ahora) if aire else (None, None)
    if pico is not None and hora is not None and pico > (aqi or 0) + 5:
        sub = f"Pico hoy {round(pico)} a las {hora} h"
        if pico > 100:
            sub += " · evita ejercicio afuera"
    elif pm25 is not None:
        sub = f"PM2.5 {pm25:.0f} µg/m³ · índice AQI (EE. UU.)"
    else:
        sub = "índice AQI (EE. UU.)"
    f_s, _ = texto_que_entre(d, sub, "Regular", [22, 20, 18], disponible, 1)
    d.text((x, y + 30), sub, font=f_s, fill=GRIS if pico is None or pico <= 100 else NEGRO)
    return y + alto + 6


# ---------------------------------------------------------------- anotaciones (dibujo)
def recortar(d, texto, fnt, ancho_max):
    """Una sola línea; si no entra, la corta con «…»."""
    if d.textlength(texto, font=fnt) <= ancho_max:
        return texto
    while texto and d.textlength(texto + "…", font=fnt) > ancho_max:
        texto = texto[:-1]
    return texto.rstrip() + "…"


def dibujar_notas(d, notas, ahora, y, fondo, util):
    d.text((MARGEN, y), "ANOTACIONES", font=fuente("Bold", 22), fill=GRIS)
    y += 32
    f_tit, f_det, f_cuando = fuente("Bold", 27), fuente("Regular", 21), fuente("Regular", 18)
    sangria = 26
    ancho_txt = util - sangria - 54
    mostradas = 0
    for i, n in enumerate(notas):
        alto = 34 + (25 if n["detalle"] else 0) + 6
        reserva = 26 if i < len(notas) - 1 else 0
        if y + alto + reserva > fondo and mostradas:
            break
        d.ellipse([MARGEN + 4, y + 12, MARGEN + 14, y + 22], fill=NEGRO)
        c = cuando(n["fecha"], ahora)
        if c:
            d.text((ANCHO - MARGEN - d.textlength(c, font=f_cuando), y + 8), c, font=f_cuando, fill=GRIS)
        d.text((MARGEN + sangria, y), recortar(d, n["titulo"], f_tit, ancho_txt), font=f_tit, fill=NEGRO)
        y += 34
        if n["detalle"]:
            d.text((MARGEN + sangria, y), recortar(d, n["detalle"], f_det, ancho_txt), font=f_det, fill=GRIS)
            y += 25
        y += 6
        mostradas += 1
    faltan = len(notas) - mostradas
    if faltan > 0:
        d.text((MARGEN + sangria, y), f"+ {faltan} más en el correo", font=fuente("Medium", 20), fill=GRIS)
        y += 26
    return y


def dibujar_contenido_del_dia(d, ahora, y, fondo, util):
    n_dia = ahora.date().toordinal() + DESFASE_DIA
    titulo, principal, secundario = contenido_del_dia(n_dia)
    d.text((MARGEN, y), titulo.upper(), font=fuente("Bold", 22), fill=GRIS)
    y += 34
    espacio = fondo - y
    estilo = {"Palabra en italiano": ("Black", [56, 48, 42, 36]),
              "Frase del día": ("Italic", [38, 34, 31, 28, 25, 22]),
              }.get(titulo, ("Medium", [36, 33, 30, 27, 24, 22]))
    for t in estilo[1]:
        f_p = fuente(estilo[0], t)
        lin_p = envolver(d, principal, f_p, util)
        alto = len(lin_p) * t * 1.25
        f_s, lin_s = None, []
        if secundario:
            t_s = max(20, min(26, int(t * .72)))
            f_s = fuente("Regular", t_s)
            lin_s = envolver(d, secundario, f_s, util)
            alto += 8 + len(lin_s) * t_s * 1.3
        if alto <= espacio:
            break
    for l in lin_p:
        d.text((MARGEN, y), l, font=f_p, fill=NEGRO)
        y += f_p.size * 1.25
    if lin_s:
        y += 8
        for l in lin_s:
            d.text((MARGEN, y), l, font=f_s, fill=GRIS)
            y += f_s.size * 1.3


# ---------------------------------------------------------------- dibujo
def dibujar(clima, ahora, aire=None, notas=None, error_notas=None):
    img = Image.new("L", (ANCHO, ALTO), BLANCO)
    d = ImageDraw.Draw(img)
    util = ANCHO - 2 * MARGEN
    y = 22

    # --- día y fecha en una sola línea (se achica si no entra)
    dia_txt = DIAS[ahora.weekday()]
    fecha_txt = f"{ahora.day} de {MESES[ahora.month - 1]}"
    for t_dia in (60, 56, 52, 48, 44):
        f_dia, f_fecha = fuente("Black", t_dia), fuente("Medium", int(t_dia * .55))
        w_dia = d.textlength(dia_txt, font=f_dia)
        if w_dia + 16 + d.textlength(fecha_txt, font=f_fecha) <= util:
            break
    d.text((MARGEN, y), dia_txt, font=f_dia, fill=NEGRO)
    base = y + f_dia.getbbox(dia_txt)[3]          # línea de base del día
    alto_fecha = f_fecha.getbbox(fecha_txt)[3]
    d.text((MARGEN + w_dia + 16, base - alto_fecha), fecha_txt, font=f_fecha, fill=GRIS)
    y = base + 14
    d.line([MARGEN, y, ANCHO - MARGEN, y], fill=NEGRO, width=3)
    y += 16

    # --- clima actual
    if clima:
        cur, dia = clima["current"], clima["daily"]
        texto, tipo = CODIGOS.get(cur["weather_code"], ("—", "nube"))
        temp = f"{round(cur['temperature_2m'])}°"
        icono(d, tipo, MARGEN + 64, y + 74, 60)
        f_temp = fuente("Black", 118)
        d.text((MARGEN + 150, y - 8), temp, font=f_temp, fill=NEGRO)
        x_der = MARGEN + 160 + d.textlength(temp, font=f_temp) + 8
        f_lado = fuente("Bold", 32)
        d.text((x_der, y + 18), f"↑ {round(dia['temperature_2m_max'][0])}°", font=f_lado, fill=NEGRO)
        d.text((x_der, y + 62), f"↓ {round(dia['temperature_2m_min'][0])}°", font=f_lado, fill=GRIS)
        y += 148
        lluvia = dia["precipitation_probability_max"][0]
        linea = texto + (f"  ·  lluvia {lluvia}%" if lluvia is not None else "")
        f_cond, _ = texto_que_entre(d, linea, "Medium", [34, 30, 26], util, 1)
        d.text((MARGEN, y), linea, font=f_cond, fill=NEGRO)
        y += 50

        # --- calidad del aire (Polanco)
        y = dibujar_aire(d, aire, ahora, y, util)

        # --- próximos 3 días (compacto: día + icono chico, temperaturas debajo)
        col = util / 3
        f_d, f_mm, f_ll = fuente("Bold", 26), fuente("Medium", 24), fuente("Regular", 19)
        for i in range(1, 4):
            x0 = MARGEN + col * (i - 1)
            fecha = datetime.strptime(dia["time"][i], "%Y-%m-%d")
            nombre = DIAS_CORTOS[fecha.weekday()]
            _, tipo_i = CODIGOS.get(dia["weather_code"][i], ("", "nube"))
            w_n = d.textlength(nombre, font=f_d)
            bloque = w_n + 10 + 40
            xi = x0 + (col - bloque) / 2
            d.text((xi, y), nombre, font=f_d, fill=NEGRO)
            icono(d, tipo_i, xi + w_n + 10 + 20, y + 16, 19)
            mm = f"{round(dia['temperature_2m_max'][i])}° / {round(dia['temperature_2m_min'][i])}°"
            p = dia["precipitation_probability_max"][i]
            if p:
                mm += f"  {p}%"
            # temperaturas en negro; % de lluvia en gris al lado
            base = mm.split("  ")[0]
            w_total = d.textlength(base, font=f_mm) + (d.textlength(f"  {p}%", font=f_ll) if p else 0)
            xt = x0 + (col - w_total) / 2
            d.text((xt, y + 38), base, font=f_mm, fill=NEGRO)
            if p:
                d.text((xt + d.textlength(base, font=f_mm), y + 43), f"  {p}%", font=f_ll, fill=GRIS)
        y += 78
    else:
        d.text((MARGEN, y + 40), "Sin datos del clima por ahora", font=fuente("Medium", 30), fill=GRIS)
        y += 200
        y = dibujar_aire(d, aire, ahora, y, util)
        y += 78

    d.line([MARGEN, y, ANCHO - MARGEN, y], fill=NEGRO, width=3)
    y += 20

    # --- anotaciones del correo (o, si no hay, la frase/palabra/dato del día)
    fondo = ALTO - 30
    if notas:
        y = dibujar_notas(d, notas, ahora, y, fondo, util)
    else:
        if error_notas:
            f_e = fuente("Regular", 18)
            d.text((MARGEN, fondo + 6), error_notas, font=f_e, fill=GRIS)
        dibujar_contenido_del_dia(d, ahora, y, fondo, util)

    # --- pie: hora de actualización
    act = f"act. {ahora:%H:%M}"
    f_act = fuente("Regular", 18)
    d.text((ANCHO - MARGEN - d.textlength(act, font=f_act), ALTO - 26), act, font=f_act, fill=GRIS)

    return img


def main():
    global DESFASE_DIA, SALIDA
    ahora = datetime.now(TZ)
    if "--dia" in sys.argv:
        DESFASE_DIA = int(sys.argv[sys.argv.index("--dia") + 1])
        SALIDA = SALIDA.replace(".png", f"-prueba{DESFASE_DIA}.png")
    if "--demo" in sys.argv:
        clima = clima_demo(ahora)
        aire = aire_demo(ahora)
        notas, error_notas = (notas_demo(ahora), None) if "--sin-notas" not in sys.argv else (None, None)
    else:
        try:
            clima = obtener_clima()
        except Exception as e:  # si falla el clima, igual se genera la imagen
            print("No se pudo obtener el clima:", e, file=sys.stderr)
            clima = None
        try:
            aire = obtener_aire()
        except Exception as e:
            print("No se pudo obtener la calidad del aire:", e, file=sys.stderr)
            aire = None
        notas, error_notas = leer_notas(ahora)
    img = dibujar(clima, ahora, aire, notas, error_notas)
    os.makedirs(os.path.dirname(SALIDA), exist_ok=True)
    img.save(SALIDA, optimize=True)
    print("Imagen generada.")  # sin el nombre: es el link secreto


if __name__ == "__main__":
    main()
