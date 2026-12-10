"""Separate live integration check using a JSON schema on the empty development board."""
import argparse
import json
import os
from pathlib import Path
from urllib.request import Request, urlopen

from backend import atomic
from protocol import order, parse, prompt
import sudoku_bridge as bridge

parser = argparse.ArgumentParser()
parser.add_argument("--instance",help="ID de tablero para control suplementario")
args = parser.parse_args()
if args.instance:
    item = next(i for i in bridge.instances("benchmark") if i["id"]==args.instance)
else:
    item = next(bridge.instances("dev"))
domains = item["public"]["domains"]
schema = {"type":"object","properties":{"order":{"type":"array","items":{
    "type":"string","enum":list(domains)},"minItems":1,"maxItems":3}},
    "required":["order"],"additionalProperties":False}
payload = {"model":"qwen2.5:3b","stream":False,"format":schema,"options":{
    "temperature":0.2,"seed":42,"num_predict":64,"num_gpu":0},
    "prompt":"On an empty 9x9 standard Sudoku, choose three distinct blank cells to try first. Use coordinates r1c1 to r9c9. Return JSON."}
if args.instance:
    payload["prompt"] = prompt(item["public"],"order")[1]
endpoint = os.getenv("OLLAMA_URL","http://127.0.0.1:11434")
request = Request(endpoint+"/api/generate",json.dumps(payload).encode(),{"Content-Type":"application/json"})
with urlopen(request,timeout=180) as response:
    body=json.load(response)
assert body["done"] and body.get("done_reason")!="length"
hints, rejected=order(parse(body["response"]),domains)
assert hints
record={"instance_id":item["id"],"request":payload,"response":body["response"],"accepted":hints,
        "rejected":rejected,"scope":"schema-constrained development check; excluded from benchmark"}
for label,prefix in (("neutral",[]),("guided",hints)):
    solution, counts=bridge.solve(item["native"],prefix,42,180)
    assert bridge.validate(item["native"],solution["assignment"])
    record[label]=counts
if not args.instance:
    assert record["guided"]["branch_trace"][0]==hints[0]
else:
    record["scope"]="supplementary schema-constrained check on original puzzle; excluded from benchmark"
file = "priority_check.json" if not args.instance else f"priority_{item['id']}.json"
atomic(Path("results/sudoku")/file,json.dumps(record,indent=2))
print({label:record[label]["branch_trace"][:3] for label in ("neutral","guided")})
