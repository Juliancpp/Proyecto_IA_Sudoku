import copy
from pathlib import Path
import tempfile
import time
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import fixture_adapter
from test_methods import analyze, bench, Fault, parse
from diagnose import check_priority, dataset
from deadline import deadline


class Audit(unittest.TestCase):
    def test_invalid_json_numbers(self):
        for raw in ('{"x":NaN}','{"x":1e999}','{"x":Infinity}'):
            with self.assertRaises(Fault):
                parse(raw)

    def test_deadline(self):
        with self.assertRaises(TimeoutError), deadline(.02):
            time.sleep(1)

    def test_data_defects(self):
        original, = fixture_adapter.instances("dev")
        for edit in ("duplicate","truth","empty","leak","domain"):
            def instances(split):
                if split == "dev":
                    return [original]
                row, = fixture_adapter.instances(split)
                if edit=="duplicate":
                    return [original]
                if edit=="empty":
                    return []
                if edit=="truth":
                    row["expected"]="UNKNOWN"
                if edit=="leak":
                    row["public"]["expected"]="SAT"
                if edit=="domain":
                    row["public"]["domains"]["benchmark_a"]=[1,1]
                return [row]
            with self.subTest(edit), self.assertRaises(ValueError):
                dataset(SimpleNamespace(instances=instances))

    def test_priority_ignored(self):
        def ignores(native, order, seed, timeout):
            return fixture_adapter.solve(native,(),seed,timeout)
        adapter = SimpleNamespace(solve=ignores,validate=fixture_adapter.validate)
        with self.assertRaisesRegex(ValueError,"sin evidencia"):
            check_priority(adapter,list(fixture_adapter.instances("dev")),1)

    def test_interrupted_resume(self):
        with tempfile.TemporaryDirectory() as tmp:
            args = SimpleNamespace(results=Path(tmp),method="ablation",limit=1,instance=None,
                difficulty=None,seeds=[42,123],timeout=5,temperature=.2,backend="ollama",model="m",
                model_version="v",max_tokens=5,retries=0,experiment_id="test",revision="1",resume=True)
            initial = bench.evaluate
            def interrupt(item,method,req,row,adapter,args):
                if row["seed"]==123:
                    raise KeyboardInterrupt()
                return initial(item,method,req,row,adapter,args)
            with patch.dict("os.environ",CAPSTONE_ADAPTER="fixture_adapter"):
                with patch("bench.evaluate",side_effect=interrupt), self.assertRaises(KeyboardInterrupt):
                    bench.run(args)
                initial_row, = analyze.read(args.results/"ablation.csv")
                bench.run(args)
                old,new = analyze.read(args.results/"ablation.csv")
                self.assertEqual(old,initial_row)
                self.assertNotEqual(old["run_id"],new["run_id"])

    def test_cluster_pairing(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = dict(difficulty="easy",experiment_id="test",error_type="NA",status="ok",run_id="test")
            rows = [dict(base,instance_id=i,method=m,seed=s,correct=c) for i,m,s,c in [
                ("x","hybrid","42","1"),("x","hybrid","123","1"),("y","hybrid","42","0"),
                ("x","ablation","NA","0"),("y","ablation","NA","0")]]
            analyze.summarize(rows,Path(tmp),100)
            result, = [r for r in analyze.read(Path(tmp)/"summary.csv") if r["difficulty"]=="ALL"
                       and r["metric"]=="accuracy" and r["method"]=="hybrid" and r["minus"]=="ablation"]
            self.assertEqual((result["estimate"],result["n_instances"],result["n_rows"]),("0.5","2","3"))
            self.assertEqual((float(result["low95"]),float(result["high95"])),(0,1))

    def test_ollama_wire_contract(self):
        from io import BytesIO
        import json
        from backend import generate
        req = dict(backend="ollama", model="fixture", prompt="JSON", seed=123, max_tokens=12,
                   temperature=.2, endpoint="http://127.0.0.1:11434")
        with patch("backend.urlopen",return_value=BytesIO(b'{"response":"{}","done":true}')) as send:
            self.assertTrue(generate(req,1)["done"])
        request = send.call_args.args[0]
        payload = json.loads(request.data)
        self.assertEqual(request.full_url,req["endpoint"]+"/api/generate")
        self.assertEqual(payload["options"],dict(temperature=.2,seed=123,num_predict=12,num_gpu=0))
        self.assertEqual(payload["format"],"json")

    def test_single_neutral_run(self):
        with tempfile.TemporaryDirectory() as tmp:
            args = SimpleNamespace(results=Path(tmp),method="ablation",limit=1,instance=None,
                difficulty=None,seeds=[42,123,2026],timeout=5,temperature=.2,backend="ollama",model="m",
                model_version="v",max_tokens=5,retries=0,experiment_id="test",revision="1",resume=True,
                deterministic_ablation=True)
            with patch.dict("os.environ",CAPSTONE_ADAPTER="fixture_adapter"):
                bench.run(args)
                bench.run(args)
            row, = analyze.read(args.results/"ablation.csv")
            self.assertEqual((row["seed"],row["correct"]),("NA","1"))

    def test_corrupt_cache_is_not_model_failure(self):
        from backend import CacheError, infer
        from protocol import digest
        req = {"seed":42,"timeout":1,"retries":0}
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp)/(digest(req)+".json")).write_text("{")
            with self.assertRaises(CacheError):
                infer(req,tmp,"offline")
