"""Modeli taklit et, callback ile plugin'i gerçek ADK akışında çalıştır."""

import unittest
from unittest.mock import patch

from google.adk.models.google_llm import Gemini
from google.adk.models.llm_response import LlmResponse
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types

from bank_assistant.agent import app
from bank_assistant.services import read_balance
from run_local import DEMO_USERS, QUESTION, ask


class FallbackTests(unittest.IsolatedAsyncioTestCase):
    async def run_scenario(self, scenario):
        sessions = InMemorySessionService()
        session = await sessions.create_session(
            app_name=app.name, user_id=DEMO_USERS[scenario]
        )
        results = []

        async def fake_model(model, llm_request, stream=False):
            result = llm_request.contents[-1].parts[0].function_response
            if result is None:
                part = types.Part.from_function_call(name="get_balance", args={})
            else:
                results.append(result.response)
                part = types.Part(text="Demo tamamlandı.")
            yield LlmResponse(content=types.Content(role="model", parts=[part]))

        with patch.object(Gemini, "generate_content_async", fake_model):
            async with Runner(app=app, session_service=sessions) as runner:
                await ask(runner, session, QUESTION)

        saved = await sessions.get_session(
            app_name=app.name, user_id=session.user_id, session_id=session.id
        )
        self.assertEqual(len(results), 1)
        self.assertEqual(saved.events[2].get_function_responses()[0].response, results[0])
        return results[0]

    async def test_callback_skips_service(self):
        with patch("bank_assistant.tools.read_balance") as service:
            result = await self.run_scenario("blocked")
        service.assert_not_called()
        self.assertEqual(result, {"status": "denied"})

    async def test_missing_is_a_normal_result(self):
        with patch("bank_assistant.tools.read_balance", wraps=read_balance) as service:
            result = await self.run_scenario("missing")
        service.assert_called_once_with("missing_user")
        self.assertEqual(result, {"status": "not_found"})

    async def test_plugin_converts_timeout_to_fallback(self):
        with patch("bank_assistant.tools.read_balance", wraps=read_balance) as service:
            result = await self.run_scenario("timeout")
        service.assert_called_once_with("timeout_user")
        self.assertEqual(result, {"status": "unavailable"})

    async def test_plugin_does_not_hide_unexpected_errors(self):
        with patch("bank_assistant.tools.read_balance", side_effect=ValueError("test")):
            # Runner hata olayı üretir. ask() hata kodunu RuntimeError ile iletir.
            with (
                self.assertLogs("google_adk", level="ERROR"),
                self.assertRaisesRegex(RuntimeError, "ValueError"),
            ):
                await self.run_scenario("ok")
