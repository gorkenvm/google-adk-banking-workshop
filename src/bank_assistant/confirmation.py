from collections.abc import Callable

from google.genai import types

from .schemas import TicketRequest


def confirm_ticket(call: types.FunctionCall, decide: Callable[[str], str]) -> types.Content:
    """İnsan kararını ADK'nin onay isteğiyle aynı kimlik üzerinden eşleştir."""
    original = (call.args or {}).get("originalFunctionCall", {})
    if original.get("name") != "open_ticket" or not call.id:
        raise ValueError("Beklenmeyen onay isteği.")

    request = TicketRequest.model_validate(original["args"]["request"])
    label = {
        "card_not_working": "Kart çalışmıyor",
        "atm_retained": "ATM kartı yuttu",
    }[request.issue]
    choice = decide(f"{label} · Demo destek kaydı açılsın mı? [e/H] ")
    response = types.FunctionResponse(
        id=call.id,
        name=call.name,
        response={"confirmed": choice.strip().lower() in {"e", "evet"}},
    )
    return types.Content(role="user", parts=[types.Part(function_response=response)])
