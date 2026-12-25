"""Tests for usage events and feedback. No network: Gmail and Azure are stubbed."""
import logging
import os
import unittest
from unittest.mock import patch

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.routers import usage
from app.services import feedback_service, usage_service

app = FastAPI()
app.include_router(usage.router, prefix="/api")
client = TestClient(app)

EVENT = {"type": "search", "visitId": "v1", "path": "/", "question": "What is maya?"}
GMAIL = {
    "FEEDBACK_GMAIL_ADDRESS": "owner@example.com",
    "FEEDBACK_GMAIL_APP_PASSWORD": "abcd efgh ijkl mnop",
}


class EventTests(unittest.TestCase):
    def setUp(self):
        usage.event_limit.calls.clear()

    def test_event_is_logged_as_a_custom_event(self):
        logging.getLogger("vedanta.usage").setLevel(logging.INFO)
        with patch.object(usage_service, "_enabled", True), \
                self.assertLogs("vedanta.usage", "INFO") as logs:
            self.assertEqual(client.post("/api/events", json=EVENT).status_code, 202)
        record = logs.records[0].__dict__
        self.assertEqual(record["microsoft.custom_event.name"], "search")
        self.assertEqual(record["question"], "What is maya?")
        self.assertNotIn("referrer", record)

    def test_nothing_is_sent_without_a_connection_string(self):
        with patch.object(usage_service._logger, "info") as info:
            self.assertEqual(client.post("/api/events", json=EVENT).status_code, 202)
        info.assert_not_called()

    def test_unknown_type_and_oversized_question_are_rejected(self):
        for change in ({"type": "x"}, {"question": "a" * 1001}):
            self.assertEqual(client.post("/api/events", json={**EVENT, **change}).status_code, 422)

    def test_events_are_capped(self):
        with patch.object(usage, "track_event") as track, \
                patch.object(usage.event_limit, "max_calls", 2):
            for _ in range(4):
                client.post("/api/events", json=EVENT)
        self.assertEqual(track.call_count, 2)


class FeedbackTests(unittest.TestCase):
    def setUp(self):
        usage.feedback_limit.calls.clear()

    def send(self, **body):
        with patch.dict(os.environ, GMAIL), \
                patch.object(feedback_service.smtplib, "SMTP_SSL") as smtp:
            response = client.post("/api/feedback", json=body)
        return response, smtp.return_value.__enter__.return_value

    def test_feedback_is_emailed(self):
        response, smtp = self.send(message=" Great ", contact="a@b.org", path="/q")
        self.assertEqual(response.status_code, 201)
        smtp.login.assert_called_once_with("owner@example.com", "abcdefghijklmnop")
        email = smtp.send_message.call_args[0][0]
        self.assertEqual((email["To"], email["Reply-To"]), ("owner@example.com", "a@b.org"))
        self.assertTrue(email.get_content().startswith("Great\n"))

    def test_contact_cannot_inject_headers(self):
        response, smtp = self.send(message="x", contact="a@b.org\nBcc: c@d.org")
        self.assertEqual(response.status_code, 201)
        email = smtp.send_message.call_args[0][0]
        self.assertIsNone(email["Reply-To"])
        self.assertIsNone(email["Bcc"])

    def test_visitor_is_told_when_it_fails(self):
        with patch.dict(os.environ, {}, clear=True):
            self.assertEqual(client.post("/api/feedback", json={"message": "x"}).status_code, 503)
        self.assertEqual(client.post("/api/feedback", json={"message": " "}).status_code, 400)


if __name__ == "__main__":
    unittest.main()
