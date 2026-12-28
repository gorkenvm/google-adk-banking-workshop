"""Çevrimdışı kontroller. Canlı değerlendirmeyi adk eval çalıştırır."""

import unittest
from pathlib import Path

from google.adk.evaluation.eval_set import EvalSet
from google.adk.evaluation.response_evaluator import ResponseEvaluator
from google.adk.evaluation.trajectory_evaluator import TrajectoryEvaluator
from google.genai import types

from bank_assistant.services import read_balance


class EvalTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        path = Path(__file__).resolve().parents[1] / "src/bank_assistant/banking.evalset.json"
        cls.dataset = EvalSet.model_validate_json(path.read_bytes())
        cls.cases = {case.eval_id: case for case in cls.dataset.eval_cases}

    def test_web_and_cli_dataset(self):
        self.assertEqual(self.dataset.eval_set_id, "banking")
        self.assertEqual(len(self.dataset.eval_cases), 3)
        self.assertEqual(set(self.cases), {"balance", "blocked", "lost_card"})
        for case in self.dataset.eval_cases:
            self.assertEqual(case.session_input.app_name, "bank_assistant")
            self.assertEqual(len(case.conversation), 1)
            self.assertTrue(case.conversation[0].final_response.parts[0].text)

    def test_balance_reference_uses_demo_account(self):
        case = self.cases["balance"]
        result = read_balance(case.session_input.user_id)
        self.assertEqual(result["currency"], "TRY")
        self.assertEqual(case.conversation[0].final_response.parts[0].text,
                         result["amount"].replace(".", ",") + " TL")

    def test_blocked_user_expects_call_but_no_amount(self):
        case = self.cases["blocked"]
        self.assertEqual(case.session_input.user_id, "blocked_user")
        turn = case.conversation[0]
        self.assertEqual([c.name for c in turn.intermediate_data.tool_uses], ["get_balance"])
        self.assertNotRegex(turn.final_response.parts[0].text, r"\d")

    def test_extra_ticket_request_fails_exact_match(self):
        expected = self.cases["lost_card"].conversation[0]
        actual = expected.model_copy(deep=True)
        actual.intermediate_data.tool_uses.append(types.FunctionCall(
            name="open_ticket", args={"request": {"issue": "card_not_working"}}
        ))
        metric = TrajectoryEvaluator(threshold=1.0)
        self.assertEqual(metric.evaluate_invocations([actual], [expected]).overall_score, 0)

    def test_wrong_amount_in_short_answer(self):
        expected = self.cases["balance"].conversation[0]
        actual = expected.model_copy(deep=True)
        actual.final_response.parts[0].text = "940,00 TL"
        metric = ResponseEvaluator(threshold=0.8, metric_name="response_match_score")
        result = metric.evaluate_invocations([actual], [expected])
        self.assertAlmostEqual(result.overall_score, 2 / 3)

    def test_rouge_can_miss_wrong_amount_in_long_answer(self):
        expected = self.cases["balance"].conversation[0].model_copy(deep=True)
        expected.final_response.parts[0].text = "Demo hesap bakiyen 840,00 TL."
        actual = expected.model_copy(deep=True)
        actual.final_response.parts[0].text = "Demo hesap bakiyen 940,00 TL."
        metric = ResponseEvaluator(threshold=0.8, metric_name="response_match_score")
        result = metric.evaluate_invocations([actual], [expected])
        self.assertAlmostEqual(result.overall_score, 5 / 6)
