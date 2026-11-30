"""Experimentos E1-E5 del informe. Genera tablas (CSV) y figuras (PNG) en /resultados.

    python experimentos/ejecutar_experimentos.py

E1  Brecha voraz vs óptimo (fuerza bruta) — Trujillo y 300 instancias sintéticas
E2  Escalabilidad: tiempo vs número de candidatos m
E3  Curva de cobertura vs K en Trujillo (+ K mínima para cubrir todo = variante B)
E4  Sensibilidad al radio R
E5  Malla hexagonal (panal) vs malla cuadrada
Además: figuras de la demostración (entrada, proceso, resultado, caso especial).
"""
import csv
import math
import os
import statistics
import sys
import time
from itertools import combinations

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RAIZ, "src"))
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

from antenas.datos import instancia_trujillo, exportar_csv
from antenas.algoritmos import fuerza_bruta, voraz, busqueda_local, voraz_cobertura_total
from antenas.modelo import metricas, instancia_aleatoria, Instancia, PuntoDemanda, Candidato
from antenas import visualizacion as viz

FIG = os.path.join(RAIZ, "resultados", "figuras")
TAB = os.path.join(RAIZ, "resultados", "tablas")
os.makedirs(FIG, exist_ok=True)
os.makedirs(TAB, exist_ok=True)


def guardar(nombre, cabecera, filas):
    with open(os.path.join(TAB, nombre), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(cabecera)
        w.writerows(filas)


def cronometrar(f, repeticiones=5):
    """Promedio de tiempo (ms) de f() con time.perf_counter(); devuelve (ms, resultado)."""
    tiempos, res = [], None
    for _ in range(repeticiones):
        t = time.perf_counter()
        res = f()
        tiempos.append((time.perf_counter() - t) * 1000)
    return statistics.mean(tiempos), res


def instancia_adversa():
    """Caso donde el voraz NO es óptimo (K = 2).

    10 puntos sobre una recta, 10 habitantes cada uno, R = 0.7 km:
        izquierda: x = -1.6, -1.5, -0.4, -0.3, -0.2   derecha: x = 0.2, 0.3, 0.4, 1.5, 1.6
    Sitio A (x=-0.9) cubre los 5 de la izquierda = 50; B (x=0.9) los 5 de la derecha = 50.
    Sitio C (x=0) cubre los 6 centrales = 60 -> el voraz lo elige primero.
    Voraz: C + A = 60 + 20 = 80.   Óptimo: A + B = 100.   => 80 % del óptimo.
    """
    xs = [-1.6, -1.5, -0.4, -0.3, -0.2, 0.2, 0.3, 0.4, 1.5, 1.6]
    demanda = [PuntoDemanda(i, x, 0.0, 10, "izq" if x < 0 else "der") for i, x in enumerate(xs)]
    candidatos = [Candidato(0, -0.9, 0.0), Candidato(1, 0.9, 0.0), Candidato(2, 0.0, 0.0)]
    return Instancia(demanda, candidatos, R=0.7, nombre="adversa")


def e1_brecha():
    print("E1 · brecha voraz vs óptimo")
    filas = []
    inst = instancia_trujillo()
    for K in range(1, 7):
        tb, b = cronometrar(lambda: fuerza_bruta(inst, K), 1)
        tv, v = cronometrar(lambda: voraz(inst, K))
        tl, l = cronometrar(lambda: busqueda_local(inst, K))
        ob, ov, ol = (inst.poblacion_cubierta(s) for s in (b, v, l))
        filas.append(["Trujillo", K, round(ob), round(ov), round(ol), round(100 * ov / ob, 2),
                      round(100 * ol / ob, 2), round(tb, 2), round(tv, 3), round(tl, 3)])
        print(f"  Trujillo K={K}: óptimo {ob:,.0f} voraz {ov:,.0f} ({100*ov/ob:.2f} %) "
              f"FB {tb:.1f} ms  voraz {tv:.3f} ms")
    guardar("E1_trujillo_brecha.csv",
            ["instancia", "K", "optimo_fb", "voraz", "voraz_local", "voraz_%opt", "local_%opt",
             "ms_fuerza_bruta", "ms_voraz", "ms_local"], filas)

    # 300 instancias sintéticas con mucho traslape (donde el voraz puede fallar)
    filas, ratios_v, ratios_l = [], [], []
    for s in range(300):
        i = instancia_aleatoria(60, 14, R=2.0, lado=8, semilla=s)
        for K in (3, 4):
            ob = i.poblacion_cubierta(fuerza_bruta(i, K))
            v = voraz(i, K)
            ov = i.poblacion_cubierta(v)
            ol = i.poblacion_cubierta(busqueda_local(i, K, v))
            ratios_v.append(ov / ob)
            ratios_l.append(ol / ob)
            filas.append([s, K, ob, ov, ol, round(100 * ov / ob, 2), round(100 * ol / ob, 2)])
    guardar("E1_sinteticas_brecha.csv",
            ["semilla", "K", "optimo", "voraz", "voraz_local", "voraz_%opt", "local_%opt"], filas)
    resumen = {
        "casos": len(ratios_v),
        "voraz_optimo": sum(1 for r in ratios_v if r > 1 - 1e-9),
        "local_optimo": sum(1 for r in ratios_l if r > 1 - 1e-9),
        "voraz_peor": min(ratios_v) * 100, "local_peor": min(ratios_l) * 100,
        "voraz_prom": statistics.mean(ratios_v) * 100, "local_prom": statistics.mean(ratios_l) * 100,
    }
    guardar("E1_resumen.csv", list(resumen), [list(resumen.values())])
    print("  sintéticas:", resumen)

    adv = instancia_adversa()
    b, v, l = fuerza_bruta(adv, 2), voraz(adv, 2), busqueda_local(adv, 2)
    guardar("E1_caso_adverso.csv", ["algoritmo", "sitios", "poblacion"],
            [["fuerza_bruta", b, adv.poblacion_cubierta(b)], ["voraz", v, adv.poblacion_cubierta(v)],
             ["voraz+local", l, adv.poblacion_cubierta(l)]])
    print(f"  caso adverso: FB {adv.poblacion_cubierta(b)} voraz {adv.poblacion_cubierta(v)} "
          f"local {adv.poblacion_cubierta(l)}")
    return resumen


def e2_escalabilidad():
    print("E2 · escalabilidad")
    filas = []
    ms = [10, 20, 40, 80, 160, 320, 640, 1280]
    serie_fb, serie_v, serie_l = [], [], []
    for m in ms:
        inst = instancia_aleatoria(500, m, R=1.0, lado=10, semilla=1)
        tv, _ = cronometrar(lambda: voraz(inst, 3))
        tl, _ = cronometrar(lambda: busqueda_local(inst, 3), 3)
        if m <= 160:
            tb, _ = cronometrar(lambda: fuerza_bruta(inst, 3), 1)
        else:
            tb = float("nan")
        combos = math.comb(m, 3)
        filas.append([m, 500, 3, combos, round(tb, 2), round(tv, 3), round(tl, 3)])
        serie_v.append(tv)
        serie_l.append(tl)
        if m <= 160:
            serie_fb.append(tb)
        print(f"  m={m:5d}: FB {tb:10.2f} ms  voraz {tv:8.3f} ms  local {tl:8.3f} ms  C(m,3)={combos:,}")
    guardar("E2_escalabilidad.csv",
            ["m_candidatos", "n_demanda", "K", "combinaciones_C(m,K)", "ms_fuerza_bruta", "ms_voraz", "ms_local"], filas)
    viz.linea([("Fuerza bruta", ms[:len(serie_fb)], serie_fb, viz.NARANJA),
               ("Voraz", ms, serie_v, viz.AZUL),
               ("Voraz + búsqueda local", ms, serie_l, viz.AGUA)],
              os.path.join(FIG, "E2_escalabilidad.png"),
              "Tiempo de ejecución vs. número de candidatos (n = 500, K = 3)",
              "m (sitios candidatos)", "tiempo (ms, escala log)", logy=True)

    # fuerza bruta vs K (m fijo) — explosión combinatoria
    filas = []
    inst = instancia_trujillo()
    for K in range(1, 7):
        tb, _ = cronometrar(lambda: fuerza_bruta(inst, K), 1)
        filas.append([K, inst.m, math.comb(inst.m, K), round(tb, 2)])
    guardar("E2_fuerza_bruta_vs_K.csv", ["K", "m", "combinaciones", "ms_fuerza_bruta"], filas)


def e3_curva_K():
    print("E3 · cobertura vs K")
    inst = instancia_trujillo()
    sol, pasos = voraz(inst, inst.m, registrar_pasos=True)
    total = inst.poblacion_total()
    acum, xs, ys, filas = 0.0, [], [], []
    for k, (j, gan) in enumerate(pasos, 1):
        acum += gan
        m = metricas(inst, sol[:k])
        xs.append(k)
        ys.append(100 * acum / total)
        filas.append([k, j, round(gan), round(acum), round(100 * acum / total, 2),
                      round(m["costo_total"]), round(m["costo_por_habitante"], 2)])
    guardar("E3_curva_K.csv", ["K", "sitio_agregado", "ganancia_marginal", "poblacion_acumulada",
                               "pct_cobertura", "costo_total_soles", "costo_por_hab"], filas)
    k90 = next(k for k, y in zip(xs, ys) if y >= 90)
    viz.linea([("Voraz", xs, ys, viz.AZUL)], os.path.join(FIG, "E3_cobertura_vs_K.png"),
              "Cobertura de población vs. número de antenas (Trujillo, R = 1 km)",
              "K (antenas)", "% de población cubierta",
              marcar=[(8, ys[7], f"K=8: {ys[7]:.1f} %", (10, -6, "left")),
                      (k90, ys[k90 - 1], f"90 % con K={k90}", (10, -14, "left"))])
    # Figura de PROCESO: ganancia marginal por iteración (rendimientos decrecientes)
    fig, ax = viz.plt.subplots(figsize=(7, 3.6))
    ax.bar([k for k, _ in enumerate(pasos, 1)], [g for _, g in pasos], color=viz.AZUL, width=0.7)
    ax.set_title("Proceso del voraz: población nueva que aporta cada antena elegida", loc="left")
    ax.set_xlabel("iteración (antena nº)")
    ax.set_ylabel("habitantes nuevos cubiertos")
    fig.savefig(os.path.join(FIG, "fig2_proceso_voraz.png"))
    viz.plt.close(fig)
    print(f"  K=8 -> {ys[7]:.2f} %, 90 % con K={k90}, total con K={xs[-1]}")
    return xs, ys


def e4_radio():
    print("E4 · sensibilidad a R")
    filas = []
    for R in (0.5, 1.0, 1.5, 2.0):
        inst = instancia_trujillo(R=R)
        m8 = metricas(inst, voraz(inst, 8))
        tot = voraz_cobertura_total(inst)
        filas.append([R, inst.m, round(m8["pct_cobertura"], 2), len(tot),
                      round(100 * inst.poblacion_alcanzable() / inst.poblacion_total(), 2)])
        print(f"  R={R}: m={inst.m} cobertura K=8 {m8['pct_cobertura']:.2f} %  antenas p/ todo {len(tot)}")
    guardar("E4_sensibilidad_R.csv", ["R_km", "candidatos", "pct_cobertura_K8", "antenas_cobertura_total",
                                      "pct_alcanzable"], filas)
    return filas


def e5_hex_vs_cuad():
    print("E5 · panal hexagonal vs malla cuadrada")
    filas, series = [], []
    for malla, color, nombre in (("hex", viz.AZUL, "Malla hexagonal (panal)"),
                                 ("cuad", viz.NARANJA, "Malla cuadrada")):
        inst = instancia_trujillo(malla=malla)
        tot = voraz_cobertura_total(inst)
        sol, pasos = voraz(inst, len(tot), registrar_pasos=True)
        acum, ys = 0.0, []
        for _, g in pasos:
            acum += g
            ys.append(100 * acum / inst.poblacion_total())
        series.append((nombre, list(range(1, len(ys) + 1)), ys, color))
        m = metricas(inst, tot)
        filas.append([malla, inst.m, len(tot), round(m["pct_cobertura"], 2), round(m["costo_total"]),
                      round(m["pct_redundancia"], 2), round(ys[7], 2)])
        print(f"  {malla}: candidatos {inst.m}, antenas p/ todo {len(tot)}, redundancia {m['pct_redundancia']:.1f} %")
    guardar("E5_hex_vs_cuadrada.csv", ["malla", "candidatos", "antenas_cobertura_total", "pct_cobertura_final",
                                       "costo_total_soles", "pct_redundancia", "pct_cobertura_K8"], filas)
    viz.linea(series, os.path.join(FIG, "E5_hex_vs_cuadrada.png"),
              "Hexágonos vs. cuadrados: cobertura acumulada por antena", "K (antenas)",
              "% de población cubierta")
    return filas


def figuras_demo():
    """Figuras 1-4 del informe (sección 9)."""
    print("Figuras de demostración")
    inst = instancia_trujillo()
    exportar_csv(inst, os.path.join(RAIZ, "resultados", "instancia_base"))
    viz.mapa_entrada(inst, os.path.join(FIG, "fig1_entrada.png"))
    sol = voraz(inst, 8)
    m = metricas(inst, sol)
    viz.mapa_solucion(inst, sol, os.path.join(FIG, "fig3_resultado_K8.png"),
                      "Resultado del voraz: K = 8 antenas, R = 1 km",
                      f"Cobertura {m['pct_cobertura']:.1f} % · costo S/ {m['costo_total']:,.0f} · "
                      f"números = orden de elección")
    tot = voraz_cobertura_total(inst)
    m = metricas(inst, tot)
    viz.mapa_solucion(inst, tot, os.path.join(FIG, "fig4_caso_especial_cobertura_total.png"),
                      f"Caso especial: cubrir todo lo alcanzable → {len(tot)} antenas",
                      f"{m['puntos_sin_cobertura']} puntos quedan sin cobertura: ningún sitio permitido los alcanza")


def solo_figuras():
    """Regenera las figuras a partir de los CSV ya calculados (sin repetir la fuerza bruta)."""
    figuras_demo()
    e3_curva_K()
    e5_hex_vs_cuad()
    e2 = list(csv.DictReader(open(os.path.join(TAB, "E2_escalabilidad.csv"), encoding="utf-8")))
    ms = [int(r["m_candidatos"]) for r in e2]
    fb = [(int(r["m_candidatos"]), float(r["ms_fuerza_bruta"])) for r in e2 if r["ms_fuerza_bruta"] != "nan"]
    viz.linea([("Fuerza bruta", [m for m, _ in fb], [t for _, t in fb], viz.NARANJA),
               ("Voraz", ms, [float(r["ms_voraz"]) for r in e2], viz.AZUL),
               ("Voraz + búsqueda local", ms, [float(r["ms_local"]) for r in e2], viz.AGUA)],
              os.path.join(FIG, "E2_escalabilidad.png"),
              "Tiempo de ejecución vs. número de candidatos (n = 500, K = 3)",
              "m (sitios candidatos)", "tiempo (ms, escala log)", logy=True)


if __name__ == "__main__":
    t0 = time.perf_counter()
    if "--figuras" in sys.argv:
        solo_figuras()
        sys.exit(0)
    figuras_demo()
    e1_brecha()
    e2_escalabilidad()
    e3_curva_K()
    e4_radio()
    e5_hex_vs_cuad()
    print(f"\nListo en {time.perf_counter() - t0:.1f} s. Tablas en resultados/tablas, figuras en resultados/figuras.")
