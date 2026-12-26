# DL to AI · Google ADK Atölyesi

## 06 · ADK Web ve tracing

[Sunumda](slides/ADK-Atolye.html) 13. ekran olayları, 14. ekran süreleri gösterir. Bu örnekler çevrimdışı çalışır. Canlı arayüz için kurulumdan sonra proje kökünde sanal ortamı etkinleştirin. Gemini anahtarı ortamda veya `src/.env` içinde tanımlı olmalı.

```powershell
adk web --no_use_local_storage src
```

Terminali açık tutun. [Yerel arayüzde](http://127.0.0.1:8000) `bank_assistant` seçiliyken yeni bir oturumda **Hesabımda ne kadar para var?** diye sorun. ADK Web, `src/bank_assistant/agent.py` içindeki uygulamayı yükler. `run_local.py` çalışmaz. Web’deki `user` için 840,00 TL, terminaldeki `demo_user` için 1.250,75 TL tanımladık.

| Nerede? | Ne arıyoruz? |
| --- | --- |
| Events | Kullanıcı mesajı, araç çağrısı, araç sonucu ve son yanıt. Modelin seçimine göre olay sayısı değişebilir. |
| Info → Request ve Response | Model çağrısına karşılık gelen olayı seçin. İlk istekte araç tanımını, ilk yanıtta araç seçimini, ikinci istekte araç sonucunu bulun. |
| Info → Raw JSON | `functionCall.id` ile `functionResponse.id` eşleşir. `invocationId` aynı tura ait olayları gruplar. |
| State | `last_answer` son yanıtı tutar. New Session ile açılan yeni konuşmada bu alan henüz yoktur. |
| Traces | Bir turun izini açın. İki `generate_content` çağrısı arasında `get_balance` arayın. Bir satırdaki zaman aralığına span denir. Üst satırlar alt satırları kapsayabilir. Toplam gecikmeyi Total latency alanından okuyun. |

Önce mevcut turun izini inceleyin, sonra **New Session** açın. Karşılaştırma için yalnızca “Merhaba” yazın. Bakiye aracının çağrılması gerekmiyor. Sunumda iz süreleri öğretim amaçlı örnek değerlerdir.

Sunucuyu **Ctrl+C** ile durdurun. Seçtiğimiz ayarda oturumlar bellekte tutulur. Yeniden başlatınca önceki oturumlar kaybolur. ADK Web'i yalnızca yerel geliştirme ve hata ayıklama için kullanın. İstekler ve araç sonuçları görünebildiğinden yalnızca örnek veriler girin.

[ADK Web](https://adk.dev/runtime/web-interface/) · [Traces](https://adk.dev/observability/traces/)

## 05 · Kart desteğinde kim karar verir?

Kurulumdan sonra [sunumun](slides/ADK-Atolye.html) 11. ekranında onay ve ret yollarını karşılaştırın. 12. ekrandaki kutulardan kod ayrıntılarını açın. Proje kökünde sanal ortam etkinken şu komutu çalıştırın.

```powershell
python src/run_local.py --scenario card
```

Aynı banka asistanı hem bakiye sorgularını hem kart taleplerini karşılar. Kart senaryosu gerçek Gemini çağrıları yapar ve API kotası kullanır. Örnek müşteri verileri sentetiktir. Gerçek bir destek kaydı açılmaz. Bellek ve oturumlar süreç kapanınca silinir.

| Bileşen | Nerede? | Ne yapar? |
| --- | --- | --- |
| Memory | [memory.py](src/bank_assistant/memory.py) | İlk oturumun dil tercihini kaydeder. Aynı kullanıcı için ararız ve sonucu yeni oturuma taşırız. |
| Multi-Agent | [agent.py](src/bank_assistant/agent.py) | Kök agent, kart sorusunu `transfer_to_agent` ile `card_agent` adlı uzmana aktarabilir. |
| Pydantic | [schemas.py](src/bank_assistant/schemas.py) | `TicketRequest`, `issue` alanını zorunlu kılar. Yalnızca `card_not_working` ve `atm_retained` kabul edilir. Ek alanlar reddedilir. |
| HITL | [confirmation.py](src/bank_assistant/confirmation.py) | İnsan kararını aynı ADK onay isteğinin kimliğiyle eşleştirir. |
| Araç | [tools.py](src/bank_assistant/tools.py) | `open_ticket`, onay sonrası sorunu ve destek dilini oturuma yazar. |

İlk çalıştırmada `h` veya Enter ile reddedin. Tekrar çalıştırıp `e` ile onaylayın. `--events` ile araç isteğini ve sonucunu karşılaştırın. Örnek çağrıda `args` değeri `{"request":{"issue":"card_not_working"}}` olur. Modelin seçimi değişebilir. Bu örnek bir oturumda tek bir kayıt onayı işler.

12. ekrandaki **Escalation** sekmesi ayrı bir kavramı gösterir. `LoopAgent`, `event.actions.escalate` sinyaliyle döngüyü bitirebilir. İnsan temsilciye aktarım ayrıca uygulanır.

## 04 · Callback, plugin ve fallback

`tools.py` içindeki `get_balance()`, `return read_balance(tool_context.user_id)` satırıyla `services.py` içindeki fonksiyonu çağırır. Bu, doğrudan bir Python çağrısıdır. Servis normalde bakiyeyi okur. Yalnızca `timeout_user` için bilerek `TimeoutError` üretir. Bu ayrım sayesinde aynı sorguyu ADK olmadan da çalıştırıp test edebiliriz.

Sanal ortamı etkinleştirdikten sonra ana klasörde aşağıdaki komutları çalıştırın. Aynı bakiye sorusu dört farklı demo kullanıcısı için gönderilir. Her çalıştırma Gemini API kotası kullanır.

| Komut | Araç sonucu | Neden? |
| --- | --- | --- |
| `python src/run_local.py --scenario ok` | `ok` | Servis sentetik bakiyeyi döndürür. |
| `python src/run_local.py --scenario blocked` | `denied` | Agent üzerindeki `before_tool_callback` sözlük döndürür. Araç çalışmaz. |
| `python src/run_local.py --scenario missing` | `not_found` | Servis çalışır, hesap kaydı bulamaz. |
| `python src/run_local.py --scenario timeout` | `unavailable` | Servis zaman aşımına uğrar. App üzerindeki plugin bu hatayı alternatif bir araç sonucuna dönüştürür. |

Komutun sonuna `--events` ekleyin. `function_response.response.status` ile son yanıtı karşılaştırın. Zaman aşımında plugin modele alternatif bir araç sonucu verir. Kullanıcıya gösterilen cümleyi model yazar.

**Step 05’te uygulama düzeyinde hata yönetimi** · Plugin’in işlemediği bir araç hatasında Runner hata olayı üretebilir. `run_turn()` bu olayı `RuntimeError` olarak iletir. Terminalde `main()` hatayı yakalar, teknik ayrıntıları proje kökündeki `workshop.log` dosyasına kaydeder ve yeni bir model çağrısı yapmadan “Beklenmeyen bir hata oluştu. Lütfen tekrar deneyin.” mesajını gösterir. Bu durumda `--events` açık olsa bile olaylar ekrana yazılmaz. Loglar Git kapsamı dışındadır.

Demo kimlikleri yalnızca senaryo seçimi içindir. Gerçek sistemde kimlik ve erişim yetkisi servis tarafında doğrulanmalıdır.

[Sunumun](slides/ADK-Atolye.html) 8. ekranında bir senaryo seçip akışı izleyin. 9. ekranda araç sonucuyla model yanıtını karşılaştırın. 10. ekranda agent, model ve araç için sekiz callback türünü inceleyin. [Callback](https://adk.dev/callbacks/types-of-callbacks/) ve [Plugin](https://adk.dev/plugins/) belgeleri.

## 03 · Tek soru, dört olay

[Sunumu](slides/ADK-Atolye.html) açıp Dizin üzerinden 4–7. ekranlara geçin. Ok tuşlarıyla alanlar arasında, Page Up ve Page Down ile sayfalar arasında ilerleyin. Event laboratuvarı, testte sabitlenen model yanıtları ile ADK 2.17.1 tarafından kaydedilen örnek bir oturumu gösterir.

Kurulumdan sonra proje kökünden aşağıdaki komut ile kendi demo oturumunuzun JSON kaydını inceleyebilirsiniz.

```powershell
python src/run_local.py --events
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

Yalnızca sentetik veriler kullanılır. Terminalde `demo_user` için 1.250,75 TL, `user` için 840,00 TL tanımlıdır. Bu örnekteki kullanıcı kimliği gerçek bir banka hesabına erişim yetkisi sağlamaz.

### Sürümler arasında geçiş

Ana klasörde `git fetch origin --tags` ve `git worktree list` çalıştırın. `adk-ders` henüz oluşturulmadıysa bir kez `git worktree add --detach ../adk-ders step-01` kullanın. Mevcut çalışma ağacında yalnızca `switch` gerekir.

Sunumu ana klasörden açın. Dersin kodunu VS Code'da `../adk-ders` klasöründen gösterin. Terminal ana klasörde ve sanal ortam aktifken aşağıdaki komutları sırayla kullanın.

```powershell
git -C ../adk-ders switch --detach step-01
python ../adk-ders/src/run_local.py
git -C ../adk-ders switch --detach step-02
python ../adk-ders/src/run_local.py
git -C ../adk-ders switch --detach step-03
python ../adk-ders/src/run_local.py --events
git -C ../adk-ders switch --detach step-04
python ../adk-ders/src/run_local.py --scenario timeout --events
git -C ../adk-ders switch --detach step-05
python ../adk-ders/src/run_local.py --scenario card
git -C ../adk-ders switch --detach step-06
adk web --no_use_local_storage ../adk-ders/src
```

Her çalışma ağacı kendi `src/.env` dosyasını okur. Terminalde tanımlı API anahtarını iki klasör de kullanabilir. Kendi değişikliklerinizi saklamak için geçişten önce ayrı bir dal açın ve kaydedin.

## Kurulum

Proje kökünde PowerShell açın. Örnek Python 3.12 ve Google ADK 2.17.1 ile sınandı.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-dev.txt
adk --version
```

VS Code'da **Python: Select Interpreter** ile proje içindeki `.venv` ortamını seçin. Gemini anahtarınız zaten ortam değişkenindeyse dosya oluşturmanız gerekmez. İlk kurulumda yerel dosya kullanmak için aşağıdaki komutu çalıştırın ve `src/.env` içindeki `GOOGLE_API_KEY` alanını doldurun.

```powershell
if (-not (Test-Path src/.env)) { Copy-Item src/.env.example src/.env }
```

Anahtarı kaynak koduna eklemeyin. Yerel ayarlar deploy edilecek paketin dışında kalır.

## İlk çalıştırma

```powershell
python src/run_local.py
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
try { python -m unittest discover -s ../tests -v }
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
| 75–85 | Multi-Agent, Memory, Pydantic, escalation ve HITL | Hangi durumda insan onayı gerekir? |
| 85–95 | ADK Web ile tracing | Model ve araç kaç kez çağrıldı? |
| 95–105 | Hazır örneklerle evaluation | Hangi senaryolar geçti? |
| 105–120 | Eğitmen projesinde Cloud Run dağıtımı ve doğrulama | Kimlik doğrulamalı istek yanıt alıyor mu? |

## Eğitmen hazırlığı

- Aynı proje üzerinde ilerleyin. Çalışan aşamaları Git etiketiyle saklayın. Örneğin ilk aşama için `step-01`. Yeni bir sorumluluk doğduğunda ilgili modülü ekleyin.
- Ders öncesinde evaluation bağımlılıklarını geliştirme ortamına kurun. Bunları Cloud Run paketine eklemeyin.

```powershell
python -m pip install -r requirements-dev.txt "google-adk[eval]==2.17.1"
```

- ADK Web, banka asistanını kendi çalışma ortamında başlatır. Yerel `run_local.py` yalnızca terminal örneğidir.
- Ders öncesinde eğitmenin Google Cloud projesinde faturalandırmayı, gcloud oturumunu, gerekli API'leri, hizmet hesabını, izinleri ve model erişimini doğrulayın. Özel bir Cloud Run servisiyle prova yapın. Derleme uzarsa önceden dağıtılmış sürüm üzerinden testi gösterin.
- Cloud Run için hedef klasör `src/bank_assistant`. Yalnızca bu klasördeki uygulama kodu ve çalışma zamanı bağımlılıkları dağıtım kapsamındadır. Gizli değerler için Secret Manager kullanın.
- Bellek içi oturumlar süreç kapanınca kaybolur. Gerçek müşteri kullanımı için kalıcı oturum, kullanıcı kimliği ve hesap erişim yetkisi, hassas veri maskeleme ve izleme tasarımı gerekir.

## Resmî kaynaklar

[Python başlangıcı](https://adk.dev/get-started/python/) · [Runner ve Event](https://adk.dev/runtime/event-loop/) · [Session](https://adk.dev/sessions/session/) · [Tracing](https://adk.dev/observability/traces/) · [Evaluation](https://adk.dev/evaluate/) · [Cloud Run](https://adk.dev/deploy/cloud-run/)
