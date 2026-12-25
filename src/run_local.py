import asyncio
from pathlib import Path

from dotenv import load_dotenv
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService, Session
from google.genai import types

from bank_assistant.agent import root_agent


APP_NAME = "bank_assistant"
QUESTION = "Hesabımda ne kadar para var?"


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


async def main() -> None:
    load_dotenv(Path(__file__).with_name(".env"))

    # Oturumu bir kez açıyoruz. Sonraki mesajlarda aynı oturumu kullanabiliriz.
    sessions = InMemorySessionService()
    session = await sessions.create_session(app_name=APP_NAME, user_id="demo_user")

    async with Runner(
        app_name=APP_NAME,
        agent=root_agent,
        session_service=sessions,
    ) as runner:
        print("Kullanıcı:", QUESTION)
        answer = await ask(runner, session, QUESTION)
        print("Asistan:", answer)


if __name__ == "__main__":
    asyncio.run(main())
