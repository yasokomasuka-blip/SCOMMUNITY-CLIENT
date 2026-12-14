# Değişim Kaydı

Tüm sürümler kademeli olarak yayınlanır. En yenisi en üstte.

## [0.10.0] — 2026-12-14

### Eklendi
- **Plugin sistemi**: `plugins/*.py` içindeki `register(app)` çağrıları açılışta yüklenir.
- **İndirme yöneticisi**: kuyruk, duraklat/devam/iptal, hız göstergesi, `.part` dosyasından devam.
- **Araçlar** sayfası: indirmeler ve eklentiler.

## [0.9.0] — 2026-12-14

### Eklendi
- **Java Yöneticisi**: Java algılama, Adoptium'dan otomatik JDK indirme (8/17/21/25).
- Oyun başlatılırken sürümün gerektirdiği Java otomatik seçilir/indirilir.
- JVM performans profili ve tanılamaya CPU/RAM bilgisi.

## [0.8.0] — 2026-12-14

### Eklendi
- **Paketler** sayfası: shader ve resource pack ekleme, silme, aç/kapat, klasör açma ve URL'den indirme.
- `packs.py` modülü.

## [0.7.0] — 2026-12-14

### Eklendi
- **Mod İndir** sayfası: Modrinth arama/indirme, CurseForge arama (API anahtarı ile).
- Ayarlara CurseForge API anahtarı alanı.

## [0.6.0] — 2026-12-14

### Eklendi
- **Mod yükleyicileri:** Fabric, Forge, NeoForge ve Quilt profil kurulumu (resmi API/maven).
- **Yükleyiciler** sayfası: sürüme göre loader sürümlerini tarama, kurulum ve mod indirme kaynakları.
- `inheritsFrom` desteği (Forge/NeoForge alt sürümleri), özel sürüm kurulum altyapısı.
- Çevrimdışı mod, TR/EN dil desteği, `diagnose` CLI komutu, bütünlük kontrolü.
- Bildirim animasyonu, arayüz ölçekleme.

### Düzeltildi
- **Kritik hata:** "Kur / Güncelle" düğmesindeki `App.install(done=...)` parametre uyuşmazlığı.
- Gizli sayfaların gereksiz yenilenmesi ve ilerleme bildirimi yoğunluğu azaltıldı.

## [0.5.0] — 2026-12-14

### Eklendi
- Klavye kısayolları: `Ctrl+L` giriş, `Ctrl+I` kurulum, `Ctrl+Enter` oynat, `Ctrl+,` ayarlar, `F5` yenile.
- Çıktı konsolunda metin arama ve seviye filtresi.
- Ayarlara arayüz ölçeği kaydırıcısı ve bildirim aç/kapat.
- Uygulama simgesi pencereye uygulandı; sürüm manifestosu için 24 saatlik önbellek süresi.

## [0.4.0] — 2026-12-14

### Eklendi
- **Çoklu hesap**: kayıtlı hesapları listeleme, aktif hesap değiştirme, hesap silme.
- **Yedekleme**: ayarlar/oturum/hesaplar/mod listesi zip yedeği ve geri yükleme.
- **Tanılama** sayfası: Java, platform, dizinler, kurulu sürümler, mod sayısı raporu.
- `accounts.py`, `backup.py`, `diagnostics.py` modülleri.

## [0.3.0] — 2026-12-14

### Eklendi
- **Modlar** sayfası: `.jar` mod ekleme, açma/kapatma (`.disabled`), silme ve klasör kısayolu.
- Sürümler sayfasına kurulu sürümü **kaldırma** düğmesi ve onay penceresi.
- Başlatmada GitHub releases üzerinden **otomatik güncelleme kontrolü** ve bildirim.
- `mods.py` ve `updater.py` modülleri.

## [0.2.0] — 2026-12-14

### Eklendi
- CustomTkinter tabanlı tamamen yeni arayüz: koyu/açık tema, 5 sayfalı gezinme.
- Genel Bakış sayfası: hesap kartı, sürüm seçici, kurulum durumu, büyük başlatma düğmesi, çıktı konsolu.
- Sürümler sayfası: arama, Release/Snapshot filtresi, satır başına kurulum, "daha fazla göster".
- Hesap sayfası: profil bilgileri, oturum ve Client ID durumu.
- Ayarlar sayfası: tema, bellek kaydırıcısı, çözünürlük, tam ekran, Java yolu, sürüm tipi.
- Hakkında sayfası, bildirim (toast) sistemi, arka plan iş kuyruğu ve ilerleme çubuğu.
- Uygulama simgesi (`tools/make_icon.py`) ve PyInstaller derleme betiği (`build.bat`).
- Hazır tek dosya exe: `bin/SCommunityClient.exe`.
- `requirements.txt`, `requirements-dev.txt`, `CHANGELOG.md`.

### Değiştirildi
- Eski tkinter arayüzü kaldırıldı; `ui/` paketi eklendi.
- Versiyon 0.1.0 → 0.2.0.

## [0.1.0] — 2026-12-14

### Eklendi
- İlk sürüm: Microsoft cihaz kodu girişi, sürüm manifestosu, SHA-1 doğrulamalı indirme,
  JVM komut satırı oluşturma, basit tkinter arayüzü ve CLI.
- README, LICENSE, .gitignore ve birim testler.
