# CMP4004 · Métodos directo e híbrido

Estado de la entrega: implementación escrita. Integración de los datos y las funciones nativas, revisión de la propuesta, ejecución y conclusiones pendientes. Python 3.10+ y biblioteca estándar. El directorio Proyecto_IA estaba vacío durante la preparación. El apellido de entrega adoptado es diaz.

## Preparar Fedora

Desde el directorio project/diaz del clon:

```bash
sudo dnf install -y python3 curl
python3 -m venv .venv
source .venv/bin/activate
cp -n .env.example .env
source .env
python -m unittest discover -s code/tests -p 'test_*.py' -v
```

Si falta Ollama, instalarlo mediante el instalador oficial. El modelo local y el backend manual están descritos en la [guía de la materia](https://github.com/aproano2/cmp-4004-fall26/blob/main/resources/setup.md).

```bash
curl -fsSL https://ollama.com/install.sh -o /tmp/cmp4004-install-ollama.sh
sh /tmp/cmp4004-install-ollama.sh
sudo systemctl start ollama
ollama pull "$MODEL"
export MODEL_VERSION="$(curl -fsS "$OLLAMA_URL/api/tags" | python -c 'import json,os,sys; print(next(x["digest"] for x in json.load(sys.stdin)["models"] if x["name"]==os.environ["MODEL"]))')"
```

Guardar el digest y versión de Ollama junto con CPU, RAM, versión Python, revisión del código y adaptador antes del estudio. Mantener modelo, opciones, equipo y política de calentamiento constantes. Para reproducir offline, exportar el mismo MODEL_VERSION guardado sin consultar Ollama. MODEL_VERSION identifica el modelo declarado por el operador. La generación local solicita CPU. El backend manual se activa con --backend manual --model NOMBRE --model-version VERSION. Registrar interfaz, fecha y condiciones, usar una conversación nueva por solicitud. Temperatura y semilla del backend manual son parámetros solicitados sin garantía de aplicación. Su latencia incluye interacción humana.

## Conectar el trabajo del compañero

Leer [el contrato](data/CONTRACT.md). Preparar el adaptador y hacer su módulo importable desde code/ o mediante PYTHONPATH. El lector nativo decide la ruta de los archivos originales. Dev y benchmark necesitan referencias independientes, sin fixtures. La integración manual usa las instancias dev y el solver real.

```bash
python -m unittest discover -s code/tests -p 'integration_*.py' -v
python code/bench.py --method llm_direct --limit 1 --seeds 42 --results results/smoke --experiment-id smoke --resume
```

## Congelar el prompt en desarrollo

```bash
python code/bench.py --method dev --results results/dev --experiment-id dev --resume
export PROMPT="$(python code/analyze.py --select --results results/dev)"
```

El runner de desarrollo prueba las tres variantes con cada instancia y semilla. Selección por número de aciertos en las mismas celdas. El orden de desempate fijado es baseline, structured y fewshot. Completar el runner antes de seleccionar. Conservar prompt_experiments.csv y el valor de PROMPT.

## Ejecutar y reanudar

```bash
python code/bench.py --method llm_direct --prompt "$PROMPT" --resume
python code/bench.py --method hybrid --resume
python code/bench.py --method ablation --resume
python code/analyze.py
```

Repetir el mismo comando tras una interrupción. Conservar runs.sqlite, diario transaccional desde el cual se reconstruyen los CSV. Cada fila terminada, incluso fallida, se conserva. Una interrupción durante una petición puede requerir repetir esa petición. Los resultados de una configuración adicional deben ir en otro directorio y experiment-id. Cambiar STUDY_REVISION al cambiar adaptador, código o etiquetas. La identidad incorpora prompt, contenido de instancia, modelo, revisión, semilla y presupuestos. Añadir --instance ID, --limit N o --difficulty NIVEL para subconjuntos. Usar --seeds 42 123 2026, --timeout 180, --temperature 0.2, --max-tokens 768 y --retries 0 para explicitar los valores principales. --cache off conserva evidencia en results/transcripts pero desactiva la reutilización. La entrega oficial usa --cache on (predeterminado).

Reevaluar desde caché en otro directorio, con el mismo experiment-id y configuración. Hace falta el validador y, para el híbrido, el solver local. Un fallo de caché offline detiene el proceso para conservar la distinción entre ausencia de evidencia y error de método.

```bash
python code/bench.py --method llm_direct --prompt "$PROMPT" --cache offline --results results/replay --resume
python code/bench.py --method hybrid --cache offline --results results/replay --resume
```

La caché incluye transcripciones fallidas, intentos, metadatos de respuesta y tiempo original. cache_read_ms mide la lectura; total_runtime_ms mide la ejecución observada. El análisis omite tiempos totales de replay para comparaciones de latencia. llm_runtime_ms y tokens de una fila recuperada describen la petición original. Semillas nominales distintas generan claves distintas también en manual.

## Análisis y entrega

Compartir results/{llm_direct,hybrid,ablation,summary,failure_taxonomy}.csv, results/dev/prompt_experiments.csv, el prompt seleccionado y .llm_cache/. Incorporar el clásico, una vez exportado al contrato, con:

```bash
python code/analyze.py --classic results/classic.csv
```

summary.csv incluye dificultad, método, comparador, métrica, estadístico, denominadores y extremos low95/high95. Para graficar, usar barras asimétricas estimate−low95 y high95−estimate. Si un intervalo falta, indicar muestra insuficiente. Failure_taxonomy incluye un registro por evento; una fila del benchmark puede tener varios. El CSV crudo es la fuente de denominadores. El informe detalla los estimandos. Las cinco figuras corresponden al compañero.

## Diagnóstico y validación técnica

Antes del benchmark definitivo, completar data/bridge.json con los nombres reales de data/bridge.example.json y ejecutar python code/diagnose.py. El intercambio con el compañero está en [INTEGRATION_HANDOFF.md](INTEGRATION_HANDOFF.md). La demostración con fixtures puede reproducirse con CAPSTONE_ADAPTER=fixture_adapter PYTHONPATH=code/tests python code/diagnose.py --fixture.

Con el servicio Ollama disponible, ejecutar python code/technical_ollama.py desde el entorno activado. Usa los dos fixtures, una semilla y cinco solicitudes previstas sin reintentos: tres variantes en desarrollo, directo e híbrido en el fixture de benchmark. La ablación, reanudación y replay offline no requieren solicitudes adicionales. Mantener results/technical_validation y su caché al repetir. El script guarda digest, versión del servidor y memoria del modelo cargado según /api/ps. La memoria reportada corresponde al modelo cargado, no al pico RSS del sistema. Los CSV y las transcripciones se guardan solo en ese directorio. El conjunto técnico es insuficiente para inferencia estadística.

Para el estudio con un solver neutral confirmado determinista usar python code/bench.py --method ablation --deterministic-ablation --resume. Con 100 instancias produce 100 controles emparejables con las tres semillas de cada brazo. Si la neutralidad del solver incluye decisiones aleatorias, omitir --deterministic-ablation y usar las mismas tres semillas. Cada corrida se confirma en SQLite. Los CSV se actualizan tras la primera corrida nueva, cada diez y al terminar. Ctrl+C conserva los registros confirmados. Repetir el mismo comando con --resume reconstruye la exportación. La ETA se basa en las corridas observadas en la invocación actual y puede variar al cambiar de dificultad.

## Checklist de entrega académica

- [x] Métodos directo, híbrido y ablación con caché, CSV progresivos, reanudación y pruebas técnicas.
- [x] Diseño emparejado por instancia, tres semillas nominales y límites de confianza para las barras de error.
- [ ] Integrar propuesta, guía específica de Duel 2, solver, etiquetas, datos y validador.
- [ ] Revisar semántica pública, referencia independiente y completitud del solver bajo prioridades.
- [ ] Confirmar CPU, digest, tokens y replay con Ollama en Fedora.
- [ ] Congelar el prompt en desarrollo y ejecutar los tres brazos sobre el benchmark final.
- [ ] Incorporar clásico, cinco figuras, limitaciones, conclusiones y transcripciones.
- [ ] Reproducir desde un clon limpio y actualizar AI_LOG.md, reporte y presentación.
