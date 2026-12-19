# TKdropminer

Automatic Twitch and Kick drop miner - a single-file Windows desktop app.

**Summary:** watches Twitch and Kick drops for you, discovers new campaigns automatically, shows real server-side progress, handles daily Kick chests, and runs both platforms at once. Any game category, no installation - one `TKdropminer.exe`.

Twitch and Kick drops progress on their own while you are away. TKdropminer finds the active campaigns, watches the right channel for you, shows the real server-side progress and handles daily Kick chests. Twitch and Kick can run at the same time.

> [!WARNING]
> **Disclaimer**
>
> This tool may violate the Twitch and Kick Terms of Service. Automated watching can be treated as artificial viewership and your account can be suspended. You use it entirely at your own risk; never share your auth token.

![TKdropminer interface](docs/ekran.png)

## English

### Compatibility

- Windows 10/11, single `TKdropminer.exe` - no installation, no Python needed
- Twitch `auth-token` and Kick `session_token` (both optional; each platform works alone)

### Features

- Separate Twitch and Kick start buttons; both platforms can mine at the same time
- Real progress from the server (Twitch inventory + Kick `/drops/progress`), never a fake percentage
- New campaigns are discovered from the Twitch inventory, ViewerDropsDashboard and live channel scans
- Campaigns are refreshed silently every 5 minutes while mining, so new drops appear without stopping the watch
- Turkish streamers are preferred on Kick when the channel language/tags are `tr`, `türkçe`, `turkish`
- Platform filter (All / Twitch / Kick) and game categories from the campaigns; Rust is selected by default, Ctrl adds more
- Pick a specific drop from the drop list ("Watch Selected") or let the app choose automatically
- **Find Active Drops** scans live channels and selected categories for new campaigns
- Twitch watch time advances through the HLS stream; 100% drops open the inventory/claim page for a single click
- Kick watch time is reported in the background through Kick's viewer WebSocket session
- **Chests & Rewards**: daily Kick chest challenges, unopened chests and earned rewards; claim and unbox from one window
- Unclaimed Kick challenges also appear in the Kick section of the campaign list; claimed ones are hidden
- Offline streamer drops stay visible and progress is never reset by a refresh
- Tokens are entered on the main account rows; without a token the tables stay hidden
- System tray: closing keeps the app running in the notification area, clicking the icon restores the window maximized
- Turkish / English interface, dark / light / system theme, five accent colours

### Buttons

Group | Button | What it does
--- | --- | ---
Watching | Start Twitch | Starts the Twitch miner
Watching | Start Kick | Starts the Kick miner
Watching | Stop | Stops both miners
General | Refresh Campaigns | Reloads campaigns from the platforms
General | Find Active Drops | Scans live channels for new campaigns
Twitch | Drops Page | Opens the Twitch drop inventory
Twitch | Claim Drops | Opens twitch.facepunch.com/connect#account
Kick | Chests & Rewards | Daily challenges, chests and rewards
Kick | Drops Page | Opens Kick drops campaigns
Kick | Claim Drops | Opens kick.facepunch.com/connect#account

### Installation

1. Download from [Releases](https://github.com/EymenAkcan/Twitch-Kick-DropMiner/releases):
   - `TKdropminer_Kurulum.exe` - installer (Turkish/English, chooses your language automatically; optional desktop shortcut, start-with-Windows and launch-after-install checkboxes, closes a running copy)
   - `TKdropminer.exe` - portable, no installation needed
2. Paste your Twitch and/or Kick token into the account rows and press **Connect**
3. Select your game categories and press **Start Twitch** / **Start Kick**

From source:

```bat
pip install -r requirements.txt
python src\main.py
```

### How to get a token?

**Twitch:** Log in to twitch.tv → `F12` → Application → Local Storage → `https://www.twitch.tv` → copy the `auth-token` value → click **Paste** on the Twitch row → **Connect**.

**Kick:** Log in to kick.com → `F12` → Application → Cookies → `https://kick.com` → copy the `session_token` value → click **Paste** on the Kick row → **Connect**.

### Notes

- Twitch bot protection (integrity) may block automatic claiming; the app opens the inventory page so one manual click claims the drop
- Rust rewards require linking your account at `twitch.facepunch.com` or `kick.facepunch.com`
- `settings.json`, `auth.json` and `kampanya_cache.json` are created next to the exe and stay out of the repository

### Project layout

```
src\        Source code
veri\       Facepunch campaign database and icons
docs\       Screenshots
```

### Build

```bat
pip install -r requirements.txt pyinstaller
python -m PyInstaller TKdropminer.spec --noconfirm
```

The single-file exe is written to `dist\TKdropminer.exe` and includes Python, tkinter and the data files.

### License

MIT - see [LICENSE](LICENSE).

---

## Türkçe

**Özet:** Twitch ve Kick drop'larını senin yerine izler, yeni kampanyaları otomatik keşfeder, gerçek sunucu ilerlemesini gösterir, günlük Kick sandıklarını yönetir ve iki platformu aynı anda çalıştırır. Her oyun kategorisi, kurulum yok - tek `TKdropminer.exe`.

Twitch ve Kick üzerindeki drop'ları otomatik izleyen tek dosyalık Windows masaüstü uygulaması. Sen yokken drop'lar kendi kendine ilerler; uygulama aktif kampanyaları bulur, doğru kanalı senin yerine izler, gerçek sunucu ilerlemesini gösterir ve günlük Kick sandıklarını yönetir. Twitch ve Kick aynı anda çalışabilir.

> [!WARNING]
> **Uyarı**
>
> Bu araç Twitch ve Kick Kullanım Koşulları'na aykırı olabilir. Otomatik izleme, platformlar tarafından yapay görüntüleme olarak değerlendirilebilir ve hesabınız askıya alınabilir. Kullanım tamamen sizin sorumluluğunuzdadır; token'ınızı kimseyle paylaşmayın.

### Uyumluluk

- Windows 10/11, tek `TKdropminer.exe` - kurulum yok, Python gerekmez
- Twitch `auth-token` ve Kick `session_token` (ikisi de opsiyonel; her platform tek başına çalışır)

### Özellikler

- Ayrı Twitch ve Kick başlat düğmeleri; iki platform aynı anda mining yapabilir
- Gerçek sunucu ilerlemesi (Twitch envanteri + Kick `/drops/progress`), sahte yüzde yok
- Yeni kampanyalar Twitch envanteri, ViewerDropsDashboard ve canlı kanal taramasından keşfedilir
- İzleme sürerken kampanyalar 5 dakikada bir sessizce yenilenir; yeni droplar izlemeyi bozmadan listeye girer
- Kick'te kanal dili/etiketleri `tr`, `türkçe`, `turkish` ise Türkçe yayıncılar tercih edilir
- Platform filtresi (Tümü / Twitch / Kick) ve oyun kategorileri; varsayılan Rust, Ctrl ile çoklu seçim
- Drop listesinden belirli bir drop seçme ("Seçileni İzle") veya otomatik seçim
- **Aktif Drop Bul** canlı kanalları ve seçili kategorileri tarayarak yeni kampanyaları bulur
- Twitch izleme süresi HLS akışıyla ilerler; %100 droplar tek tık için envanter/talep sayfasını açar
- Kick izleme süresi arka planda viewer WebSocket oturumu ile bildirilir
- **Sandık & Ödüller**: günlük Kick sandık görevleri, açılmamış sandıklar ve kazanılmış ödüller; talep ve açma tek pencerede
- Talep edilmemiş Kick görevleri kampanya listesinde Kick olarak görünür; alınmış olanlar gizlenir
- Offline yayıncı dropları listede kalır, yenileme ilerlemeyi sıfırlamaz
- Token'lar ana ekrandaki hesap satırlarından girilir; token yoksa tablo gizli kalır
- Sistem tepsisi: kapatınca bildirim alanında çalışmaya devam eder, simgeye tıklayınca pencere tam ekran döner
- Türkçe / İngilizce arayüz, karanlık / açık / sistem teması, beş vurgu rengi

### Düğmeler

Grup | Düğme | Ne yapar
--- | --- | ---
İzleme | Twitch Başlat | Twitch madenciliğini başlatır
İzleme | Kick Başlat | Kick madenciliğini başlatır
İzleme | Durdur | İki madenciliği de durdurur
Genel | Kampanyaları Yenile | Kampanyaları platformlardan yeniler
Genel | Aktif Drop Bul | Canlı kanalları yeni kampanyalar için tarar
Twitch | Drop Sayfası | Twitch drop envanterini açar
Twitch | Dropları Talep Et | twitch.facepunch.com/connect#account adresini açar
Kick | Sandık & Ödüller | Günlük görev, sandık ve ödüller
Kick | Drop Sayfası | Kick drop kampanyalarını açar
Kick | Dropları Talep Et | kick.facepunch.com/connect#account adresini açar

### Kurulum

1. [Releases](https://github.com/EymenAkcan/Twitch-Kick-DropMiner/releases) sayfasından indir:
   - `TKdropminer_Kurulum.exe` - kurulum (Türkçe/İngilizce, PC diline göre otomatik; masaüstü kısayolu, Windows ile başlat ve kurulumdan sonra çalıştır seçenekleri, açık uygulamayı kapatır)
   - `TKdropminer.exe` - taşınabilir, kurulum gerekmez
2. Twitch ve/veya Kick token'ını hesap satırına yapıştırıp **Bağlan**'a bas
3. Oyun kategorilerini seç ve **Twitch Başlat** / **Kick Başlat**'a bas

Kaynaktan:

```bat
pip install -r requirements.txt
python src\main.py
```

### Token nasıl alınır?

**Twitch:** Tarayıcıda twitch.tv'ye giriş yap → `F12` → Application → Local Storage → `https://www.twitch.tv` → `auth-token` değerini kopyala → ana ekrandaki Twitch satırında **Yapıştır** → **Bağlan**.

**Kick:** kick.com'a giriş yap → `F12` → Application → Cookies → `https://kick.com` → `session_token` değerini kopyala → ana ekrandaki Kick satırında **Yapıştır** → **Bağlan**.

### Notlar

- Twitch bot koruması (integrity) otomatik talebi engelleyebilir; uygulama envanter sayfasını açar, tek tıkla alınır
- Rust ödülleri için hesabını `twitch.facepunch.com` veya `kick.facepunch.com` üzerinden bağlaman gerekir
- `settings.json`, `auth.json` ve `kampanya_cache.json` exe'nin yanında oluşur ve depoya girmez

### Klasör yapısı

```
src\        Kaynak kod
veri\       Facepunch kampanya veritabanı ve simgeler
docs\       Ekran görüntüleri
```

### Derleme

```bat
pip install -r requirements.txt pyinstaller
python -m PyInstaller TKdropminer.spec --noconfirm
```

Tek dosya exe `dist\TKdropminer.exe` olarak oluşur; Python, tkinter ve veri dosyalarını içerir.

### Lisans

MIT - bkz. [LICENSE](LICENSE).
