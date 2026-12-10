# Registro conjunto de asistencia de IA

## Mateo Yépez · contribución clásica

Artificial intelligence was used as a technical support
tool during project development, primarily for:

- Technical documentation and report writing.
- Implementation assistance, debugging and error correction.
- Generation and formatting of experimental figures.

The implementation, validation and experimental results
were tested locally. All reported metrics were obtained
from actual program execution.

El aporte incluye el conjunto de instancias y testigos, el solver clásico, el validador y las mediciones originales. El registro de Mateo no identifica la herramienta por nombre.

## Julián Díaz · contribución LLM e integración

## Validación local posterior autorizada

Fedora, Python 3.15.2, Ryzen 7 5700G (16 CPU lógicas), 14 GiB de RAM. Se creó .venv y se copió .env.example a .env. Las cinco pruebas originales pasaron. Se añadió code/tests/fixture_adapter.py y test_cli.py, y corrigió integration_partner.py para respetar CAPSTONE_ADAPTER. En la última ejecución pasaron siete pruebas y la prueba de integración con el adaptador de fixture. El smoke de los tres métodos usó transcripciones escritas y directorios temporales. La integración nativa falló al faltar data/bridge.json. No hay mediciones del problema académico.

Cliente Ollama 0.22.1 presente. Modelo solicitado qwen2.5:3b, CPU (num_gpu=0). La consulta al servidor, el pull y la solicitud mínima (temperature=0, seed=42, num_predict=4) no pudieron acceder al socket local desde la sesión aislada. Se desconoce el digest instalado. No hubo texto generado ni inferencia verificada. No se ejecutó el benchmark completo.

## Auditoría de continuidad

Julian ejecutó systemctl status ollama, ollama --version, ollama list, ss -ltnp y curl sin proxy a 127.0.0.1:11434. El entorno negó D-Bus, netlink y la creación del socket HTTP. La política de aprobación rechazó la consulta externa. Se observaron el cliente 0.22.1 y la URL local esperada. Digest, servicio del host, memoria, latencia y tokens reales siguen sin medición.

Se añadieron diagnose.py, technical_ollama.py, test_audit.py, la plantilla de bridge, el handoff y el registro técnico aislado. Se revisaron los módulos existentes y se corrigieron cierre de SQLite en interrupciones, validación de números JSON, caché corrupta, plazo del validador, selección dev incompleta, diagnóstico del bridge, evidencia de prioridad y emparejamiento de una única ablación determinista. Se probaron 16 tests locales y la integración con fixture. Todos pasaron. El test de integración real terminó con error por falta del bridge. El fixture cambió su primera visita de dev_a a dev_b. No se generaron mediciones académicas, ni se ejecutó una inferencia real. Se dejó un procedimiento de cinco solicitudes en el anfitrión y un checklist en README.md. Git sigue pendiente de coordinación humana.

## Integración académica y medición en el repositorio compartido · 9 de diciembre de 2026

Julian conectó los 100 registros estándar y Jigsaw de Yépez, validó sus 100 testigos, adaptó los prompts al tablero y al mapa de regiones, y derivó una copia instrumentada del solver para desempatar MRV. El diagnóstico cambió la primera rama de r1c1 a r1c2 con soluciones válidas. Pasaron 16 pruebas unitarias y una prueba de integración con el módulo nativo. La ablación determinista resolvió 100/100. El clásico proviene del CSV original del compañero.

Se confirmó el digest local de qwen2.5:3b y se ejecutó el piloto desde el host. Se fijó baseline por anticipado para priorizar cobertura en el plazo disponible. Se eligieron los menores IDs por estrato y tres semillas. Los registros de Ollama conservaron tanto los fallos del directo como los retornos al orden neutral del híbrido. El informe y las diapositivas se recalculan desde los CSV, con intervalos bootstrap por instancia y cinco figuras. El corte numérico está en REPORT.md y las transcripciones en .llm_cache/. La comprobación adicional con salida restringida por esquema usa un tablero vacío exclusivamente para diagnosticar la integración.

En la prueba adicional, el modelo devolvió r1c1, r3c5 y r7c8. Las trazas coincidieron hasta la octava decisión. En la novena, el control eligió r2c1 y la guía eligió r3c5. Ambos tableros finales fueron válidos. La petición, la respuesta y ambas trazas están en `results/sudoku/priority_check.json`.

Se añadieron dos pruebas de regresión específicas. Comprueban la respuesta directa en estándar y Jigsaw y reproducen los contadores neutrales del solver original en los 100 tableros. El conjunto final aprobó 18 pruebas y la prueba explícita de integración.

En el diagnóstico suplementario sobre sudoku_039, la segunda decisión cambió de r2c2 a r6c6. Ambas soluciones fueron válidas. El orden guiado visitó 197 nodos frente a 139 del neutral. Este experimento con esquema se excluyó del benchmark principal.

## Cierre documental

Julian cotejó los CSV académicos, el diario de reanudación y las transcripciones, adaptó el generador a las diez secciones del informe y completó la guía de reproducción. Las 19 pruebas aprobadas corresponden a la validación histórica descrita arriba. En el cierre solo se regeneraron los entregables derivados.


