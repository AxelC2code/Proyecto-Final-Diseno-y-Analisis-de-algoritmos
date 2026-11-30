"""Casos de prueba (sección 10 del informe).   Ejecutar:  python -m unittest -v

Cubre: caso normal, casos límite (K=0, K>m, R=0), caso especial (punto
inalcanzable, zona prohibida), caso adverso (voraz no óptimo) y propiedades
generales (voraz >= (1-1/e)·óptimo, búsqueda local nunca empeora).
"""
import math
import os
import sys
import unittest

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RAIZ, "src"))
sys.path.insert(0, os.path.join(RAIZ, "experimentos"))

from antenas.modelo import Instancia, PuntoDemanda, Candidato, metricas, instancia_aleatoria
from antenas.algoritmos import fuerza_bruta, voraz, busqueda_local, voraz_cobertura_total
from antenas.geo import punto_en_poligono, latlon_a_km
from antenas.datos import instancia_trujillo, en_zona
from ejecutar_experimentos import instancia_adversa


def mini():
    """3 barrios en línea, 3 candidatos. R = 1 km.
    P0 (x=0, 100 hab), P1 (x=2, 300 hab), P2 (x=4, 200 hab)
    C0 en x=0 cubre P0; C1 en x=1 cubre P0+P1 (400); C2 en x=4 cubre P2.
    """
    d = [PuntoDemanda(0, 0, 0, 100), PuntoDemanda(1, 2, 0, 300), PuntoDemanda(2, 4, 0, 200)]
    c = [Candidato(0, 0, 0), Candidato(1, 1, 0), Candidato(2, 4, 0)]
    return Instancia(d, c, R=1.0)


class TestModelo(unittest.TestCase):
    def test_matriz_cobertura(self):
        inst = mini()
        self.assertEqual(inst.cubre, [[0], [0, 1], [2]])
        self.assertEqual(inst.cubierto_por, [[0, 1], [1], [2]])

    def test_borde_exacto_del_radio_cuenta_como_cubierto(self):
        inst = Instancia([PuntoDemanda(0, 1.0, 0, 5)], [Candidato(0, 0, 0)], R=1.0)
        self.assertEqual(inst.poblacion_cubierta([0]), 5)

    def test_metricas(self):
        inst = mini()
        m = metricas(inst, [1])
        self.assertEqual(m["poblacion_cubierta"], 400)
        self.assertAlmostEqual(m["pct_cobertura"], 400 / 600 * 100)
        self.assertEqual(m["puntos_sin_cobertura"], 1)


class TestAlgoritmos(unittest.TestCase):
    def test_caso_normal(self):
        inst = mini()
        self.assertEqual(sorted(voraz(inst, 2)), [1, 2])               # 400 + 200 = 600
        self.assertEqual(inst.poblacion_cubierta(fuerza_bruta(inst, 2)), 600)

    def test_K_cero(self):
        inst = mini()
        for f in (fuerza_bruta, voraz, busqueda_local):
            self.assertEqual(f(inst, 0), [])

    def test_K_mayor_que_m(self):
        inst = mini()
        self.assertEqual(inst.poblacion_cubierta(fuerza_bruta(inst, 10)), 600)
        # el voraz se detiene cuando ya no hay ganancia: no instala C0 (redundante)
        self.assertEqual(sorted(voraz(inst, 10)), [1, 2])

    def test_radio_cero(self):
        inst = Instancia([PuntoDemanda(0, 0, 0, 10), PuntoDemanda(1, 1, 1, 10)],
                         [Candidato(0, 0, 0), Candidato(1, 5, 5)], R=0.0)
        self.assertEqual(inst.poblacion_cubierta(voraz(inst, 2)), 10)    # solo el punto coincidente

    def test_punto_inalcanzable(self):
        d = [PuntoDemanda(0, 0, 0, 50), PuntoDemanda(1, 50, 50, 999)]   # P1 lejos de todo
        inst = Instancia(d, [Candidato(0, 0, 0)], R=1.0)
        self.assertEqual(inst.poblacion_alcanzable(), 50)
        sol = voraz_cobertura_total(inst)
        self.assertEqual(metricas(inst, sol)["puntos_sin_cobertura"], 1)

    def test_caso_adverso_voraz_no_optimo(self):
        inst = instancia_adversa()
        self.assertEqual(inst.poblacion_cubierta(fuerza_bruta(inst, 2)), 100)
        self.assertEqual(inst.poblacion_cubierta(voraz(inst, 2)), 80)
        self.assertEqual(inst.poblacion_cubierta(busqueda_local(inst, 2)), 100)   # la local lo corrige

    def test_garantia_voraz_y_local_no_empeora(self):
        cota = 1 - 1 / math.e
        for s in range(40):
            inst = instancia_aleatoria(40, 10, R=2.0, lado=8, semilla=s)
            for K in (2, 3):
                opt = inst.poblacion_cubierta(fuerza_bruta(inst, K))
                v = voraz(inst, K)
                vv = inst.poblacion_cubierta(v)
                ll = inst.poblacion_cubierta(busqueda_local(inst, K, v))
                self.assertGreaterEqual(vv, cota * opt - 1e-6)
                self.assertGreaterEqual(ll, vv - 1e-6)
                self.assertLessEqual(ll, opt + 1e-6)
                self.assertLessEqual(len(v), K)

    def test_desempate_por_costo(self):
        d = [PuntoDemanda(0, 0, 0, 10)]
        c = [Candidato(0, 0.5, 0, costo=200), Candidato(1, -0.5, 0, costo=100)]
        self.assertEqual(voraz(Instancia(d, c, R=1.0), 1), [1])        # misma ganancia, más barato


class TestGeoYTrujillo(unittest.TestCase):
    def test_punto_en_poligono(self):
        cuadrado = [(0, 0), (2, 0), (2, 2), (0, 2)]
        self.assertTrue(punto_en_poligono(1, 1, cuadrado))
        self.assertFalse(punto_en_poligono(3, 1, cuadrado))

    def test_conversion_latlon(self):
        x, y = latlon_a_km(-8.1116 + 0.01, -79.0287, -8.1116, -79.0287)
        self.assertAlmostEqual(y, 1.1057, places=3)
        self.assertAlmostEqual(x, 0.0)

    def test_ningun_candidato_en_zona_prohibida(self):
        inst = instancia_trujillo()
        for c in inst.candidatos:
            self.assertFalse(en_zona(c.x, c.y, inst.zonas))

    def test_ninguna_demanda_en_chan_chan_ni_mar(self):
        inst = instancia_trujillo()
        for d in inst.demanda:
            self.assertFalse(en_zona(d.x, d.y, inst.zonas, solo_sin_demanda=True))

    def test_poblacion_total_conservada(self):
        inst = instancia_trujillo()
        self.assertAlmostEqual(inst.poblacion_total(), 1080811, delta=1)

    def test_trujillo_voraz_igual_optimo_K3(self):
        inst = instancia_trujillo()
        self.assertAlmostEqual(inst.poblacion_cubierta(voraz(inst, 3)),
                               inst.poblacion_cubierta(fuerza_bruta(inst, 3)), places=3)


if __name__ == "__main__":
    unittest.main(verbosity=2)
