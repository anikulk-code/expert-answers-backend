"""Chat request shape for the live API model. No network or secrets."""
import os
import unittest
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from app.services import llm_service


class ChatModelRequestTests(unittest.TestCase):
    def test_default_chat_model_is_gpt_63_astra(self):
        self.assertEqual(
            os.getenv("OPENAI_CHAT_MODEL", "gpt-6.3-astra"),
            llm_service.OPENAI_CHAT_MODEL,
        )
        if "OPENAI_CHAT_MODEL" not in os.environ:
            self.assertEqual("gpt-6.3-astra", llm_service.OPENAI_CHAT_MODEL)

    def test_astra_maps_rejected_or_missing_effort_to_low(self):
        with patch.object(llm_service, "OPENAI_REASONING_EFFORT", "none"):
            self.assertEqual("low", llm_service.resolved_reasoning_effort("gpt-6.3-astra"))
        with patch.object(llm_service, "OPENAI_REASONING_EFFORT", "minimal"):
            self.assertEqual("low", llm_service.resolved_reasoning_effort("gpt-6.3-astra"))
        with patch.object(llm_service, "OPENAI_REASONING_EFFORT", "max"):
            self.assertEqual("xhigh", llm_service.resolved_reasoning_effort("gpt-6.3-astra"))
        with patch.object(llm_service, "OPENAI_REASONING_EFFORT", "high"):
            self.assertEqual("high", llm_service.resolved_reasoning_effort("gpt-6.3-astra"))

    def test_astra_request_omits_temperature_and_none_effort(self):
        client = MagicMock()
        client.chat.completions.create.return_value = SimpleNamespace(choices=[])
        with patch.object(llm_service, "OPENAI_CHAT_MODEL", "gpt-6.3-astra"), \
                patch.object(llm_service, "OPENAI_REASONING_EFFORT", "none"), \
                patch.object(llm_service, "get_openai_client", return_value=client):
            llm_service.create_chat_completion(
                messages=[{"role": "user", "content": "match this"}],
                max_tokens=300,
                response_format={"type": "json_object"},
            )

        kwargs = client.chat.completions.create.call_args.kwargs
        self.assertEqual("gpt-6.3-astra", kwargs["model"])
        self.assertEqual("low", kwargs["reasoning_effort"])
        self.assertEqual(300 + llm_service._REASONING_TOKEN_HEADROOM, kwargs["max_completion_tokens"])
        self.assertNotIn("temperature", kwargs)
        self.assertNotIn("max_tokens", kwargs)
        self.assertEqual({"type": "json_object"}, kwargs["response_format"])

    def test_related_question_uses_shared_chat_helper(self):
        completion = SimpleNamespace(
            choices=[SimpleNamespace(message=SimpleNamespace(content="What is maya?"))]
        )
        with patch.object(llm_service, "create_chat_completion", return_value=completion) as create:
            related = llm_service.get_related_question("Who am I?", ["What is the Self?"])

        self.assertEqual("What is maya?", related)
        create.assert_called_once()
        self.assertNotIn("gpt-3.5-turbo", str(create.call_args))


if __name__ == "__main__":
    unittest.main()
