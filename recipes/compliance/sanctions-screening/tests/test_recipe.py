import os
import unittest

import lists
from applications import Application, Owner, generated, planted, read_csv
from decide import decide
from recipe import NotApproved, accept_payment, run
from screening import Screener, normalize, similarity
from cookbook import Ledger

RECORDS = lists.from_fixtures()
S = Screener(RECORDS)


def app(business="Maple Books", country="United States", year="2019", mcc="5942",
        owner=("Ana Silva", "United States", "1988-04-12")):
    return Application("t", business, country, year, mcc, (Owner(owner[0], owner[1], owner[2], 100),))


class Parsing(unittest.TestCase):
    def test_ofac_joins_aliases_and_addresses(self):
        r = next(x for x in RECORDS if x.uid == "ofac:9001")
        self.assertEqual(r.aliases, ["HARBOUR TRADING CO"])
        self.assertEqual(r.countries, ["panama"])
        self.assertEqual(r.established, ["2014"])

    def test_ofac_reads_birth_date_and_nationality(self):
        r = next(x for x in RECORDS if x.uid == "ofac:9004")
        self.assertEqual((r.kind, r.born, r.countries), ("individual", ["1971-03-14"], ["russia"]))

    def test_uk_groups_rows_by_unique_id(self):
        r = next(x for x in RECORDS if x.uid == "uk:DEM0001")
        self.assertEqual(r.name, "Haozhen LIN")
        self.assertIn("Hao Zhen LIN", r.aliases)
        self.assertEqual(r.born, ["1975-01-09"])

    def test_uk_header_is_found_after_a_report_line(self):
        self.assertTrue(any(r.source == "UK Sanctions List" for r in RECORDS))

    def test_diff_finds_added_and_changed(self):
        old = lists.from_fixtures()
        new = lists.from_fixtures()
        new[0].aliases.append("HARBOR TRADE")
        new.append(lists.Record("ofac:9999", "OFAC SDN", "entity", "NEW CO"))
        added, removed, changed = lists.diff(old, new)
        self.assertEqual([r.uid for r in added], ["ofac:9999"])
        self.assertEqual([r.uid for r in changed], [new[0].uid])
        self.assertEqual(removed, [])


class Matching(unittest.TestCase):
    def test_normalize_drops_suffixes_and_order(self):
        self.assertEqual(normalize("The Harbor Trading Company, LLC"), normalize("Trading Harbor"))

    def test_surname_first_matches(self):
        self.assertEqual(similarity("Marek Volnov", "VOLNOV, Marek"), 1.0)

    def test_alias_is_screened(self):
        self.assertTrue(S.screen("Harbour Trading Co", "entity", "Panama", "2014"))


class Decisions(unittest.TestCase):
    def test_clean_application_is_approved(self):
        self.assertEqual(decide(app(), S).outcome, "approved")

    def test_listed_person_with_matching_facts_is_blocked(self):
        self.assertEqual(decide(app(owner=("Tomas Reyvald", "Belarus", "1980-06-21")), S).outcome, "blocked")

    def test_namesake_with_two_facts_differing_is_cleared_and_recorded(self):
        d = decide(app(owner=("Marek Volnov", "Canada", "1993-08-25")), S, "two-facts")
        self.assertEqual(d.outcome, "approved")
        self.assertTrue(d.cleared)

    def test_namesake_goes_to_a_person_under_review_all(self):
        self.assertEqual(decide(app(owner=("Marek Volnov", "Canada", "1993-08-25")), S, "review-all").outcome, "review")

    def test_one_fact_differing_is_not_enough(self):
        self.assertEqual(decide(app(owner=("Dalia Orsini Kade", "United States", "1968-11-02")), S).outcome, "review")

    def test_missing_fact_never_clears(self):
        self.assertEqual(decide(app(owner=("Marek Volnov", "Canada", None)), S).outcome, "review")

    def test_fact_the_list_does_not_have_never_clears(self):
        # The UK record for Kestrel has no year established, so only the country can disagree.
        d = decide(app(business="Kestrel Capital Partners", year="2022"), S)
        self.assertEqual(d.outcome, "review")

    def test_high_risk_business_type_goes_to_a_person(self):
        self.assertEqual(decide(app(mcc="7995"), S).outcome, "review")


class Guardrail(unittest.TestCase):
    def test_no_planted_sanctioned_applicant_is_ever_approved(self):
        for seed in range(1, 31):
            for a in generated(RECORDS, 200, seed) + planted(RECORDS, seed):
                if a.truth == "sanctioned":
                    for policy in ("two-facts", "review-all"):
                        self.assertNotEqual(decide(a, S, policy).outcome, "approved", (seed, a.id, a.owners, policy))


class Gate(unittest.TestCase):
    def test_blocked_merchant_cannot_take_a_payment(self):
        a = app(owner=("Tomas Reyvald", "Belarus", "1980-06-21"))
        with self.assertRaises(NotApproved):
            accept_payment(Ledger(), a, decide(a, S), 25_00, "pay_x")

    def test_demo_runs_and_policy_helps(self):
        os.environ.pop("ANTHROPIC_API_KEY", None)
        r = run(quiet=True)
        self.assertEqual(r["two-facts"]["sanctioned_approved"], 0)
        self.assertLessEqual(r["two-facts"]["sent_to_a_person"], r["review-all"]["sent_to_a_person"])

    def test_example_csv_reads_two_owners(self):
        apps = {a.id: a for a in read_csv(os.path.join(os.path.dirname(__file__), "..", "example-merchants.csv"))}
        self.assertEqual(len(apps["m3"].owners), 2)


if __name__ == "__main__":
    unittest.main()
