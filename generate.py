# -*- coding: utf-8 -*-
"""Genera la imagen del Kindle 4: 600x800, escala de grises, vertical.

Uso:
    python generate.py                 # datos reales de Open-Meteo
    python generate.py --demo          # datos de ejemplo (sin internet)
Salida: public/dashboard.png
"""
import json
import math
import os
import sys
import urllib.request
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from PIL import Image, ImageDraw, ImageFont

from contenido import contenido_del_dia

# ---------------------------------------------------------------- ajustes
LAT, LON = 19.43, -99.19          # Ciudad de México
TZ = ZoneInfo("America/Mexico_City")
ANCHO, ALTO = 600, 800
MARGEN = 36
DESFASE_DIA = 0                   # solo para pruebas (--dia N)
SALIDA = os.path.join(os.path.dirname(__file__), "public", "dashboard.png")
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


# ---------------------------------------------------------------- dibujo
def dibujar(clima, ahora):
    img = Image.new("L", (ANCHO, ALTO), BLANCO)
    d = ImageDraw.Draw(img)
    util = ANCHO - 2 * MARGEN
    y = 22

    # --- fecha
    d.text((MARGEN, y), DIAS[ahora.weekday()], font=fuente("Black", 72), fill=NEGRO)
    y += 86
    d.text((MARGEN, y), f"{ahora.day} de {MESES[ahora.month - 1]}", font=fuente("Medium", 38), fill=GRIS)
    act = f"act. {ahora:%H:%M}"
    f_act = fuente("Regular", 20)
    d.text((ANCHO - MARGEN - d.textlength(act, font=f_act), y + 14), act, font=f_act, fill=GRIS)
    y += 58
    d.line([MARGEN, y, ANCHO - MARGEN, y], fill=NEGRO, width=3)
    y += 22

    # --- clima actual
    if clima:
        cur, dia = clima["current"], clima["daily"]
        texto, tipo = CODIGOS.get(cur["weather_code"], ("—", "nube"))
        temp = f"{round(cur['temperature_2m'])}°"
        icono(d, tipo, MARGEN + 70, y + 85, 68)
        f_temp = fuente("Black", 130)
        d.text((MARGEN + 165, y - 8), temp, font=f_temp, fill=NEGRO)
        x_der = MARGEN + 175 + d.textlength(temp, font=f_temp) + 8
        f_lado = fuente("Bold", 34)
        d.text((x_der, y + 22), f"↑ {round(dia['temperature_2m_max'][0])}°", font=f_lado, fill=NEGRO)
        d.text((x_der, y + 70), f"↓ {round(dia['temperature_2m_min'][0])}°", font=f_lado, fill=GRIS)
        y += 168
        lluvia = dia["precipitation_probability_max"][0]
        linea = texto + (f"  ·  lluvia {lluvia}%" if lluvia is not None else "")
        f_cond, _ = texto_que_entre(d, linea, "Medium", [34, 30, 26], util, 1)
        d.text((MARGEN, y), linea, font=f_cond, fill=NEGRO)
        y += 56

        # --- próximos 3 días
        col = util / 3
        for i in range(1, 4):
            cx = MARGEN + col * (i - 1) + col / 2
            fecha = datetime.strptime(dia["time"][i], "%Y-%m-%d")
            nombre = DIAS_CORTOS[fecha.weekday()]
            f_d = fuente("Bold", 30)
            d.text((cx - d.textlength(nombre, font=f_d) / 2, y), nombre, font=f_d, fill=NEGRO)
            _, tipo_i = CODIGOS.get(dia["weather_code"][i], ("", "nube"))
            icono(d, tipo_i, cx, y + 78, 34)
            mm = f"{round(dia['temperature_2m_max'][i])}° / {round(dia['temperature_2m_min'][i])}°"
            f_mm = fuente("Medium", 28)
            d.text((cx - d.textlength(mm, font=f_mm) / 2, y + 122), mm, font=f_mm, fill=NEGRO)
            p = dia["precipitation_probability_max"][i]
            if p:
                ll = f"lluvia {p}%"
                f_ll = fuente("Regular", 22)
                d.text((cx - d.textlength(ll, font=f_ll) / 2, y + 158), ll, font=f_ll, fill=GRIS)
        y += 186
    else:
        d.text((MARGEN, y + 40), "Sin datos del clima por ahora", font=fuente("Medium", 30), fill=GRIS)
        y += 380

    d.line([MARGEN, y, ANCHO - MARGEN, y], fill=NEGRO, width=3)
    y += 24

    # --- frase / palabra / dato del día
    n_dia = ahora.date().toordinal() + DESFASE_DIA
    titulo, principal, secundario = contenido_del_dia(n_dia)
    d.text((MARGEN, y), titulo.upper(), font=fuente("Bold", 22), fill=GRIS)
    y += 38
    espacio = ALTO - 18 - y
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

    return img


def main():
    global DESFASE_DIA, SALIDA
    ahora = datetime.now(TZ)
    if "--dia" in sys.argv:
        DESFASE_DIA = int(sys.argv[sys.argv.index("--dia") + 1])
        SALIDA = SALIDA.replace(".png", f"-prueba{DESFASE_DIA}.png")
    if "--demo" in sys.argv:
        clima = clima_demo(ahora)
    else:
        try:
            clima = obtener_clima()
        except Exception as e:  # si falla el clima, igual se genera la imagen
            print("No se pudo obtener el clima:", e, file=sys.stderr)
            clima = None
    img = dibujar(clima, ahora)
    os.makedirs(os.path.dirname(SALIDA), exist_ok=True)
    img.save(SALIDA, optimize=True)
    print("Imagen generada:", SALIDA)


if __name__ == "__main__":
    main()
