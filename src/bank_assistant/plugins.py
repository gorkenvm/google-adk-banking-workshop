from typing import Any

from google.adk.plugins.base_plugin import BasePlugin
from google.adk.tools import BaseTool, ToolContext


class BalanceFallbackPlugin(BasePlugin):
    """Uygulama genelinde yalnızca bakiye aracının zaman aşımını ele alır."""

    def __init__(self) -> None:
        super().__init__(name="balance_fallback")

    async def on_tool_error_callback(
        self,
        *,
        tool: BaseTool,
        tool_args: dict[str, Any],
        tool_context: ToolContext,
        error: Exception,
    ) -> dict[str, str] | None:
        if tool.name == "get_balance" and isinstance(error, TimeoutError):
            return {"status": "unavailable"}
        return None  # Beklenmeyen hataları gizleme.
