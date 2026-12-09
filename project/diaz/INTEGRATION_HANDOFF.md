# CMP4004 · Entrega para integrar el método clásico

Julián ejecutará el directo y el híbrido sobre las mismas instancias del clásico. Para conectar tu trabajo, comparte los siguientes archivos del repositorio con sus rutas originales y revisión. Si los nombres difieren, basta indicar las rutas reales.

| Entrega | Información necesaria |
|---|---|
| Propuesta aprobada y guía de Duel 2 | Pregunta académica, garantías esperadas, semántica de cada restricción y formato de la taxonomía. |
| Archivos de instancias y lector | Particiones identificables dev y benchmark, IDs estables, al menos 100 instancias finales en cuatro niveles originales. Indica cómo se generaron y cómo se evitó solapamiento. |
| Archivo de ground truth | Correspondencia entre ID y SAT/UNSAT, procedencia de cada etiqueta y testigos SAT o certificados disponibles. Mantener etiquetas y testigos fuera de la vista pública. |
| Código del solver y sus módulos importados | Entrada pública, timeout, semilla, punto de selección de variables, política neutral y si el solver neutral es determinista. |
| Validador y dependencias | Función independiente que comprueba el testigo completo y todas las restricciones. Adjuntar versiones de dependencias y comandos de instalación. |
| Resultados del clásico | CSV crudo, revisión del solver, entorno, política de timeout, nodos y backtracks si están disponibles. |
| Mapeo para nuestro runner | Entregar data/bridge.json basado en data/bridge.example.json o indicar el módulo compatible con CAPSTONE_ADAPTER. |

El módulo de enlace llama a tres funciones: instances(split), solve(native, order, seed, timeout) y validate(native, assignment). El contrato con los esquemas de entrada y salida está en [data/CONTRACT.md](data/CONTRACT.md). Si el lector devuelve otros tipos, la conversión se hace en un envoltorio. El código ejecutable de ejemplo en code/tests/fixture_adapter.py es un doble de prueba exclusivo de la suite.

Para demostrar el consumo de prioridades, necesitamos un caso dev donde el solver pueda elegir entre dos variables libres. Registrar en contadores.branch_trace los nombres elegidos **en el punto real de ramificación**, antes de explorar valores. El diagnóstico compara la primera decisión neutral con la observada al sugerir otra variable. Una traza vacía es admisible si la propagación resuelve una instancia. El diagnóstico requiere al menos un caso con cambio observable. Preservar todos los valores legales y las restricciones originales. Documentar el significado exacto de nodes_explored y backtracks. La ausencia de una métrica se representa mediante NA.

Desde project/diaz, ejecutar python code/diagnose.py para comprobar estructura, etiquetas, distribución y prioridad. Para reproducir la integración después, conservar estos archivos en el repositorio compartido cuando el equipo lo cree.
