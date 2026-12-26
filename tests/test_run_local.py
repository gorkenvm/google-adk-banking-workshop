"""Yalnızca Gemini çağrısını taklit ederek ADK akışını çevrimdışı doğrular."""

import unittest
from contextlib import redirect_stdout
from io import StringIO
from unittest.mock import patch

from google.adk.models.google_llm import Gemini
from google.adk.models.llm_response import LlmResponse
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types

from bank_assistant.agent import app
from run_local import APP_NAME, ERROR_REPLY, QUESTION, ask, main


class BankAssistantTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.sessions = InMemorySessionService()
        self.session = await self.sessions.create_session(
            app_name=APP_NAME, user_id="test_user"
        )
        self.runner = await self.enterAsyncContext(
            Runner(app=app, session_service=self.sessions)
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
        self.assertEqual([e.author for e in saved.events], ["user", app.root_agent.name])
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


class TerminalTests(unittest.IsolatedAsyncioTestCase):
    async def test_error_is_logged_and_only_safe_reply_is_shown(self):
        async def fake_model(model, llm_request, stream=False):
            yield LlmResponse(error_code="TEST_ERROR", error_message="technical detail")

        output = StringIO()
        with (
            patch.object(Gemini, "generate_content_async", fake_model),
            self.assertLogs("run_local", level="ERROR") as logs,
            redirect_stdout(output),
        ):
            await main(show_events=True, scenario="card")

        self.assertIn("TEST_ERROR", logs.output[0])
        self.assertIs(logs.records[0].exc_info[0], RuntimeError)
        visible = output.getvalue()
        self.assertEqual(visible.splitlines()[-1], f"Asistan: {ERROR_REPLY}")
        self.assertEqual(visible.count("Asistan:"), 1)
        for detail in ("Traceback", "TEST_ERROR", "technical detail", "Oturumdaki destek kaydı"):
            self.assertNotIn(detail, visible)

    async def test_success_is_not_replaced_by_error_reply(self):
        output = StringIO()
        with (
            patch("run_local.ask", return_value="Bakiye yanıtı"),
            self.assertNoLogs("run_local", level="ERROR"),
            redirect_stdout(output),
        ):
            await main()
        self.assertTrue(output.getvalue().endswith("Asistan: Bakiye yanıtı\n"))
