# Posicionamiento de antenas de internet en Trujillo Metropolitano

Proyecto final del curso **Análisis de Algoritmos y Estrategias de Programación** (UPN, 2026-2), opción 04.

**Problema (máxima cobertura):** hay un presupuesto de **K antenas** y cada una cubre a la población que está a menos de **R km**. Las antenas solo pueden ir en **sitios candidatos permitidos**, es decir, fuera de Chan Chan, de las Huacas del Sol y de la Luna, del Centro Histórico y del mar. Hay que elegir en qué sitios instalarlas para **maximizar la población cubierta**.

Se implementaron y compararon tres algoritmos:

| Algoritmo | Papel | Garantía | Tiempo |
|---|---|---|---|
| Fuerza bruta | Referencia exacta | Óptimo | O(C(m,K)·K·n) |
| **Voraz (greedy)** | **Algoritmo seleccionado** | ≥ (1 − 1/e) ≈ 63 % del óptimo | O(K·m·n) |
| Voraz + búsqueda local | Mejora | Óptimo local (intercambio 1×1) | O(iter·K·m·n) |

Los sitios candidatos son los centros de una **malla hexagonal** con separación R·√3. Es la idea del panal de abejas: los hexágonos cubren el plano sin huecos y con el mínimo traslape.

---

**Demostración**
(voraz, K = 8, R = 1 km). Imprime las métricas y guarda los mapas en `resultados/ejecucion/`:
```powershell
python main.py
```

**Comparar los tres algoritmos.** La fuerza bruta solo es viable con K ≤ 5:
```powershell
python main.py --algoritmo todos --K 4
```

## Supuestos del modelo

- El terreno es plano y la cobertura es un círculo de radio R. No se modelan edificios, interferencia ni capacidad por antena.
- La población de cada distrito se reparte por igual en una malla de puntos cada 400 m, dentro de su radio urbano aproximado.
- Los polígonos de las zonas restringidas son simplificados. El Centro Histórico se trata como **prohibido**, aunque en la realidad no hay una prohibición absoluta, sino que la instalación requiere la intervención del Ministerio de Cultura.
- El costo es una **métrica**, no el objetivo. Se calcula como equipo (US$ 75,000 × tipo de cambio) + permisos (S/ 20,435), con un recargo de 20 % si el sitio está a menos de 500 m de una zona patrimonial.

Las fuentes de cada número están dentro de los archivos JSON de `datos/` y en la sección 13 del informe.
