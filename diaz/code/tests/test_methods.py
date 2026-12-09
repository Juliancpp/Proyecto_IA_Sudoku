import json
import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import analyze
import bench
from backend import infer
from protocol import Fault, answer, order, parse, prompt

PUBLIC = {"description":"fixture", "domains":{"a":[1]}, "constraints":["a = 1"]}
ITEM = dict(id="fixture",public=PUBLIC,native="opaque",expected="SAT",difficulty="easy")
SAT = dict(status="SAT",assignment={"a":1})


class Methods(unittest.TestCase):
    def test_prompt_and_schema(self):
        prompts = [prompt(PUBLIC,k) for k in ("baseline","structured","fewshot","order")]
        self.assertEqual(len(set(prompts)),4)
        self.assertTrue(all(v.endswith("-v1") and "opaque" not in p for v,p in prompts))
        for raw in ("{","[]",'{"a":1,"a":2}'):
            with self.assertRaises(Fault):
                parse(raw)
        for assignment,kind in (({},"INCOMPLETE_SOLUTION"),({"b":1},"HALLUCINATED_VARIABLE"),
                                ({"a":True},"INVALID_ASSIGNMENT")):
            with self.assertRaises(Fault) as exc:
                answer(dict(status="SAT",assignment=assignment),PUBLIC["domains"])
            self.assertEqual(exc.exception.kind,kind)
        self.assertEqual(order({"order":["a","b","a"]}, PUBLIC["domains"]),(["a"],["b","a"]))
        with self.assertRaises(Fault):
            order({"order":[],"constraints":[]}, PUBLIC["domains"])

    def test_cache(self):
        with tempfile.TemporaryDirectory() as tmp:
            req = dict(timeout=5,retries=1,seed=42)
            transport = Mock(side_effect=[ConnectionError(),{"response":"{}","done":True}])
            rec,hit,_ = infer(req,tmp,"on",transport)
            self.assertFalse(hit)
            self.assertEqual(len(rec["attempts"]),2)
            self.assertEqual(infer(req,tmp,"offline",transport)[:2],(rec,True))
            with self.assertRaises(FileNotFoundError):
                infer(dict(req,seed=43),tmp,"offline",transport)
            self.assertEqual(transport.call_count,2)

    def test_pipeline(self):
        for method,body,error,hints,ok in [
                ("hybrid",{"order":["a"]},None,("a",),True),
                ("hybrid",{},None,(),True),("hybrid",{},"TIMEOUT",(),True),
                ("ablation",{},None,(),True),("llm_direct",SAT,None,None,False),
                ("llm_direct",{},"BACKEND_ERROR",None,False),
                ("llm_direct",{},"INCOMPLETE_RESPONSE",None,False)]:
            with self.subTest(method=method,error=error):
                adapter = Mock()
                adapter.solve.return_value = SAT,{}
                adapter.validate.return_value = ok
                last = {"body":{"response":json.dumps(body)},"error":error}
                result = ({"attempts":[last],"original_ms":15},False,None)
                row = {"seed":42}
                with patch("bench.infer",return_value=result) as llm:
                    bench.evaluate(ITEM,method,{},row,adapter,SimpleNamespace(cache="on",cache_dir="",timeout=5))
                self.assertEqual(bool(row["correct"]),ok)
                if hints is None:
                    adapter.solve.assert_not_called()
                    self.assertEqual(row["error_type"],error or "CONSTRAINT_VIOLATION")
                else:
                    adapter.solve.assert_called_once_with("opaque",hints,42,5)
                if method=="ablation":
                    llm.assert_not_called()
                if method=="hybrid":
                    self.assertEqual(row["fallback_used"],int(not hints))

    def test_resume(self):
        with tempfile.TemporaryDirectory() as tmp:
            args = SimpleNamespace(results=Path(tmp),method="ablation",limit=1,instance=None,
                difficulty=None,seeds=[42],timeout=5,temperature=.2,backend="ollama",model="m",
                model_version="v",max_tokens=5,retries=0,experiment_id="test",revision="1",resume=False)
            adapter = Mock()
            adapter.solve.return_value = SAT,{}
            adapter.validate.return_value = True
            with patch("bench.dataset",return_value={"benchmark":[ITEM]}), patch(
                    "bench.importlib.import_module",return_value=adapter):
                bench.run(args)
                with self.assertRaises(ValueError):
                    bench.run(args)
                args.resume = True
                bench.run(args)
            self.assertEqual(adapter.solve.call_count,1)
            self.assertEqual(len(analyze.read(Path(tmp)/"ablation.csv")),1)

    def test_statistics(self):
        result = analyze.estimates([0,1],{},30,True)[0]
        self.assertEqual(result["estimate"],.5)
        self.assertLessEqual(result["low95"],.5)
        self.assertEqual(analyze.quantile([0,10],.9),9)
