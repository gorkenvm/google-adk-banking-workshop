"""Offline smoke tests for the deployed API contract. Only Gemini is replaced."""
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient
from google.adk.models.google_llm import Gemini
from google.adk.models.llm_response import LlmResponse
from google.genai import types

from server import app
from cloud_preview import preview

SESSIONS = "/apps/bank_assistant/users/user/sessions"


class PreviewTests(unittest.TestCase):
    def test_private_preview(self):
        import httpx
        url = "https://example.run.app"
        local = "http://127.0.0.1:8081"
        with TestClient(preview(url, "fake-token"), base_url=local) as browser:
            with patch.object(httpx.AsyncClient, "request", return_value=httpx.Response(200, json={"id":"demo"})) as send:
                self.assertEqual(browser.post("/run", json={}, headers={"Origin":"https://example.org"}).status_code, 403)
                self.assertEqual(browser.get("/docs").status_code, 404)
                self.assertEqual(browser.get("/", headers={"host":"example.org"}).status_code, 400)
                send.assert_not_called()
                reply = browser.post(SESSIONS, json={}, headers={"Origin":local})
                self.assertEqual(reply.json()["id"], "demo")
                self.assertEqual(send.call_args.args, ("POST", url + SESSIONS))
                self.assertEqual(send.call_args.kwargs["headers"]["Authorization"], "Bearer fake-token")
                self.assertNotIn("fake-token", reply.text)


async def model(self, llm_request, stream=False, **kwargs):
    last = llm_request.contents[-1].parts[0]
    result = last.function_response
    if result and result.name == "get_balance":
        part = types.Part(text=result.response["amount"].replace(".", ",") + " TL")
    elif result and result.name == "open_ticket":
        created = result.response.get("status") == "created"
        part = types.Part(text="Kayıt açıldı." if created else "Kayıt açılmadı.")
    elif last.text and "hesab" in last.text.lower():
        part = types.Part.from_function_call(name="get_balance", args={})
    elif "open_ticket" in llm_request.tools_dict:
        issue = "atm_retained" if any(
            "ATM" in (part.text or "") for content in llm_request.contents for part in content.parts
        ) else "card_not_working"
        part = types.Part.from_function_call(name="open_ticket", args={"request": {"issue": issue}})
    else:
        part = types.Part.from_function_call(name="transfer_to_agent", args={"agent_name": "card_agent"})
    yield LlmResponse(content=types.Content(role="model", parts=[part]))


class BankUiTests(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch.object(Gemini, "generate_content_async", model))
        self.client = self.enterContext(TestClient(app, base_url="http://127.0.0.1:8090"))
        self.session = self.client.post(SESSIONS, json={}).raise_for_status().json()["id"]

    def turn(self, part):
        response = self.client.post("/run", json={
            "appName": "bank_assistant", "userId": "user", "sessionId": self.session,
            "newMessage": {"role": "user", "parts": [part]},
        }, headers={"Origin": "http://127.0.0.1:8090"})
        events = response.raise_for_status().json()
        return [p for event in events for p in event.get("content", {}).get("parts", [])]

    def test_assets(self):
        for path in ("/", "/environment", "/web/app.js", "/web/style.css", "/web/card.svg"):
            self.assertEqual(self.client.get(path).status_code, 200)
        for path in ("/dev-ui/", "/web/.env", "/web/server.py"):
            self.assertEqual(self.client.get(path).status_code, 404)

    def test_balance(self):
        parts = self.turn({"text": "Hesabımda ne kadar para var?"})
        self.assertEqual(parts[-1]["text"], "840,00 TL")
        self.assertTrue(any(p.get("functionResponse", {}).get("name") == "get_balance" for p in parts))

    def decision(self, approve):
        parts = self.turn({"text": "Kartım çalışmıyor. Destek kaydı açar mısın?"})
        call, = [p["functionCall"] for p in parts
                 if p.get("functionCall", {}).get("name") == "adk_request_confirmation"]
        self.assertEqual(call["args"]["originalFunctionCall"]["args"]["request"]["issue"], "card_not_working")
        def state():
            return self.client.get(f"{SESSIONS}/{self.session}").raise_for_status().json()["state"]
        self.assertNotIn("ticket", state())
        reply = self.turn({"functionResponse": {
            "id": call["id"], "name": call["name"], "response": {"confirmed": approve}
        }})
        self.assertEqual("ticket" in state(), approve)
        self.assertEqual(reply[-1]["text"], "Kayıt açıldı." if approve else "Kayıt açılmadı.")

    def test_accept(self):
        self.decision(True)

    def test_reject(self):
        self.decision(False)

    def test_atm(self):
        parts = self.turn({"text": "ATM kartımı yuttu. Destek kaydı açar mısın?"})
        call, = [p["functionCall"] for p in parts
                 if p.get("functionCall", {}).get("name") == "adk_request_confirmation"]
        self.assertEqual(call["args"]["originalFunctionCall"]["args"]["request"]["issue"], "atm_retained")


if __name__ == "__main__":
    unittest.main()
