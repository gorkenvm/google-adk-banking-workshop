from google.adk.events import Event
from google.adk.memory import InMemoryMemoryService
from google.adk.sessions import InMemorySessionService
from google.genai import types


async def remember_language(
    sessions: InMemorySessionService,
    memory: InMemoryMemoryService,
    app_name: str,
    user_id: str,
) -> None:
    """Önceki konuşmayı tek bir sentetik mesajla canlandır."""
    previous = await sessions.create_session(app_name=app_name, user_id=user_id)
    content = types.Content(role="user", parts=[types.Part(text="Tercihim Türkçe")])
    await sessions.append_event(session=previous, event=Event(author="user", content=content))
    await memory.add_session_to_memory(previous)


async def find_language(memory: InMemoryMemoryService, app_name: str, user_id: str) -> str:
    result = await memory.search_memory(
        app_name=app_name, user_id=user_id, query="Tercihim"
    )
    for entry in result.memories:
        for part in entry.content.parts or []:
            if part.text in {"Tercihim Türkçe", "Tercihim İngilizce"}:
                return part.text.removeprefix("Tercihim ")
    return "belirtilmedi"
