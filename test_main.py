import unittest

from main import classify, process


class TriageTests(unittest.TestCase):
    def test_sensitive_ticket_email_is_human_only(self):
        email = {
            "id": "x1",
            "subject": "Burning smell, SR-40112",
            "body": "The microwave smells of burning plastic. Is it safe? SR-40112",
        }
        result = classify(email, {"SR-40112": {"status": "scheduled"}})
        self.assertEqual(result[0], "safety")
        self.assertEqual(result[2], "human_review")
        self.assertEqual(result[4], "")

    def test_status_draft_requires_exact_ticket_match(self):
        email = {"id": "x2", "subject": "Status", "body": "SR-4011 status please"}
        result = classify(email, {"SR-40112": {"status": "scheduled"}})
        self.assertEqual(result[2], "human_review")
        self.assertEqual(result[4], "")

    def test_process_redacts_body_content_from_output(self):
        data = {"inbox": [{"id": "x", "received": "now", "subject": "Refund", "body": "Order 12345678 phone +91 90000 11223"}]}
        row = process(data)[0]
        self.assertNotIn("body", row)
        self.assertNotIn("12345678", str(row))
        self.assertNotIn("90000 11223", str(row))

    def test_drafts_use_customer_language_without_internal_terms(self):
        data = {
            "inbox": [
                {"id": "a", "subject": "Status", "body": "SR-40112 status"},
                {"id": "b", "subject": "Status", "body": "SR-40102 status"},
            ],
            "open_tickets_export": {"tickets": [
                {"ticket": "SR-40112", "status": "scheduled", "visit_date": "2026-12-11", "slot": "10:00-13:00"},
                {"ticket": "SR-40102", "status": "awaiting_part", "visit_date": None, "slot": None},
            ]},
        }
        drafts = [row["draft_reply"] for row in process(data)]
        for draft in drafts:
            self.assertNotIn("snapshot", draft.lower())
            self.assertNotIn("awaiting_part", draft.lower())


if __name__ == "__main__":
    unittest.main()
