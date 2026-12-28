# Google ADK ile banka asistanı

**“Hesabımda ne kadar para var?”** sorusuyla başlayın. Sekiz adımda Gemini’nin bir araçtan bakiye almasını, kart sorununu uzman bir agent’a aktarmasını ve kayıt açmadan önce kullanıcıdan onay istemesini inceleyin.

[Kurulum](#kurulum) · [Arayüzler](#arayüzler) · [Sekiz adım](#sekiz-adım) · [Testler](#testler) · [Cloud Run](deploy/README.md) · [İnteraktif sunum](slides/ADK-Atolye.html)

## Kurulum

Git ve Python 3.12 ile başlayın. Proje Google ADK 2.17.1 ve `gemini-3.5-flash-lite` ile sınandı. Yerel kullanım için Cloud Run kurulumu gerekmez.

### 1. Projeyi indirin

```shell
git clone https://github.com/gorkenvm/google-adk-banking-workshop.git
cd google-adk-banking-workshop
```

### 2. Sanal ortamı hazırlayın

**Windows · PowerShell**

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
```

<details>
<summary><strong>macOS ve Linux</strong></summary>

```bash
python3.12 -m venv .venv
source .venv/bin/activate
```

</details>

Ardından proje kökünde bağımlılıkları kurun.

```shell
python -m pip install -r requirements-dev.txt
python -m pip check
adk --version
```

VS Code kullanıyorsanız **Python: Select Interpreter** menüsünden `.venv` ortamını seçin. Her yeni terminalde sanal ortamı etkinleştirin.

### 3. Gemini anahtarını tanımlayın

`GEMINI_API_KEY` veya `GOOGLE_API_KEY` zaten tanımlıysa bu adımı atlayın. Aksi hâlde [Google AI Studio](https://aistudio.google.com/apikey) üzerinden anahtar alın. [src/.env.example](src/.env.example) dosyasını aynı klasörde `.env` adıyla kopyalayın ve `GOOGLE_API_KEY=` satırına anahtarınızı ekleyin.

> [!IMPORTANT]
> Örnek hesaplar ve kart kayıtları sentetiktir. Gerçek müşteri bilgisi girmeyin. Anahtarınızı Git’e göndermeyin. Canlı sohbet ve değerlendirme Gemini kotası kullanır ve ücret doğurabilir. Anahtarsız başlamak için [çevrimdışı testleri](#testler) çalıştırın.

### 4. İlk sorguyu çalıştırın

```shell
python src/run_local.py
```

`main` dalında beklenen terminal çıktısı şöyle görünür.

```text
Senaryo: ok
Kullanıcı: Hesabımda ne kadar para var?
Asistan: 1250,75 TL
```

Aynı sorguyu web’de çalıştırınca **840,00 TL** görürsünüz. Terminal `demo_user`, web arayüzleri `user` hesabını kullanır. İki tutar da [services.py](src/bank_assistant/services.py) içindeki demo verilerinden gelir.

## Arayüzler

Komutları proje kökünde çalıştırın. İki ekranı aynı anda kullanmak için ayrı terminaller açın. Bir sunucuyu durdurmak için çalıştığı terminalde **Ctrl+C** tuşlarına basın.

| Ne yapmak istiyorsunuz? | Komut | Tarayıcı |
| --- | --- | --- |
| Araç çağrılarını, süreleri ve değerlendirmeleri incelemek | `adk web --no_use_local_storage src` | [ADK Web · 8000](http://127.0.0.1:8000) |
| Bakiyeyi görmek ve kart desteğini denemek | `python deploy/server.py` | [Fora Bank · 8090](http://127.0.0.1:8090) |

**ADK Web** üzerinde `bank_assistant` seçin. **Fora Bank** üzerinde **Bakiye sorgula** veya **Kartım çalışmıyor** seçeneğini deneyin. İki sunucu aynı agent kodunu yükler. Oturumları ve izleri ayrıdır. Sunucu kapanınca bellekteki konuşmalar kaybolur.

### Bir bakiye sorgusu nasıl işlenir?

```mermaid
sequenceDiagram
    actor U as Kullanıcı
    participant A as ADK · Runner ve Agent
    participant M as Gemini
    participant T as get_balance
    U->>A: Hesabımda ne kadar para var?
    A->>M: Soru, talimat ve araç tanımları
    M-->>A: get_balance çağrısı
    A->>T: ToolContext ile çalıştır
    T-->>A: 840.00 TRY
    A->>M: Araç sonucu
    M-->>A: 840,00 TL
    A-->>U: Son yanıt
```

Bu akışta Gemini iki kez, araç bir kez çalışır. Model araç adını seçer. ADK, kullanıcı kimliğini `ToolContext` üzerinden araca iletir. Bakiyeyi [get_balance](src/bank_assistant/tools.py) içinden çağrılan `read_balance` okur.

## Sekiz adım

Son sürümü kullanmak için `main` dalında kalın. Projenin nasıl geliştiğini görmek için aşağıdaki bölümleri sırayla açın. Her bölümdeki ilk komut aynı klasörü ilgili Git etiketine geçirir. Geçişten önce sunucuyu durdurun ve kendi değişikliklerinizi bir dalda kaydedin.

[Bu rehberi tarayıcıda açık tutun](https://github.com/gorkenvm/google-adk-banking-workshop/blob/main/README.md). Etiket değişince yerel README ve sunum da o sürüme döner. Sunumu görüntülemek için indirdiğiniz `slides/ADK-Atolye.html` dosyasını tarayıcıda açın.

<details>
<summary><strong>01 · Agent, Runner ve Session</strong> — Model hangi bilgiye erişebiliyor?</summary>

```shell
git switch --detach step-01
python src/run_local.py
```

İlk sürümde hesap verisine ulaşan araç yoktur. Asistanın tutar tahmin etmeden erişim kısıtını açıklamasını bekleyin.

[agent.py](https://github.com/gorkenvm/google-adk-banking-workshop/blob/step-01/src/bank_assistant/agent.py) modeli ve talimatı tanımlar. [run_local.py](https://github.com/gorkenvm/google-adk-banking-workshop/blob/step-01/src/run_local.py) oturumu açar, mesajı Runner’a verir ve yanıtı okur.

</details>

<details>
<summary><strong>02 · Araç çağrısı</strong> — Kullanıcı kimliği nereden geliyor?</summary>

```shell
git switch --detach step-02
python src/run_local.py
```

Aynı soruyu bu kez hesap verisiyle yanıtlayın. [tools.py](https://github.com/gorkenvm/google-adk-banking-workshop/blob/step-02/src/bank_assistant/tools.py) içinde `get_balance(tool_context)` fonksiyonunu açın. Modelin dolduracağı alan olmadığı için çağrının `args` değeri `{}` olabilir. `tool_context.user_id` çalışma anında sağlanır.

</details>

<details>
<summary><strong>03 · Events ve State</strong> — Bir soru neden dört olay üretir?</summary>

```shell
git switch --detach step-03
python src/run_local.py --events
```

Başarılı örnekte aynı `invocation_id` altında kullanıcı mesajını, `function_call` isteğini, `function_response` sonucunu ve son yanıtı bulun. Araç çağrısı ile sonucunun kimliklerini eşleştirin.

`output_key="last_answer"` ayarıyla son yanıt `session.state["last_answer"]` alanına yazılır. `session.events` geçmişi, `session.state` ise güncel değerleri gösterir. Modelin seçtiği yola göre olay sayısı değişebilir.

</details>

<details>
<summary><strong>04 · Callback, plugin ve fallback</strong> — Servis yanıt vermezse ne olur?</summary>

```shell
git switch --detach step-04
python src/run_local.py --scenario timeout --events
```

`--scenario` değerini değiştirip araç sonucundaki `status` alanını karşılaştırın.

| Senaryo | Sonuç | Ne oldu? |
| --- | --- | --- |
| `ok` | `ok` | Servis demo bakiyesini döndürdü. |
| `blocked` | `denied` | [Callback](https://github.com/gorkenvm/google-adk-banking-workshop/blob/step-04/src/bank_assistant/callbacks.py) araç çalışmadan erişimi reddetti. |
| `missing` | `not_found` | Servis bu kullanıcıya ait hesap bulamadı. |
| `timeout` | `unavailable` | [Plugin](https://github.com/gorkenvm/google-adk-banking-workshop/blob/step-04/src/bank_assistant/plugins.py) zaman aşımını alternatif araç sonucuna çevirdi. |

Zaman aşımında son cümleyi model üretir. Plugin yalnızca tanıdığı hatayı işler. Sonraki sürümde terminal uygulaması beklenmeyen çalışma hatalarını da ele alır.

</details>

<details>
<summary><strong>05 · Multi-agent, Memory ve insan onayı</strong> — Destek kaydı ne zaman açılır?</summary>

```shell
git switch --detach step-05
python src/run_local.py --scenario card --events
```

İlk denemede `h` veya Enter ile reddedin. İkinci denemede `e` ile onaylayın. Oturumda `ticket` alanının hangi durumda oluştuğunu inceleyin.

- [Memory](https://github.com/gorkenvm/google-adk-banking-workshop/blob/step-05/src/bank_assistant/memory.py) örnek bir önceki konuşmadan dil tercihini bulur. Terminal uygulaması bu değeri yeni oturuma taşır.
- [Kök agent](https://github.com/gorkenvm/google-adk-banking-workshop/blob/step-05/src/bank_assistant/agent.py) kart sorusunu `transfer_to_agent` ile `card_agent` adlı uzmana aktarır.
- [Pydantic şeması](https://github.com/gorkenvm/google-adk-banking-workshop/blob/step-05/src/bank_assistant/schemas.py) yalnızca `card_not_working` ve `atm_retained` değerlerini kabul eder.
- [Onay akışı](https://github.com/gorkenvm/google-adk-banking-workshop/blob/step-05/src/bank_assistant/confirmation.py) insan kararını `adk_request_confirmation` çağrısının kimliğiyle eşleştirir. Onaydan sonra `open_ticket` demo kaydını oturuma yazar.

Burada insan onayı (HITL) uygulanır. Bir banka çalışanına otomatik yönlendirme yapılmaz.

</details>

<details>
<summary><strong>06 · ADK Web ve tracing</strong> — Süre nerede harcanıyor?</summary>

```shell
git switch --detach step-06
adk web --no_use_local_storage src
```

[ADK Web](http://127.0.0.1:8000) içinde `bank_assistant` seçin. Önce bakiyenizi sorun. Sonra **New Session** ile yeni bir konuşmada “Merhaba” yazın.

| Sekme | Karşılaştırın |
| --- | --- |
| **Events** | Hangi turda `get_balance` çağrıldı? |
| **Info → Request / Response** | İlk istekte araç tanımı, ilk yanıtta araç seçimi ve ikinci istekte araç sonucu nerede? |
| **State** | `last_answer` yeni oturuma taşındı mı? |
| **Traces** | Kaç `generate_content` çağrısı var? `get_balance` ne kadar sürdü? |

Bir üst işlem alt işlemlerin sürelerini kapsayabilir. Toplam süre için **Total latency** değerine bakın.

</details>

<details>
<summary><strong>07 · Evaluation</strong> — Doğru aracı seçmek yeterli mi?</summary>

```shell
git switch --detach step-07
adk web --no_use_local_storage src
```

[ADK Web](http://127.0.0.1:8000) içinde **Evals → banking** bölümünü açın. **Eval Cases** beklenen davranışları, **Runs** tamamlanan çalıştırmaların sonuçlarını gösterir. **Run All → Standard** ile aşağıdaki [üç vakayı](https://github.com/gorkenvm/google-adk-banking-workshop/blob/step-07/src/bank_assistant/banking.evalset.json) değerlendirin.

| Vaka | Beklenen davranış |
| --- | --- |
| `balance` | `get_balance()` çağrılır ve yanıt `840,00 TL` olur. |
| `blocked` | Model aynı aracı ister. Callback erişimi engeller ve yanıtta tutar verilmez. |
| `lost_card` | `card_agent` devralır. Kayıp kart desteklenmediği için kayıt açılmaz. |

**Tool Trajectory** için `1.0`, **Response Match** için `0.8` seçin. İlk ölçüt beklenen araç çağrılarını, ikincisi ROUGE-1 ile yanıtın metinsel benzerliğini ölçer. “Demo hesap bakiyen 840,00 TL.” ile “Demo hesap bakiyen 940,00 TL.” yaklaşık `0.83` puan alabilir. Bu yüzden tutarı ve para birimini ayrıca [test ediyoruz](tests/test_eval.py).

Terminalden çalıştırmak isterseniz tek bir komut seçin. Her çalıştırma yeni model çağrıları yapar.

```shell
adk eval src/bank_assistant banking
adk eval src/bank_assistant banking:balance --print_detailed_results
```

</details>

<details>
<summary><strong>08 · Fora Bank ve Cloud Run</strong> — Aynı agent kendi arayüzünüzde nasıl çalışır?</summary>

```shell
git switch --detach step-08
python deploy/server.py
```

[Fora Bank](http://127.0.0.1:8090) içinde **Bakiye sorgula** ile başlayın. **Kartım çalışmıyor** seçeneğinde kaydı reddedin. Yeni bir sohbet açıp bu kez onaylayın.

Tarayıcının **Network** sekmesinde ilk mesajın açtığı oturumu ve `POST /run` isteğini bulun. [app.js](deploy/web/app.js) mesajı gönderir ve ADK olaylarını ekrana taşır. [server.py](deploy/server.py) arayüzü ve API’yi birlikte sunar.

Bulutta çalıştırmak için [Cloud Run rehberini](deploy/README.md) izleyin. Arayüz ve API tek özel servise dağıtılır.

</details>

**Güncel sürüme dönmek için** açık sunucuyu durdurup `git switch main` çalıştırın. Bir etiketten kendi projenizi geliştirecekseniz değişikliklerden önce `git switch -c kendi-asistanim` ile dal açın.

## Testler

`main` dalında proje kökünden çalıştırın. Testler canlı Gemini çağrısı yapmadan gerçek ADK Runner’ı, araçları, oturum durumunu, onay akışını ve değerlendirme kurallarını sınar.

```shell
cd src
python -m unittest discover -s ../tests -v
cd ..
python deploy/test_ui.py -v
```

## Sorun giderme

| Belirti | Kontrol |
| --- | --- |
| `No module named 'google'` | Terminalde `.venv` ortamını etkinleştirin. `python -m pip show google-adk` ile kurulum yolunu kontrol edin. |
| `ERR_CONNECTION_REFUSED` | İlgili sunucuyu başlatın ve terminali açık tutun. 8000 ADK Web, 8090 yerel banka ekranı, 8081 bulut önizlemesi içindir. |
| `WinError 10048` | Port kullanımda. Önceki sunucuyu durdurun veya `adk web --port 8001 --no_use_local_storage src` çalıştırın. |
| Evals bölümünde `banking` görünmüyor | `main`, `step-07` veya `step-08` sürümünde olduğunuzu doğrulayın ve ADK Web’i yeniden başlatın. |

[Google ADK](https://adk.dev/get-started/python/) · [Araçlar](https://adk.dev/tools-custom/) · [İnsan onayı](https://adk.dev/tools-custom/confirmation/) · [Değerlendirme ölçütleri](https://adk.dev/evaluate/criteria/) · [Cloud Run](https://adk.dev/deploy/cloud-run/)
