"""Sadece Gemini yanıtlarını taklit et. Aktarım ve onay ADK üzerinden geçer."""

import unittest
from unittest.mock import patch

from google.adk.memory import InMemoryMemoryService
from google.adk.models.google_llm import Gemini
from google.adk.models.llm_response import LlmResponse
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types
from pydantic import ValidationError

from bank_assistant.agent import app
from bank_assistant.memory import find_language, remember_language
from bank_assistant.schemas import TicketRequest
from run_local import CARD_QUESTION, ask


class CardSupportTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.sessions = InMemorySessionService()
        self.memory = InMemoryMemoryService()
        self.user = "demo_user"
        await remember_language(self.sessions, self.memory, app.name, self.user)

    async def test_memory_is_scoped_to_user(self):
        self.assertEqual(await find_language(self.memory, app.name, "other"), "belirtilmedi")
        self.assertEqual(await find_language(self.memory, app.name, self.user), "Türkçe")

    def test_schema_rejects_invalid_issue_and_extra_fields(self):
        for args in ({}, {"issue": "other"}, {"issue": "atm_retained", "user_id": "x"}):
            with self.subTest(args=args), self.assertRaises(ValidationError):
                TicketRequest.model_validate(args)

    async def check_decision(self, choice):
        language = await find_language(self.memory, app.name, self.user)
        session = await self.sessions.create_session(
            app_name=app.name, user_id=self.user, state={"language": language}
        )
        prompts = []

        def decide(prompt):
            prompts.append(prompt)
            return choice

        calls = 0

        async def fake_model(model, llm_request, stream=False):
            nonlocal calls
            calls += 1
            if calls == 1:
                part = types.Part.from_function_call(
                    name="transfer_to_agent", args={"agent_name": "card_agent"}
                )
            elif calls == 2:
                part = types.Part.from_function_call(
                    name="open_ticket", args={"request": {"issue": "card_not_working"}}
                )
            else:
                self.assertEqual(calls, 3)
                result = llm_request.contents[-1].parts[0].function_response
                self.assertEqual(result.name, "open_ticket")
                self.assertEqual(result.response.get("status") == "created", choice == "e")
                part = types.Part(text="Sonuç.")
            yield LlmResponse(content=types.Content(role="model", parts=[part]))

        with patch.object(Gemini, "generate_content_async", fake_model):
            async with Runner(
                app=app, session_service=self.sessions, memory_service=self.memory
            ) as runner:
                await ask(runner, session, CARD_QUESTION, decide)
        self.assertEqual(len(prompts), 1)
        self.assertIn("Kart çalışmıyor", prompts[0])
        saved = await self.sessions.get_session(
            app_name=app.name, user_id=self.user, session_id=session.id
        )
        events = saved.events
        self.assertTrue(any(e.actions.transfer_to_agent == "card_agent" for e in events))
        confirmation = next(
            call for e in events for call in e.get_function_calls()
            if call.name == "adk_request_confirmation"
        )
        reply_index = next(
            i for i, e in enumerate(events)
            if any(r.id == confirmation.id for r in e.get_function_responses())
        )
        self.assertFalse(any("ticket" in e.actions.state_delta for e in events[:reply_index]))
        return saved

    async def test_only_approval_creates_one_record(self):
        saved = await self.check_decision("e")
        self.assertEqual(saved.state["ticket"], {"issue": "card_not_working", "language": "Türkçe"})
        self.assertEqual(sum("ticket" in e.actions.state_delta for e in saved.events), 1)

    async def test_denial_and_empty_answer_create_no_record(self):
        for choice in ("h", ""):
            with self.subTest(choice=choice):
                saved = await self.check_decision(choice)
                self.assertNotIn("ticket", saved.state)
