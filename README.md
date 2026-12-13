# TKdropminer

Twitch ve Kick üzerinde Rust drop'larını otomatik izleyen masaüstü uygulaması (Python + tkinter).

> **Uyarı / Disclaimer**
> Bu araç Twitch ve Kick Kullanım Koşulları'na aykırı olabilir. Otomatik izleme, platformlar tarafından yapay görüntüleme olarak değerlendirilebilir ve hesabınız askıya alınabilir. Kullanım tamamen sizin sorumluluğunuzdadır; hesabınızı kendi riskinizle kullanın. Token'ınızı kimseyle paylaşmayın.

![TKdropminer arayüzü](docs/ekran.png)

## Özellikler

- Twitch ve Kick hesaplarını aynı arayüzden, ayrı kartlarda bağlama; token girişi ana ekrandaki hesap satırlarındadır
- Twitch ve Kick için ayrı **Başlat** düğmeleri; iki platform aynı anda çalışabilir
- Platformlar renkleriyle ayrılır: Twitch mor, Kick yeşil; ayrı ilerleme çubukları ve durum satırları
- Vurgu rengi Ayarlar'dan seçilebilir: mavi, mor, yeşil, turuncu, kırmızı
- Twitch ve Kick işlemleri ayrı gruplarda: Twitch'te **Drop Sayfası** ve **Dropları Talep Et** (Facepunch hesap bağlama), Kick'te sandık/ödül penceresi, **Drop Sayfası** ve **Dropları Talep Et**
- **Kick Sandık & Ödüller**: günlük sandık görevleri, açılmamış sandıklar ve hesaba geçmiş ödüller görüntülenir; görev ödülü talep edilebilir ve sandıklar açılabilir
- Kick sandık görevleri drop kampanyaları listesinde **Kick** olarak görünür; ilerleme Kick API'sinden gelir ve alınmış görevler listeden kaldırılır
- Kick izlenirken Türkçe yayın yapan kanallar tercih edilir (kanal dili/etiketleri `tr`, `türkçe`, `turkish` ise öne alınır)
- Drop listesini Tümü / Twitch / Kick olarak filtreleme; seçim hatırlanır
- Kategori listesinden oyun seçimi; varsayılan olarak yalnızca Rust açıktır, Ctrl ile birden fazla kategori seçilebilir
- Drop seçim listesinden izlenecek drop'u elle seçme ("Seçileni İzle") veya otomatik seçime dönme
- **Aktif Drop Bul**: canlı kanalları ve seçili kategorileri tarayarak yeni/aktif drop kampanyalarını bulur
- Gerçek drop ilerlemesi (Twitch envanteri + Kick `/drops/progress`), sahte yüzde yok
- Twitch'te HLS akışını izleyerek dakika ilerletme; %100 olan droplar Twitch bölümündeki **Dropları Talep Et** (twitch.facepunch.com/connect#account) ve envanter sayfasından elle talep edilir
- Kick izleme süresi arka planda viewer WebSocket oturumu ile Kick'e bildirilir; sandık ve drop ilerlemesi sunucudan doğrulanır
- Twitch bot koruması (integrity) talebi engellerse envanter sayfası açılır ve drop tek tıkla alınabilir
- Kick'te talep reddedilirse nedeni logda gösterilir; örneğin Rust ödülleri için Kick hesabının `kick.facepunch.com` üzerinden oyun hesabına bağlı olması gerekir
- "Talep Rehberi" düğmesi Twitch, Kick ve Facepunch hesap bağlama/talep adımlarını ayrıntılı gösterir
- Kick izleme, viewer WebSocket oturumu ile çalışır; ilerleme her zaman sunucudan doğrulanır
- Token girilmediği sürece tablo ve drop listesi boş kalır; token silinince ilgili platform anında devre dışı olur
- Offline yayıncıların drop'ları listede kalır
- Kapatınca sistem tepsisinde (görev çubuğu bildirim alanı) çalışmaya devam eder; simgeye tıklayınca pencere geri açılır
- Yenilemede ilerleme sıfırlanmaz
- Türkçe / İngilizce arayüz, karanlık / açık / sistem teması
- Pencere varsayılan olarak tam ekran (büyütülmüş) açılır; Ayarlar'dan kapatılabilir
- Yeşil ilerleme göstergeleri, çalışma durumu göstergesi, isteğe bağlı arka planda çalışma
- Ayarlar; tema, dil ve tepsi davranışını içerir

## Kurulum

Hazır sürüm: [Releases](https://github.com/EymenAkcan/Twitch-Kick-DropMiner/releases) sayfasından `TKdropminer.exe` dosyasını indirip çalıştırın (tek dosya, kurulum gerekmez).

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

**Twitch:** Tarayıcıda twitch.tv'ye giriş yapın → `F12` → Application → Local Storage → `https://www.twitch.tv` → `auth-token` değerini kopyalayın → ana ekrandaki Twitch satırında "Yapıştır" düğmesine basıp "Bağlan" deyin.

**Kick:** kick.com'a giriş yapın → `F12` → Application → Cookies → `https://kick.com` → `session_token` değerini kopyalayın → ana ekrandaki Kick satırında "Yapıştır" düğmesine basıp "Bağlan" deyin.

Token'lar `auth.json` dosyasında saklanır ve `.gitignore` ile depo dışında tutulur.

## Klasör yapısı

```
src\        Kaynak kod
veri\       Paketlenen veri dosyası (Facepunch kampanya veritabanı) ve simgeler
docs\       Ekran görüntüleri
```

Çalışma zamanında yanında oluşan `settings.json`, `auth.json` ve `kampanya_cache.json` kişisel veridir; `.gitignore` ile depo dışında tutulur ve sürüm paketine dahil edilmez.

## English

TKdropminer is a desktop tool that automatically watches Rust Twitch/Kick drops. It supports both platforms with separate start buttons, shows real server-side progress, and helps you claim completed drops. The drop list can be filtered by platform (All / Twitch / Kick) and by game category (Rust is selected by default, other categories can be added with Ctrl). "Find Active Drops" scans live channels and selected categories for new campaigns, and a "Claim Guide" button walks through linking Twitch/Kick/Facepunch accounts and claiming rewards. Each platform group has its own "Drops Page" button (Twitch inventory / Kick campaigns) and a "Claim Drops" button that opens the Facepunch account linking page (twitch.facepunch.com or kick.facepunch.com, #account). Kick account chests and challenge rewards are handled in the "Chests & Rewards" window, which lists daily chest challenges, unopened chests and earned rewards and lets you claim or open them. Unclaimed Kick challenges also appear in the Kick section of the campaign list with live progress; claimed ones are hidden. When watching Kick, channels broadcasting in Turkish are preferred based on language/tags, and watch time is reported in the background through Kick's viewer WebSocket session. Tokens are entered on the account rows of the main screen; if no token is present the tables stay hidden. Because Twitch's bot protection may block automatic claiming, the app opens the inventory page and a single manual click claims the drop. Interface is available in Turkish and English. When closed, it keeps running in the Windows system tray; click the tray icon to reopen the window.

## Release notes

- Single-file `TKdropminer.exe`, no installation required.
- Settings, tokens and the campaign cache stay next to the executable (`settings.json`, `auth.json`, `kampanya_cache.json`) and are never committed to the repository.

**Warning:** Automating watch time may violate the Twitch/Kick Terms of Service and could get your account suspended. Use at your own risk. Never share your auth token.

## Lisans

MIT - bkz. [LICENSE](LICENSE).
