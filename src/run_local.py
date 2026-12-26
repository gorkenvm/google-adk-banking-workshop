import argparse
import asyncio
import logging
from collections.abc import Callable
from logging.handlers import RotatingFileHandler
from pathlib import Path

from dotenv import load_dotenv
from google.adk.memory import InMemoryMemoryService
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService, Session
from google.genai import types

from bank_assistant.agent import app
from bank_assistant.confirmation import confirm_ticket
from bank_assistant.memory import find_language, remember_language


logger = logging.getLogger(__name__)
LOG_PATH = Path(__file__).resolve().parents[1] / "workshop.log"
ERROR_REPLY = "Beklenmeyen bir hata oluştu. Lütfen tekrar deneyin."
APP_NAME = app.name
QUESTION = "Hesabımda ne kadar para var?"
CARD_QUESTION = "Kartım çalışmıyor. Destek kaydı açar mısın?"
DEMO_USERS = {
    "ok": "demo_user",
    "blocked": "blocked_user",
    "missing": "missing_user",
    "timeout": "timeout_user",
    "card": "demo_user",
}


async def run_turn(
    runner: Runner, session: Session, message: types.Content
) -> tuple[str, types.FunctionCall | None]:
    answer = ""
    confirmation = None

    async for event in runner.run_async(
        user_id=session.user_id,
        session_id=session.id,
        new_message=message,
    ):
        if event.error_code:
            raise RuntimeError(f"ADK isteği başarısız oldu ({event.error_code}).")

        for call in event.get_function_calls():
            if call.name == "adk_request_confirmation":
                if confirmation is not None:
                    raise RuntimeError("Bir seferde yalnızca bir onay destekleniyor.")
                confirmation = call
            elif call.name in {"transfer_to_agent", "open_ticket"}:
                print(f"{event.author} → {call.name} {call.args}")

        if event.is_final_response() and event.content:
            answer = "".join(
                part.text
                for part in event.content.parts or []
                if part.text and not part.thought
            ).strip()

    return answer, confirmation


async def ask(
    runner: Runner, session: Session, question: str, decide: Callable[[str], str] = input
) -> str:
    message = types.Content(role="user", parts=[types.Part(text=question)])
    answer, confirmation = await run_turn(runner, session, message)
    if confirmation:
        reply = confirm_ticket(confirmation, decide)
        answer, repeated = await run_turn(runner, session, reply)
        if repeated:
            raise RuntimeError("İkinci bir kayıt isteği onaylanmadı.")
    if not answer:
        raise RuntimeError("Kullanıcıya gösterilecek bir yanıt alınamadı.")
    return answer


async def run_scenario(scenario: str, show_events: bool) -> tuple[str, Session | None]:
    user_id = DEMO_USERS[scenario]
    sessions = InMemorySessionService()
    memory = InMemoryMemoryService()
    state = {}
    if scenario == "card":
        await remember_language(sessions, memory, APP_NAME, user_id)
        state["language"] = await find_language(memory, APP_NAME, user_id)
        print("Memory → destek dili:", state["language"])
    session = await sessions.create_session(
        app_name=APP_NAME, user_id=user_id, state=state
    )

    async with Runner(app=app, session_service=sessions, memory_service=memory) as runner:
        question = CARD_QUESTION if scenario == "card" else QUESTION
        print("Senaryo:", scenario)
        print("Kullanıcı:", question)
        answer = await ask(runner, session, question)

        saved = None
        if show_events or scenario == "card":
            # Demo verileri için. Gerçek müşteri bilgilerini günlüğe yazmayın.
            saved = await sessions.get_session(
                app_name=APP_NAME, user_id=session.user_id, session_id=session.id
            )
            if saved is None:
                raise RuntimeError("Oturum bulunamadı.")
        return answer, saved


async def main(show_events: bool = False, scenario: str = "ok") -> None:
    load_dotenv(Path(__file__).with_name(".env"))
    try:
        answer, saved = await run_scenario(scenario, show_events)
    except RuntimeError:
        # Teknik ayrıntılar logda kalır. Kullanıcı mesajı için yeni model çağrısı yok.
        logger.exception("Agent çalıştırılamadı")
        print("Asistan:", ERROR_REPLY)
        return

    print("Asistan:", answer)
    if saved is not None:
        if scenario == "card":
            print("Oturumdaki destek kaydı:", saved.state.get("ticket", "yok"))
        if show_events:
            print(saved.model_dump_json(indent=2, exclude_none=True))


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.ERROR,
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
        handlers=[RotatingFileHandler(
            LOG_PATH, maxBytes=1_000_000, backupCount=2, encoding="utf-8", delay=True
        )],
    )
    parser = argparse.ArgumentParser()
    parser.add_argument("--events", action="store_true", help="Demo oturumunu göster")
    parser.add_argument("--scenario", choices=DEMO_USERS, default="ok")
    options = parser.parse_args()
    asyncio.run(main(show_events=options.events, scenario=options.scenario))
