# Sudoku estándar y Jigsaw · resultados del Capstone

**Julián Díaz y Mateo Yépez**

CMP4004 · Inteligencia Artificial · Proyecto final · Diciembre de 2026

**Pregunta experimental** · ¿Puede una prioridad sugerida por un modelo de lenguaje reducir el coste de resolver un Sudoku verificable?

## 1. Problem and motivation

¿Puede un LLM completar el Sudoku directamente o reducir el trabajo de un solver completo? Los 100 tableros de Yépez incluyen 50 estándar y 50 Jigsaw, con 25 por dificultad. Cada celda vacía admite dígitos de 1 a 9. Cada fila, columna y región debe contener cada dígito una vez. El mapa de regiones también se entrega al modelo. El validador independiente comprueba pistas y restricciones y acepta soluciones alternativas. Los 100 testigos de referencia pasaron el diagnóstico. Todos son SAT, de modo que este corpus solo evalúa casos satisfacibles.

## 2. Classical approach

Modelamos el problema como un CSP (X, D, C) [1]. X contiene 81 variables x(r,c), con r,c entre 1 y 9. Para una pista p, D(r,c) = {p}; para un blanco, D(r,c) = {1,…,9}. C exige AllDifferent en cada fila, columna y región. En el Sudoku estándar las regiones son cajas de 3 × 3; en Jigsaw se leen del mapa irregular. La implementación aplica desigualdades entre pares que comparten una unidad.

El clásico representa cada casilla como una variable. Propaga los dominios unitarios y elige por mínimo dominio restante (MRV). Al fijar un valor, lo elimina de los dominios vecinos y propaga cada nuevo singleton. MRV [2] desempata por coordenada, y se exploran valores en orden ascendente sobre copias del estado. Ante una contradicción retrocede y prueba el siguiente valor. La búsqueda termina porque los dominios son finitos y cada rama fija una casilla. Para entradas bien formadas, si se le permite terminar, encuentra una solución si existe y agota las alternativas si el problema es insatisfacible. La primera solución basta para certificar SAT. Un vencimiento del plazo deja la respuesta indeterminada.

## 3. LLM approach

Qwen2.5 es una familia de modelos generativos [3]. Las configuraciones y resultados siguientes corresponden a nuestra evaluación local mediante la API de Ollama [4]. El directo recibe únicamente pistas, regiones e instrucciones y devuelve nueve filas. Se fijó el prompt baseline antes del piloto, sin selección empírica de variantes. El código incluye una variante que pide revisar pistas y regiones y otra que añade un ejemplo de codificación de una fila. La comparación académica evalúa únicamente el baseline. El cliente pide JSON al modelo qwen2.5:3b Q4_K_M en CPU con temperatura 0,2, cero reintentos, 180 s por etapa y límites de 192 tokens para la solución y 64 para prioridades.

## 4. Hybrid architecture

En esta división de trabajo, la generación neuronal orienta una decisión de búsqueda y las restricciones simbólicas determinan qué soluciones son admisibles [5]. Limitar la intervención al desempate conserva la completitud y permite aislar el efecto de la prioridad.

![Arquitectura híbrida](fig/architecture.svg)

El híbrido pide hasta cuatro celdas, filtra duplicados y nombres inválidos, y usa el orden recibido para desempatar MRV en cada nodo. Explora todos los valores del dominio. Una prioridad inválida o ausente activa el orden clásico. La ablación ejecuta exactamente la misma búsqueda con el orden vacío. El control independiente en un tablero vacío cambió la primera rama de r1c1 a r1c2 y ambas soluciones pasaron el validador. En una prueba adicional con Ollama y salida restringida por esquema en el tablero de control, la primera sugerencia fue r1c1 y la primera rama guiada fue r1c1. Este control se excluye de las métricas. La primera divergencia ocurrió en la decisión 9: r2c1 con orden neutral y r3c5 con el prefijo de Ollama.

## 5. Experimental design

Siguiendo la consigna del curso [8], comparamos métodos sobre entradas comunes. El contraste emparejado permite estudiar el coste de un componente bajo condiciones observadas [6]. La dificultad se define por 45, 38, 32 o 28 pistas. Cada control determinista se mide una vez por tablero. El protocolo prevé tres semillas de inferencia por tablero y método estocástico. El mismo validador comprueba los tableros resueltos y el prompt solo contiene información pública.

## 6. Results

### Duel Scorecard [9]

| Eje | Clásico | LLM directo | Híbrido | Evidencia |
|---|---|---|---|---|
| Corrección | 100/100 | 0/24 | 24/24 | Tabla de exactitud con IC |
| Garantía | Completo si termina | Sin garantía | Misma búsqueda completa si termina | Secciones 2–4 |
| Coste mediano por intento | 3 nodos [2; 4] | 380 tokens [380; 380] | 286,3 tokens [286; 286,7] | summary.csv |
| Latencia mediana / p95 | 0,84 / 1,41 ms (solver) | 10,53 / 11,76 s | 3,50 / 7,46 s | summary.csv |
| Reproducibilidad | Orden fijo | Tres semillas | Tres semillas y fallback | Cinco repeticiones idénticas pendientes |
| Escalabilidad | 25 tableros/nivel | 2 tableros/nivel | 2 tableros/nivel | Figura 6 y tabla por nivel |
| Interpretabilidad | Solución verificable | Filas contrastables | Prioridad y solución contrastables | Validador y trazas |
| Fallo observado | Ninguno | Pistas o formato | Propuesta inválida recuperada | Figura 7 |

Los corchetes indican IC del 95 %. Para mediana y p95 de latencia, respectivamente, los IC son [0,80; 0,89] y [1,11; 2,24] ms en el clásico, [10,42; 10,76] y [10,55; 12,30] s en el directo, y [3,45; 5,03] y [3,52; 8,77] s en el híbrido. El directo carece de soluciones correctas para estimar coste por éxito.

### Exactitud y ablación

| Método | Tableros | Ejecuciones | Aciertos | Exactitud e IC 95 % |
|---|---:|---:|---:|---:|
| Clásico | 100 | 100 | 100 | 100.0% (100%–100%) |
| LLM directo | 8 | 24 | 0 | 0.0% (0%–0%) |
| Híbrido | 8 | 24 | 24 | 100.0% (100%–100%) |
| Ablación | 100 | 100 | 100 | 100.0% (100%–100%) |

Híbrido cuenta con 24/300 intentos, semillas 123, 2026, 42 y 4 niveles. LLM directo cuenta con 24/300 intentos, semillas 123, 2026, 42 y 4 niveles. El directo cubre 4 tableros estándar y 4 Jigsaw. Los primeros cuatro tableros son el menor ID de cada dificultad y son estándar. El orden fijo de IDs limita la representatividad de cualquier corte parcial. Los intentos fallidos cuentan en el denominador. Los CSV técnicos de fixtures están excluidos. El corte suma 248 ejecuciones académicas. Faltan 276 por método estocástico para completar el protocolo.

Aciertos sobre intentos por dificultad:

| Dificultad | Clásico | Directo | Híbrido | Ablación |
|---|---:|---:|---:|---:|
| easy | 25/25 | 0/6 | 6/6 | 25/25 |
| medium | 25/25 | 0/6 | 6/6 | 25/25 |
| hard | 25/25 | 0/6 | 6/6 | 25/25 |
| expert | 25/25 | 0/6 | 6/6 | 25/25 |

La diferencia emparejada híbrido menos ablación fue de 0 (IC 95 % 0 a 0, 8 tableros) nodos y 4,33 (IC 95 % 3,47 a 5,66, 8 tableros) s de tiempo total. Una propuesta aceptada solo puede cambiar la búsqueda si existe un empate elegible. El coste de inferencia se paga también cuando la propagación completa el tablero.

En el control suplementario con esquema sobre el experto sudoku_039, el modelo propuso r3c4, r5c9, r6c6. La búsqueda neutral visitó 139 nodos y la guiada 197, con 253 y 373 retrocesos respectivamente. Ambas soluciones fueron válidas. Este caso confirma que una prioridad real puede aumentar el trabajo. Se excluye de la comparación principal.

Para los intervalos bootstrap [7], se promediaron las semillas por tablero y se remuestrearon tableros con reemplazo 1.000 veces (semilla analítica 2026). Los IC percentiles del 95 % describen esta muestra. Una tasa constante produce un intervalo degenerado. Las comparaciones emparejan ID y semilla y reutilizan el único control determinista de cada tablero. El CSV clásico original mide únicamente el solver, por lo que se excluye del gráfico de latencia total.

## 7. Failure analysis

El híbrido recurrió al orden neutral en 24 de 24 intentos. En este corte, todos sus aciertos se obtuvieron con búsqueda neutral. Eventos observados: CONSTRAINT_VIOLATION (18), INVALID_FORMAT (6), INVALID_LLM_PROPOSAL (24), FALLBACK_TRIGGERED (24). Por ejemplo, en sudoku_001, semilla 42, el directo registró «pista modificada». Una ejecución puede generar varios eventos, incluidos fallos de propuesta recuperados. El detalle por intento figura en [la taxonomía](results/failure_taxonomy.csv).

En el clásico y la ablación hubo cero fallos finales en 100 intentos cada uno. Los errores de formato y las violaciones de pistas se detectan automáticamente. Una declaración UNSAT errónea podría pasar inadvertida sin testigo SAT o búsqueda exhaustiva. Una prioridad válida pero costosa exige comparar trazas o tiempos para detectar su efecto.

## 8. Where we may have been unfair

El clásico incorpora las restricciones de Sudoku de forma explícita. El directo debe conservar 81 dígitos y respetar el formato en una sola generación. El presupuesto de salida y la ausencia de reparación condicionan esa comparación. Las semillas repiten los mismos tableros. El corpus comparte estructuras de solución y un único mapa Jigsaw, y la cantidad de pistas solo aproxima la dificultad. El cliente solicita mantener el modelo en memoria diez minutos entre llamadas. La latencia incluye carga inicial y posibles esperas del servicio compartido. El promedio de latencia total excluye lecturas desde caché.

## 9. Deployment recommendation

Monitorizaríamos tasa de salidas válidas, tiempos límite y latencia p95 por dificultad. Reconsideraríamos la guía si un estudio emparejado más amplio redujera la latencia total manteniendo la validez. Para resolver estos Sudokus recomendamos el clásico con validación de salida. Resolvió el corpus completo. En los pares medidos, añadir inferencia elevó la latencia sin reducir los nodos. El control con esquema permite estudiar prioridades, pero una sugerencia válida también puede empeorar la búsqueda.

## 10. What we would do with three more months

Completaríamos las combinaciones pendientes y reservaríamos tableros independientes para comparar el baseline con prompts estructurados. Mediríamos qué prioridades pasan el filtro, cuántas cambian un empate y cuánto cambia la búsqueda en esos casos. Ampliaríamos los mapas Jigsaw e incluiríamos instancias insatisfacibles verificadas para evaluar ambas decisiones.

### Figuras y datos

Las figuras 1–5 muestran los IC por tablero y el tamaño muestral de cada grupo. La figura 6 traza la dificultad mediante el número de pistas en tableros de tamaño fijo. La figura 7 cuenta eventos en el registro completo de este corte.

![Exactitud](fig/01_accuracy.png)

![Latencia total](fig/02_runtime.png)

![Nodos explorados](fig/03_nodes.png)

![Retrocesos](fig/04_backtracks.png)

![Tokens de salida](fig/05_tokens.png)

![Escalabilidad por dificultad](fig/06_scaling.png)

![Taxonomía de errores](fig/07_errors.png)

[Comparación](results/comparison.csv) · [Estadísticas](results/summary.csv) · [Referencia clásica](results/classical.csv)

### Referencias bibliográficas

[1] S. Russell y P. Norvig, *Artificial Intelligence: A Modern Approach*, 3.ª ed., Pearson, 2010, cap. 6, «Constraint Satisfaction Problems». [Índice de los autores](https://aima.cs.berkeley.edu/3rd-ed/contents.html).

[2] University of California, Berkeley, *CS 188: Introduction to Artificial Intelligence*, §2.4, «Ordering», s. f. [Texto de la asignatura](https://inst.eecs.berkeley.edu/~cs188/textbook/csp/ordering.html).

[3] Qwen Team, «Qwen2.5 Technical Report», arXiv:2412.15115, 2024. [Informe técnico](https://arxiv.org/abs/2412.15115).

[4] Ollama, «Generate a response», *API reference*, s. f. [Documentación de la API](https://docs.ollama.com/api/generate).

[5] T. R. Besold et al., «Neural-Symbolic Learning and Reasoning: A Survey and Interpretation», arXiv:1711.03902, 2017. [Artículo](https://arxiv.org/abs/1711.03902).

[6] J. N. Hooker, «Needed: An Empirical Science of Algorithms», *Operations Research*, vol. 42, n.º 2, pp. 201–212, 1994. [doi:10.1287/opre.42.2.201](https://doi.org/10.1287/opre.42.2.201).

[7] B. Efron y R. J. Tibshirani, *An Introduction to the Bootstrap*, Chapman & Hall, 1993. [doi:10.1007/978-1-4899-4541-9](https://doi.org/10.1007/978-1-4899-4541-9).

[8] CMP-4004, «Capstone Project», repositorio oficial de la asignatura, Fall 2026. [Consigna, entregables y rúbrica](https://github.com/aproano2/cmp-4004-fall26/blob/4358befedfb03767bf169cf4faeb996c4afe26a1/project/capstone.md).

[9] CMP-4004, «The Duel Scorecard», repositorio oficial de la asignatura, Fall 2026. [Ocho ejes de evaluación](https://github.com/aproano2/cmp-4004-fall26/blob/4358befedfb03767bf169cf4faeb996c4afe26a1/resources/duel-scorecard.md).
