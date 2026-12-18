"""Sözlük tabanlı çok dilli metin desteği (Türkçe / English)."""

DILLER: dict[str, str] = {"tr": "Türkçe", "en": "English"}

_aktif_dil: str = "en"

METINLER: dict[str, dict[str, str]] = {
    "tr": {
        # Genel
        "uygulama_baslik": "TKdropminer v1.0.6",
        "iptal": "İptal",
        "kaydet": "Kaydet",
        "uyari": "Uyarı",
        "ayarlar": "Ayarlar",
        "tema": "Tema",
        "vurgu_rengi": "Vurgu rengi",
        "mavi": "Mavi",
        "mor": "Mor",
        "yesil": "Yeşil",
        "turuncu": "Turuncu",
        "kirmizi": "Kırmızı",
        "karanlik": "Karanlık",
        "acik": "Açık",
        "sistem": "Sistem",
        "dil": "Dil",
        "platform": "Platform",
        # Platform filtresi ve özet
        "filtre_hepsi": "Tümü",
        "filtre_bos": "Bu filtrede gösterilecek drop yok.",
        "ozet_satir": "Twitch: {twitch}    |    Kick: {kick}",
        "drop_sayi": "{sayi} drop",
        "hazir_ek": "{sayi} hazır",
        "kategoriler": "Kategoriler",
        "kategoriler_baslik": "Kategoriler (Ctrl: çoklu, sağ tık: ekle)",
        "menu_kategori_ekle": "Kategori Ekle…",
        "kategori_ekle_mesaj": "Oyun adı veya slug (ör. rust, apex):",
        "kategori_eklendi": "Kategori eklendi: {kategori}",
        "drop_secimi": "Drop Seçimi (çift tık: izle)",
        "sec_izle": "Seçileni İzle",
        "otomatik_sec": "Otomatik",
        "drop_sec_once": "Önce listeden bir drop seç.",
        "drop_secildi": "Öncelikli drop seçildi: {drop}",
        "otomatik_secildi": "Otomatik drop seçimine dönüldü.",
        "ayarlar_talep_baslik": "Talep bilgisi",
        "ayarlar_talep_bilgi": "Twitch bot koruması (integrity) otomatik talebi engellerse envanter sayfası açılır; oradaki 'Talep Et' düğmesine bir kez basman yeterli. Kick'te ödül reddedilirse neden logda yazar; Rust ödülleri için hesabını kick.facepunch.com üzerinden bağlaman gerekir.",
        "talep_rehberi": "Adım Adım Talep Rehberi",
        "talep_rehberi_baslik": "Drop talep rehberi",
        "talep_rehberi_mesaj": (
            "Droplar %100 olunca otomatik talep denenir; Twitch bot koruması engellerse tek tık gerekir.\n\n"
            "TWITCH (Rust dahil):\n"
            "1) https://twitch.facepunch.com/connect#account adresine gir; Steam ve Twitch hesabını bağla.\n"
            "2) Twitch bölümündeki 'Drop Sayfası' düğmesiyle envanteri aç.\n"
            "3) 'Talep Et' düğmesine bas; ödül birkaç dakika içinde Steam envanterine düşer.\n\n"
            "KICK:\n"
            "1) https://kick.facepunch.com/connect#account adresine gir; Steam ve Kick hesabını bağla.\n"
            "2) Kick bölümündeki 'Drop Sayfası' düğmesiyle kampanyaları aç.\n"
            "3) 'Claim / Talep Et' düğmesine bas.\n\n"
            "FACE PUNCH HESABI:\n"
            "- Rust ödülleri Steam'e gider; Facepunch hesabında Steam bağlantısı zorunludur.\n"
            "- Twitch ve Kick bağlantıları ayrıdır; biri diğerini kapsamaz.\n"
            "- Eksik ödül varsa twitch.facepunch.com üzerinden 'Check for Missing Drops' kullan."
        ),
        "aktif_drop_bul": "Aktif Drop Bul",
        "aktif_drop_taraniyor": "Aktif droplar taranıyor... (canlı kanallar ve seçili kategoriler)",
        "drop_bulunamadi": "Bu filtrede aktif drop bulunamadı.",
        "yenile": "Yenile",
        "kapat": "Kapat",
        "dakika": "dk",
        "twitch_baslat": "Twitch Başlat",
        "kick_baslat": "Kick Başlat",
        "izleme_basladi": "{platform} izlemesi başlatıldı.",
        "drop_sayfasi": "Drop Sayfası",
        "twitch_talep_sayfasi_acildi": "Twitch talep sayfası açıldı: https://twitch.facepunch.com/connect#account",
        "kick_talep_sayfasi_acildi": "Kick talep sayfası açıldı: https://kick.facepunch.com/connect#account",
        "kick_sandik_oduller": "Sandık & Ödüller",
        "kick_drop_sayfasi": "Drop Sayfası",
        "kick_drop_sayfasi_acildi": "Kick drop sayfası açıldı: https://kick.com/drops/campaigns",
        "kick_tarama_ozeti": "Kick: {toplam} kampanya bulundu, {uygun} tanesi seçili kategoride.",
        "kick_kategori_ipucu": "Kick için seçili kategoride aktif kampanya yok. Sağdaki kategori listesinden başka bir oyun seçebilirsin.",
        "twitch_kategori_ipucu": "Twitch için seçili kategoride aktif kampanya yok. Sağdaki kategori listesinden başka bir oyun seçebilirsin.",
        "kick_odul_baslik": "Kick Sandık ve Ödüller",
        "kick_odul_aciklama": "İzleme süresiyle kazanılan görev ödülleri, açılmamış sandıklar ve hesabına geçmiş ödüller burada görünür.",
        "kick_gorevler": "Görevler / Günlük Sandık",
        "kick_gorev_adi": "Görev",
        "kick_gorev_durum": "Durum",
        "kick_gorev_ilerleme": "İlerleme",
        "kick_gorev_talep": "Seçili Ödülü Talep Et",
        "kick_gorev_talep_onay": "Seçili görev ödülünü talep etmek istiyor musun?",
        "kick_gorev_alindi": "Kick görev ödülü alındı.",
        "kick_gorev_alinamadi": "Kick görev ödülü alınamadı: {hata}",
        "kick_durum_alindi": "Alındı",
        "kick_durum_devam": "Devam ediyor",
        "kick_sandiklar": "Açılmamış Sandıklar",
        "kick_sandik_adi": "Ödül",
        "kick_sandik_tur": "Tür",
        "kick_sandik_nadirlik": "Nadirlik",
        "kick_sandik_kaynak": "Kaynak",
        "kick_sandik_ac": "Seçileni Aç",
        "kick_sandik_tumunu_ac": "Tümünü Aç",
        "kick_sandik_ac_onay": "Seçili sandığı açmak istiyor musun?",
        "kick_sandik_tumunu_ac_onay": "Açılmamış tüm sandıkları açmak istiyor musun?",
        "kick_sandik_acildi": "Sandık açıldı; kazanılan ödüller listeye eklendi.",
        "kick_sandik_acilamadi": "Sandık açılamadı: {hata}",
        "kick_oduller": "Kazanılan Ödüller",
        "kick_odul_adi": "Ödül",
        "kick_odul_tur": "Tür",
        "kick_odul_kaynak": "Kaynak",
        "kick_odul_tarih": "Tarih",
        "kick_odul_hata": "Kick ödülleri yüklenemedi: {hata}",
        "kick_bekleniyor": "Kick bağlanıyor, lütfen birkaç saniye sonra tekrar dene.",
        "kick_odul_yukleniyor": "Kick ödülleri yükleniyor...",
        "kick_odul_ozet": "{sandik} açılmamış sandık, {odul} kazanılmış ödül.",
        "kick_gorev_talep_yok": "Bu görev henüz tamamlanmadı veya ödülü zaten alınmış.",
        "kick_odul_sayfasi": "Ödüller Sayfası",
        "token_gerekli": "Twitch veya Kick token'ı gerekli. Ayarlar'dan token girip 'Kaydet' düğmesine bas.",
        "token_gerekli_tablo": "Token girilmedi. Drop kampanyaları gizlendi; Ayarlar'dan Twitch/Kick token'ı ekleyin.",
        "hesap_yeniden_baglaniyor": "Hesap değişti; yeniden bağlanıyor...",
        "kick_token_gerekli": "Kick oturum token'ı gerekli. Ayarlar'dan girip 'Kaydet' düğmesine bas.",
        "token_silme_onay": "Twitch token'ını silmek istediğine emin misin? Twitch devre dışı kalacak.",
        "kick_token_silme_onay": "Kick token'ını silmek istediğine emin misin? Kick devre dışı kalacak.",
        "token_silindi": "Twitch token silindi; Twitch devre dışı.",
        "kick_token_silindi": "Kick token silindi; Kick devre dışı.",
        "yapistir": "Yapıştır",
        "kick_token_nasil_baslik": "Kick token nasıl alınır?",
        "kick_token_nasil_mesaj": "kick.com'a giriş yapın → F12 → Application (Uygulama) → Cookies → https://kick.com → session_token değerini kopyalayın.\n\nUygulamada Kick satırındaki 'Yapıştır' düğmesiyle ekleyip 'Bağlan'a basın.",
        # Giriş paneli
        "auth_token": "Auth Token:",
        "kick_token": "Kick Token:",
        "kick_token_dogrulaniyor": "Kick token doğrulanıyor...",
        "kick_giris_basarili": "Kick girişi başarılı!",
        "kick_token_gecersiz": "Kick token geçersiz. kick.com oturum çerezini yenileyin.",
        "goster": "Göster",
        "baglan": "Bağlan",
        "bagli_degil": "Bağlı değil",
        "dogrulaniyor": "Doğrulanıyor...",
        "giris_basarisiz": "Giriş başarısız",
        "baglanti_hatasi": "Bağlantı hatasi",
        "hesap_girili_degil": "Hesap girili değil",
        "hesap_girili_degil_ipucu": "Token bulunamadı. '?' düğmesiyle nasıl alınacağını görebilir, ardından 'Yapıştır' ile token'ı girip 'Bağlan' düğmesine basabilirsiniz.",
        "token_nasil_baslik": "Auth token nasıl alınır?",
        "token_nasil_mesaj": (
            "1) Tarayıcınızda twitch.tv'ye giriş yapın\n"
            "2) F12 (Geliştirici Araçları) → Application / Depolama → Local Storage → https://www.twitch.tv\n"
            "3) 'auth-token' anahtarının değerini kopyalayın\n"
            "4) Uygulamada 'Yapıştır' düğmesine basıp 'Bağlan' deyin\n\n"
            "Not: Token'ınızı kimseyle paylaşmayın."
        ),
        "token_dogrulaniyor_log": "Token doğrulanıyor...",
        "giris_basarili_log": "Giriş başarılı! Kullanıcı ID: {id}",
        "kampanya_ag_hatasi": "Kampanyaları çekerken geçici ağ hatası oluştu: {hata}",
        "baslat_ipucu": "İzlemeyi başlatmak için 'Twitch Başlat' veya 'Kick Başlat' düğmesine bas.",
        "token_gecersiz": "Token geçersiz. Twitch'ten yeni bir auth-token alın.",
        "baglanti_hatasi_log": "Bağlantı hatası: {hata}",
        "pano_bos": "Pano boş görünüyor. Twitch token'ını kopyalayıp tekrar deneyin.",
        "token_panodan_alindi": "Auth token panodan alındı.",
        # Kampanya tablosu
        "drop_kampanyalari": "Drop Kampanyaları",
        "oyun": "Oyun",
        "kampanya": "Kampanya",
        "drop": "Drop",
        "ilerleme": "İlerleme",
        "durum": "Durum",
        # Tablo durum metinleri
        "yayinda": "Yayında",
        "offline": "Yayın kapalı",
        "canli_aranıyor": "Canlı Kanal Aranıyor",
        "simdi_al": "Şimdi Al → envanter",
        "izleniyor": "▶ İzleniyor (%{yuzde})",
        "tamamlandi": "Tamamlandı",
        "sirada": "Sırada (yayın açık)",
        "devam_ediyor": "Devam Ediyor (%{yuzde}) - {canli}",
        "hesap_bagli_degil": "Hesap Bağlı Değil",
        "bekliyor": "Bekliyor ({canli})",
        "kilitli": "Kilitli",
        "bagli": "Bağlı",
        # İzleme durumu
        "izleme_durumu": "İzleme Durumu",
        # Kontroller
        "durdur": "Durdur",
        "kampanyalari_yenile": "Kampanyaları Yenile",
        "drops_talep": "Dropları Talep Et",
        "istek_araligi": "İstek aralığı (sn):",
        "otomatik_baslat": "Otomatik başlat",
        "log": "Log",
        "durum_calisiyor": "Çalışıyor",
        "durum_durduruldu": "Durduruldu",
        # Sağ tık menüsü
        "menu_alindi": "Alındı olarak işaretle (gizle)",
        "menu_general": "General Drops olarak işaretle",
        "menu_streamer": "Streamer Drops olarak işaretle",
        "menu_sifirla": "Tüm elle işaretleri sıfırla",
        # Log / işlem mesajları
        "kampanyalar_yenileniyor": "Kampanyalar yenileniyor...",
        "kampanya_yenileme_hatasi": "Kampanya yenileme hatası: {hata}",
        "envanter_acildi": "Twitch envanter sayfası açıldı (https://www.twitch.tv/drops/inventory). Hazır droplar kontrol ediliyor...",
        "once_giris": "Önce giriş yapın.",
        "zaten_calisiyor": "Mining zaten çalışıyor.",
        # Ayarlar penceresi
        "ayarlar_baslik": "Ayarlar",
        "ayarlar_gorunum": "Görünüm",
        "ayarlar_izleme": "İzleme",
        "ayarlar_genel": "Genel",
        "arka_plan_aciklama": "Pencere kapanınca uygulama görev çubuğu bildirim alanında (yukarı ok) çalışmaya devam eder. Simgeye tıklayarak geri açabilirsiniz.",
        "arka_planda_calis": "Kapatınca sistem tepsisinde çalış",
        "tam_ekran": "Pencere tam ekran (büyütülmüş) başlasın",
        "tepsi_ac": "Pencereyi Aç",
        "tepsi_cikis": "Tamamen Çıkış",
        "tepsi_bildirim": "TKdropminer arka planda çalışıyor. Pencereyi açmak için simgeye tıklayın.",
        "arka_planda_log": "Pencere sistem tepsisine küçültüldü. Geri açmak için simgeye tıklayın.",
        "ayarlar_kaydedildi": "Ayarlar kaydedildi.",
        "dil_degisti": "Dil değiştirildi: {dil}",
        # Bildirimler
        "bildirim_drop_tamam": "Drop tamamlandı: {drop}",
    },
    "en": {
        # General
        "uygulama_baslik": "TKdropminer v1.0.6",
        "iptal": "Cancel",
        "kaydet": "Save",
        "uyari": "Warning",
        "ayarlar": "Settings",
        "tema": "Theme",
        "vurgu_rengi": "Accent color",
        "mavi": "Blue",
        "mor": "Purple",
        "yesil": "Green",
        "turuncu": "Orange",
        "kirmizi": "Red",
        "karanlik": "Dark",
        "acik": "Light",
        "sistem": "System",
        "dil": "Language",
        "platform": "Platform",
        # Platform filter and summary
        "filtre_hepsi": "All",
        "filtre_bos": "No drops to show for this filter.",
        "ozet_satir": "Twitch: {twitch}    |    Kick: {kick}",
        "drop_sayi": "{sayi} drops",
        "hazir_ek": "{sayi} ready",
        "kategoriler": "Categories",
        "kategoriler_baslik": "Categories (Ctrl: multi, right-click: add)",
        "menu_kategori_ekle": "Add Category…",
        "kategori_ekle_mesaj": "Game name or slug (e.g. rust, apex):",
        "kategori_eklendi": "Category added: {kategori}",
        "drop_secimi": "Drop Selection (double-click: watch)",
        "sec_izle": "Watch Selected",
        "otomatik_sec": "Automatic",
        "drop_sec_once": "Select a drop from the list first.",
        "drop_secildi": "Priority drop selected: {drop}",
        "otomatik_secildi": "Switched back to automatic drop selection.",
        "ayarlar_talep_baslik": "Claim info",
        "ayarlar_talep_bilgi": "If Twitch bot protection (integrity) blocks automatic claiming, the inventory page opens; click 'Claim' there once. If Kick rejects a reward, the reason is shown in the log; Rust rewards require linking your account at kick.facepunch.com.",
        "talep_rehberi": "Step-by-Step Claim Guide",
        "talep_rehberi_baslik": "Drop claim guide",
        "talep_rehberi_mesaj": (
            "The app tries to claim automatically at 100%; if Twitch bot protection blocks it, one click is needed.\n\n"
            "TWITCH (including Rust):\n"
            "1) Open https://twitch.facepunch.com/connect#account and link your Steam and Twitch accounts.\n"
            "2) Use the 'Drops Page' button in the Twitch section to open the inventory.\n"
            "3) Click 'Claim'; the reward lands in your Steam inventory within minutes.\n\n"
            "KICK:\n"
            "1) Open https://kick.facepunch.com/connect#account and link your Steam and Kick accounts.\n"
            "2) Use the 'Drops Page' button in the Kick section to open the campaigns.\n"
            "3) Click 'Claim'.\n\n"
            "FACE PUNCH ACCOUNT:\n"
            "- Rust rewards go to Steam; a Steam link on your Facepunch account is required.\n"
            "- Twitch and Kick links are separate; one does not cover the other.\n"
            "- If a reward is missing, use 'Check for Missing Drops' on twitch.facepunch.com."
        ),
        "aktif_drop_bul": "Find Active Drops",
        "aktif_drop_taraniyor": "Scanning for active drops... (live channels and selected categories)",
        "drop_bulunamadi": "No active drops found for this filter.",
        "yenile": "Refresh",
        "kapat": "Close",
        "dakika": "min",
        "twitch_baslat": "Start Twitch",
        "kick_baslat": "Start Kick",
        "izleme_basladi": "{platform} watching started.",
        "drop_sayfasi": "Drops Page",
        "twitch_talep_sayfasi_acildi": "Twitch claim page opened: https://twitch.facepunch.com/connect#account",
        "kick_talep_sayfasi_acildi": "Kick claim page opened: https://kick.facepunch.com/connect#account",
        "kick_sandik_oduller": "Chests & Rewards",
        "kick_drop_sayfasi": "Drops Page",
        "kick_drop_sayfasi_acildi": "Kick drops page opened: https://kick.com/drops/campaigns",
        "kick_tarama_ozeti": "Kick: {toplam} campaigns found, {uygun} in the selected category.",
        "kick_kategori_ipucu": "No active Kick campaign in the selected category. Pick another game from the category list on the right.",
        "twitch_kategori_ipucu": "No active Twitch campaign in the selected category. Pick another game from the category list on the right.",
        "kick_odul_baslik": "Kick Chests and Rewards",
        "kick_odul_aciklama": "Watch-time challenge rewards, unopened chests and rewards already in your account are shown here.",
        "kick_gorevler": "Challenges / Daily Chest",
        "kick_gorev_adi": "Challenge",
        "kick_gorev_durum": "Status",
        "kick_gorev_ilerleme": "Progress",
        "kick_gorev_talep": "Claim Selected Reward",
        "kick_gorev_talep_onay": "Claim the selected challenge reward?",
        "kick_gorev_alindi": "Kick challenge reward claimed.",
        "kick_gorev_alinamadi": "Kick challenge reward could not be claimed: {hata}",
        "kick_durum_alindi": "Claimed",
        "kick_durum_devam": "In progress",
        "kick_sandiklar": "Unopened Chests",
        "kick_sandik_adi": "Reward",
        "kick_sandik_tur": "Type",
        "kick_sandik_nadirlik": "Rarity",
        "kick_sandik_kaynak": "Source",
        "kick_sandik_ac": "Open Selected",
        "kick_sandik_tumunu_ac": "Open All",
        "kick_sandik_ac_onay": "Open the selected chest?",
        "kick_sandik_tumunu_ac_onay": "Open all unopened chests?",
        "kick_sandik_acildi": "Chest opened; earned rewards were added to the list.",
        "kick_sandik_acilamadi": "Chest could not be opened: {hata}",
        "kick_oduller": "Earned Rewards",
        "kick_odul_adi": "Reward",
        "kick_odul_tur": "Type",
        "kick_odul_kaynak": "Source",
        "kick_odul_tarih": "Date",
        "kick_odul_hata": "Could not load Kick rewards: {hata}",
        "kick_bekleniyor": "Kick is connecting; try again in a few seconds.",
        "kick_odul_yukleniyor": "Loading Kick rewards...",
        "kick_odul_ozet": "{sandik} unopened chests, {odul} earned rewards.",
        "kick_gorev_talep_yok": "This challenge is not complete yet or its reward was already claimed.",
        "kick_odul_sayfasi": "Rewards Page",
        "token_gerekli": "A Twitch or Kick token is required. Enter one in Settings and press 'Save'.",
        "token_gerekli_tablo": "No token entered. Drop campaigns are hidden; add a Twitch/Kick token in Settings.",
        "hesap_yeniden_baglaniyor": "Account changed; reconnecting...",
        "kick_token_gerekli": "A Kick session token is required. Enter it in Settings and press 'Save'.",
        "token_silme_onay": "Delete the Twitch token? Twitch will be disabled.",
        "kick_token_silme_onay": "Delete the Kick token? Kick will be disabled.",
        "token_silindi": "Twitch token removed; Twitch disabled.",
        "kick_token_silindi": "Kick token removed; Kick disabled.",
        "yapistir": "Paste",
        "kick_token_nasil_baslik": "How to get a Kick token?",
        "kick_token_nasil_mesaj": "Log in at kick.com → F12 → Application → Cookies → https://kick.com → copy the session_token value.\n\nPaste it with the 'Paste' button on the Kick row and press 'Connect'.",
        # Login panel
        "auth_token": "Auth Token:",
        "kick_token": "Kick Token:",
        "kick_token_dogrulaniyor": "Verifying Kick token...",
        "kick_giris_basarili": "Kick login successful!",
        "kick_token_gecersiz": "Invalid Kick token. Refresh your kick.com session cookie.",
        "goster": "Show",
        "baglan": "Connect",
        "bagli_degil": "Not connected",
        "dogrulaniyor": "Verifying...",
        "giris_basarisiz": "Login failed",
        "baglanti_hatasi": "Connection error",
        "hesap_girili_degil": "Account not logged in",
        "hesap_girili_degil_ipucu": "No token found. Use the '?' button to see how to get one, then click 'Paste' and 'Connect'.",
        "token_nasil_baslik": "How to get an auth token?",
        "token_nasil_mesaj": (
            "1) Log in to twitch.tv in your browser\n"
            "2) F12 (DevTools) → Application → Local Storage → https://www.twitch.tv\n"
            "3) Copy the value of the 'auth-token' key\n"
            "4) In the app, click 'Paste' and then 'Connect'\n\n"
            "Note: never share your token with anyone."
        ),
        "token_dogrulaniyor_log": "Verifying token...",
        "giris_basarili_log": "Login successful! User ID: {id}",
        "kampanya_ag_hatasi": "Temporary network error while fetching campaigns: {hata}",
        "baslat_ipucu": "Press 'Start Twitch' or 'Start Kick' to begin watching.",
        "token_gecersiz": "Invalid token. Get a new auth-token from Twitch.",
        "baglanti_hatasi_log": "Connection error: {hata}",
        "pano_bos": "Clipboard looks empty. Copy your Twitch token and try again.",
        "token_panodan_alindi": "Auth token pasted from clipboard.",
        # Campaign table
        "drop_kampanyalari": "Drop Campaigns",
        "oyun": "Game",
        "kampanya": "Campaign",
        "drop": "Drop",
        "ilerleme": "Progress",
        "durum": "Status",
        # Table status texts
        "yayinda": "Live",
        "offline": "Offline",
        "canli_aranıyor": "Looking for a live channel",
        "simdi_al": "Claim now → inventory",
        "izleniyor": "▶ Watching ({yuzde}%)",
        "tamamlandi": "Completed",
        "sirada": "Queued (stream live)",
        "devam_ediyor": "In progress ({yuzde}%) - {canli}",
        "hesap_bagli_degil": "Account Not Connected",
        "bekliyor": "Waiting ({canli})",
        "kilitli": "Locked",
        "bagli": "Connected",
        # Watch status
        "izleme_durumu": "Watch Status",
        # Controls
        "durdur": "Stop",
        "kampanyalari_yenile": "Refresh Campaigns",
        "drops_talep": "Claim Drops",
        "istek_araligi": "Request interval (s):",
        "otomatik_baslat": "Auto start",
        "log": "Log",
        "durum_calisiyor": "Running",
        "durum_durduruldu": "Stopped",
        # Context menu
        "menu_alindi": "Mark as claimed (hide)",
        "menu_general": "Mark as General Drops",
        "menu_streamer": "Mark as Streamer Drops",
        "menu_sifirla": "Reset all manual marks",
        # Log / action messages
        "kampanyalar_yenileniyor": "Refreshing campaigns...",
        "kampanya_yenileme_hatasi": "Campaign refresh error: {hata}",
        "envanter_acildi": "Twitch inventory page opened (https://www.twitch.tv/drops/inventory). Checking claimable drops...",
        "once_giris": "Please log in first.",
        "zaten_calisiyor": "Mining is already running.",
        # Settings window
        "ayarlar_baslik": "Settings",
        "ayarlar_gorunum": "Appearance",
        "ayarlar_izleme": "Watching",
        "ayarlar_genel": "General",
        "arka_plan_aciklama": "When the window is closed the app keeps running in the taskbar notification area (up arrow). Click the icon to reopen it.",
        "arka_planda_calis": "Keep running in system tray when closed",
        "tam_ekran": "Start window maximized",
        "tepsi_ac": "Open Window",
        "tepsi_cikis": "Quit Completely",
        "tepsi_bildirim": "TKdropminer is running in the background. Click the icon to open the window.",
        "arka_planda_log": "Window minimized to the system tray. Click the icon to restore it.",
        "ayarlar_kaydedildi": "Settings saved.",
        "dil_degisti": "Language changed: {dil}",
        # Notifications
        "bildirim_drop_tamam": "Drop completed: {drop}",
    },
}


# --- Log mesajları (miner.py) ---
METINLER["tr"].update({'log_fp_yuklendi': 'Facepunch kampanya veritabanı yüklendi: {sayi} kampanya', 'log_fp_hata': 'Facepunch kampanya dosyası okuma hatası: {hata}', 'log_fp_yok': 'facepunch_campaigns.json bulunamadı.', 'log_kick_ws': 'Kick izleme oturumu başladı: {kanal}', 'log_cache_yuklendi': 'Önbellek yüklendi: {sayi} kampanya', 'log_cache_yukleme_hatasi': 'Önbellek yükleme hatası: {hata}', 'log_cache_kaydetme_hatasi': 'Önbellek kaydetme hatası: {hata}', 'log_isaretler_sifirlandi': 'Elle alındı işaretleri sıfırlandı. Kampanyaları yenileyin.', 'log_yukleme_suruyor': 'Kampanya yüklemesi zaten sürüyor, sonucu bekleniyor...', 'log_kampanyalar_yukleniyor': 'Kampanyalar yükleniyor...', 'log_dashboard_bos': 'ViewerDropsDashboard boş döndü (integrity check); yerel Facepunch veritabanı kullanılacak, 10 dk sonra tekrar denenecek.', 'log_gameevent_yok': "Envanter yanıtında gameEventDrops alanı yok; alınanları sağ tık > 'Alındı olarak işaretle' ile gizleyebilirsin.", 'log_alinanlar': 'Hesapta daha önce alınmış {sayi} ödül bulundu. {ornek}', 'log_ornek': 'Örnek: {ornek}', 'log_devam_eden': 'Envanterden {sayi} devam eden kampanya bulundu.', 'log_kesif_basladi': 'Canlı kanallardan yeni kampanyalar keşfediliyor...', 'log_kampanya_yok': 'Hiç kampanya bulunamadı.', 'log_kampanya_sayisi': '{sayi} kampanya bulundu.', 'log_kick_sandik_var': "Kick'te {sayi} açılmamış sandık var. 'Sandık & Ödüller' penceresinden açabilirsin.", 'log_kick_sandik_talep': 'Kick sandık ödülü talep ediliyor: {drop}', 'log_kick_sandik_alindi': 'Kick sandık ödülü alındı: {drop}', 'log_kick_sandik_alinamadi': 'Kick sandık ödülü alınamadı: {drop}{ek}', 'log_kick_talep': 'Kick drop talep ediliyor: {drop} ({kampanya})', 'log_kick_talep_kisa': 'Kick drop talep ediliyor: {drop}', 'log_kick_talep_ok': 'Kick drop başarıyla talep edildi: {drop}', 'log_kick_talep_hata': 'Kick drop talep edilemedi: {drop}{ek}', 'log_talep': 'Drop talep ediliyor: {drop} ({kampanya})', 'log_talep_kisa': 'Drop talep ediliyor: {drop}', 'log_integrity': '{drop} (%100 tamamlandı!) Twitch bot koruması (integrity) otomatik talebi engelliyor. Envanterden elle talep et.', 'log_talep_ok': 'Drop başarıyla talep edildi: {drop}', 'log_talep_hata': 'Drop talep edilemedi (önceden alınmış veya kısıtlı): {drop}', 'log_kanal_cekme_hatasi': 'Canlı kanal çekme hatası ({slug}): {hata}', 'log_available_hatasi': 'AvailableDrops hatası ({kanal}): {hata}', 'log_yeni_kampanya': 'Yeni kampanya keşfedildi: {kampanya} ({kanal} kanalında)', 'log_genel_drop': "'{kampanya}' kampanyası genel drop olarak işaretlendi ({neden}).", 'log_atlanan': 'Atlanan kampanya: {kampanya} - {neden}', 'log_tarama': 'Kanal taraması: {kanal} kanal tarandı, {yeni} yeni kampanya bulundu.', 'log_slug_yok': "'{oyun}' için slug bulunamadı.", 'log_aktif_yok': 'Mine edilecek aktif kampanya yok. 5 dakika sonra tekrar kontrol edilecek.', 'log_canli_yok': 'İzlenecek canlı kanal bulunamadı. 60 saniye sonra tekrar denenecek...', 'log_hedef': 'Hedef seçildi: {drop} ({kampanya})', 'log_izleniyor': 'İzleniyor [{tip}]: {kanal}', 'log_secim_degisti': 'Drop seçimi değişti; yeni hedefe geçiliyor...', 'log_sinyal_hata': 'İzleme sinyali gönderilemedi.', 'log_ilerleme': '{platform} ilerleme onayladı: {drop} ({mevcut}/{gerekli} dk)', 'log_saymiyor': '{kanal} kanalında {dakika} dakikadır {platform} ilerleme saymıyor. Başka bir kanal deneniyor...', 'log_bagli_mi': '{kanal} izleniyor ancak {platform} drop ilerlemesi saymadı. Hesabın oyuna bağlı mı ({baglanti}) kontrol et.', 'log_drop_tamam': 'DROP TAMAMLANDI (%100): {drop} ({kampanya})', 'log_sonraki': 'Sonraki drop/kampanyaya geçiliyor...', 'log_offline': '{kanal} offline oldu.', 'log_oncelikli': 'Öncelikli streamer yayına girdi: {kanal} ({kampanya})', 'log_hata': 'Hata ({sayi}/{maks}): {hata}', 'log_maks_hata': 'Maksimum hata sayısına ulaşıldı. Mining durduruluyor.', 'log_bekleme': '{saniye} saniye sonra yeniden denenecek...', 'log_dongu_bitti': 'Mining döngüsü sona erdi.', 'log_zaten': 'Mining zaten çalışıyor.', 'log_basladi': 'Mining başlatıldı.', 'log_durdu': 'Mining durduruldu.'})
METINLER["en"].update({'log_fp_yuklendi': 'Facepunch campaign database loaded: {sayi} campaigns', 'log_fp_hata': 'Facepunch campaign file read error: {hata}', 'log_fp_yok': 'facepunch_campaigns.json not found.', 'log_kick_ws': 'Kick watch session started: {kanal}', 'log_cache_yuklendi': 'Cache loaded: {sayi} campaigns', 'log_cache_yukleme_hatasi': 'Cache load error: {hata}', 'log_cache_kaydetme_hatasi': 'Cache save error: {hata}', 'log_isaretler_sifirlandi': 'Manual claim marks cleared. Refresh campaigns.', 'log_yukleme_suruyor': 'A campaign load is already running, waiting for the result...', 'log_kampanyalar_yukleniyor': 'Loading campaigns...', 'log_dashboard_bos': 'ViewerDropsDashboard returned empty (integrity check); falling back to the local Facepunch database, will retry in 10 min.', 'log_gameevent_yok': "Inventory response has no gameEventDrops field; hide claimed rewards with right click > 'Mark as claimed'.", 'log_alinanlar': '{sayi} rewards already claimed on this account. {ornek}', 'log_ornek': 'Example: {ornek}', 'log_devam_eden': '{sayi} campaigns in progress found in inventory.', 'log_kesif_basladi': 'Discovering new campaigns from live channels...', 'log_kampanya_yok': 'No campaigns found.', 'log_kampanya_sayisi': '{sayi} campaigns found.', 'log_kick_sandik_var': "You have {sayi} unopened Kick chests. Open them from the 'Chests & Rewards' window.", 'log_kick_sandik_talep': 'Claiming Kick chest reward: {drop}', 'log_kick_sandik_alindi': 'Kick chest reward claimed: {drop}', 'log_kick_sandik_alinamadi': 'Kick chest reward could not be claimed: {drop}{ek}', 'log_kick_talep': 'Claiming Kick drop: {drop} ({kampanya})', 'log_kick_talep_kisa': 'Claiming Kick drop: {drop}', 'log_kick_talep_ok': 'Kick drop claimed successfully: {drop}', 'log_kick_talep_hata': 'Kick drop could not be claimed: {drop}{ek}', 'log_talep': 'Claiming drop: {drop} ({kampanya})', 'log_talep_kisa': 'Claiming drop: {drop}', 'log_integrity': '{drop} (100% complete!) Twitch bot protection (integrity) blocks automatic claiming. Claim it manually from the inventory.', 'log_talep_ok': 'Drop claimed successfully: {drop}', 'log_talep_hata': 'Drop could not be claimed (already claimed or restricted): {drop}', 'log_kanal_cekme_hatasi': 'Live channel fetch error ({slug}): {hata}', 'log_available_hatasi': 'AvailableDrops error ({kanal}): {hata}', 'log_yeni_kampanya': 'New campaign discovered: {kampanya} (on channel {kanal})', 'log_genel_drop': "'{kampanya}' campaign marked as a general drop ({neden}).", 'log_atlanan': 'Skipped campaign: {kampanya} - {neden}', 'log_tarama': 'Channel scan: {kanal} channels scanned, {yeni} new campaigns found.', 'log_slug_yok': "No slug found for '{oyun}'.", 'log_aktif_yok': 'No active campaign to mine. Checking again in 5 minutes.', 'log_canli_yok': 'No live channel to watch. Retrying in 60 seconds...', 'log_hedef': 'Target selected: {drop} ({kampanya})', 'log_izleniyor': 'Watching [{tip}]: {kanal}', 'log_secim_degisti': 'Drop selection changed; switching to the new target...', 'log_sinyal_hata': 'Watch signal could not be sent.', 'log_ilerleme': '{platform} progress confirmed: {drop} ({mevcut}/{gerekli} min)', 'log_saymiyor': '{kanal} has not counted {platform} progress for {dakika} minutes. Trying another channel...', 'log_bagli_mi': '{kanal} is being watched but {platform} drop progress is not counted. Check whether your account is linked to the game ({baglanti}).', 'log_drop_tamam': 'DROP COMPLETED (100%): {drop} ({kampanya})', 'log_sonraki': 'Moving to the next drop/campaign...', 'log_offline': '{kanal} went offline.', 'log_oncelikli': 'Priority streamer went live: {kanal} ({kampanya})', 'log_hata': 'Error ({sayi}/{maks}): {hata}', 'log_maks_hata': 'Maximum error count reached. Stopping mining.', 'log_bekleme': 'Retrying in {saniye} seconds...', 'log_dongu_bitti': 'Mining loop ended.', 'log_zaten': 'Mining is already running.', 'log_basladi': 'Mining started.', 'log_durdu': 'Mining stopped.'})

def dil_ayarla(kod: str) -> None:
    """Aktif dili değiştirir."""
    global _aktif_dil
    if kod in METINLER:
        _aktif_dil = kod


def t(anahtar: str, **kwargs) -> str:
    """Anahtara karşılık gelen metni aktif dilde döndürür."""
    metin = METINLER.get(_aktif_dil, {}).get(anahtar)
    if metin is None:
        metin = METINLER["tr"].get(anahtar, anahtar)
    if kwargs:
        try:
            return metin.format(**kwargs)
        except (KeyError, IndexError):
            return metin
    return metin
