import unittest
from pathlib import Path

from pydantic import ValidationError

from shiftproof.coverage import Request, verify_coverage
from shiftproof.handler import lambda_handler

EXAMPLES = Path(__file__).resolve().parents[1] / "examples"


class CoverageTest(unittest.TestCase):
    def setUp(self):
        self.request = Request.model_validate_json((EXAMPLES / "builder-loft.json").read_text())
        self.roster = self.request.roster

    def test_a_two_person_swap_covers_both_stations(self):
        result = verify_coverage(self.roster, {"Sam"})
        self.assertEqual(result["covered_after_cancellation"], 1)
        self.assertEqual(result["covered_with_plan"], 2)
        self.assertEqual([seat["after"] for seat in result["stations"]], ["Maya", "Jordan"])
        self.assertIsNone(result["bottleneck"])

    def test_remaining_gap_identifies_both_competing_stations(self):
        result = verify_coverage(self.roster, {"Sam", "Jordan"})
        self.assertEqual(result["covered_with_plan"], 1)
        self.assertEqual([seat["after"] for seat in result["stations"]], [None, "Maya"])
        self.assertEqual(result["bottleneck"], {
            "stations": ["Live demo table", "Meetup check-in"],
            "eligible_volunteers": ["Maya"],
            "short_by": 1,
        })

    def test_no_available_volunteers(self):
        result = verify_coverage(self.roster, {"Sam", "Maya", "Jordan"})
        self.assertEqual(result["covered_with_plan"], 0)
        self.assertEqual(result["bottleneck"]["short_by"], 2)

    def test_existing_double_booking_is_rejected(self):
        payload = self.request.model_dump()
        payload["roster"]["stations"][0]["assigned"] = "Maya"
        with self.assertRaisesRegex(ValidationError, "only one station"):
            Request.model_validate(payload)

    def test_lambda_rejects_bad_requests_before_model_invocation(self):
        self.assertEqual(lambda_handler({"roster": {}}, None)["status"], "invalid_request")


if __name__ == "__main__":
    unittest.main()
