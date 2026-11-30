"""Construcción de la instancia de Trujillo a partir de los archivos de /datos.

Pasos:
 1. Leer distritos (centros, radio urbano, población) y zonas restringidas.
 2. Convertir lat/lon a km (origen: Plaza de Armas).
 3. Puntos de demanda: malla cuadrada cada 'paso' km dentro de cada sector;
    la población del distrito se reparte por igual entre sus puntos.
 4. Sitios candidatos: malla HEXAGONAL (idea del panal de abejas) con
    separación R*sqrt(3) — o malla cuadrada R*sqrt(2) para comparar.
 5. Se descartan candidatos en zonas restringidas y los que no cubren a nadie.
 6. Costo de cada sitio = equipo + permisos (+ recargo cerca de patrimonio).
"""
import csv
import json
import math
import os

from .geo import latlon_a_km, punto_en_poligono, distancia_a_poligono, octogono, distancia
from .modelo import PuntoDemanda, Candidato, Instancia

RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DIR_DATOS = os.path.join(RAIZ, "datos")


def _leer_json(nombre):
    with open(os.path.join(DIR_DATOS, nombre), encoding="utf-8") as f:
        return json.load(f)


def cargar_parametros():
    return _leer_json("parametros.json")


def cargar_zonas(lat0, lon0):
    """Devuelve las zonas restringidas con su polígono convertido a km."""
    zonas = []
    for z in _leer_json("zonas_restringidas.json")["zonas"]:
        if "poligono" in z:
            pol = [latlon_a_km(lat, lon, lat0, lon0) for lat, lon in z["poligono"]]
        else:
            cx, cy = latlon_a_km(z["centro"][0], z["centro"][1], lat0, lon0)
            pol = octogono(cx, cy, z["radio_km"])
        zonas.append({"nombre": z["nombre"], "tipo": z["tipo"],
                      "sin_demanda": z["sin_demanda"], "poligono": pol})
    return zonas


def en_zona(x, y, zonas, solo_sin_demanda=False):
    for z in zonas:
        if solo_sin_demanda and not z["sin_demanda"]:
            continue
        if punto_en_poligono(x, y, z["poligono"]):
            return True
    return False


def generar_demanda(paso=0.4):
    """Puntos de demanda de Trujillo (ver docstring del módulo)."""
    info = _leer_json("distritos.json")
    lat0, lon0 = info["origen"]["lat"], info["origen"]["lon"]
    zonas = cargar_zonas(lat0, lon0)

    # sectores en km
    sectores = []
    for d in info["distritos"]:
        for s in d["sectores"]:
            cx, cy = latlon_a_km(s["lat"], s["lon"], lat0, lon0)
            sectores.append({"distrito": d["nombre"], "cx": cx, "cy": cy,
                             "r": s["radio_km"], "pob": d["poblacion"] * s["fraccion"],
                             "puntos": []})

    # malla global: cada punto se asigna al sector con menor dist/radio
    xs = [s["cx"] - s["r"] for s in sectores] + [s["cx"] + s["r"] for s in sectores]
    ys = [s["cy"] - s["r"] for s in sectores] + [s["cy"] + s["r"] for s in sectores]
    x = math.floor(min(xs) / paso) * paso
    while x <= max(xs):
        y = math.floor(min(ys) / paso) * paso
        while y <= max(ys):
            if not en_zona(x, y, zonas, solo_sin_demanda=True):
                mejor, mejor_rel = None, 1.0
                for s in sectores:
                    rel = distancia((x, y), (s["cx"], s["cy"])) / s["r"]
                    if rel <= mejor_rel:
                        mejor, mejor_rel = s, rel
                if mejor is not None:
                    mejor["puntos"].append((x, y))
            y += paso
        x += paso

    demanda = []
    for s in sectores:
        if not s["puntos"]:
            continue
        w = s["pob"] / len(s["puntos"])
        for (px, py) in s["puntos"]:
            demanda.append(PuntoDemanda(len(demanda), round(px, 4), round(py, 4), w, s["distrito"]))
    return demanda, zonas


def malla_hexagonal(xmin, xmax, ymin, ymax, R):
    """Centros de una teselación hexagonal cuyos círculos de radio R cubren el plano.

    Hexágonos de circunradio R  ->  distancia entre centros vecinos = R*sqrt(3).
    Filas separadas 1.5*R, desplazadas media columna en filas impares.
    """
    dx, dy = R * math.sqrt(3), 1.5 * R
    puntos, fila = [], 0
    y = ymin
    while y <= ymax + 1e-9:
        x = xmin + (dx / 2 if fila % 2 else 0.0)
        while x <= xmax + 1e-9:
            puntos.append((x, y))
            x += dx
        y += dy
        fila += 1
    return puntos


def malla_cuadrada(xmin, xmax, ymin, ymax, R):
    """Malla cuadrada cuyos círculos de radio R cubren el plano: lado = R*sqrt(2)."""
    d = R * math.sqrt(2)
    puntos = []
    y = ymin
    while y <= ymax + 1e-9:
        x = xmin
        while x <= xmax + 1e-9:
            puntos.append((x, y))
            x += d
        y += d
    return puntos


def costo_sitio(x, y, zonas, p):
    base = p["costo_equipo_usd"] * p["tipo_cambio"] + p["costo_permisos_pen"]
    cerca = any(z["tipo"] == "patrimonio" and
                distancia_a_poligono((x, y), z["poligono"]) <= p["distancia_recargo_km"]
                for z in zonas)
    return (base * (1 + p["recargo_cerca_patrimonio"]) if cerca else base), cerca


def instancia_trujillo(R=None, malla="hex", paso=None):
    """Instancia completa de Trujillo lista para los algoritmos."""
    p = cargar_parametros()
    R = p["R_km"] if R is None else R
    paso = p["paso_demanda_km"] if paso is None else paso
    demanda, zonas = generar_demanda(paso)

    xmin = min(d.x for d in demanda) - R
    xmax = max(d.x for d in demanda) + R
    ymin = min(d.y for d in demanda) - R
    ymax = max(d.y for d in demanda) + R
    generar = malla_hexagonal if malla == "hex" else malla_cuadrada
    candidatos = []
    for (x, y) in generar(xmin, xmax, ymin, ymax, R):
        if en_zona(x, y, zonas):                       # restricción: zona prohibida
            continue
        if not any(distancia((x, y), (d.x, d.y)) <= R + 1e-9 for d in demanda):
            continue                                   # no cubre a nadie: inútil
        costo, cerca = costo_sitio(x, y, zonas, p)
        candidatos.append(Candidato(len(candidatos), round(x, 4), round(y, 4), costo, cerca))
    return Instancia(demanda, candidatos, R, zonas, nombre=f"Trujillo R={R} malla={malla}")


def exportar_csv(inst, carpeta):
    """Guarda la instancia en CSV (entrada verificable del problema)."""
    os.makedirs(carpeta, exist_ok=True)
    with open(os.path.join(carpeta, "demanda.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["id", "distrito", "x_km", "y_km", "poblacion"])
        for d in inst.demanda:
            w.writerow([d.id, d.distrito, d.x, d.y, round(d.poblacion, 2)])
    with open(os.path.join(carpeta, "candidatos.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["id", "x_km", "y_km", "costo_soles", "cerca_patrimonio", "puntos_que_cubre"])
        for j, c in enumerate(inst.candidatos):
            w.writerow([c.id, c.x, c.y, round(c.costo, 2), c.cerca_patrimonio, len(inst.cubre[j])])
