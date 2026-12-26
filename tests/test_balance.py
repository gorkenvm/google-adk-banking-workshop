import unittest
from unittest.mock import patch

from google.adk.models.google_llm import Gemini
from google.adk.models.llm_response import LlmResponse
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types

from bank_assistant.agent import app
from bank_assistant.services import read_balance
from run_local import APP_NAME, QUESTION, ask


class BalanceTests(unittest.IsolatedAsyncioTestCase):
    def test_unknown_user_has_no_balance(self):
        self.assertEqual(read_balance("unknown"), {"status": "not_found"})

    async def test_tool_round_trip(self):
        await self.check_balance("demo_user", "1250.75", "Demo hesap bakiyen 1.250,75 TL.")

    async def test_web_user_and_new_session(self):
        sessions = await self.check_balance("user", "840.00", "Demo hesap bakiyen 840,00 TL.")
        fresh = await sessions.create_session(app_name=APP_NAME, user_id="user")
        self.assertNotIn("last_answer", fresh.state)
        self.assertEqual(fresh.events, [])

    async def check_balance(self, user_id, amount, expected_answer):
        sessions = InMemorySessionService()
        session = await sessions.create_session(app_name=APP_NAME, user_id=user_id)
        calls = []

        async def fake_model(model, llm_request, stream=False):
            calls.append(llm_request.contents[-1])
            if len(calls) == 1:
                part = types.Part.from_function_call(name="get_balance", args={})
            else:
                self.assertEqual(len(calls), 2)
                result = calls[-1].parts[0].function_response
                self.assertEqual(result.name, "get_balance")
                self.assertEqual(
                    result.response,
                    {"status": "ok", "amount": amount, "currency": "TRY"},
                )
                part = types.Part(text=expected_answer)
            yield LlmResponse(content=types.Content(role="model", parts=[part]))

        with patch.object(Gemini, "generate_content_async", fake_model):
            async with Runner(app=app, session_service=sessions) as runner:
                answer = await ask(runner, session, QUESTION)

        self.assertEqual(answer, expected_answer)
        saved = await sessions.get_session(
            app_name=APP_NAME, user_id=session.user_id, session_id=session.id
        )
        self.assertEqual(len(saved.events), 4)
        self.assertEqual(len({event.invocation_id for event in saved.events}), 1)
        self.assertEqual(saved.events[1].get_function_calls()[0].name, "get_balance")
        self.assertEqual(saved.events[2].get_function_responses()[0].name, "get_balance")
        self.assertTrue(saved.events[-1].is_final_response())
        self.assertEqual(saved.events[-1].actions.state_delta, {"last_answer": answer})
        self.assertEqual(saved.state, {"last_answer": answer})
        self.assertEqual(saved.events[1].get_function_calls()[0].args, {})
        self.assertEqual(
            saved.events[1].get_function_calls()[0].id,
            saved.events[2].get_function_responses()[0].id,
        )
        return sessions
