# DL to AI · Google ADK Atölyesi

## 01 · Hesabımda ne kadar para var?

İlk hedef, tek bir mesajın uygulamadan modele gidip kullanıcıya nasıl döndüğünü görmek. Asistanın henüz hesap verisine erişimi yok. Beklenen davranış, tutar uydurmadan bu sınırı açıklaması. Gerçek müşteri verisi kullanmayın.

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

Bu komut bir Gemini isteği gönderir. API kotası kullanır. Örnek yanıt “Hesap bilgilerine erişemediğim için bakiyeni göremiyorum.” Cümlenin değişmesi normaldir.

| Sunumda | Kodda |
| --- | --- |
| Agent ve LLM | `src/bank_assistant/agent.py` içindeki `root_agent`, `instruction` ve `model` |
| Oturum hazırlığı | `src/run_local.py` içinde `main()` önce bir oturum oluşturur. |
| Kullanıcı mesajı | `ask()` soruyu bir `Content` nesnesine dönüştürür. |
| Runner ve Session | `run_async()` mevcut oturumu bulur ve mesajı kaydeder. |
| Dönüş | Runner, agent’ın ürettiği olayları işler ve uygulamaya iletir. |
| Final yanıt | `ask()` son yanıtın görünür metnini döndürür. |

**Sınıfa soru** · Agent doğru talimatı alıyor. Peki bakiyeyi hangi kaynaktan öğrenebilir?

## Çevrimdışı kontrol

Proje kökünden çalıştırın. Bu testlerde yalnızca Gemini çağrısı taklit edilir. Gerçek ADK Runner ve oturum servisi kullanılır.

```powershell
Push-Location src
try { ..\.venv\Scripts\python.exe -m unittest discover -s ../tests -v }
finally { Pop-Location }
```

Testler soru ile yanıtın aynı oturuma yazılmasını, görünür metnin seçilmesini, hata olayını ve boş yanıtı kontrol eder. Modelin talimatlara uyup uymadığı ayrıca canlı evaluation ile ölçülecek.

## İki saatlik ders planı

| Dakika | Uygulama | Kontrol sorusu |
| --- | --- | --- |
| 00–10 | Araç haritası ve banka sorusu | Modelin elinde hangi veri var? |
| 10–30 | Tek agent, Runner, Session ve Event | Mesaj ile yanıtı aynı oturumda görebiliyor muyuz? |
| 30–55 | Sentetik hesap verisi ve bakiye aracı | Bakiye sorulunca doğru araç çağrılıyor mu? |
| 55–70 | Hata senaryosu ve bir callback | Hesap bulunamadığında asistan ne söylüyor? |
| 70–85 | ADK Web ile tracing | Model ve araç kaç kez çağrıldı? |
| 85–100 | Hazır örneklerle evaluation | Bakiye, selamlaşma ve bulunamayan hesap senaryoları geçiyor mu? |
| 100–120 | Eğitmen projesinde Cloud Run dağıtımı ve doğrulama | Kimlik doğrulamalı istek yanıt alıyor mu? |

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
