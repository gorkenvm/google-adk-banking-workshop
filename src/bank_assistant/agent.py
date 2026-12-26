from google.adk.agents import Agent
from google.adk.apps import App
from google.adk.tools import FunctionTool

from .callbacks import check_access
from .plugins import BalanceFallbackPlugin
from .tools import get_balance, open_ticket


MODEL = "gemini-3.5-flash-lite"

card_agent = Agent(
    name="card_agent",
    model=MODEL,
    description="Çalışmayan veya ATM’de kalan kartlar için demo destek kaydı açar.",
    instruction=(
        "Kart desteği uzmanısın. Kullanıcı kayıt istiyorsa open_ticket aracını "
        "bir kez çağır. Onayı ADK alır. Kart bilgisi veya şifre isteme. "
        "Sadece created sonucunda demo kaydının açıldığını ve destek dilini belirt. "
        "Onay reddedilirse kayıt açılmadığını söyle ve tekrar deneme. "
        "Kısa ve Türkçe yanıt ver."
    ),
    tools=[FunctionTool(open_ticket, require_confirmation=True)],
    disallow_transfer_to_parent=True,
    disallow_transfer_to_peers=True,
)


root_agent = Agent(
    name="bank_assistant",
    model=MODEL,
    description="Demo bakiyeyi sorgular ve kart sorunlarını uzmana aktarır.",
    instruction=(
        "Sen bir banka asistanısın. Türkçe ve kısa yanıt ver. "
        "Kart desteği taleplerini transfer_to_agent ile card_agent'a aktar. "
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
    sub_agents=[card_agent],
    before_tool_callback=check_access,
    output_key="last_answer",
)

app = App(
    name="bank_assistant",
    root_agent=root_agent,
    plugins=[BalanceFallbackPlugin()],
)
