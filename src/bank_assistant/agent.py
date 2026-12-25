from google.adk.agents import Agent

from .tools import get_balance


root_agent = Agent(
    name="bank_assistant",
    model="gemini-3.5-flash-lite",
    description="Kullanıcının demo hesap bakiyesini sorgular.",
    instruction=(
        "Sen bir banka asistanısın. Türkçe ve kısa yanıt ver. "
        "Kullanıcı kendi bakiyesini sorduğunda get_balance aracını çağır. "
        "Yalnızca bu çağrının başarılı sonucundaki tutarı ve para birimini bildir. "
        "Hesap bulunamazsa bunu belirt. Başkasının hesabını sorgulama. "
        "Selamlaşma gibi diğer mesajlarda aracı çağırma. "
        "Tutar tahmin etme. Kart numarası, şifre veya doğrulama kodu isteme."
    ),
    tools=[get_balance],
    output_key="last_answer",
)
