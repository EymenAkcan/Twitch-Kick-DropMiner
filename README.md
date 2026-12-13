# TKdropminer

Automatic Twitch and Kick drop miner for Rust - a single-file Windows desktop app.

Twitch and Kick drops progress on their own while you are away. TKdropminer finds the active campaigns, watches the right channel for you, shows the real server-side progress and handles daily Kick chests - Twitch and Kick can run at the same time.

Türkçe

Rust için Twitch ve Kick drop madenciliği - tek dosyalık Windows masaüstü uygulaması.

Sen yokken Twitch ve Kick drop'ları kendi kendine ilerler. TKdropminer aktif kampanyaları bulur, doğru kanalı senin yerine izler, gerçek sunucu ilerlemesini gösterir ve günlük Kick sandıklarını yönetir - Twitch ve Kick aynı anda çalışabilir.

> **Uyarı / Disclaimer**
> Bu araç Twitch ve Kick Kullanım Koşulları'na aykırı olabilir. Otomatik izleme, platformlar tarafından yapay görüntüleme olarak değerlendirilebilir ve hesabınız askıya alınabilir. Kullanım tamamen sizin sorumluluğunuzdadır; hesabınızı kendi riskinizle kullanın. Token'ınızı kimseyle paylaşmayın.
>
> Automating watch time may violate the Twitch/Kick Terms of Service and could get your account suspended. Use at your own risk. Never share your auth token.

![TKdropminer arayüzü](docs/ekran.png)

## Compatibility / Uyumluluk

- Windows 10/11, single `TKdropminer.exe` - no installation, no Python needed
- Twitch `auth-token` and Kick `session_token` (both optional; each platform works alone)
- Türkçe

- Windows 10/11, tek `TKdropminer.exe` - kurulum yok, Python gerekmez
- Twitch `auth-token` ve Kick `session_token` (ikisi de opsiyonel; her platform tek başına çalışır)

## Features / Özellikler

- Separate Twitch and Kick start buttons; both platforms can mine at the same time
- Real progress from the server (Twitch inventory + Kick `/drops/progress`), never a fake percentage
- Turkish streamers are preferred on Kick when the channel language/tags are `tr`, `türkçe`, `turkish`
- Platform filter (All / Twitch / Kick) and game categories; Rust is selected by default, Ctrl adds more
- Pick a specific drop from the drop list ("Watch Selected") or let the app choose automatically
- **Find Active Drops** scans live channels and selected categories for new campaigns
- Campaigns are refreshed silently every 5 minutes while mining, so new drops appear without stopping the watch
- New campaigns are discovered from the Twitch inventory, ViewerDropsDashboard and live channel scans
- Twitch watch time advances through the HLS stream; 100% drops open the inventory/claim page for a single click
- Kick watch time is reported in the background through Kick's viewer WebSocket session
- **Chests & Rewards**: daily Kick chest challenges, unopened chests and earned rewards; claim and unbox from one window
- Unclaimed Kick challenges also appear in the Kick section of the campaign list; claimed ones are hidden
- Offline streamer drops stay visible, progress is never reset by a refresh
- Tokens are entered on the main account rows; without a token the tables stay hidden
- System tray: closing keeps the app running in the notification area, clicking the icon restores the window maximized
- Turkish / English interface, dark / light / system theme, five accent colours
- Türkçe

- Ayrı Twitch ve Kick başlat düğmeleri; iki platform aynı anda mining yapabilir
- Gerçek sunucu ilerlemesi (Twitch envanteri + Kick `/drops/progress`), sahte yüzde yok
- Kick'te kanal dili/etiketleri `tr`, `türkçe`, `turkish` ise Türkçe yayıncılar tercih edilir
- Platform filtresi (Tümü / Twitch / Kick) ve oyun kategorileri; varsayılan Rust, Ctrl ile çoklu seçim
- Drop listesinden belirli bir drop seçme ("Seçileni İzle") veya otomatik seçim
- **Aktif Drop Bul** canlı kanalları ve seçili kategorileri tarayarak yeni kampanyaları bulur
- İzleme sürerken kampanyalar 5 dakikada bir sessizce yenilenir; yeni droplar izlemeyi bozmadan listeye girer
- Yeni kampanyalar Twitch envanteri, ViewerDropsDashboard ve canlı kanal taramasından keşfedilir
- Twitch izleme süresi HLS akışıyla ilerler; %100 droplar tek tık için envanter/talep sayfasını açar
- Kick izleme süresi arka planda viewer WebSocket oturumu ile bildirilir
- **Sandık & Ödüller**: günlük Kick sandık görevleri, açılmamış sandıklar ve kazanılmış ödüller; talep ve açma tek pencerede
- Talep edilmemiş Kick görevleri kampanya listesinde Kick olarak görünür; alınmış olanlar gizlenir
- Offline yayıncı dropları listede kalır, yenileme ilerlemeyi sıfırlamaz
- Token'lar ana ekrandaki hesap satırlarından girilir; token yoksa tablo gizli kalır
- Sistem tepsisi: kapatınca bildirim alanında çalışmaya devam eder, simgeye tıklayınca pencere tam ekran döner
- Türkçe / İngilizce arayüz, karanlık / açık / sistem teması, beş vurgu rengi

## Buttons / Düğmeler

Group / Grup | Button / Düğme | What it does / Ne yapar
--- | --- | ---
Watching / İzleme | Start Twitch / Twitch Başlat | Starts the Twitch miner / Twitch madenciliğini başlatır
Watching / İzleme | Start Kick / Kick Başlat | Starts the Kick miner / Kick madenciliğini başlatır
Watching / İzleme | Stop / Durdur | Stops both miners / iki madenciliği durdurur
General / Genel | Refresh Campaigns / Kampanyaları Yenile | Reloads campaigns from the platforms / kampanyaları platformlardan yeniler
General / Genel | Find Active Drops / Aktif Drop Bul | Scans live channels for new campaigns / canlı kanalları tarar
Twitch | Drops Page / Drop Sayfası | Opens the Twitch drop inventory / Twitch drop envanterini açar
Twitch | Claim Drops / Dropları Talep Et | Opens twitch.facepunch.com/connect#account
Kick | Chests & Rewards / Sandık & Ödüller | Daily challenges, chests and rewards / günlük görev, sandık ve ödüller
Kick | Drops Page / Drop Sayfası | Opens Kick drops campaigns / Kick drop kampanyalarını açar
Kick | Claim Drops / Dropları Talep Et | Opens kick.facepunch.com/connect#account

## Installation / Kurulum

1. Download `TKdropminer.exe` from [Releases](https://github.com/EymenAkcan/Twitch-Kick-DropMiner/releases)
2. Run it - no installation needed
3. Paste your Twitch and/or Kick token into the account rows and press Connect
4. Select your game categories and press Start Twitch / Start Kick

Türkçe

1. [Releases](https://github.com/EymenAkcan/Twitch-Kick-DropMiner/releases) sayfasından `TKdropminer.exe` indir
2. Çalıştır - kurulum gerekmez
3. Twitch ve/veya Kick token'ını hesap satırına yapıştırıp Bağlan'a bas
4. Oyun kategorilerini seç ve Twitch Başlat / Kick Başlat'a bas

From source / Kaynaktan:

```bat
pip install -r requirements.txt
python src\main.py
```

## Token nasıl alınır? / How to get a token?

**Twitch:** Tarayıcıda twitch.tv'ye giriş yap → `F12` → Application → Local Storage → `https://www.twitch.tv` → `auth-token` değerini kopyala → ana ekrandaki Twitch satırında "Yapıştır" → "Bağlan".

**Kick:** kick.com'a giriş yap → `F12` → Application → Cookies → `https://kick.com` → `session_token` değerini kopyala → ana ekrandaki Kick satırında "Yapıştır" → "Bağlan".

**Twitch:** Log in to twitch.tv → `F12` → Application → Local Storage → `https://www.twitch.tv` → copy the `auth-token` value → click "Paste" on the Twitch row → "Connect".

**Kick:** Log in to kick.com → `F12` → Application → Cookies → `https://kick.com` → copy the `session_token` value → click "Paste" on the Kick row → "Connect".

## Notes / Notlar

- Twitch bot protection (integrity) may block automatic claiming; the app opens the inventory page so one manual click claims the drop.
- Rust rewards require linking your account at `twitch.facepunch.com` or `kick.facepunch.com`.
- `settings.json`, `auth.json` and `kampanya_cache.json` are created next to the exe and stay out of the repository.
- Türkçe

- Twitch bot koruması (integrity) otomatik talebi engelleyebilir; uygulama envanter sayfasını açar, tek tıkla alınır.
- Rust ödülleri için hesabını `twitch.facepunch.com` veya `kick.facepunch.com` üzerinden bağlaman gerekir.
- `settings.json`, `auth.json` ve `kampanya_cache.json` exe'nin yanında oluşur ve depoya girmez.

## Klasör yapısı / Project layout

```
src\        Kaynak kod / Source code
veri\       Facepunch kampanya veritabanı ve simgeler / Facepunch campaign database and icons
docs\       Ekran görüntüleri / Screenshots
```

## Build / Derleme

```bat
pip install -r requirements.txt pyinstaller
python -m PyInstaller TKdropminer.spec --noconfirm
```

The single-file exe is written to `dist\TKdropminer.exe` and includes Python, tkinter and the data files.

## Lisans / License

MIT - bkz. [LICENSE](LICENSE).
