import unittest

from cookbook import Ledger, Line, LedgerError, parse_amount, format_amount, Money
from cookbook.fakes import Fakes


class LedgerTest(unittest.TestCase):
    def setUp(self):
        self.l = Ledger()

    def test_balanced_entry_moves_balances(self):
        self.l.transfer("cash", "merchant_payable:mer_001", 2500)
        self.assertEqual(self.l.balance("cash"), 2500)
        self.assertEqual(self.l.balance("merchant_payable:mer_001", normal="credit"), 2500)
        self.l.check()

    def test_unbalanced_entry_is_refused(self):
        with self.assertRaises(LedgerError):
            self.l.post([Line("cash", 100), Line("revenue", -99)])

    def test_balance_is_per_currency(self):
        with self.assertRaises(LedgerError):
            self.l.post([Line("cash", 100, "USD"), Line("cash_brl", -100, "BRL")])
        self.l.post([Line("cash", 100, "USD"), Line("fx", -100, "USD"), Line("fx", 500, "BRL"), Line("cash_brl", -500, "BRL")])
        self.l.check()

    def test_floats_and_zero_are_refused(self):
        with self.assertRaises(LedgerError):
            Line("cash", 10.5)
        with self.assertRaises(LedgerError):
            Line("cash", 0)

    def test_idempotency_key_posts_once(self):
        a = self.l.transfer("cash", "sales", 500, idempotency_key="k1")
        b = self.l.transfer("cash", "sales", 500, idempotency_key="k1")
        self.assertEqual(a.id, b.id)
        self.assertEqual(self.l.balance("cash"), 500)
        with self.assertRaises(LedgerError):
            self.l.transfer("cash", "sales", 600, idempotency_key="k1")

    def test_reversal_is_a_new_entry_and_happens_once(self):
        e = self.l.transfer("cash", "sales", 700)
        r = self.l.reverse(e.id)
        self.assertNotEqual(e.id, r.id)
        self.assertEqual(r.reverses, e.id)
        self.assertEqual(self.l.balance("cash"), 0)
        self.assertEqual(len(self.l.entries()), 2)
        with self.assertRaises(LedgerError):
            self.l.reverse(e.id)
        with self.assertRaises(LedgerError):
            self.l.reverse(r.id)


class MoneyTest(unittest.TestCase):
    def test_parse_and_format(self):
        self.assertEqual(parse_amount("12.34", "USD"), 1234)
        self.assertEqual(parse_amount("1.000001", "USDC"), 1000001)
        with self.assertRaises(ValueError):
            parse_amount("1.001", "USD")
        self.assertEqual(format_amount(123456, "USD"), "1,234.56 USD")
        self.assertEqual(str(Money(500, "BRL")), "5.00 BRL")


class FakesTest(unittest.TestCase):
    def test_same_seed_same_data(self):
        a, b = Fakes(1), Fakes(1)
        self.assertEqual(a.merchants(3), b.merchants(3))
        f = Fakes(2)
        m, c = f.merchants(), f.customers()
        pays = f.payments(m, c, n=10)
        self.assertEqual(len(pays), 10)
        self.assertTrue(all(isinstance(p.amount, int) for p in pays))


if __name__ == "__main__":
    unittest.main()
