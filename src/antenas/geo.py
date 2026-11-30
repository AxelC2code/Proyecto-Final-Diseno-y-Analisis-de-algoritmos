"""Utilidades geométricas del modelo.

Todo el modelo trabaja en un plano cartesiano en kilómetros. Las coordenadas
geográficas (lat, lon) se convierten con una proyección equirrectangular local,
suficientemente precisa para un área de ~25 km como Trujillo Metropolitano.
"""
import math

KM_POR_GRADO_LAT = 110.57      # km por grado de latitud (aprox. a 8° S)
KM_POR_GRADO_LON_ECUADOR = 111.32


def latlon_a_km(lat, lon, lat0, lon0):
    """Convierte (lat, lon) a (x, y) en km respecto al origen (lat0, lon0).

    x crece hacia el Este y y crece hacia el Norte.
    """
    x = (lon - lon0) * KM_POR_GRADO_LON_ECUADOR * math.cos(math.radians(lat0))
    y = (lat - lat0) * KM_POR_GRADO_LAT
    return x, y


def distancia(p, q):
    """Distancia euclidiana entre dos puntos (x, y) en km."""
    return math.hypot(p[0] - q[0], p[1] - q[1])


def punto_en_poligono(x, y, poligono):
    """Ray casting: True si (x, y) está dentro del polígono [(x, y), ...]."""
    dentro = False
    n = len(poligono)
    for i in range(n):
        x1, y1 = poligono[i]
        x2, y2 = poligono[(i + 1) % n]
        if (y1 > y) != (y2 > y):  # el lado cruza la horizontal del punto
            x_cruce = x1 + (y - y1) * (x2 - x1) / (y2 - y1)
            if x < x_cruce:
                dentro = not dentro
    return dentro


def distancia_punto_segmento(p, a, b):
    """Distancia mínima del punto p al segmento ab."""
    ax, ay = a
    bx, by = b
    dx, dy = bx - ax, by - ay
    largo2 = dx * dx + dy * dy
    if largo2 == 0:
        return distancia(p, a)
    t = max(0.0, min(1.0, ((p[0] - ax) * dx + (p[1] - ay) * dy) / largo2))
    return distancia(p, (ax + t * dx, ay + t * dy))


def distancia_a_poligono(p, poligono):
    """0 si p está dentro del polígono; si no, distancia al borde más cercano."""
    if punto_en_poligono(p[0], p[1], poligono):
        return 0.0
    n = len(poligono)
    return min(distancia_punto_segmento(p, poligono[i], poligono[(i + 1) % n])
               for i in range(n))


def octogono(cx, cy, radio):
    """Polígono regular de 8 lados (aproxima un círculo) centrado en (cx, cy)."""
    return [(cx + radio * math.cos(2 * math.pi * k / 8),
             cy + radio * math.sin(2 * math.pi * k / 8)) for k in range(8)]
