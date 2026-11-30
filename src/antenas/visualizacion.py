"""Gráficos del proyecto (matplotlib). Paleta fija y sobria, apta para impresión."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon, Circle, RegularPolygon

AZUL = "#2a78d6"       # serie 1: población cubierta / voraz
NARANJA = "#eb6834"    # serie 2: antenas / fuerza bruta
AGUA = "#1baf7a"       # serie 3: búsqueda local
TEXTO = "#0b0b0b"
TEXTO_2 = "#52514e"
GRIS = "#b9b8b3"
GRILLA = "#e6e5e1"
MAR = "#dceaf7"
PATRIMONIO = "#efe3d3"

plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 9, "axes.edgecolor": GRIS,
    "axes.labelcolor": TEXTO_2, "xtick.color": TEXTO_2, "ytick.color": TEXTO_2,
    "axes.titlesize": 11, "axes.titleweight": "bold", "axes.titlecolor": TEXTO,
    "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "grid.color": GRILLA, "grid.linewidth": 0.6,
    "legend.frameon": False, "savefig.dpi": 180, "savefig.bbox": "tight",
})


def _zonas(ax, zonas):
    for z in zonas:
        if z["tipo"] == "fisica":
            ax.add_patch(Polygon(z["poligono"], closed=True, facecolor=MAR, edgecolor="none", zorder=0))
        else:
            ax.add_patch(Polygon(z["poligono"], closed=True, facecolor=PATRIMONIO, edgecolor=TEXTO_2,
                                 hatch="///", linewidth=0.8, zorder=1))
            cx = sum(p[0] for p in z["poligono"]) / len(z["poligono"])
            cy = sum(p[1] for p in z["poligono"]) / len(z["poligono"])
            nombre = z["nombre"].split("(")[0].replace("Complejo Arqueológico ", "").strip()
            ax.text(cx, cy, nombre, fontsize=7, ha="center", va="center", color=TEXTO_2,
                    zorder=6, bbox=dict(boxstyle="round,pad=0.2", fc="white", ec="none", alpha=0.85))


def _etiquetas_distritos(ax, inst):
    grupos = {}
    for d in inst.demanda:
        grupos.setdefault(d.distrito, []).append((d.x, d.y))
    desplazar = {"Florencia de Mora": (0.0, -1.0), "El Porvenir": (0.6, 0.4), "Huanchaco": (0.0, 1.0)}
    for nombre, pts in grupos.items():
        cx = sum(p[0] for p in pts) / len(pts) + desplazar.get(nombre, (0, 0))[0]
        cy = sum(p[1] for p in pts) / len(pts) + desplazar.get(nombre, (0, 0))[1]
        ax.text(cx, cy + 0.15, nombre, fontsize=7.5, ha="center", color=TEXTO, weight="bold", zorder=7,
                bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none", alpha=0.7))


def _limites(ax, inst):
    xs = [d.x for d in inst.demanda] + [c.x for c in inst.candidatos]
    ys = [d.y for d in inst.demanda] + [c.y for c in inst.candidatos]
    ax.set_xlim(min(xs) - 1, max(xs) + 1)
    ax.set_ylim(min(ys) - 1, max(ys) + 1)
    ax.set_aspect("equal")
    ax.set_xlabel("x (km, Este)  — origen: Plaza de Armas")
    ax.set_ylabel("y (km, Norte)")


def mapa_entrada(inst, ruta, titulo=None, hexagonos=True):
    """Figura de ENTRADA: población, sitios candidatos y zonas restringidas."""
    fig, ax = plt.subplots(figsize=(8, 8.5))
    _zonas(ax, inst.zonas)
    if hexagonos:
        for c in inst.candidatos:
            ax.add_patch(RegularPolygon((c.x, c.y), numVertices=6, radius=inst.R, orientation=0,
                                        facecolor="none", edgecolor=GRIS, linewidth=0.6, zorder=2))
    wmax = max(d.poblacion for d in inst.demanda)
    ax.scatter([d.x for d in inst.demanda], [d.y for d in inst.demanda],
               s=[6 + 30 * d.poblacion / wmax for d in inst.demanda], color=AZUL, alpha=0.75,
               linewidths=0, zorder=3, label="Punto de demanda (tamaño = población)")
    ax.scatter([c.x for c in inst.candidatos], [c.y for c in inst.candidatos], marker="^", s=28,
               color="white", edgecolors=TEXTO_2, linewidths=0.9, zorder=4, label="Sitio candidato (centro de hexágono)")
    _etiquetas_distritos(ax, inst)
    _limites(ax, inst)
    ax.set_title(titulo or f"Entrada: {inst.n} puntos de demanda, {inst.m} sitios candidatos, R = {inst.R} km")
    ax.legend(loc="lower left", fontsize=8)
    fig.savefig(ruta)
    plt.close(fig)


def mapa_solucion(inst, solucion, ruta, titulo, subtitulo=""):
    """Figura de RESULTADO: antenas elegidas, círculos de cobertura y puntos cubiertos/no cubiertos."""
    cubiertos = set()
    for j in solucion:
        cubiertos.update(inst.cubre[j])
    fig, ax = plt.subplots(figsize=(8, 8.5))
    _zonas(ax, inst.zonas)
    for j in solucion:
        c = inst.candidatos[j]
        ax.add_patch(Circle((c.x, c.y), inst.R, facecolor=NARANJA, alpha=0.10, edgecolor=NARANJA,
                            linewidth=1.2, zorder=2))
    cub = [d for d in inst.demanda if d.id in cubiertos]
    nocub = [d for d in inst.demanda if d.id not in cubiertos]
    ax.scatter([d.x for d in nocub], [d.y for d in nocub], s=9, color=GRIS, linewidths=0, zorder=3,
               label=f"Sin cobertura ({len(nocub)} puntos)")
    ax.scatter([d.x for d in cub], [d.y for d in cub], s=11, color=AZUL, linewidths=0, zorder=3,
               label=f"Cubierto ({len(cub)} puntos)")
    ax.scatter([inst.candidatos[j].x for j in solucion], [inst.candidatos[j].y for j in solucion],
               marker="^", s=90, color=NARANJA, edgecolors="white", linewidths=1.2, zorder=5,
               label=f"Antena instalada ({len(solucion)})")
    for orden, j in enumerate(solucion, 1):
        c = inst.candidatos[j]
        ax.annotate(str(orden), (c.x, c.y), xytext=(5, 5), textcoords="offset points",
                    fontsize=8, color=TEXTO, weight="bold", zorder=9,
                    bbox=dict(boxstyle="circle,pad=0.15", fc="white", ec=NARANJA, lw=0.8))
    _etiquetas_distritos(ax, inst)
    _limites(ax, inst)
    ax.set_title(titulo, pad=20 if subtitulo else 6)
    if subtitulo:
        ax.text(0.5, 1.008, subtitulo, transform=ax.transAxes, fontsize=8.5, color=TEXTO_2,
                va="bottom", ha="center")
    ax.legend(loc="lower left", fontsize=8)
    fig.savefig(ruta)
    plt.close(fig)


def linea(series, ruta, titulo, xlabel, ylabel, logy=False, marcar=None):
    """Gráfico de líneas. series = [(nombre, xs, ys, color), ...]."""
    fig, ax = plt.subplots(figsize=(7, 4))
    for nombre, xs, ys, color in series:
        ax.plot(xs, ys, color=color, linewidth=2, marker="o", markersize=4, label=nombre)
    if marcar:
        for marca in marcar:
            x, y, texto = marca[:3]
            dx, dy, ha = marca[3] if len(marca) > 3 else (0, 12, "center")
            ax.annotate(texto, (x, y), xytext=(dx, dy), textcoords="offset points", ha=ha,
                        fontsize=8, color=TEXTO)
    if logy:
        ax.set_yscale("log")
    ax.set_title(titulo, loc="left")
    ax.set_xlabel(xlabel)
    ax.set_ylabel(ylabel)
    if len(series) > 1:
        ax.legend(fontsize=8)
    fig.savefig(ruta)
    plt.close(fig)


def captura_consola(texto, ruta, titulo="Salida de consola"):
    """Renderiza texto de consola como imagen (evidencia de ejecución)."""
    lineas = texto.rstrip("\n").split("\n")
    alto = 0.6 + 0.16 * len(lineas)
    fig = plt.figure(figsize=(8.2, alto))
    fig.patch.set_facecolor("#1e1e1e")
    fig.text(0.02, 1 - 0.25 / alto, titulo, color="#9cdcfe", family="monospace", fontsize=8.5, va="top")
    fig.text(0.02, 1 - 0.5 / alto, "\n".join(lineas), color="#e8e8e8", family="monospace",
             fontsize=7.6, va="top", linespacing=1.35)
    fig.savefig(ruta, facecolor=fig.get_facecolor())
    plt.close(fig)
