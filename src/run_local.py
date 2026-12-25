import argparse
import asyncio
from pathlib import Path

from dotenv import load_dotenv
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService, Session
from google.genai import types

from bank_assistant.agent import app


APP_NAME = app.name
QUESTION = "Hesabımda ne kadar para var?"
DEMO_USERS = {
    "ok": "demo_user",
    "blocked": "blocked_user",
    "missing": "missing_user",
    "timeout": "timeout_user",
}


async def ask(runner: Runner, session: Session, question: str) -> str:
    message = types.Content(role="user", parts=[types.Part(text=question)])
    answer = ""

    async for event in runner.run_async(
        user_id=session.user_id,
        session_id=session.id,
        new_message=message,
    ):
        if event.error_code:
            raise RuntimeError(f"ADK isteği başarısız oldu ({event.error_code}).")

        if event.is_final_response() and event.content:
            answer = "".join(
                part.text
                for part in event.content.parts or []
                if part.text and not part.thought
            ).strip()

    if not answer:
        raise RuntimeError("Kullanıcıya gösterilecek bir yanıt alınamadı.")
    return answer


async def main(show_events: bool = False, scenario: str = "ok") -> None:
    load_dotenv(Path(__file__).with_name(".env"))

    # Oturumu bir kez açıyoruz. Sonraki mesajlarda aynı oturumu kullanabiliriz.
    sessions = InMemorySessionService()
    session = await sessions.create_session(
        app_name=APP_NAME, user_id=DEMO_USERS[scenario]
    )

    async with Runner(app=app, session_service=sessions) as runner:
        print("Senaryo:", scenario)
        print("Kullanıcı:", QUESTION)
        answer = await ask(runner, session, QUESTION)
        print("Asistan:", answer)

        if show_events:
            # Demo verileri için. Gerçek müşteri bilgilerini günlüğe yazmayın.
            saved = await sessions.get_session(
                app_name=APP_NAME, user_id=session.user_id, session_id=session.id
            )
            if saved is None:
                raise RuntimeError("Oturum bulunamadı.")
            print(saved.model_dump_json(indent=2, exclude_none=True))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--events", action="store_true", help="Demo oturumunu göster")
    parser.add_argument("--scenario", choices=DEMO_USERS, default="ok")
    options = parser.parse_args()
    asyncio.run(main(show_events=options.events, scenario=options.scenario))
