from google.adk.tools import ToolContext

from .schemas import TicketRequest
from .services import read_balance


def get_balance(tool_context: ToolContext) -> dict[str, str]:
    """Mevcut kullanıcının demo hesap bakiyesini ve para birimini getirir."""
    # Kullanıcı kimliğini modelden istemiyoruz. Bağlamı ADK sağlar.
    return read_balance(tool_context.user_id)


def open_ticket(request: TicketRequest, tool_context: ToolContext) -> dict[str, str]:
    """Kart sorunu için onayla birlikte yalnızca demo oturumunda kayıt açar."""
    language = tool_context.state.get("language", "Türkçe")
    ticket = {**request.model_dump(), "language": language}
    tool_context.state["ticket"] = ticket
    return {"status": "created", **ticket}
