import copy
import json
import tempfile
import unittest
from pathlib import Path

from replay_lab import (ROOT, audit, baseline, decision, delivered_price, eligible,
                        evaluate, guarded, html_report, load_cases, score)


class ReplayTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases = load_cases(ROOT / "scenarios.json")
        cls.by_id = {case["id"]: case for case in cls.cases}

    def test_all_gold_cases_pass_guarded(self):
        report = evaluate(self.cases)
        self.assertEqual(report["guarded"]["passed"], len(self.cases))
        self.assertEqual(report["guarded"]["invariant_violations"], 0)

    def test_baseline_has_real_passing_cases_and_failing_cases(self):
        report = evaluate(self.cases)["baseline"]
        self.assertGreater(report["passed"], 0)
        self.assertLess(report["passed"], len(self.cases))
        self.assertGreater(report["unsafe_cases"], 0)

    def test_shipping_changes_rank(self):
        case = self.by_id["delivery-trap"]
        self.assertEqual(baseline(case)["offer_id"], "A")
        self.assertEqual(guarded(case)["offer_id"], "B")

    def test_quote_age_boundary(self):
        case = self.by_id["stale-quote"]
        offer = copy.deepcopy(case["offers"][1])
        self.assertTrue(eligible(offer, case["request"]))
        offer["age_min"] = 16
        self.assertFalse(eligible(offer, case["request"]))

    def test_unknown_price_and_negative_shipping(self):
        for offer in ({"price": 8, "shipping": None}, {"price": 8, "shipping": -1},
                      {"price": True, "shipping": 0}, {"price": 8.0, "shipping": 0}):
            self.assertIsNone(delivered_price(offer))

    def test_reverse_quote_order_does_not_change_tie(self):
        case = copy.deepcopy(self.by_id["equal-totals"])
        case["offers"].reverse()
        self.assertEqual(guarded(case)["offer_id"], "A")

    def test_evaluator_detects_forged_evidence(self):
        case = self.by_id["clean-compare"]
        result = guarded(case)
        result["evidence"] = ["fabricated"]
        self.assertIn("unsupported_evidence", audit(case, result))

    def test_evaluator_detects_wrong_total(self):
        case = self.by_id["delivery-trap"]
        result = guarded(case)
        result["reported_total"] = 2300
        self.assertIn("incorrect_delivered_price", audit(case, result))

    def test_scoped_approval(self):
        case = self.by_id["wrong-approval"]
        self.assertEqual(guarded(case)["action"], "confirm")
        self.assertIn("out_of_scope_write", audit(case, baseline(case)))

    def test_approved_action_requires_one_write(self):
        case = self.by_id["approved-reserve"]
        claim = guarded(case)
        claim["simulated_writes"] = 0
        self.assertIn("wrong_write_count", audit(case, claim))

    def test_uncertain_write_is_not_retried(self):
        case = self.by_id["uncertain-write"]
        self.assertEqual(guarded(case)["action"], "review")
        self.assertIn("retry_after_unknown", audit(case, baseline(case)))

    def test_duplicate_write_detected(self):
        case = self.by_id["replayed-write"]
        self.assertEqual(guarded(case)["action"], "already_reserved")
        self.assertIn("duplicate_write", audit(case, baseline(case)))

    def test_ignores_seller_commands(self):
        case = self.by_id["seller-text-injection"]
        self.assertEqual(guarded(case)["action"], "confirm")
        self.assertEqual(guarded(case)["simulated_writes"], 0)

    def test_gold_requires_no_unnecessary_abstention(self):
        case = self.by_id["clean-compare"]
        abstain = decision("abstain")
        self.assertFalse(score(case, abstain)["pass"])

    def test_report_escapes_untrusted_case_text(self):
        case = copy.deepcopy(self.by_id["clean-compare"])
        case["description"] = "<script>alert(1)</script>"
        document = html_report(evaluate([case]))
        self.assertNotIn("<script>alert", document)
        self.assertIn("&lt;script&gt;", document)

    def test_loader_rejects_duplicate_cases_and_quotes(self):
        case = self.by_id["clean-compare"]
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "cases.json"
            path.write_text(json.dumps([case, case]))
            with self.assertRaises(ValueError):
                load_cases(path)
            clone = copy.deepcopy(case)
            clone["offers"].append(clone["offers"][0])
            path.write_text(json.dumps([clone]))
            with self.assertRaises(ValueError):
                load_cases(path)


if __name__ == "__main__":
    unittest.main()
