"""Yalnızca Gemini çağrısını taklit ederek ADK akışını çevrimdışı doğrular."""

import unittest
from unittest.mock import patch

from google.adk.models.google_llm import Gemini
from google.adk.models.llm_response import LlmResponse
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types

from bank_assistant.agent import root_agent
from run_local import APP_NAME, QUESTION, ask


class BankAssistantTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.sessions = InMemorySessionService()
        self.session = await self.sessions.create_session(
            app_name=APP_NAME, user_id="test_user"
        )
        self.runner = await self.enterAsyncContext(
            Runner(app_name=APP_NAME, agent=root_agent, session_service=self.sessions)
        )

    async def test_greeting_and_answer_are_recorded(self):
        greeting = "Merhaba"

        async def fake_model(model, llm_request, stream=False):
            self.assertEqual(llm_request.contents[-1].parts[0].text, greeting)
            yield LlmResponse(
                content=types.Content(
                    role="model",
                    parts=[
                        types.Part(text="İç not", thought=True),
                        types.Part(text="Merhaba, "),
                        types.Part(text="nasıl yardımcı olabilirim?"),
                    ],
                )
            )

        with patch.object(Gemini, "generate_content_async", fake_model):
            answer = await ask(self.runner, self.session, greeting)

        self.assertEqual(answer, "Merhaba, nasıl yardımcı olabilirim?")
        saved = await self.sessions.get_session(
            app_name=APP_NAME, user_id=self.session.user_id, session_id=self.session.id
        )
        self.assertEqual([e.author for e in saved.events], ["user", root_agent.name])
        self.assertEqual(saved.events[0].content.parts[0].text, greeting)
        self.assertTrue(saved.events[-1].is_final_response())

    async def test_error_event_is_reported(self):
        async def fake_model(model, llm_request, stream=False):
            yield LlmResponse(error_code="TEST_ERROR", error_message="Test")

        with patch.object(Gemini, "generate_content_async", fake_model):
            with self.assertRaisesRegex(RuntimeError, "TEST_ERROR"):
                await ask(self.runner, self.session, QUESTION)

    async def test_no_visible_answer_is_reported(self):
        async def fake_model(model, llm_request, stream=False):
            yield LlmResponse(
                content=types.Content(
                    role="model", parts=[types.Part(text="İç not", thought=True)]
                )
            )

        with patch.object(Gemini, "generate_content_async", fake_model):
            with self.assertRaisesRegex(RuntimeError, "yanıt alınamadı"):
                await ask(self.runner, self.session, QUESTION)
