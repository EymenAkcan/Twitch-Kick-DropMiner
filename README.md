# TKdropminer

Twitch ve Kick üzerinde Rust drop'larını otomatik izleyen masaüstü uygulaması (Python + tkinter).

> **Uyarı / Disclaimer**
> Bu araç Twitch ve Kick Kullanım Koşulları'na aykırı olabilir. Otomatik izleme, platformlar tarafından yapay görüntüleme olarak değerlendirilebilir ve hesabınız askıya alınabilir. Kullanım tamamen sizin sorumluluğunuzdadır; hesabınızı kendi riskinizle kullanın. Token'ınızı kimseyle paylaşmayın.

![TKdropminer arayüzü](docs/ekran.png)

## Özellikler

- Twitch ve Kick hesaplarını aynı arayüzden, ayrı satırlarda bağlama; token girişi yalnızca **Ayarlar → Hesaplar** bölümündedir
- Drop listesini Tümü / Twitch / Kick olarak filtreleme; seçim hatırlanır
- Kategori listesinden oyun seçimi; varsayılan olarak yalnızca Rust açıktır, Ctrl ile birden fazla kategori seçilebilir
- Drop seçim listesinden izlenecek drop'u elle seçme ("Seçileni İzle") veya otomatik seçime dönme
- **Aktif Drop Bul**: canlı kanalları ve seçili kategorileri tarayarak yeni/aktif drop kampanyalarını bulur
- Gerçek drop ilerlemesi (Twitch envanteri + Kick `/drops/progress`), sahte yüzde yok
- HLS akışını izleyerek dakika ilerletme; %100 olan droplar "Dropları Talep Et" ile elle talep edilir
- Twitch bot koruması (integrity) talebi engellerse envanter sayfası açılır ve drop tek tıkla alınabilir
- Kick'te talep reddedilirse nedeni logda gösterilir; örneğin Rust ödülleri için Kick hesabının `kick.facepunch.com` üzerinden oyun hesabına bağlı olması gerekir
- "Talep Rehberi" düğmesi Twitch, Kick ve Facepunch hesap bağlama/talep adımlarını ayrıntılı gösterir
- Kick izleme deneyseldir: Kick ilerlemesi gerçek oynatıcı oturumu isteyebilir; ilerleme her zaman sunucudan doğrulanır
- Token girilmediği sürece tablo ve drop listesi boş kalır; token silinince ilgili platform anında devre dışı olur
- Offline yayıncıların drop'ları listede kalır
- Kapatınca sistem tepsisinde (görev çubuğu bildirim alanı) çalışmaya devam eder; simgeye tıklayınca pencere geri açılır
- Yenilemede ilerleme sıfırlanmaz
- Türkçe / İngilizce arayüz, karanlık / açık / sistem teması
- Yeşil ilerleme göstergeleri, çalışma durumu göstergesi, isteğe bağlı arka planda çalışma
- Ayarlar; tema, dil ve tepsi davranışının yanında Twitch/Kick token alanlarını da içerir; kaydedince token'lar otomatik doğrulanır

## Kurulum

Hazır sürüm: [Releases] sayfasından `TKdropminer.exe` indirip çalıştırın.

Kaynaktan:

```bat
pip install -r requirements.txt
python src\main.py
```

Exe oluşturma:

```bat
pip install pyinstaller
pyinstaller TKdropminer.spec
```

## Token nasıl alınır?

**Twitch:** Tarayıcıda twitch.tv'ye giriş yapın → `F12` → Application → Local Storage → `https://www.twitch.tv` → `auth-token` değerini kopyalayın → **Ayarlar → Hesaplar** bölümünde "Yapıştır" düğmesine basıp "Kaydet" deyin.

**Kick:** kick.com'a giriş yapın → `F12` → Application → Cookies → `https://kick.com` → `session_token` değerini kopyalayın → **Ayarlar → Hesaplar** bölümünde "Yapıştır" düğmesine basıp "Kaydet" deyin.

Token'lar `auth.json` dosyasında saklanır ve `.gitignore` ile depo dışında tutulur.

## Klasör yapısı

```
src\        Kaynak kod
veri\       Paketlenen veri dosyaları
docs\       Ekran görüntüleri
```

## English

TKdropminer is a desktop tool that automatically watches Rust Twitch/Kick drops. It supports both platforms, shows real server-side progress, and helps you claim completed drops. The drop list can be filtered by platform (All / Twitch / Kick) and by game category (Rust is selected by default, other categories can be added with Ctrl). "Find Active Drops" scans live channels and selected categories for new campaigns, and a "Claim Guide" button walks through linking Twitch/Kick/Facepunch accounts and claiming rewards. Tokens are entered only in Settings → Accounts; if no token is present the tables stay hidden. Because Twitch's bot protection may block automatic claiming, the app opens the inventory page and a single manual click claims the drop. Interface is available in Turkish and English. When closed, it keeps running in the Windows system tray; click the tray icon to reopen the window.

**Warning:** Automating watch time may violate the Twitch/Kick Terms of Service and could get your account suspended. Use at your own risk. Never share your auth token.

## Lisans

MIT - bkz. [LICENSE](LICENSE).
