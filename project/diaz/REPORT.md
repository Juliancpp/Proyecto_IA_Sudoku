# CMP4004 · Contribución de los métodos LLM e híbrido

## Problema e interfaz

TODO al integrar la propuesta: identificar el problema, describir una variable, un dominio y una restricción reales, y verificar que la pregunta de decisión y la representación conservan la semántica del problema. La infraestructura recibe una vista pública del CSP, un objeto nativo para el solver y una etiqueta de referencia reservada a evaluación.

## Método LLM directo

El prompt presenta la descripción, los dominios y las restricciones de la instancia. La respuesta pide SAT con una asignación completa o UNSAT con una asignación vacía. Se implementaron tres variantes: baseline zero-shot, instrucciones explícitas para comprobar dominios y restricciones, y esas instrucciones acompañadas de dos ejemplos didácticos independientes. Los ejemplos ilustran un caso satisfacible y otro imposible. Una misma instancia y semilla recibe una sola respuesta evaluada, sin retroalimentación del validador. Los reintentos de transporte son configurables y su valor principal es cero. El parser comprueba estructura, variables y pertenencia a dominios. El validador del equipo evalúa cada testigo completo; la referencia independiente permite calificar UNSAT.

TODO después del desarrollo: registrar tamaños por dificultad, aciertos de las tres variantes, desempates, versión seleccionada y digest del modelo.

## Arquitectura híbrida y ablación

```mermaid
flowchart TD
    I[Instancia pública] --> L[LLM propone orden de variables]
    L --> P[Parser y filtro de nombres y duplicados]
    P -->|Prefijo válido| S[Solver CSP del equipo]
    P -->|Sin propuesta utilizable| N[Orden clásico habitual]
    A[Ablación] --> N
    N --> S
    I --> S
    S -->|SAT con asignación| V[Validador independiente]
    S -->|UNSAT| G[Comparación con referencia]
    V --> G
    G --> R[Registro experimental]
```

La prioridad puede cambiar qué rama explora primero el solver y cuánto tarda en encontrar un testigo. Solo se suministran identificadores de variables. La completitud depende de que el solver explore todos los valores permitidos y conserve sus restricciones, y de que termine la búsqueda. El tiempo máximo puede impedir esa terminación. Una propuesta mal formada o un fallo de inferencia registrado activa el orden neutral. Las sugerencias parcialmente válidas se filtran. La ablación llama al mismo solver y al mismo validador con el prefijo vacío en todas las instancias. El coste total incluye el trabajo que requiere cada método. Los presupuestos de generación y búsqueda son por etapa; el híbrido puede consumir la suma. Comparar también el tiempo y los nodos del solver por separado.

## Diseño y análisis

El benchmark completo exige al menos 100 instancias, cuatro dificultades originales y tres semillas. El desarrollo usa otra partición. Las comparaciones conservan etiquetas, máquina, modelo y límites por etapa. La política neutral puede repetirse para emparejar costes con cada semilla. La unidad de análisis es la instancia. Para cada métrica se promedian primero las semillas disponibles de la instancia. La media global da igual peso a cada instancia. Mediana, desviación estándar muestral, P90 y P95 describen la distribución de estos promedios por instancia. Los percentiles usan interpolación lineal. En diferencias se restan valores del mismo ID y semilla antes de promediar. Una referencia clásica determinista con semilla NA puede emparejarse con cada semilla del otro brazo.

Los intervalos percentiles del 95 % remuestrean instancias con reemplazo, con 1.000 réplicas y semilla analítica fija. Con una sola instancia el intervalo queda ausente. Con pocos casos o tasas extremas el bootstrap puede dar intervalos degenerados. Los intervalos describen variación entre las instancias observadas; la generalización depende del muestreo. El agregado global refleja la mezcla de dificultades del corpus.

Cada intento terminal fallido cuenta como cero en accuracy y sigue en el denominador. La tasa de éxito operativo terminal coincide con accuracy para estos métodos. La validez del testigo se calcula sobre candidatos SAT que llegaron al validador. Los timeouts conservan el tiempo observado y tienen su propio indicador, incluido un timeout de generación recuperado por el híbrido. Los tiempos son observaciones limitadas por el presupuesto. El coste sin contador se marca NA. Los agregados informan número de filas disponibles y número de instancias. Las comparaciones parciales solo cubren la intersección con observaciones aplicables. Comprobar cobertura por brazo antes de publicar. El tiempo total agregado excluye recuperaciones desde caché.

## Fallos, despliegue y limitaciones

Un JSON ilegible, una asignación parcial y una variable ausente del dominio requieren diagnósticos diferentes. El registro conserva las propuestas filtradas y distingue el evento operacional de fallback del resultado terminal. Un UNSAT falso puede pasar inadvertido sin referencia o certificado. Una traducción incompleta de las restricciones a la vista pública puede sesgar sistemáticamente al modelo; un defecto compartido del lector y del validador también puede ocultar errores. Antes del uso real hay que contrastar ambas representaciones con las reglas originales. En producción, una respuesta SAT se puede verificar con el validador. Un timeout deja la satisfacibilidad sin resolver. CPU, cuantización, longitud máxima de salida y tiempo de calentamiento condicionan cualquier comparación de latencias.

TODO tras los experimentos: completar la tabla con cifras y referencias a filas, incluir casos representativos por método, diferencias híbrido menos ablación e intervalos. Informar también beneficios nulos o perjuicios. Revisar manualmente las transcripciones antes de atribuir confianza, rechazo deliberado o causa de un timeout.

| Eje Duel | Clásico | Directo | Híbrido | Evidencia prevista |
|---|---|---|---|---|
| Corrección | TODO equipo | TODO | TODO | summary.csv |
| Garantía | TODO equipo | Testigo SAT verificable | Condiciones del solver descritas arriba | Contrato |
| Coste y latencia | TODO equipo | TODO | TODO | CSV crudos y summary.csv |
| Reproducibilidad y escala | TODO equipo | TODO | TODO | Semillas, caché, dificultad |
| Interpretabilidad | TODO equipo | Asignación | Asignación y prefijo sugerido | Transcripción y CSV |
| Fallos | TODO equipo | TODO | TODO | failure_taxonomy.csv |

Trabajo futuro: medir si el efecto del orden se mantiene con nuevos tamaños y otra muestra independiente. TODO para despliegue: decidir con el equipo qué tasa de error y coste son admisibles al conocer los resultados.

Para un solver neutral determinista confirmado, la ablación puede medirse una vez por instancia. Las diferencias por semilla se calculan contra ese mismo control antes de promediar por instancia. Este diseño produciría 300 ejecuciones por brazo con LLM y 100 controles para 100 instancias. La auditoría local verificó el emparejamiento y la reanudación con fixtures. El servicio Ollama y la integración académica siguen pendientes de validación en el anfitrión.
