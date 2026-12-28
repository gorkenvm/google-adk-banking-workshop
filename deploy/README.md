# Step 08 · Banka asistanını API olarak çalıştırmak

Tek bir Python agent'ını iki tarayıcı sekmesinde inceliyoruz. Komutları ana proje klasöründe, sanal ortam açıkken çalıştırın. Ders sırasında `adk-ders` kullanıyorsanız önce o klasörde `step-08` etiketine geçin.

## Atölye finali · 15 dakika

**İlk 5 dakika.** Birinci terminalde `adk web --no_use_local_storage src` çalıştırın. [ADK Web](http://127.0.0.1:8000) içinde `bank_assistant` seçin. “Hesabımda ne kadar para var?” diye sorun. Events'te `get_balance` çağrısını ve sonucu, Traces'te iki model çağrısını bulun.

**Sonraki 5 dakika.** İkinci terminalde `python deploy/server.py` çalıştırın. [Fora Bank](http://127.0.0.1:8090) ekranında **Bakiye sorgula** seçin. Tarayıcının Network sekmesinde `sessions` ve `run` isteklerini gösterin. Öğrencilere “840,00 TL hangi yanıttan geldi?” diye sorun. [app.js](web/app.js) içindeki `turn` ve `render` işlevleri istek gönderip yanıtı ekrana taşır.

**Son 5 dakika.** Önceden dağıtılmış uygulamayı aşağıdaki bulut önizleme komutuyla açın. **Kartım çalışmıyor** seçin ve ilk kaydı reddedin. **Yeni sohbet** ile tekrar deneyip onaylayın. `askApproval`, `adk_request_confirmation` isteğindeki kimlikle aynı oturuma bir `functionResponse` gönderir. Demo kaydı yalnızca onay sonrasında oturumda tutulur.

İki arayüz aynı agent kodunu ayrı süreçlerde çalıştırır. Oturumları ve izleri paylaşmazlar. ADK Web'de gördüğünüz iz, oradan gönderdiğiniz soruya aittir. Yerel ve bulut demolarındaki her gerçek mesaj Gemini kotasını kullanabilir. Öğrencilere gerçek müşteri verisi girmemelerini hatırlatın.

## 1. Yerel prova

İlk terminalde sanal ortamı etkinleştirin. Önceki aşamadaki Gemini anahtarını ortam değişkeninde veya `src/.env` içinde kullanın.

```powershell
python deploy/server.py
```

İkinci terminalde istemciyi çalıştırın. Gerçek model çağrısı Gemini kotası kullanır.

```powershell
.\deploy\Test-BankApi.ps1
```

| İstek | ADK ne yapar? |
| --- | --- |
| `POST /apps/bank_assistant/users/user/sessions` | Yeni oturum açar ve kimliğini verir. |
| `POST /run` | Aynı oturum kimliğini ve soruyu alır, olay dizisini döndürür. |

[İstemci](Test-BankApi.ps1) doğru aracın istendiğini, araç sonucunda 840.00 TRY bulunduğunu ve son yanıtın “840,00 TL” olduğunu doğrular. Biçim kontrolü bilinçli olarak katıdır. Örnek kullanıcı sentetiktir. İlk terminalde Ctrl+C ile durdurun.

## 2. Bulut öncesi kontrol

```powershell
.\deploy\Deploy-Workshop.ps1
```

Varsayılan komut API dosyalarını ve ayarları listeler. Arayüzlü paketi incelemek için `-WithBankUI` ekleyin. `-Deploy` verilmedikçe yükleme yapılmaz. [Dağıtım betiği](Deploy-Workshop.ps1) izin verilen dosyaları geçici klasöre kopyalar. API sürümünde `adk deploy cloud_run`, banka ekranıyla birlikte [Dockerfile](Dockerfile) ve `gcloud run deploy --source` kullanılır. [server.py](server.py) içindeki `get_fast_api_app(web=False)` ADK API'sine banka ekranını eklememizi sağlar. Cloud Build imajı oluşturur, Artifact Registry saklar, Cloud Run özel HTTPS servisini çalıştırır. Yerel Docker kurulumu gerekmez.

Gerçek model çağrısı yapmadan API, onay ve erişim testlerini çalıştırmak için `python deploy/test_ui.py` kullanın.

## 3. Eğitmenin Google Cloud projesi

Canlı işlemden önce aşağıdaki hazırlıkları eğitmen hesabında yapın. Her katılımcının ayrı bulut projesi açması gerekmez.

- Özel bir atölye projesi seçin. Project ID, proje görünen adından farklı olabilir. Faturalandırma durumunu, ücretsiz kotaları ve bütçe bildirimlerini doğrulayın. Ücretsiz kullanım garantisi yoktur.
- [Google Cloud CLI](https://cloud.google.com/sdk/docs/install) ile oturum açın. Bu bilgisayara özel taşınabilir kurulum varsa betik onu kullanır. Diğer ortamlarda `gcloud.cmd` PATH üzerinde olmalı.
- Cloud Run harcama sınırı yalnızca seçtiğiniz projedeki Cloud Run hizmetini kapsar. Uygulama gecikebilir. Cloud Build, Artifact Registry, Secret Manager ve anahtarın bağlı olduğu projedeki Gemini kullanımı ayrı ücret doğurabilir.

### Bir defalık hazırlık

Aşağıdaki örnekte proje kimliğini kendi atölye projenizle değiştirin. İlk komut ayarları gösterir. `-Apply` ile çalıştırdığınızda Google Cloud üzerinde değişiklik yapılır.

```powershell
$project = 'adk-banking-workshop'
.\deploy\Initialize-Workshop.ps1 -ProjectId $project
.\deploy\Initialize-Workshop.ps1 -ProjectId $project -Apply
```

[Kurulum betiği](Initialize-Workshop.ps1) etkin projeyi doğrular. Cloud Run, Cloud Build, Artifact Registry, IAM ve Secret Manager API’lerini açar. Derleme hesabı `adk-bank-build` projede [Cloud Run Builder](https://cloud.google.com/run/docs/configuring/services/build-service-account) rolünü alır. Çalışma hesabı `adk-bank-api` yalnızca `adk-bank-gemini` kaydına Secret Accessor rolüyle erişir. Betik boş bir gizli değer kaydı oluşturur. Yerel anahtarı okumaz.

`READY` mesajını görünce konsolda doğru projeyi seçin. [Secret Manager](https://console.cloud.google.com/security/secret-manager) → `adk-bank-gemini` → **Add new version** yolunu izleyin. Yalnızca Gemini API anahtarının değerini girin. Anahtarı komuta, koda veya Git’e yazmayın. Sürüm numarasını kontrol edin. Sonraki dağıtımlarda aynı sürümü kullanabilirsiniz.

## 4. Yetkili dağıtım ve kontrol

Bu işlem kaynak oluşturur ve ücret doğurabilir. İlk sürüm için aşağıdaki komutu kullanın. Farklı bir sürüm gerekiyorsa `-SecretVersion` değerini değiştirin.

```powershell
.\deploy\Deploy-Workshop.ps1 -ProjectId $project -Region europe-west1 -SecretVersion 1 -WithBankUI -Deploy
```

Dağıtımın sonunda yalnızca erişim ve oturum kontrolü yapılır. `PASS - session (no Gemini request)` mesajı görülmelidir. Testi yeniden derlemeden tekrarlamak için ilk komutu kullanın. İkinci komut ayrıca gerçek Gemini çağrıları yapar ve ücret doğurabilir.

```powershell
.\deploy\Test-BankApi.ps1 -ProjectId $project -SessionOnly
.\deploy\Test-BankApi.ps1 -ProjectId $project
```

Önce anonim erişimin reddedildiğini kontrol eder, sonra CLI üzerinden alınan kimlik belirteciyle oturum ve mesaj isteklerini tekrarlar. CLI belirtecini ekranda paylaşmayın. Cloud Run IAM servisi kimin çağırabileceğini belirler. Gerçek bir banka uygulamasında müşteri kimliği güvenilir oturumdan türetilmeli ve her hesap sorgusunda yetki ayrıca denetlenmelidir. Bu demoda oturumlar bellektedir ve instance sonlandığında kaybolabilir.

### Özel Cloud Run servisini tarayıcıda gösterme

Mevcut API servisi için de yukarıdaki komut aynı hizmetin yeni sürümünü oluşturur. `-WithBankUI` olmadan yeniden dağıtmak yalnızca API'yi sunar. Özellikle eski dağıtımda kök adreste banka arayüzü yoktur. Eğitim öncesi `PASS - bank UI` ve `PASS - session` çıktılarını kontrol edin.

```powershell
python deploy/cloud_preview.py adk-banking-workshop
```

[Buluttaki banka ekranını açın](http://127.0.0.1:8081). Üstte **Cloud Run · Demo** yazmalıdır. Windows'taki [önizleme](cloud_preview.py) sayfa ve API isteklerini sabit bölgedeki özel Cloud Run adresine iletir. Giriş yapan eğitmenin gcloud kimlik belirteci sunucu tarafında eklenir. Yalnızca bu bilgisayarda, bu ders için kullanın. Anahtarı veya belirteci öğrencilere vermeyin. Kimlik süresi dolarsa Ctrl+C ile kapatıp komutu yeniden çalıştırın. Doğrudan run.app adresi anonim ziyaretçiye kapalı kalır.

## 5. Ders sonrası

1. Yerel terminalleri Ctrl+C ile durdurun. Billing → Reports altında atölye projesini filtreleyin. Cloud Run, Artifact Registry, Cloud Build, Cloud Storage ve Secret Manager kullanımını kontrol edin. Gemini anahtarı başka bir projeye aitse onun kullanımı ayrı görünür.
2. Sadece atölyeye ayrılmış projeyi kapatacaksanız önce proje kimliğini ve diğer kaynakları kontrol edin. Gerekli verileri yedekleyin. [Google'ın önerisine göre](https://docs.cloud.google.com/resource-manager/docs/delete-restore-projects) o projenin faturalandırma bağlantısını kapatın. Ortak faturalandırma hesabını açık bırakın.
3. **IAM & Admin → Settings → Shut down** yolunda yalnızca atölye projesinin kimliğini doğrulayın. Projenin bekleyen silme listesine girdiğini kontrol edin. Önceki kullanım raporlara gecikmeli yansıyabilir. Başka bir projedeki anahtar bu işlemle silinmez.

[ADK Cloud Run](https://adk.dev/deploy/cloud-run/) · [Kimlik doğrulama](https://cloud.google.com/run/docs/authenticating/developers) · [Ücretler](https://cloud.google.com/run/pricing)
