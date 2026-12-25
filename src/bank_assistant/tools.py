from google.adk.tools import ToolContext

from .services import read_balance


def get_balance(tool_context: ToolContext) -> dict[str, str]:
    """Mevcut kullanıcının demo hesap bakiyesini ve para birimini getirir."""
    # Kullanıcı kimliğini modelden istemiyoruz. Bağlamı ADK sağlar.
    return read_balance(tool_context.user_id)
