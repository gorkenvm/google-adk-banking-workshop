from typing import Any

from google.adk.tools import BaseTool, ToolContext


def check_access(
    tool: BaseTool, args: dict[str, Any], tool_context: ToolContext
) -> dict[str, str] | None:
    """Demo kuralı. Gerçek uygulamada servis de erişim yetkisini doğrular."""
    if tool.name == "get_balance" and tool_context.user_id == "blocked_user":
        return {"status": "denied"}
    return None  # ADK aracı çalıştırmaya devam eder.
