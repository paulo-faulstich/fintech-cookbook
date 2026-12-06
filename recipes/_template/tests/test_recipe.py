import unittest

from recipe import run


class RecipeTest(unittest.TestCase):
    def test_runs_and_ledger_balances(self):
        ledger = run(seed=1)
        ledger.check()
        self.assertEqual(len(ledger.entries()), 2)


if __name__ == "__main__":
    unittest.main()
