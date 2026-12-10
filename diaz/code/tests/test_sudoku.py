"""Regression checks for the actual Sudoku wire format and guided branching."""
import json
from types import SimpleNamespace
from unittest.mock import patch
from test_methods import bench, unittest
from protocol import prompt
import sudoku_bridge as bridge


class SudokuIntegration(unittest.TestCase):
    def test_direct_rows_for_both_region_types(self):
        records = json.loads((bridge.PARTNER / "data/instances.json").read_text())
        items = {i["id"]:i for i in bridge.instances("benchmark")}
        for variant in ("standard","jigsaw"):
            rec=next(r for r in records if r["variant"]==variant)
            item=items[rec["id"]]
            rows=["".join(map(str,line)) for line in rec["solution"]]
            _, content=prompt(item["public"],"baseline")
            self.assertNotIn("/".join(rows),content)
            for candidate, correct in ((rows,1),(["1"*9]*9,0)):
                with self.subTest(variant=variant,correct=correct):
                    body={"response":json.dumps({"rows":candidate})}
                    inference=({"attempts":[{"body":body}],"original_ms":1},False,None)
                    result={"seed":42}
                    with patch("bench.infer",return_value=inference):
                        bench.evaluate(item,"llm_direct",{},result,bridge,
                                       SimpleNamespace(cache_dir="",cache="on",timeout=5))
                    self.assertEqual(result["correct"],correct)

    def test_guided_branch_and_neutral_equivalence(self):
        from classical_solver import solve
        for item in bridge.instances("benchmark"):
            raw=solve(*item["native"])
            solution, stats=bridge.solve(item["native"],(),42,180)
            self.assertEqual((raw["nodes"],raw["backtracks"]),(stats["nodes_explored"],stats["backtracks"]))
            self.assertTrue(bridge.validate(item["native"],solution["assignment"]))
        control=next(bridge.instances("dev"))
        for hints,first in (((),"r1c1"),(("r9c9",),"r9c9")):
            result,stats=bridge.solve(control["native"],hints,42,180)
            self.assertEqual(stats["branch_trace"][0],first)
            self.assertTrue(bridge.validate(control["native"],result["assignment"]))
