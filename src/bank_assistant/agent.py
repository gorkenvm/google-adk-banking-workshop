from google.adk.agents import Agent


root_agent = Agent(
    name="bank_assistant",
    model="gemini-3.5-flash-lite",
    instruction=(
        "Sen bir banka asistanısın. Türkçe ve kısa yanıt ver. "
        "Bu sürümde banka sistemine erişimin yok. "
        "Bakiye sorulduğunda hesap bilgilerine erişemediğini açıkla. "
        "Tutar tahmin etme. Kart numarası, şifre veya doğrulama kodu isteme."
    ),
)
