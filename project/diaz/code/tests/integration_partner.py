"""Run explicitly, only with the partner bridge and independent development data."""
from test_methods import bench, unittest
import importlib
import os
from protocol import answer


class Integration(unittest.TestCase):
    def test_native_solver_and_validator(self):
        adapter = importlib.import_module(os.getenv("CAPSTONE_ADAPTER", "partner_adapter"))
        items = bench.dataset(adapter)["dev"]
        self.assertTrue(items)
        for item in items:
            domains = item["public"]["domains"]
            for order in ((), tuple(reversed(domains))):
                result, _ = adapter.solve(item["native"],order,42,180)
                status, values = answer(result,domains)
                self.assertEqual(status,item["expected"])
                if status=="SAT":
                    self.assertIs(adapter.validate(item["native"],values),True)
