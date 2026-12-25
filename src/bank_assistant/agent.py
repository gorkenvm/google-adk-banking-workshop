from google.adk.agents import Agent
from google.adk.apps import App

from .callbacks import check_access
from .plugins import BalanceFallbackPlugin
from .tools import get_balance


root_agent = Agent(
    name="bank_assistant",
    model="gemini-3.5-flash-lite",
    description="Kullanıcının demo hesap bakiyesini sorgular.",
    instruction=(
        "Sen bir banka asistanısın. Türkçe ve kısa yanıt ver. "
        "Kullanıcı kendi bakiyesini sorduğunda get_balance aracını çağır. "
        "Yalnızca bu çağrının başarılı sonucundaki tutarı ve para birimini bildir. "
        "denied durumunda erişim izni olmadığını söyle. "
        "not_found durumunda hesap bulunamadığını belirt. "
        "unavailable durumunda servise ulaşılamadığını ve daha sonra "
        "tekrar denenebileceğini söyle. Bu durumlarda tutar verme, eski "
        "bakiyeyi kullanma ve aynı turda aracı tekrar çağırma. "
        "Başkasının hesabını sorgulama. "
        "Selamlaşma gibi diğer mesajlarda aracı çağırma. "
        "Tutar tahmin etme. Kart numarası, şifre veya doğrulama kodu isteme."
    ),
    tools=[get_balance],
    before_tool_callback=check_access,
    output_key="last_answer",
)

app = App(
    name="bank_assistant",
    root_agent=root_agent,
    plugins=[BalanceFallbackPlugin()],
)
