"""Modelo simplificado del problema de posicionamiento de antenas.

Problema (variante de MÁXIMA COBERTURA):
    Dados
      - n puntos de demanda i, cada uno con población w_i y posición (x_i, y_i),
      - m sitios candidatos j donde se PUEDE instalar una antena,
      - un radio de cobertura R (km) y un presupuesto de K antenas,
    elegir un conjunto S de sitios con |S| <= K que MAXIMICE la población
    cubierta:  sum(w_i) para todo i tal que exista j en S con dist(i, j) <= R.
"""
from dataclasses import dataclass, field
import random

from .geo import distancia


@dataclass
class PuntoDemanda:
    id: int
    x: float
    y: float
    poblacion: float
    distrito: str = ""


@dataclass
class Candidato:
    id: int
    x: float
    y: float
    costo: float = 1.0
    cerca_patrimonio: bool = False


@dataclass
class Instancia:
    """Datos de entrada + matriz de cobertura precalculada."""
    demanda: list
    candidatos: list
    R: float
    zonas: list = field(default_factory=list)   # solo para dibujar
    nombre: str = "instancia"

    def __post_init__(self):
        self.construir_cobertura()

    def construir_cobertura(self):
        """Matriz de cobertura en forma de listas de adyacencia.

        cubre[j]       -> índices de puntos de demanda que cubre el candidato j
        cubierto_por[i]-> índices de candidatos que alcanzan al punto i
        Costo: O(n * m) comparaciones de distancia.
        """
        n, m = len(self.demanda), len(self.candidatos)
        self.cubre = [[] for _ in range(m)]
        self.cubierto_por = [[] for _ in range(n)]
        for j, c in enumerate(self.candidatos):
            for i, d in enumerate(self.demanda):
                if distancia((c.x, c.y), (d.x, d.y)) <= self.R + 1e-9:
                    self.cubre[j].append(i)
                    self.cubierto_por[i].append(j)
        self.pesos = [d.poblacion for d in self.demanda]

    @property
    def n(self):
        return len(self.demanda)

    @property
    def m(self):
        return len(self.candidatos)

    def poblacion_total(self):
        return sum(self.pesos)

    def poblacion_alcanzable(self):
        """Población que podría cubrirse si se instalaran TODOS los candidatos."""
        return sum(self.pesos[i] for i in range(self.n) if self.cubierto_por[i])

    def poblacion_cubierta(self, solucion):
        """Función objetivo: población cubierta por el conjunto de sitios dado."""
        cubiertos = set()
        for j in solucion:
            cubiertos.update(self.cubre[j])
        return sum(self.pesos[i] for i in cubiertos)


def metricas(inst, solucion):
    """Métricas de evaluación de una solución (lista de índices de candidatos)."""
    veces = [0] * inst.n
    for j in solucion:
        for i in inst.cubre[j]:
            veces[i] += 1
    total = inst.poblacion_total()
    alcanzable = inst.poblacion_alcanzable()
    cubierta = sum(w for w, v in zip(inst.pesos, veces) if v > 0)
    redundante = sum(w for w, v in zip(inst.pesos, veces) if v > 1)
    costo = sum(inst.candidatos[j].costo for j in solucion)

    por_distrito = {}
    for d, v in zip(inst.demanda, veces):
        tot, cub = por_distrito.get(d.distrito, (0.0, 0.0))
        por_distrito[d.distrito] = (tot + d.poblacion, cub + (d.poblacion if v > 0 else 0))

    return {
        "antenas": len(solucion),
        "poblacion_total": total,
        "poblacion_cubierta": cubierta,
        "pct_cobertura": 100.0 * cubierta / total if total else 0.0,
        "pct_de_alcanzable": 100.0 * cubierta / alcanzable if alcanzable else 0.0,
        "costo_total": costo,
        "costo_por_habitante": costo / cubierta if cubierta else float("inf"),
        "puntos_sin_cobertura": sum(1 for v in veces if v == 0),
        "pct_redundancia": 100.0 * redundante / cubierta if cubierta else 0.0,
        "por_distrito": {k: (100.0 * c / t if t else 0.0) for k, (t, c) in por_distrito.items()},
    }


def instancia_aleatoria(n, m, R=1.0, lado=10.0, semilla=0):
    """Instancia sintética reproducible (para pruebas de rendimiento).

    n puntos de demanda con población aleatoria [100, 1000] y m candidatos,
    todos distribuidos uniformemente en un cuadrado de 'lado' km.
    """
    rnd = random.Random(semilla)
    demanda = [PuntoDemanda(i, rnd.uniform(0, lado), rnd.uniform(0, lado),
                            rnd.randint(100, 1000), "sintetico") for i in range(n)]
    candidatos = [Candidato(j, rnd.uniform(0, lado), rnd.uniform(0, lado))
                  for j in range(m)]
    return Instancia(demanda, candidatos, R, nombre=f"aleatoria_n{n}_m{m}_s{semilla}")
