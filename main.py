import argparse
import os
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "src"))
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

from antenas.datos import instancia_trujillo, cargar_parametros, exportar_csv
from antenas.algoritmos import fuerza_bruta, voraz, busqueda_local, voraz_cobertura_total
from antenas.modelo import metricas
from antenas import visualizacion as viz

ALGORITMOS = {
    "fuerza": ("Fuerza bruta", lambda inst, K: fuerza_bruta(inst, K)),
    "voraz": ("Voraz (greedy)", lambda inst, K: voraz(inst, K)),
    "local": ("Voraz + búsqueda local", lambda inst, K: busqueda_local(inst, K)),
}


def imprimir_metricas(nombre, inst, sol, segundos):
    m = metricas(inst, sol)
    print(f"\n=== {nombre} ===")
    print(f"Antenas instaladas     : {m['antenas']}  -> sitios {sol}")
    print(f"Población cubierta     : {m['poblacion_cubierta']:,.0f} de {m['poblacion_total']:,.0f} hab.")
    print(f"% de cobertura         : {m['pct_cobertura']:.2f} %  ({m['pct_de_alcanzable']:.2f} % de lo alcanzable)")
    print(f"Costo total            : S/ {m['costo_total']:,.0f}")
    print(f"Costo por hab. cubierto: S/ {m['costo_por_habitante']:,.2f}")
    print(f"Puntos sin cobertura   : {m['puntos_sin_cobertura']} de {inst.n}")
    print(f"Redundancia            : {m['pct_redundancia']:.2f} % de la población cubierta tiene 2+ antenas")
    print(f"Tiempo de ejecución    : {segundos * 1000:.3f} ms")
    print("Cobertura por distrito :")
    for d, pct in sorted(m["por_distrito"].items(), key=lambda t: -t[1]):
        print(f"   {d:<22} {pct:6.2f} %")
    return m


def main():
    p = cargar_parametros()
    ap = argparse.ArgumentParser(description="Posicionamiento de antenas (máxima cobertura con K antenas)")
    ap.add_argument("--K", type=int, default=p["K"], help="número máximo de antenas (presupuesto)")
    ap.add_argument("--R", type=float, default=p["R_km"], help="radio de cobertura en km")
    ap.add_argument("--malla", choices=["hex", "cuad"], default="hex", help="malla de sitios candidatos")
    ap.add_argument("--algoritmo", choices=list(ALGORITMOS) + ["todos"], default="voraz")
    ap.add_argument("--cobertura-total", action="store_true", help="variante B: cubrir toda la población alcanzable")
    ap.add_argument("--salida", default=os.path.join("resultados", "ejecucion"), help="carpeta de salida")
    args = ap.parse_args()

    if args.K < 0 or args.R < 0:
        ap.error("K y R deben ser no negativos")

    os.makedirs(args.salida, exist_ok=True)
    t0 = time.perf_counter()
    inst = instancia_trujillo(R=args.R, malla=args.malla)
    t_inst = time.perf_counter() - t0
    exportar_csv(inst, args.salida)

    print("POSICIONAMIENTO DE ANTENAS — TRUJILLO METROPOLITANO")
    print(f"Modelo: R = {inst.R} km | K = {args.K} | malla de candidatos = {args.malla}")
    print(f"Entrada: {inst.n} puntos de demanda | {inst.m} sitios candidatos válidos | "
          f"población total {inst.poblacion_total():,.0f} | alcanzable {inst.poblacion_alcanzable():,.0f}")
    print(f"Construcción de la instancia y matriz de cobertura: {t_inst * 1000:.1f} ms")
    viz.mapa_entrada(inst, os.path.join(args.salida, "mapa_entrada.png"))

    if args.cobertura_total:
        t = time.perf_counter()
        sol = voraz_cobertura_total(inst)
        seg = time.perf_counter() - t
        imprimir_metricas("Variante B: voraz hasta cubrir todo lo alcanzable", inst, sol, seg)
        viz.mapa_solucion(inst, sol, os.path.join(args.salida, "mapa_cobertura_total.png"),
                          f"Cobertura total: {len(sol)} antenas (R = {inst.R} km)")
        return

    claves = list(ALGORITMOS) if args.algoritmo == "todos" else [args.algoritmo]
    for clave in claves:
        nombre, f = ALGORITMOS[clave]
        if clave == "fuerza" and args.K > 5:
            print(f"\n[Aviso] Fuerza bruta con K={args.K} y m={inst.m} es inviable "
                  f"(combinaciones enormes). Se omite; use K <= 5.")
            continue
        t = time.perf_counter()
        sol = f(inst, args.K)
        seg = time.perf_counter() - t
        m = imprimir_metricas(nombre, inst, sol, seg)
        viz.mapa_solucion(inst, sol, os.path.join(args.salida, f"mapa_{clave}_K{args.K}.png"),
                          f"{nombre}: K = {args.K}, R = {inst.R} km",
                          f"Cobertura {m['pct_cobertura']:.1f} % · costo S/ {m['costo_total']:,.0f}")
    print(f"\nArchivos generados en: {args.salida}")


if __name__ == "__main__":
    main()
