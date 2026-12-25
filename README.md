# DL to AI · Google ADK Atölyesi

## 03 · Tek soru, dört olay

[Sunumu](slides/ADK-Atolye.html) açıp Dizin üzerinden 4–7. ekranlara geçin. Ok tuşlarıyla alanlar arasında, Page Up ve Page Down ile sayfalar arasında ilerleyin. Event laboratuvarı, testte sabitlenen model yanıtları ile ADK 2.17.1 tarafından kaydedilen örnek bir oturumu gösterir.

Kurulumdan sonra proje kökünden aşağıdaki komut ile kendi demo oturumunuzun JSON kaydını inceleyebilirsiniz.

```powershell
.\.venv\Scripts\python.exe src/run_local.py --events
```

Beklenen örnekte aynı `invocation_id` altında dört kayıt vardır. `run_async()` varsayılan ayarda kullanıcı mesajını uygulama döngüsüne vermediği için döngü üç olay alır. Canlı modelin izlediği yol değişebilir.

| Oturum kaydı | İçerik | İncelenecek alan |
| --- | --- | --- |
| 1 | Kullanıcı sorusu | `author` |
| 2 | Modelin araç isteği | `function_call.name` |
| 3 | Bakiye sonucu | `function_response.response` |
| 4 | Son mesaj | `actions.state_delta.last_answer` |

Son olayın değişikliği, `output_key="last_answer"` sayesinde `session.state` içine uygulanır. Geçmişi ve state'i karşılaştırın. Gerçek müşteri verilerini veya sırları terminale yazdırmayın.

## 02 · Agent bakiyeyi nasıl öğrenir?

Üçüncü ekranda **Tool ve args** düğmesine basın. Önce mevcut fonksiyonu, sonra TL ve dolar örneklerini inceleyin. Mevcut araçta modelin dolduracağı alan yoktur. ADK, `tool_context` nesnesini çalışma anında sağlar. Diğer iki örnek yalnızca sunumda yer alır. Aynı araç tanımında farklı soruların `currency` alanını nasıl değiştirdiğini gösterir.

İlk sürümde hesap verisi yoktu. Bu sürümde aynı soruya bir araçla yanıt veriyoruz. [Sunumun](slides/ADK-Atolye.html) üçüncü ekranında adımları ok tuşlarıyla izleyin.

1. Model, `get_balance()` çağrısı ister. Kullanıcı kimliğini seçmez.
2. ADK, `tools.py` içindeki fonksiyona `ToolContext` sağlar. Fonksiyon, oturumdaki kullanıcı için `services.py` içindeki örnek veriyi okur.
3. Model araç sonucunu alır ve kullanıcıya yanıt verir.

Yalnızca sentetik veriler kullanılır. Terminalde `demo_user` için 1.250,75 TL, `user` için 840,00 TL tanımlıdır. Diğer kullanıcılar için servis `not_found` döndürür. Bu örnekteki kullanıcı kimliği gerçek bir banka hesabına erişim yetkisi sağlamaz.

### Sürümler arasında geçiş

Temiz bir çalışma kopyasında bir kez `git fetch origin --tags` çalıştırın. Ders sırasında sırasıyla `git switch --detach step-01`, `git switch --detach step-02` ve `git switch --detach step-03` ile geçiş yapabilirsiniz. Ana dala dönmek için `git switch main` kullanın. Kendi değişikliklerinizi saklamak için önce bir dal açın.

Etiketler o aşamanın sunumunu da geri getirir. Ders boyunca güncel sunumu açık tutmak için önce `main` dalında `git worktree add --detach ../adk-ders step-01` komutuyla ayrı bir kod klasörü oluşturabilirsiniz. Sunumu ana klasörden açın. Kurulumu ve sürüm geçişlerini `adk-ders` içinde yapın.

## Kurulum

Proje kökünde PowerShell açın. Örnek Python 3.12 ve Google ADK 2.17.1 ile sınandı.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\adk.exe --version
```

VS Code'da **Python: Select Interpreter** ile proje içindeki `.venv` ortamını seçin. Gemini anahtarınız zaten ortam değişkenindeyse dosya oluşturmanız gerekmez. İlk kurulumda yerel dosya kullanmak için aşağıdaki komutu çalıştırın ve `src/.env` içindeki `GOOGLE_API_KEY` alanını doldurun.

```powershell
if (-not (Test-Path src/.env)) { Copy-Item src/.env.example src/.env }
```

Anahtarı kaynak koduna eklemeyin. Yerel ayarlar deploy edilecek paketin dışında kalır.

## İlk çalıştırma

```powershell
.\.venv\Scripts\python.exe src/run_local.py
```

Bu komut Gemini API kotası kullanır. Örnek yanıt “Demo hesap bakiyen 1.250,75 TL.” Cümlenin değişmesi normaldir. Beklenen akışta model iki kez, araç bir kez çağrılır.

| Sunumda | Kodda |
| --- | --- |
| Agent ve LLM | `src/bank_assistant/agent.py` içindeki `root_agent`, `instruction` ve `model` |
| Oturum hazırlığı | `src/run_local.py` içinde `main()` önce bir oturum oluşturur. |
| Kullanıcı mesajı | `ask()` soruyu bir `Content` nesnesine dönüştürür. |
| Runner ve Session | `run_async()` mevcut oturumu bulur ve mesajı kaydeder. |
| Dönüş | Runner, agent’ın ürettiği olayları işler ve uygulamaya iletir. |
| Final yanıt | `ask()` son yanıtın görünür metnini döndürür. |

**Sınıfa soru** · Tek bir soru sorduk. Neden oturum geçmişinde dört olay görüyoruz?

## Çevrimdışı kontrol

Proje kökünden çalıştırın. Bu testlerde yalnızca Gemini çağrısı taklit edilir. Gerçek ADK Runner ve oturum servisi kullanılır.

```powershell
Push-Location src
try { ..\.venv\Scripts\python.exe -m unittest discover -s ../tests -v }
finally { Pop-Location }
```

Testler araç çağrısını, servisten dönen tutarı, dört olayın aynı tura ait olduğunu, bulunamayan hesabı, görünür metni ve hataları kontrol eder. Gerçek modelin araç seçimi ayrıca canlı evaluation ile ölçülecek.

## İki saatlik ders planı

| Dakika | Uygulama | Kontrol sorusu |
| --- | --- | --- |
| 00–10 | Araç haritası ve banka sorusu | Modelin elinde hangi veri var? |
| 10–25 | Tek agent, Runner ve Session | Model hangi bilgilere erişebilir? |
| 25–40 | Sentetik hesap verisi ve bakiye aracı | Tutarı hangi bileşen getiriyor? |
| 40–60 | Agent, Runner, Session ve Event laboratuvarı | Hangi olaylar kaydedildi? |
| 60–75 | Callback, Plugin ve fallback | Servis yanıt vermezse ne yaparız? |
| 75–85 | Multi-Agent, Memory, escalation ve HITL | Hangi durumda insan onayı gerekir? |
| 85–95 | ADK Web ile tracing | Model ve araç kaç kez çağrıldı? |
| 95–105 | Hazır örneklerle evaluation | Hangi senaryolar geçti? |
| 105–120 | Eğitmen projesinde Cloud Run dağıtımı ve doğrulama | Kimlik doğrulamalı istek yanıt alıyor mu? |

## Eğitmen hazırlığı

- Aynı proje üzerinde ilerleyin. Çalışan aşamaları Git etiketiyle saklayın. Örneğin ilk aşama için `step-01`. Yeni bir sorumluluk doğduğunda ilgili modülü ekleyin.
- Ders öncesinde evaluation bağımlılıklarını geliştirme ortamına kurun. Bunları Cloud Run paketine eklemeyin.

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt "google-adk[eval]==2.17.1"
```

- Sonraki adımlarda ADK Web için `.\.venv\Scripts\adk.exe web src` kullanın. Web arayüzü ve Cloud Run kendi çalışma ortamlarını sağlar. Yerel `run_local.py` yalnızca terminal örneğidir.
- Ders öncesinde eğitmenin Google Cloud projesinde faturalandırmayı, gcloud oturumunu, gerekli API'leri, hizmet hesabını, izinleri ve model erişimini doğrulayın. Özel bir Cloud Run servisiyle prova yapın. Derleme uzarsa önceden dağıtılmış sürüm üzerinden testi gösterin.
- Cloud Run için hedef klasör `src/bank_assistant`. Yalnızca bu klasördeki uygulama kodu ve çalışma zamanı bağımlılıkları dağıtım kapsamındadır. Gizli değerler için Secret Manager kullanın.
- Bellek içi oturumlar süreç kapanınca kaybolur. Gerçek müşteri kullanımı için kalıcı oturum, kullanıcı kimliği ve hesap erişim yetkisi, hassas veri maskeleme ve izleme tasarımı gerekir.

## Resmî kaynaklar

[Python başlangıcı](https://adk.dev/get-started/python/) · [Runner ve Event](https://adk.dev/runtime/event-loop/) · [Session](https://adk.dev/sessions/session/) · [Tracing](https://adk.dev/observability/traces/) · [Evaluation](https://adk.dev/evaluate/) · [Cloud Run](https://adk.dev/deploy/cloud-run/)
