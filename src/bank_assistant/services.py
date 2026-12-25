"""Yalnızca atölyede kullanılacak sentetik veriler. Tutarlar ondalık metindir."""


DEMO_BALANCES = {
    "demo_user": "1250.75",  # Terminal
    "user": "840.00",       # ADK Web için ikinci örnek
}


def read_balance(user_id: str) -> dict[str, str]:
    if user_id == "timeout_user":
        raise TimeoutError("Demo servisi zamanında yanıt vermedi.")

    amount = DEMO_BALANCES.get(user_id)
    if amount is None:
        return {"status": "not_found"}
    return {"status": "ok", "amount": amount, "currency": "TRY"}
