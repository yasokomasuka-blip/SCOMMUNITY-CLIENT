# SCommunity Client

Kendi yazılmış, modern arayüzlü bir **Minecraft Java Edition launcher**'ı. Oyunun kendisini veya Mojang kaynak kodunu içermez; resmi Mojang/Microsoft servislerinden sürüm meta verilerini indirir, gerekli dosyaları kurar ve oyunu Microsoft hesabınla başlatır.

**Sürüm: 0.10.0** · [Değişim kaydı](CHANGELOG.md) · Kademeli geliştirme planı izleniyor.

> Bu proje Mojang Studios veya Microsoft ile bağlantılı değildir. "Minecraft" ve ilgili markalar Mojang Studios'un mülkiyetindedir. Oynayabilmek için geçerli bir Minecraft Java Edition hesabına, Microsoft Client ID'sine ve Java kurulumuna ihtiyacın vardır.

## 0.10.0'daki yenilikler

- Plugin sistemi, duraklat/devam destekli indirme yöneticisi, Araçlar sayfası.

## 0.9.0'daki yenilikler

- Seçilen sürüme göre **otomatik Java indirme**, Java yöneticisi, JVM performans profili.

## 0.8.0'daki yenilikler

- Shader ve resource pack yöneticisi (ekleme, silme, aç/kapat, indirme).

## 0.7.0'daki yenilikler

- Modrinth mod arama/indirme ve CurseForge arama (API anahtarı ayarlardan girilir).

## 0.6.0'daki yenilikler

- **Fabric / Forge / NeoForge / Quilt** profil kurulumu ve sürüm tarama.
- **Yükleyiciler** sayfası ve mod indirme kaynakları (Modrinth, CurseForge, Fabric, Forge).
- Çevrimdışı mod, TR/EN dil, `diagnose` komutu, kritik kurulum hatası düzeltildi.

## 0.5.0'daki yenilikler

- Klavye kısayolları (`Ctrl+L`, `Ctrl+I`, `Ctrl+Enter`, `Ctrl+,`, `F5`).
- Çıktıda arama/seviye filtresi, arayüz ölçeği ve bildirim ayarı.
- Uygulama ikonu ve daha akıllı manifest önbelleği.

## 0.4.0'daki yenilikler

- **Çoklu hesap** desteği: birden fazla Microsoft hesabı kaydetme, aktif hesap değiştirme.
- **Yedekleme/geri yükleme**: ayarlar, oturumlar, hesaplar ve mod listesi zip olarak saklanır.
- **Tanılama** sayfası: Java sürümü, platform, dizinler ve kurulum özeti.

## 0.3.0'daki yenilikler

- **Mod yönetimi**: `.jar` mod ekleme, aç/kapat, silme, mods klasörü kısayolu.
- Kurulu sürümleri **kaldırma** ve GitHub releases'tan **otomatik güncelleme kontrolü**.

## 0.2.0'daki yenilikler

- **Tamamen yeni arayüz** (CustomTkinter): koyu/açık tema, 5 sayfalı gezinme, modern kartlar ve gradyan başlık.
- **Genel Bakış**: hesap kartı, sürüm seçici, kurulum durumu, büyük "OYUNAT" düğmesi ve renkli çıktı konsolu.
- **Sürümler**: arama, Release/Snapshot filtresi, kurulu durum göstergesi, satır başına kurulum.
- **Hesap**: profil bilgileri, oturum durumu, Client ID göstergesi.
- **Ayarlar**: tema, bellek kaydırıcısı, çözünürlük, tam ekran, Java yolu seçici, sürüm tipi.
- **Hakkında**: proje bilgisi ve klasör/GitHub kısayolları.
- Arka plan işleri, ilerleme çubuğu, bildirim (toast) sistemi ve güvenli token gizleme.
- Hazır **Windows `.exe`**: `bin/SCommunityClient.exe` (tek dosya, 31 MB).

## Hızlı başlangıç

### Seçenek A — hazır exe

1. `bin/SCommunityClient.exe` dosyasını indir ve çalıştır.
2. Ayarlar'dan veya ortam değişkeninden Client ID'ni gir.
3. Genel Bakış → **Giriş Yap** → **Kur / Güncelle** → **OYUNAT**.

### Seçenek B — kaynaktan

```bash
git clone https://github.com/yasokomasuka-blip/SCOMMUNITY-CLIENT.git
cd SCOMMUNITY-CLIENT
python -m pip install -r requirements.txt
python main.py gui
```

Python 3.9+ gerekir. `customtkinter` ve `Pillow` tek zorunlu bağımlılıklardır.

## Microsoft Client ID ayarı (gerekli)

Launcher başka bir uygulamanın client ID'sini kullanmaz. Giriş için kendi ücretsiz Azure/Entra uygulama kaydını oluştur:

1. [Azure Portal → App registrations](https://portal.azure.com/#view/Microsoft_AAD_RegisteredApps/ApplicationsListBlade) → **New registration**.
2. Name: `SCommunity Client`, Supported account types: **Personal Microsoft accounts only**.
3. **Authentication → Add a platform → Mobile and desktop applications**, redirect URI: `https://login.microsoftonline.com/common/oauth2/nativeclient`.
4. **Advanced settings → Allow public client flows** → **Yes**.
5. Client ID'yi kopyala ve ortam değişkeni olarak ver:

```powershell
$env:SCOMMUNITY_MSA_CLIENT_ID = "00000000-0000-0000-0000-000000000000"
python main.py login
```

Ya da uygulamadaki **Ayarlar** / `%APPDATA%\SCommunityClient\settings.json` dosyası üzerinden ayarla. Tüm veri dizinini değiştirmek için `SCOMMUNITY_HOME` ortam değişkenini kullanabilirsin.

## Komut satırı

```bash
python main.py versions                 # sürümleri listele
python main.py login                    # Microsoft girişi
python main.py install 1.21.4           # sürümü kur
python main.py launch 1.21.4            # kur (gerekirse) ve başlat
python main.py logout                   # oturumu sil
python main.py diagnose                 # ortam ve bütünlük raporu
python main.py --version                # 0.10.0
```

Exe aynı komutları destekler: `bin\SCommunityClient.exe --version`.

Java gereksinimi sürüme göre değişir (1.18+ → Java 17, yeni sürümler → Java 21+). Launcher eksik Java'yı algılayıp bildirir. Kimlik doğrulama Microsoft akışı olduğu için **1.13+** sürümler desteklenir. Hesap sayfasındaki **Çevrimdışı Mod** yalnızca tek oyunculu/çevrimdışı sunucular içindir; resmi sunucular bu oturumu kabul etmez.

## Exe derleme

```bat
python -m pip install -r requirements-dev.txt
build.bat
```

Çıktı: `bin/SCommunityClient.exe`. Simge `tools/make_icon.py` ile yeniden üretilebilir.

## Proje yapısı

```
main.py / build.bat / requirements*.txt / SCommunityClient.spec
assets/                         uygulama simgesi
tools/make_icon.py              simge üretici
src/scommunity_client/
  config.py   http.py   rules.py   auth.py
  metadata.py   installer.py   launcher.py   cli.py   mods.py   updater.py
  accounts.py   backup.py   diagnostics.py   integrity.py   i18n.py   loaders.py
  modrinth.py   packs.py   java_manager.py
  ui/
    app.py       ana pencere, gezinme, iş kuyruğu
    theme.py     renk paleti ve yazı tipleri
    pages.py     Genel Bakış / Sürümler / Hesap / Ayarlar / Hakkında
tests/                          birim testler
```

## Yol haritası

Kademeli ilerleme planı (bkz. [CHANGELOG.md](CHANGELOG.md)):

- **0.2.0** — yeni arayüz, exe, temel altyapı ✅
- **0.3.0** — mod yönetimi, sürüm kaldırma, güncelleme kontrolü ✅
- **0.4.0** — çoklu hesap, ayar yedekleme, tanılama paneli ✅
- **0.5.0** — kısayollar, log filtresi, erişilebilirlik ayarları ✅
- **0.6.0** — Fabric, Forge, NeoForge, Quilt ✅
- **0.7.0** — Modrinth ve CurseForge entegrasyonu ✅
- **0.8.0** — Shader ve Resource Pack yöneticisi ✅
- **0.9.0** — Java yöneticisi ve optimizasyon ✅
- **0.10.0** — Plugin sistemi ve indirme yöneticisi ✅
- **0.8.0** — Shader ve Resource Pack yöneticisi
- **0.9.0** — Java yöneticisi ve optimizasyon
- **0.10.0** — Plugin sistemi ve gelişmiş indirme yöneticisi
- **0.11.0** — Crash analiz ve sistem tanılama
- **0.12.0** — SCommunity entegrasyonu
- **0.13.0** — Gelişmiş tema ve kişiselleştirme
- **1.0.0** — kararlı sürüm (sonrasında durulacak)

## Lisans

MIT — bkz. [LICENSE](LICENSE).
