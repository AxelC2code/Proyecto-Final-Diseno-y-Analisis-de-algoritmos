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

## Estructura de la carpeta

```
Proyecto-Antenas-Trujillo/
├── main.py                      ← programa principal (demostración)
├── requirements.txt
├── datos/                       ← ENTRADA del modelo (editable)
│   ├── distritos.json           · centros, radio urbano y población (Censo 2025, INEI)
│   ├── zonas_restringidas.json  · polígonos de Chan Chan, Huacas, Centro Histórico y mar (con fuentes)
│   └── parametros.json          · R, K, costos, tipo de cambio (cada valor con su fuente o supuesto)
├── src/antenas/                 ← CÓDIGO
│   ├── geo.py                   · conversión lat/lon → km, punto en polígono, distancias
│   ├── modelo.py                · Instancia, matriz de cobertura, función objetivo y métricas
│   ├── datos.py                 · genera la instancia de Trujillo (demanda + malla hexagonal)
│   ├── algoritmos.py            · fuerza bruta, voraz, búsqueda local, variante de cobertura total
│   └── visualizacion.py         · mapas y gráficos
├── pseudocodigo/                ← EL VORAZ EXPLICADO PASO A PASO
│   ├── antenas_voraz.psc        · pseudocódigo PSeInt (se ejecuta con F9)
│   ├── diagrama_voraz.md        · diagrama de flujo en Mermaid (GitHub lo dibuja)
│   └── diagrama_voraz.mmd       · el mismo diagrama, para editarlo en mermaid.live
├── tests/test_algoritmos.py     ← 17 casos de prueba (normal, límite, especial, adverso)
├── experimentos/
│   └── ejecutar_experimentos.py ← experimentos E1–E5 y figuras del informe
├── resultados/
│   ├── figuras/                 · PNG usados en el informe
│   ├── tablas/                  · CSV con todas las mediciones
│   └── instancia_base/          · demanda.csv y candidatos.csv (la entrada exacta)
├── informe/
│   ├── Informe_Proyecto_Antenas_Trujillo.docx
│   ├── generar_informe.py       · regenera el .docx a partir de los resultados
│   └── diagramas_flujo.py       · dibuja las Figuras 6A y 6B (diagramas de flujo)
└── exposicion/
    └── guion_exposicion.md      ← guion de menos de 10 minutos y preguntas probables
```

## Cómo ejecutar (en un equipo limpio)

Se necesita Python 3.10 o superior.

```powershell
pip install -r requirements.txt
```

**Demostración** (voraz, K = 8, R = 1 km). Imprime las métricas y guarda los mapas en `resultados/ejecucion/`:
```powershell
python main.py
```

**Comparar los tres algoritmos.** La fuerza bruta solo es viable con K ≤ 5:
```powershell
python main.py --algoritmo todos --K 4
```

**Otro presupuesto, otro radio o la malla cuadrada:**
```powershell
python main.py --K 12 --R 1.5 --malla cuad
```

**Variante B** (mínimo de antenas para cubrir toda la población alcanzable):
```powershell
python main.py --cobertura-total
```

**Pseudocódigo en PSeInt:** abre `pseudocodigo/antenas_voraz.psc` en PSeInt y ejecútalo con F9. Te pide K. Con K = 2 muestra cada vuelta del voraz, que cubre 80 hab., y luego la fuerza bruta, que encuentra el óptimo de 100 hab. Los arreglos empiezan en 1, que es la configuración por defecto de PSeInt.

**Casos de prueba:**
```powershell
python -m unittest discover -s tests -v
```

**Experimentos y figuras** (tarda unos minutos por la fuerza bruta):
```powershell
python experimentos/ejecutar_experimentos.py
```

**Regenerar el informe .docx:**
```powershell
python informe/generar_informe.py
```

## Cómo se relacionan el código, el pseudocódigo y los diagramas

El algoritmo seleccionado (voraz) está escrito tres veces, con la **misma numeración**:

| Dónde | Qué es |
|---|---|
| `src/antenas/algoritmos.py` → `voraz()` | La implementación real, que se usa con los datos de Trujillo |
| `pseudocodigo/antenas_voraz.psc` | La traducción paso a paso a PSeInt. Los comentarios `[1]`…`[15]` marcan los bloques y las letras (`[9a]`, `[9b]`…) los sub-pasos |
| `pseudocodigo/diagrama_voraz.md` y Figuras 6A y 6B del informe | El diagrama de flujo, con los mismos números en cada caja |

Partes del algoritmo:

| Bloques | Qué hacen |
|---|---|
| `[1]`–`[4]` | Preparación: variables, entrada y validación de K, matriz de cobertura e inicialización |
| `[5]`–`[14]` | Bucle externo: pone una antena por vuelta |
| `[7]`–`[12]` | Bucle interno: revisa los m sitios y se queda con el de mayor **ganancia marginal** |
| `[9a]`–`[9e]` | Calculan esa ganancia: la población que el sitio cubriría y que todavía no está cubierta |
| `[10a]`–`[10c]` | Comparan con el mejor de la vuelta; si hay empate, gana el más barato |
| `[13]` | Termina antes si ningún sitio aporta |
| `[14b]`–`[14e]` | Marcan como cubiertos los puntos de la antena nueva |
| `[15]` | Salida |
| `[V1]`–`[V11]` | Verificación con fuerza bruta. Solo está en el `.psc` y en el Mermaid, porque no es parte del voraz |

Diferencia importante: en Python `cubre[j]` es una **lista** con los puntos que alcanza cada sitio, así que el voraz cuesta Θ(K·m·d). En PSeInt es una **matriz** m × n, porque PSeInt no tiene listas de tamaño variable, así que cuesta Θ(K·m·n). La lógica es la misma.

## Supuestos del modelo

- El terreno es plano y la cobertura es un círculo de radio R. No se modelan edificios, interferencia ni capacidad por antena.
- La población de cada distrito se reparte por igual en una malla de puntos cada 400 m, dentro de su radio urbano aproximado.
- Los polígonos de las zonas restringidas son simplificados. El Centro Histórico se trata como **prohibido**, aunque en la realidad no hay una prohibición absoluta, sino que la instalación requiere la intervención del Ministerio de Cultura.
- El costo es una **métrica**, no el objetivo. Se calcula como equipo (US$ 75,000 × tipo de cambio) + permisos (S/ 20,435), con un recargo de 20 % si el sitio está a menos de 500 m de una zona patrimonial.

Las fuentes de cada número están dentro de los archivos JSON de `datos/` y en la sección 13 del informe.
