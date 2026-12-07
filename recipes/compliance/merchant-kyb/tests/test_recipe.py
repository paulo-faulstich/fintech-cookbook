import unittest

from cookbook import Ledger
from data import SHOWCASE, WATCHLIST, Application, Owner, applications
from kyb import decide
from recipe import NotApproved, accept_payment, run
from screening import normalize, similarity


def app(business="Maple Books", country="US", year="2019", mcc="5942", owner=("Ana Silva", "US", "1988-04-12")):
    return Application("t", business, country, year, mcc, (Owner(owner[0], owner[1], owner[2], 100),), 6)


class Screening(unittest.TestCase):
    def test_normalize_drops_suffixes_and_order(self):
        self.assertEqual(normalize("The Harbor Trading Company, LLC"), normalize("Trading Harbor"))

    def test_spelling_variant_scores_high(self):
        self.assertGreaterEqual(similarity("Tomes Reyvald", "Tomas Reyvald"), 0.9)


class Decisions(unittest.TestCase):
    def test_clean_application_is_approved(self):
        self.assertEqual(decide(app(), WATCHLIST).outcome, "approved")

    def test_listed_person_with_matching_facts_is_blocked(self):
        d = decide(app(owner=("Tomas Reyvald", "BY", "1980-06-21")), WATCHLIST)
        self.assertEqual(d.outcome, "blocked")

    def test_same_name_with_two_facts_differing_is_cleared_and_recorded(self):
        d = decide(app(owner=("Marek Volnov", "CA", "1993-08-25")), WATCHLIST, "two-facts")
        self.assertEqual(d.outcome, "approved")
        self.assertTrue(d.cleared)

    def test_same_case_goes_to_a_person_under_review_all(self):
        d = decide(app(owner=("Marek Volnov", "CA", "1993-08-25")), WATCHLIST, "review-all")
        self.assertEqual(d.outcome, "review")

    def test_one_fact_differing_is_not_enough(self):
        d = decide(app(owner=("Dalia Orsini Kade", "US", "1968-11-02")), WATCHLIST, "two-facts")
        self.assertEqual(d.outcome, "review")

    def test_missing_fact_never_clears(self):
        d = decide(app(owner=("Marek Volnov", "CA", None)), WATCHLIST, "two-facts")
        self.assertEqual(d.outcome, "review")

    def test_high_risk_business_type_goes_to_a_person(self):
        self.assertEqual(decide(app(mcc="7995"), WATCHLIST).outcome, "review")


class Guardrail(unittest.TestCase):
    def test_no_sanctioned_application_is_ever_approved(self):
        for seed in range(1, 51):
            for a in applications(200, seed):
                if a.truth == "sanctioned":
                    for policy in ("two-facts", "review-all"):
                        self.assertNotEqual(decide(a, WATCHLIST, policy).outcome, "approved", (seed, a.id, policy))

    def test_showcase_has_every_path(self):
        outcomes = {decide(a, WATCHLIST).outcome for a in SHOWCASE}
        self.assertEqual(outcomes, {"approved", "review", "blocked"})


class Gate(unittest.TestCase):
    def test_blocked_merchant_cannot_take_a_payment(self):
        a = app(owner=("Tomas Reyvald", "BY", "1980-06-21"))
        with self.assertRaises(NotApproved):
            accept_payment(Ledger(), a, decide(a, WATCHLIST), 25_00, "pay_x")

    def test_demo_runs_and_policy_helps(self):
        r = run(quiet=True)
        self.assertEqual(r["two-facts"]["sanctioned_approved"], 0)
        self.assertLess(r["two-facts"]["sent_to_a_person"], r["review-all"]["sent_to_a_person"])


if __name__ == "__main__":
    unittest.main()
