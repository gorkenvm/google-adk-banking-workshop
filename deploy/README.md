# Fora Bank’ı Cloud Run’a dağıtma

Fora Bank arayüzü ve Google ADK API’si tek bir özel Cloud Run servisinde çalışır. Bu rehber Windows ve PowerShell içindir. Yalnızca yerel arayüzü denemek istiyorsanız [ana rehberdeki kurulumu](../README.md#kurulum) tamamlayıp `python deploy/server.py` çalıştırın.

## 1. Ön koşullar

- `main` veya `step-08` sürümünde, sanal ortam etkin ve terminal proje kökünde olmalı.
- [Google Cloud CLI](https://cloud.google.com/sdk/docs/install) kurulmuş olmalı. Projenizde faturalandırmayı, gerekli izinleri ve [Cloud Run kaynak kodu dağıtım koşullarını](https://cloud.google.com/run/docs/deploying-source-code) kontrol edin.
- [Gemini API anahtarı](https://aistudio.google.com/apikey) ve erişiminiz olan bir Google Cloud projesi kullanın. Bu örnek `europe-west1` bölgesinde `adk-bank-demo` servisini oluşturur veya günceller.

> [!WARNING]
> Cloud Run harcama sınırı yalnızca seçilen hizmet için geçerlidir ve gecikmeli uygulanabilir. Cloud Build, Artifact Registry, Cloud Storage, Secret Manager ve Gemini kullanımı ayrıca ücret doğurabilir. [Fiyatlandırmayı](https://cloud.google.com/run/pricing) ve [harcama sınırlarını](https://docs.cloud.google.com/billing/docs/how-to/budgets-spend-caps) önceden inceleyin.

```powershell
gcloud auth login
$project = Read-Host 'Google Cloud proje kimliği'
gcloud projects describe $project --format="value(projectId)"
```

Gösterilen kimliği doğrulayın. Aşağıdaki komutlar aynı terminalde `$project` değişkenini kullanır.

## 2. Bir kez hazırlayın

```powershell
.\deploy\Initialize-Workshop.ps1 -ProjectId $project
```

İlk komut planı gösterir. Ayarları kontrol ettikten sonra değişiklikleri uygulayın.

```powershell
.\deploy\Initialize-Workshop.ps1 -ProjectId $project -Apply
```

[Kurulum betiği](Initialize-Workshop.ps1) Cloud Run, Cloud Build, Artifact Registry, IAM ve Secret Manager API’lerini etkinleştirir.

| Kaynak | Görevi |
| --- | --- |
| `adk-bank-build` | Cloud Run Builder rolüyle imajı derler. |
| `adk-bank-api` | Uygulamayı çalıştırır. Betik bu hesaba yalnızca `adk-bank-gemini` için Secret Accessor rolü verir. |
| `adk-bank-gemini` | Gemini anahtarını tutar. İlk kurulumda içi boştur. |

`READY` sonrasında [Secret Manager](https://console.cloud.google.com/security/secret-manager) içinde aynı projeyi seçin. `adk-bank-gemini` kaydını açıp **Add new version** ile yalnızca anahtarın değerini kaydedin. Anahtarı kaynak koduna veya komut satırına yazmayın. Etkin sürümün numarasını not edin.

## 3. Arayüz ve API’yi birlikte dağıtın

Önce paketi ve hedefi kontrol edin. `-Deploy` olmadan buluta yükleme yapılmaz.

```powershell
.\deploy\Deploy-Workshop.ps1 -ProjectId $project -WithBankUI
```

Anahtarın ilk sürümünü kullanıyorsanız aşağıdaki komutu çalıştırın. Başka bir sürüm için `-SecretVersion` değerini değiştirin.

```powershell
.\deploy\Deploy-Workshop.ps1 -ProjectId $project -WithBankUI -SecretVersion 1 -Deploy
```

[Dağıtım betiği](Deploy-Workshop.ps1) seçilen agent modüllerini, bağımlılıkları, [sunucuyu](server.py) ve [web dosyalarını](web/) geçici bir klasöre kopyalar. `.env` dosyaları, oturum geçmişi ve değerlendirme verileri pakete girmez. Cloud Build [Dockerfile](Dockerfile) ile imajı oluşturur. Artifact Registry imajı saklar. Cloud Run yeni sürümü yayınlar.

`-WithBankUI` seçeneğini her dağıtımda kullanın. Seçeneği çıkarırsanız betik yalnızca ADK API’sini dağıtır.

| Beklenen çıktı | Doğrulanan davranış |
| --- | --- |
| `Anonymous access rejected.` | Kimliksiz istek reddedildi. |
| `PASS - bank UI` | Yetkili istek banka ekranının HTML’ini aldı. |
| `PASS - session (no Gemini request)` | ADK oturumu açıldı. Henüz modele soru gönderilmedi. |

## 4. Tarayıcıdan deneyin

```powershell
python deploy/cloud_preview.py $project
```

Terminali açık bırakıp [127.0.0.1:8081](http://127.0.0.1:8081) adresini açın. **Cloud Run · Demo** etiketinin üzerine geldiğinizde dağıtılan sürümü görürsünüz.

[Önizleme işlemi](cloud_preview.py) yerel tarayıcıdan gelen istekleri gcloud hesabınızın kimlik belirteciyle özel Cloud Run adresine iletir. Arayüz ve agent bulutta çalışır. Doğrudan `run.app` bağlantısı tarayıcıda `403 Forbidden` döndürebilir. [Özel servislerde kimlik doğrulama](https://docs.cloud.google.com/run/docs/authenticating/developers) hakkında bilgi edinin.

**Bakiye sorgula** seçeneği canlı Gemini çağrısı yapar. **Kartım çalışmıyor** seçeneğinde bir kaydı reddedip yeni sohbette onaylamayı deneyin. Tarayıcının Network sekmesinde ilk isteğin oturum açtığını ve `POST /run` çağrısının ADK olaylarını döndürdüğünü görebilirsiniz.

<details>
<summary><strong>Yeniden dağıtmadan doğrulama ve sorun giderme</strong></summary>

[API test betiği](Test-BankApi.ps1) ile önce erişim ve oturum kontrolünü çalıştırın.

```powershell
.\deploy\Test-BankApi.ps1 -ProjectId $project -CheckUI -SessionOnly
```

Bakiye aracını, sonucunu ve yanıt biçimini de sınamak için aşağıdaki komutu kullanın. Bu test gerçek model çağrısı yapar ve `840,00 TL` yanıtını bekler.

```powershell
.\deploy\Test-BankApi.ps1 -ProjectId $project
```

| Belirti | Kontrol |
| --- | --- |
| `8081` bağlantıyı reddediyor | `cloud_preview.py` terminalinde başlangıç hatası olup olmadığına bakın. |
| Önizleme `401` veya `403` döndürüyor | Etkin gcloud hesabını ve Cloud Run çağırma iznini kontrol edin. Süresi dolmuş belirteci yenilemek için önizlemeyi yeniden başlatın. |
| `503` dönüyor | Cloud Run’da sürümün hazır olduğunu, logları ve Billing → Budgets & caps altında harcama sınırının durumunu kontrol edin. |
| Bakiye tutarı doğru ama test başarısız | [Testin](Test-BankApi.ps1) beklediği araç adı, çağrı sayısı, para birimi ve son yanıt biçimini karşılaştırın. |

</details>

## 5. Kaynakları temizleyin

Önizlemeyi **Ctrl+C** ile durdurmak yalnızca yerel bağlantıyı kapatır. Bulut kaynaklarını artık kullanmıyorsanız doğru projeyi ve bölgeyi seçtiğinizi doğrulayın.

1. **Cloud Run → Services** altında yalnızca `adk-bank-demo` servisini silin. Bu işlem servisin tüm sürümlerini kaldırır.
2. **Artifact Registry → cloud-run-source-deploy** altında yalnızca `adk-bank-demo` imajlarını kontrol edin. Servisi silmek bu imajları kaldırmaz. Tekrar kullanmayacağınız sürümleri silin.
3. **Cloud Storage** içinde ilgili `run-sources-…` bucket’ının `services/adk-bank-demo/` klasörünü inceleyin. Gereksiz kaynak arşivlerini silin. Geçici silme politikası varsa saklama süresince depolama ücreti oluşabilir.
4. Yeniden dağıtım planlamıyorsanız uygulamaya özel gizli değerleri ve hizmet hesaplarını gözden geçirin. Paylaşılan kaynakları koruyun. **Billing → Reports** ekranında proje ve hizmet bazında maliyetleri kontrol edin.

Bu örnek sentetik hesaplarla ve bellek içi oturumlarla çalışır. Cloud Run IAM servise erişimi denetler. Gerçek bir banka uygulamasında müşteri kimliği, hesap bazında yetkilendirme, kalıcı oturumlar ve hassas veri koruması ayrıca tasarlanmalıdır.

[ADK ve Cloud Run](https://adk.dev/deploy/cloud-run/) · [Servis silme](https://docs.cloud.google.com/run/docs/managing/services#delete) · [İmaj yönetimi](https://docs.cloud.google.com/artifact-registry/docs/docker/manage-images) · [Cloud Storage saklama politikası](https://docs.cloud.google.com/storage/docs/soft-delete)
