# Registro de asistencia de IA

El 9 de diciembre de 2026, Julián solicitó a Codex preparar su parte del capstone. Definió la división con su compañero, las restricciones experimentales y la prohibición de ejecutar validaciones o inferencias durante la implementación.

Codex inspeccionó el directorio vacío Proyecto_IA, una copia local del setup y de la rúbrica general de duelos, y consultó la documentación pública del curso. Escribió code/protocol.py, backend.py, deadline.py, bench.py, partner_adapter.py, analyze.py y los tests de code/tests/. Preparó el contrato, README, REPORT, slides, este registro, .env.example y los archivos de estructura. Propuso el orden de variables como intervención de búsqueda, el prefijo vacío como control, la persistencia transaccional y el remuestreo por instancia. Los ejemplos de prompt y los fixtures de tests tienen fines didácticos.

Trabajo humano pendiente: cotejar propuesta y Duel 2; conectar y revisar la semántica del adaptador con el compañero; revisar código y ejecutar tests; fijar versión del modelo; recoger datos y transcripciones; inspeccionar errores; calcular resultados y completar la interpretación, figuras y presentación. Las afirmaciones de rendimiento requieren resultados reales. No se ejecutaron tests, verificaciones de funcionamiento, benchmarks ni modelos durante esta intervención. No se instalaron dependencias ni se hicieron commits.

## Validación local posterior autorizada

Fedora, Python 3.15.2, Ryzen 7 5700G (16 CPU lógicas), 14 GiB de RAM. Se creó .venv y se copió .env.example a .env. Las cinco pruebas originales pasaron. Codex añadió code/tests/fixture_adapter.py y test_cli.py, y corrigió integration_partner.py para respetar CAPSTONE_ADAPTER. En la última ejecución pasaron siete pruebas y la prueba de integración con el adaptador de fixture. El smoke de los tres métodos usó transcripciones escritas y directorios temporales. La integración nativa falló al faltar data/bridge.json. No hay mediciones del problema académico.

Cliente Ollama 0.22.1 presente. Modelo solicitado qwen2.5:3b, CPU (num_gpu=0). La consulta al servidor, el pull y la solicitud mínima (temperature=0, seed=42, num_predict=4) no pudieron acceder al socket local desde la sesión aislada. Se desconoce el digest instalado. No hubo texto generado ni inferencia verificada. No se ejecutó el benchmark completo.

## Auditoría de continuidad

Codex ejecutó systemctl status ollama, ollama --version, ollama list, ss -ltnp y curl sin proxy a 127.0.0.1:11434. El entorno negó D-Bus, netlink y la creación del socket HTTP. La política de aprobación rechazó la consulta externa. Se observaron el cliente 0.22.1 y la URL local esperada. Digest, servicio del host, memoria, latencia y tokens reales siguen sin medición.

Se añadieron diagnose.py, technical_ollama.py, test_audit.py, la plantilla de bridge, el handoff y el registro técnico aislado. Se revisaron los módulos existentes y se corrigieron cierre de SQLite en interrupciones, validación de números JSON, caché corrupta, plazo del validador, selección dev incompleta, diagnóstico del bridge, evidencia de prioridad y emparejamiento de una única ablación determinista. Se probaron 16 tests locales y la integración con fixture. Todos pasaron. El test de integración real terminó con error por falta del bridge. El fixture cambió su primera visita de dev_a a dev_b. No se generaron mediciones académicas, ni se ejecutó una inferencia real. Se dejó un procedimiento de cinco solicitudes en el anfitrión y un checklist en README.md. Git sigue pendiente de coordinación humana.
