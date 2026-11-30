from itertools import combinations

# A. Fuerza bruta

def fuerza_bruta(inst, K):
    """prueba TODAS las combinaciones de min (K, m) sitios y devuelve la mejor.

    tiempo: O(C(m, K) * K * n)   Espacio: O(n + K)
    solo es viable para m y K pequeños."""

    K = min(K, inst.m)
    if K <= 0:
        return []
    mejor_valor, mejor_costo, mejor = -1.0, float("inf"), []
    cubierto = [False] * inst.n
    for combo in combinations(range(inst.m), K):
        # evaluar la combinación: unión de los puntos cubiertos
        tocados = []
        valor = 0.0
        for j in combo:
            for i in inst.cubre[j]:
                if not cubierto[i]:
                    cubierto[i] = True
                    tocados.append(i)
                    valor += inst.pesos[i]
        for i in tocados:          # limpiar para la siguiente combinación
            cubierto[i] = False
        costo = sum(inst.candidatos[j].costo for j in combo)
        if valor > mejor_valor + 1e-9 or (abs(valor - mejor_valor) <= 1e-9 and costo < mejor_costo):
            mejor_valor, mejor_costo, mejor = valor, costo, list(combo)
    return mejor


# B. Voraz (greedy)  <- algoritmo seleccionado

def voraz(inst, K, registrar_pasos=False):
    """En cada paso elige el sitio que cubre MÁS población AÚN NO cubierta.

    tiempo: O(K * sum_j |cubre[j]|) <= O(K * m * n)   Espacio: O(n + m)
    garantía: población cubierta >= (1 - 1/e) * óptimo  (~63.2 %).
    Si registrar_pasos=True devuelve también la ganancia de cada iteración. """
    cubierto = [False] * inst.n
    elegido = [False] * inst.m
    solucion, pasos = [], []
    for _ in range(min(K, inst.m)):
        mejor_j, mejor_gan = -1, 0.0
        for j in range(inst.m):
            if elegido[j]:
                continue
            gan = 0.0
            for i in inst.cubre[j]:          # ganancia marginal del sitio j
                if not cubierto[i]:
                    gan += inst.pesos[i]
            if gan > mejor_gan + 1e-9 or (
                mejor_j != -1 and abs(gan - mejor_gan) <= 1e-9
                and inst.candidatos[j].costo < inst.candidatos[mejor_j].costo
            ):
                mejor_j, mejor_gan = j, gan
        if mejor_j == -1:      # ningún sitio aporta: ya no hay nada que ganar
            break
        elegido[mejor_j] = True
        solucion.append(mejor_j)
        for i in inst.cubre[mejor_j]:
            cubierto[i] = True
        pasos.append((mejor_j, mejor_gan))
    return (solucion, pasos) if registrar_pasos else solucion


def voraz_cobertura_total(inst):
    """Variante B: añade antenas (voraz) hasta cubrir toda la población alcanzable. Es el voraz clásico de Set Cover (aproximación H(n) ~ ln n).
    """
    return voraz(inst, inst.m)   # se detiene solo cuando ya no hay ganancia


# C. Búsqueda local (intercambio 1 x 1)

def busqueda_local(inst, K, inicial=None, max_iter=1000):
    """Parte de una solución (por defecto la voraz) y aplica el MEJOR
    intercambio (sacar s, meter c) mientras aumente la poblacion cubierta.

    Tiempo por iteración: O(K * m * d), d = puntos por sitio (<= n).
    Termina en un óptimo LOCAL (ningun intercambio 1x1 mejora).
    """
    sol = list(inicial) if inicial is not None else voraz(inst, K)
    if not sol:
        return sol
    veces = [0] * inst.n                     # nº de antenas que cubren cada punto
    for j in sol:
        for i in inst.cubre[j]:
            veces[i] += 1
    en_sol = [False] * inst.m
    for j in sol:
        en_sol[j] = True

    for _ in range(max_iter):
        mejor_delta, mejor_par = 1e-9, None
        for s in sol:
            # pérdida al quitar s: puntos que SOLO s cubre
            perdida = sum(inst.pesos[i] for i in inst.cubre[s] if veces[i] == 1)
            for i in inst.cubre[s]:
                veces[i] -= 1                # quitar s temporalmente
            for c in range(inst.m):
                if en_sol[c]:
                    continue
                gan = sum(inst.pesos[i] for i in inst.cubre[c] if veces[i] == 0)
                if gan - perdida > mejor_delta:
                    mejor_delta, mejor_par = gan - perdida, (s, c)
            for i in inst.cubre[s]:
                veces[i] += 1                # restaurar s
        if mejor_par is None:                # optimo local alcanzado
            break
        s, c = mejor_par
        sol[sol.index(s)] = c
        en_sol[s], en_sol[c] = False, True
        for i in inst.cubre[s]:
            veces[i] -= 1
        for i in inst.cubre[c]:
            veces[i] += 1
    return sol
