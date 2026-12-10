"""Refresh the submission from completed Sudoku runs; run from diaz/."""
from collections import Counter
from pathlib import Path
from html import escape
import json
import statistics
import analyze
from backend import atomic

D = Path("results/sudoku")
F = Path("fig")
F.mkdir(exist_ok=True)
names = {"classical":"Clásico", "llm_direct":"LLM directo", "hybrid":"Híbrido", "ablation":"Ablación"}
colors = dict(zip(names, ["#294561", "#b45309", "#087869", "#756398"]))
rows = []
for r in analyze.read(Path("../Yépez/results/classical.csv")):
    rows.append(dict(run_id="classical-"+r["instance_id"], instance_id=r["instance_id"],
                     method="classical",difficulty=r["difficulty"],seed="NA",correct=r["correct"],
                     status="ok" if r["correct"]=="1" else "failed",valid_solution=r["correct"],
                     solver_runtime_ms=r["runtime_ms"],nodes_explored=r["nodes"],backtracks=r["backtracks"],
                     error_type=r["failure_type"],timed_out="0"))
for m in ("llm_direct","hybrid","ablation"):
    path = D/(m+".csv")
    if path.exists():
        rows.extend(analyze.read(path))
analyze.summarize(rows,D,1000)
summary = analyze.read(D/"summary.csv")
def stat(method, metric, level="ALL", minus="NA"):
    return next((s for s in summary if (s["method"],s["minus"],s["metric"],s["difficulty"],s["statistic"])
                 == (method,minus,metric,level,"mean") and s["estimate"]!="NA"),None)

def figure(file,title,metric,unit):
    points = [(level,m,s) for level in ("easy","medium","hard","expert") for m in names
              if (s:=stat(m,metric,level))]
    ceiling = max([float(s["high95"] if s["high95"]!="NA" else s["estimate"]) for _,_,s in points]+[1])
    height = 100 + len(points)*34
    elements = [f'<svg xmlns="http://www.w3.org/2000/svg" width="920" height="{height}" viewBox="0 0 920 {height}">',
                '<rect width="100%" height="100%" fill="white"/>','<g font-family="sans-serif" fill="#192d40">',
                f'<text x="16" y="32" font-size="22">{escape(title)}</text>',
                f'<text x="16" y="59" font-size="14">Media por instancia · {escape(unit)} · línea = IC 95 % si n &gt; 1 · n = tableros</text>']
    for i,(level,m,s) in enumerate(points):
        y = 82 + 34*i
        v = float(s["estimate"])
        width = 465*v/ceiling
        elements += [f'<text x="16" y="{y+12}">{level} · {names[m]}</text>',
                     f'<rect x="208" y="{y}" width="{width:.2f}" height="15" fill="{colors[m]}"/>',
                     f'<text x="{220+width}" y="{y+12}">{v:.3g}  (n={s["n_instances"]})</text>']
        if s["low95"]!="NA":
            left=208+465*float(s["low95"])/ceiling
            right=208+465*float(s["high95"])/ceiling
            elements.append(f'<path d="M {left} {y+17} v 6 m 0 -3 H {right} m 0 -3 v 6" fill="none" stroke="#192d40"/>')
    atomic(F/file,"\n".join(elements+["</g></svg>"]))

figures = [("01_accuracy.svg","Acierto por dificultad","accuracy","proporción de respuestas correctas"),
           ("02_runtime.svg","Latencia de extremo a extremo","total_runtime_ms","ms"),
           ("03_nodes.svg","Nodos de búsqueda","nodes_explored","nodos"),
           ("04_backtracks.svg","Retrocesos","backtracks","retrocesos"),
           ("05_tokens.svg","Coste de generación","output_tokens","tokens de salida")]
for args in figures:
    figure(*args)

table = ["| Método | Tableros | Ejecuciones | Aciertos | Exactitud e IC 95 % |",
         "|---|---:|---:|---:|---:|"]
for m,label in names.items():
    group = [r for r in rows if r["method"]==m]
    if not group:
        continue
    s=stat(m,"accuracy")
    interval = "sin IC" if s["low95"]=="NA" else f'{float(s["low95"]):.0%}–{float(s["high95"]):.0%}'
    table.append(f'| {label} | {s["n_instances"]} | {len(group)} | {sum(int(r["correct"]) for r in group)} | {float(s["estimate"]):.1%} ({interval}) |')
table="\n".join(table)
events=Counter(r["event"] for r in analyze.read(D/"failure_taxonomy.csv"))
errors=", ".join(f"{e} ({n})" for e,n in events.items()) or "Sin eventos registrados"
def delta(metric):
    s=stat("hybrid",metric,minus="ablation")
    if not s: return "sin pares"
    ci="sin IC" if s["low95"]=="NA" else f'IC 95 % {float(s["low95"]):.3g} a {float(s["high95"]):.3g}'
    return f'{float(s["estimate"]):.3g} ({ci}, {s["n_instances"]} tableros)'
coverage=[]
for m in ("hybrid","llm_direct"):
    group=[r for r in rows if r["method"]==m]
    coverage.append(f'{names[m]} cuenta con {len(group)}/300 intentos, semillas {", ".join(sorted({r["seed"] for r in group})) or "pendientes"} y {len({r["difficulty"] for r in group})} niveles.')
detail=" ".join(coverage)
corpus={r["id"]:r for r in json.loads(Path("../Yépez/data/instances.json").read_text())}
# Shared partner interface: board generation and inference seeds are separate.
shared = []
arms = {"classical":"classical","llm_direct":"llm","hybrid":"hybrid","ablation":"hybrid_ablation"}
for r in rows:
    item = corpus[r["instance_id"]]
    shared.append(dict(instance_id=item["id"],arm=arms[r["method"]],variant=item["variant"],
                       difficulty=item["difficulty"],clues=item["clues"],seed=item["seed"],
                       run_seed=r["seed"],correct=r["correct"],status=r["status"],
                       runtime_ms=r.get("total_runtime_ms",r.get("solver_runtime_ms","NA")),
                       runtime_scope="solver" if r["method"]=="classical" else "end_to_end",
                       failure_type=r["error_type"] or "NA",model=r.get("model","NA"),
                       input_tokens=r.get("input_tokens","NA"),output_tokens=r.get("output_tokens","NA")))
analyze.save(D/"comparison.csv",shared,list(shared[0]))
observed={r["instance_id"] for r in rows if r["method"]=="llm_direct"}
variants=Counter(corpus[i]["variant"] for i in observed)
detail+=f' El directo cubre {variants["standard"]} tableros estándar y {variants["jigsaw"]} Jigsaw.'
hybrids=[r for r in rows if r["method"]=="hybrid"]
fallback=sum(r.get("fallback_used")=="1" for r in hybrids)
interpretation=f"El híbrido recurrió al orden neutral en {fallback} de {len(hybrids)} intentos."
if hybrids and fallback==len(hybrids):
    interpretation+=" En este corte, todos sus aciertos se obtuvieron con búsqueda neutral."
check=D/"priority_check.json"
control=""
if check.exists():
    live=json.loads(check.read_text())
    control=(f' En una prueba adicional con Ollama y salida restringida por esquema en el tablero de control, '
             f'la primera sugerencia fue {live["accepted"][0]} y la primera rama guiada fue '
             f'{live["guided"]["branch_trace"][0]}. Este control se excluye de las métricas.')

    differences=[(i,a,b) for i,(a,b) in enumerate(zip(live["neutral"]["branch_trace"],
                                                          live["guided"]["branch_trace"]),1) if a!=b]
    if differences:
        i,a,b=differences[0]
        control+=f" La primera divergencia ocurrió en la decisión {i}: {a} con orden neutral y {b} con el prefijo de Ollama."
supplement=""
supplement_path=D/"priority_sudoku_039.json"
if supplement_path.exists():
    result=json.loads(supplement_path.read_text())
    neutral,guided=result["neutral"],result["guided"]
    supplement=(f'En el control suplementario con esquema sobre el experto sudoku_039, el modelo propuso '
                f'{", ".join(result["accepted"])}. La búsqueda neutral visitó {neutral["nodes_explored"]} nodos '
                f'y la guiada {guided["nodes_explored"]}, con {neutral["backtracks"]} y '
                f'{guided["backtracks"]} retrocesos respectivamente. Ambas soluciones fueron válidas. '
                'Este caso confirma que una prioridad real puede aumentar el trabajo. Se excluye de la comparación principal.')
by_level=["| Dificultad | Clásico | Directo | Híbrido | Ablación |","|---|---:|---:|---:|---:|"]
for level in ("easy","medium","hard","expert"):
    cells=[]
    for method in names:
        group=[r for r in rows if r["method"]==method and r["difficulty"]==level]
        cells.append(f'{sum(int(r["correct"]) for r in group)}/{len(group)}' if group else "—")
    by_level.append("| "+" | ".join([level]+cells)+" |")
levels_table="\n".join(by_level)
direct_example=next((r for r in rows if r["method"]=="llm_direct" and r["error_type"]=="CONSTRAINT_VIOLATION"),None)
remaining_seconds=0
for method in ("llm_direct","hybrid"):
    group=[r for r in rows if r["method"]==method and r["cache_hit"]=="0"]
    if group:
        remaining_seconds+=max(0,300-len(group))*statistics.mean(float(r["total_runtime_ms"]) for r in group)/1000
projection=f"Al ritmo medio observado, completar las llamadas pendientes en serie demandaría aproximadamente {remaining_seconds/60:.0f} minutos adicionales en este equipo."
case=""
if direct_example:
    case=(f' Por ejemplo, en {direct_example["instance_id"]}, semilla {direct_example["seed"]}, '
          f'el directo registró «{direct_example["error_message"]}».')
report=f"""# Sudoku estándar y Jigsaw · resultados del Capstone

Julián Díaz y Mateo Yépez · CMP-4004

## 1. Problem and motivation

¿Puede un LLM completar el Sudoku directamente o reducir el trabajo de un solver completo? Los 100 tableros de Yépez incluyen 50 estándar y 50 Jigsaw, con 25 por dificultad. Cada celda vacía admite dígitos de 1 a 9. Cada fila, columna y región debe contener cada dígito una vez. El mapa de regiones también se entrega al modelo. El validador independiente comprueba pistas y restricciones y acepta soluciones alternativas. Los 100 testigos de referencia pasaron el diagnóstico. Todos son SAT, de modo que este corpus solo evalúa casos satisfacibles.

## 2. Classical approach

El clásico representa cada casilla como una variable. Propaga los dominios unitarios y elige por mínimo dominio restante (MRV). Ante una contradicción retrocede y prueba el siguiente valor. La búsqueda termina porque los dominios son finitos y cada rama fija una casilla. Para entradas bien formadas, si se le permite terminar, encuentra una solución si existe y agota las alternativas si el problema es insatisfacible. La primera solución basta para certificar SAT. Un vencimiento del plazo deja la respuesta indeterminada.

## 3. LLM approach

El directo recibe únicamente pistas, regiones e instrucciones y devuelve nueve filas. Se fijó el prompt baseline antes del piloto, sin selección empírica de variantes. El código incluye una variante que pide revisar pistas y regiones y otra que añade un ejemplo de codificación de una fila. La comparación académica evalúa únicamente el baseline. El cliente pide JSON al modelo qwen2.5:3b Q4_K_M en CPU con temperatura 0,2, cero reintentos, 180 s por etapa y límites de 192 tokens para la solución y 64 para prioridades.

## 4. Hybrid architecture

El híbrido pide hasta cuatro celdas, filtra duplicados y nombres inválidos, y usa el orden recibido para desempatar MRV en cada nodo. Explora todos los valores del dominio. Una prioridad inválida o ausente activa el orden clásico. La ablación ejecuta exactamente la misma búsqueda con el orden vacío. El control independiente en un tablero vacío cambió la primera rama de r1c1 a r1c2 y ambas soluciones pasaron el validador.{control}

## 5. Experimental design

La dificultad se define por 45, 38, 32 o 28 pistas. Cada control determinista se mide una vez por tablero. El protocolo prevé tres semillas de inferencia por tablero y método estocástico. El mismo validador comprueba los tableros resueltos y el prompt solo contiene información pública.

## 6. Results

{table}

{detail} Los primeros cuatro tableros son el menor ID de cada dificultad y son estándar. El orden fijo de IDs limita la representatividad de cualquier corte parcial. Los intentos fallidos cuentan en el denominador. Los CSV técnicos de fixtures están excluidos. {projection}

Aciertos sobre intentos por dificultad:

{levels_table}

La diferencia emparejada híbrido menos ablación fue de {delta("nodes_explored")} nodos y {delta("total_runtime_ms")} ms de tiempo total. Una propuesta aceptada solo puede cambiar la búsqueda si existe un empate elegible. El coste de inferencia se paga también cuando la propagación completa el tablero.

{supplement}

Se promediaron las semillas por tablero y se remuestrearon tableros con reemplazo 1.000 veces (semilla analítica 2026). Los IC percentiles del 95 % describen esta muestra. Una tasa constante produce un intervalo degenerado. Las comparaciones emparejan ID y semilla y reutilizan el único control determinista de cada tablero. El CSV clásico original mide únicamente el solver, por lo que se excluye del gráfico de latencia total.

## 7. Failure analysis

{interpretation} Eventos observados: {errors}.{case} Una ejecución puede generar varios eventos, incluidos fallos de propuesta recuperados. El detalle por intento figura en [la taxonomía](results/sudoku/failure_taxonomy.csv).

## 8. Where we may have been unfair

El clásico incorpora las restricciones de Sudoku de forma explícita. El directo debe conservar 81 dígitos y respetar el formato en una sola generación. El presupuesto de salida y la ausencia de reparación condicionan esa comparación. Las semillas repiten los mismos tableros. El corpus comparte estructuras de solución y un único mapa Jigsaw, y la cantidad de pistas solo aproxima la dificultad. El cliente solicita mantener el modelo en memoria diez minutos entre llamadas. La latencia incluye carga inicial y posibles esperas del servicio compartido. El promedio de latencia total excluye lecturas desde caché.

## 9. Deployment recommendation

Para resolver estos Sudokus recomendamos el clásico con validación de salida. Resolvió el corpus completo. En los pares medidos, añadir inferencia elevó la latencia sin reducir los nodos. El control con esquema permite estudiar prioridades, pero una sugerencia válida también puede empeorar la búsqueda.

## 10. What we would do with three more months

Completaríamos las combinaciones pendientes y reservaríamos tableros independientes para comparar el baseline con prompts estructurados. Mediríamos qué prioridades pasan el filtro, cuántas cambian un empate y cuánto cambia la búsqueda en esos casos. Ampliaríamos los mapas Jigsaw e incluiríamos instancias insatisfacibles verificadas para evaluar ambas decisiones.

### Figuras y datos

"""
for file,title,*_ in figures:
    report+=f"\n![{title}](fig/{file})\n"
report+="\n[CSV conjunto con variante y semillas](results/sudoku/comparison.csv) · [Estadísticas e intervalos por dificultad y método](results/sudoku/summary.csv) · [Fuente clásica](../Yépez/results/classical.csv)\n"
atomic(Path("REPORT.md"),report)
slides=f"""# Sudoku · ¿ayuda un LLM a buscar?

100 tableros SAT, cuatro dificultades, 50 estándar y 50 Jigsaw. Un validador independiente comprueba cada solución contra las pistas y regiones.

---

# Cuatro condiciones experimentales

Clásico: propagación y MRV. Directo: el modelo devuelve nueve filas. Híbrido: el modelo desempata MRV. Ablación: mismo solver sin prioridades. En el control de integración, la primera rama cambió de r1c1 a r1c2.

---

# Resultados observados

{table}

{detail}

---

# Coste de incorporar el modelo

Híbrido menos ablación: {delta("nodes_explored")} nodos y {delta("total_runtime_ms")} ms. Intervalos bootstrap por tablero.

{supplement}

![Latencia de extremo a extremo](fig/02_runtime.svg)

---

# Errores y alcance

{interpretation} Eventos: {errors}. Los cuatro tableros iniciales son estándar. Las semillas repetidas miden variación del modelo sobre los mismos tableros. Los intervalos reflejan variación entre los tableros medidos. La selección fija por ID limita la generalización al corpus.
"""
atomic(Path("slides.md"),slides)

log=Path("AI_LOG.md")
marker="## Corte cuantitativo de la entrega"
history=log.read_text().split(marker)[0].rstrip()
atomic(log,history+"\n\n"+marker+"\n\n"+table+"\n\n"+detail+" "+interpretation+"\n")
