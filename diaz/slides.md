# Resolver un CSP con una sola respuesta · 40 s

- El modelo recibe la vista pública y devuelve SAT con asignación o UNSAT.
- Tres prompts compiten en desarrollo. Un validador independiente evalúa el testigo.
- TODO presentar una instancia real y el prompt seleccionado.

---

# Qué aporta el LLM al solver · 50 s

- Propone qué variables explorar primero.
- El filtro conserva nombres conocidos, elimina duplicados y registra descartes.
- El solver elige valores y aplica las restricciones. Un prefijo vacío activa el orden habitual.
- Mostrar el diagrama del reporte y un prefijo real cuando esté disponible.

---

# Comparación experimental · 40 s

- Mismas instancias y dificultades en todos los brazos. Tres semillas por instancia.
- Medir corrección, tiempo total, coste del modelo y trabajo del solver.
- Explicar los intervalos remuestreando instancias completas.

---

# Ablación · 40 s

- Repetir la búsqueda con el prefijo vacío y el mismo presupuesto del solver.
- Comparar tiempo de búsqueda, nodos y coste total con cada instancia emparejada.
- TODO insertar diferencia híbrido menos ablación e intervalo del 95 %.

---

# Errores y resultados · 45 s

- Distinguir un JSON inválido, un testigo rechazado y un UNSAT falso.
- Un fallback puede terminar con una solución correcta.
- TODO mostrar una transcripción real, su registro y una figura comparativa del equipo.

---

# Límites de la evidencia · 25 s

- Un UNSAT sin certificado depende de la etiqueta de referencia.
- Los tiempos dependen del equipo, el modelo y el límite de generación.
- TODO concluir según la incertidumbre observada y ceder la palabra al compañero.

Nota del presentador para la ablación: si el solver neutral es determinista, cada instancia aporta un único control para sus tres comparaciones. Los resultados de fixtures solo respaldan comprobaciones del software.
