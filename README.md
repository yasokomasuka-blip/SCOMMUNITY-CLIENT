# SCommunity Client

Kendi yazılmış, hafif bir **Minecraft Java Edition launcher**'ı. Oyunun kendisini veya Mojang kaynak kodunu içermez; resmi Mojang/Microsoft servislerinden sürüm meta verilerini indirir, gerekli kütüphaneleri kurar ve oyunu senin Microsoft hesabınla başlatır.

> Bu proje Mojang Studios veya Microsoft ile bağlantılı değildir. "Minecraft" ve ilgili markalar Mojang Studios'un mülkiyetindedir. Oynayabilmek için geçerli bir Minecraft Java Edition hesabına ve Java kurulumuna ihtiyacın vardır.

## Özellikler

- Microsoft hesabı ile **cihaz kodu (device code)** girişi; oturum bilgisi yerel olarak saklanır.
- Resmi sürüm manifestosundan tüm release/snapshot sürümleri listeleme.
- İstemci jar'ı, kütüphaneler, yerel (native) dosyalar ve varlıkların (assets) SHA-1 doğrulamalı indirilmesi.
- Modern sürümler (`arguments.jvm` / `arguments.game`) ve eski sürümler (`minecraftArguments`) için doğru komut satırı oluşturma.
- Basit bir grafik arayüz (tkinter) ve tamamıyla komut satırı kullanımı.
- Saf Python standart kütüphanesi — harici bağımlılık yok.

## Kurulum

Python 3.9 veya üzeri gerekir.

```bash
git clone https://github.com/yasokomasuka-blip/SCOMMUNITY-CLIENT.git
cd SCOMMUNITY-CLIENT
python main.py gui
```

Harici bağımlılık olmadığı için `pip install` gerekmez. İsteğe bağlı olarak:

```bash
pip install -e .
scommunity-client gui
```

## Microsoft Client ID ayarı (gerekli)

Bu launcher, başka bir uygulamanın client ID'sini kullanmaz. Giriş yapabilmek için kendi ücretsiz Azure/Entra uygulama kaydını oluşturman gerekir:

1. [Azure Portal → App registrations](https://portal.azure.com/#view/Microsoft_AAD_RegisteredApps/ApplicationsListBlade) sayfasında **New registration** oluştur.
2. Name: `SCommunity Client`, Supported account types: **Personal Microsoft accounts only**.
3. **Authentication → Add a platform → Mobile and desktop applications** ekle ve redirect URI olarak `https://login.microsoftonline.com/common/oauth2/nativeclient` seç.
4. **Advanced settings → Allow public client flows** seçeneğini **Yes** yap.
5. **Application (client) ID** değerini kopyala ve ya ortam değişkeni olarak ver ya da ayar dosyasına yaz:

```powershell
$env:SCOMMUNITY_MSA_CLIENT_ID = "00000000-0000-0000-0000-000000000000"
python main.py login
```

Ayar dosyası: `%APPDATA%\SCommunityClient\settings.json` (Linux/macOS: `~/.scommunity-client/settings.json`)

```json
{
  "msa_client_id": "00000000-0000-0000-0000-000000000000",
  "java_path": "java",
  "memory_mb": 2048,
  "width": 1280,
  "height": 720,
  "fullscreen": false,
  "selected_version": "",
  "show_snapshots": false,
  "version_type": "SCommunity"
}
```

`SCOMMUNITY_HOME` ortam değişkeniyle tüm veri dizinini başka bir yere taşıyabilirsin.

## Kullanım

### Grafik arayüz

```bash
python main.py gui
```

Sürümü seç → **Giriş Yap** (tarayıcıda kod onayla) → **Kur / Güncelle** → **Oynat**.

### Komut satırı

```bash
python main.py versions                 # sürümleri listele
python main.py login                    # Microsoft girişi
python main.py install 1.21.4           # sürümü kur
python main.py launch 1.21.4            # kur (gerekirse) ve başlat
python main.py logout                   # kayıtlı oturumu sil
```

Java gereksinimi sürümden sürüme değişir (ör. 1.18+ için Java 17, yeni sürümler için Java 21+). Launcher eksik Java'yı algılarsa haber verir. `java_path` ayarından özel Java yolu belirtebilirsin.

> **Not:** Kimlik doğrulama Microsoft hesabı akışıdır; bu nedenle **1.13 ve üzeri** sürümler desteklenir. 1.12 ve öncesi eski sürümler Microsoft oturumuyla çalışmaz (deneyseldir).

## Proje yapısı

```
main.py                         GUI/CLI giriş noktası
src/scommunity_client/
  config.py                     dizinler ve ayarlar
  http.py                       HTTP istekleri + doğrulamalı indirme
  auth.py                       Microsoft → Xbox → Minecraft kimlik doğrulama
  metadata.py                   sürüm manifestosu ve asset index
  rules.py                      Mojang kural (rules) değerlendirme
  installer.py                  jar/kütüphane/asset kurulumu
  launcher.py                   JVM komut satırı oluşturma ve başlatma
  cli.py                        komut satırı arayüzü
  gui.py                        tkinter arayüzü
tests/                          birim testler
```

## Lisans

MIT — bkz. [LICENSE](LICENSE).
