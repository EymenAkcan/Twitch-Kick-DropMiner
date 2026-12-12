"""Sözlük tabanlı çok dilli metin desteği (Türkçe / English)."""

DILLER: dict[str, str] = {"tr": "Türkçe", "en": "English"}

_aktif_dil: str = "tr"

METINLER: dict[str, dict[str, str]] = {
    "tr": {
        # Genel
        "uygulama_baslik": "TKdropminer v0.3",
        "tamam": "Tamam",
        "iptal": "İptal",
        "kaydet": "Kaydet",
        "uyari": "Uyarı",
        "hata": "Hata",
        "yok": "Yok",
        "ayarlar": "Ayarlar",
        "tema": "Tema",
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
        "hesaplar": "Hesaplar",
        "ayarlar_token_ipucu": "Twitch auth-token ve Kick session_token değerlerini buradan girebilirsin. Kaydettiğinde otomatik doğrulanır.",
        "ayarlar_talep_baslik": "Talep bilgisi",
        "ayarlar_talep_bilgi": "Twitch bot koruması (integrity) otomatik talebi engellerse envanter sayfası açılır; oradaki 'Talep Et' düğmesine bir kez basman yeterli. Kick'te ödül reddedilirse neden logda yazar; Rust ödülleri için hesabını kick.facepunch.com üzerinden bağlaman gerekir.",
        "talep_rehberi": "Adım Adım Talep Rehberi",
        "talep_rehberi_baslik": "Drop talep rehberi",
        "talep_rehberi_mesaj": (
            "Droplar %100 olunca otomatik talep denenir; Twitch bot koruması engellerse tek tık gerekir.\n\n"
            "TWITCH (Rust dahil):\n"
            "1) https://twitch.facepunch.com adresine gir; Steam ve Twitch hesabını bağla.\n"
            "2) https://www.twitch.tv/drops/inventory sayfasını aç.\n"
            "3) 'Talep Et' düğmesine bas; ödül birkaç dakika içinde Steam envanterine düşer.\n\n"
            "KICK:\n"
            "1) https://kick.facepunch.com adresine gir; Steam ve Kick hesabını bağla.\n"
            "2) kick.com/drops sayfasını veya ilgili kampanyayı aç.\n"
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
        "envanter": "Envanter",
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
        "kick_talep_baslatildi": "Kick dropları talep ediliyor...",
        "token_gerekli": "Twitch veya Kick token'ı gerekli. Ayarlar'dan token girip 'Kaydet' düğmesine bas.",
        "token_gerekli_tablo": "Token girilmedi. Drop kampanyaları gizlendi; Ayarlar'dan Twitch/Kick token'ı ekleyin.",
        "hesap_yeniden_baglaniyor": "Hesap değişti; yeniden bağlanıyor...",
        "kick_token_gerekli": "Kick oturum token'ı gerekli. Ayarlar'dan girip 'Kaydet' düğmesine bas.",
        "token_silme_onay": "Twitch token'ını silmek istediğine emin misin? Twitch devre dışı kalacak.",
        "kick_token_silme_onay": "Kick token'ını silmek istediğine emin misin? Kick devre dışı kalacak.",
        "token_silindi": "Twitch token silindi; Twitch devre dışı.",
        "kick_token_silindi": "Kick token silindi; Kick devre dışı.",
        "token_yok_uyari": "Hiçbir token girilmedi. Uygulama token girilene kadar drop göstermez ve madencilik yapmaz.",
        "hesap_ayarlari": "Hesap Ayarları",
        "yapistir": "Yapıştır",
        "kick_token_nasil_baslik": "Kick token nasıl alınır?",
        "kick_token_nasil_mesaj": "kick.com'a giriş yapın → F12 → Application (Uygulama) → Cookies → https://kick.com → session_token değerini kopyalayın.\n\nUygulamada Kick satırındaki 'Yapıştır' düğmesiyle ekleyip 'Bağlan'a basın.",
        # Giriş paneli
        "giris": "Giriş",
        "auth_token": "Auth Token:",
        "kick_token": "Kick Token:",
        "kick_token_bos": "Lütfen Kick oturum token'ı girin.",
        "kick_token_dogrulaniyor": "Kick token doğrulanıyor...",
        "kick_giris_basarili": "Kick girişi başarılı!",
        "kick_token_gecersiz": "Kick token geçersiz. kick.com oturum çerezini yenileyin.",
        "goster": "Göster",
        "baglan": "Bağlan",
        "bagli_degil": "Bağlı değil",
        "bagli_id": "Bağlı (ID: {id})",
        "dogrulaniyor": "Doğrulanıyor...",
        "giris_basarisiz": "Giriş başarısız",
        "baglanti_hatasi": "Bağlantı hatasi",
        "token_bos": "Lütfen auth token girin.",
        "panodan_yapistir": "Panodan Yapıştır",
        "token_nasil": "Token nasıl alınır?",
        "degistir": "Değiştir",
        "hesap_girili_degil": "Hesap girili değil",
        "hesap_girili_degil_ipucu": "Token bulunamadı. '?' düğmesiyle nasıl alınacağını görebilir, token.txt dosyasına yazabilir veya TWITCH_AUTH_TOKEN ortam değişkenini ayarlayabilirsiniz.",
        "token_otomatik_bulundu": "Token otomatik bulundu ({kaynak}).",
        "token_nasil_baslik": "Auth token nasıl alınır?",
        "token_nasil_mesaj": (
            "1) Tarayıcınızda twitch.tv'ye giriş yapın\n"
            "2) F12 (Geliştirici Araçları) → Application / Depolama → Local Storage → https://www.twitch.tv\n"
            "3) 'auth-token' anahtarının değerini kopyalayın\n"
            "4) Uygulamada 'Panodan Yapıştır' düğmesine basın\n\n"
            "Alternatif otomatik bulma yolları:\n"
            "- Uygulama klasöründeki token.txt dosyasına token'ı yazın\n"
            "- TWITCH_AUTH_TOKEN ortam değişkenini ayarlayın\n"
            "- Token'ı panoya kopyalayın; uygulama açılışta panodan bulur\n\n"
            "Not: Token'ınızı kimseyle paylaşmayın."
        ),
        "twitch_token_al": "Twitch'ten Token Al",
        "twitch_ile_giris": "Twitch ile Giriş",
        "client_id": "Twitch Client ID:",
        "client_id_aciklama": "dev.twitch.tv/console/apps adresinden kendi uygulamanızı oluşturup Client ID'sini buraya girin. Twitch hesabını doğrudan bağlamak için gereklidir.",
        "client_id_gerekli": "Twitch ile giriş için önce Ayarlar'dan Twitch Client ID girmelisiniz.",
        "cihaz_kodu_baslik": "Twitch Hesabını Bağla",
        "cihaz_kodu_mesaj": "Twitch'te şu kodu girin: {kod}\n\nAdres: {adres}\n\nTarayıcı açıldı; kodu girip onaylayın. Uygulama onayı otomatik bekleyecek.",
        "cihaz_kodu_bekleniyor": "Twitch onayı bekleniyor... (kod: {kod})",
        "cihaz_giris_basarili": "Twitch hesabı bağlandı, token alındı.",
        "cihaz_giris_hata": "Twitch girişi başarısız: {hata}",
        "cihaz_kodu_alinamadi": "Twitch'ten cihaz kodu alınamadı. Client ID'yi kontrol edin.",
        "token_dogrulaniyor_log": "Token doğrulanıyor...",
        "giris_basarili_log": "Giriş başarılı! Kullanıcı ID: {id}",
        "kampanya_ag_hatasi": "Kampanyaları çekerken geçici ağ hatası oluştu: {hata}",
        "baslat_ipucu": "Mining'i başlatmak için 'Başlat' butonuna tıklayın.",
        "token_gecersiz": "Token geçersiz. Twitch'ten yeni bir auth-token alın.",
        "baglanti_hatasi_log": "Bağlantı hatası: {hata}",
        "pano_bos": "Pano boş görünüyor. Twitch token'ını kopyalayıp tekrar deneyin.",
        "token_panodan_alindi": "Auth token panodan alındı.",
        "twitch_acildi": "Twitch açıldı. Token'ı kopyaladığınızda 'Panodan Yapıştır' butonuna basın.",
        "otomatik_bekleme": "Panoda token aranıyor (30 sn)...",
        "token_bulundu_pano": "Panoda token bulundu, yapıştırıldı.",
        # Kampanya tablosu
        "drop_kampanyalari": "Drop Kampanyaları",
        "oyun": "Oyun",
        "kampanya": "Kampanya",
        "drop": "Drop",
        "ilerleme": "İlerleme",
        "durum": "Durum",
        "general_drops": "General Drops",
        "streamer_drops": "Streamer Drops",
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
        "bagli": "Bağlı",
        # İzleme durumu
        "izleme_durumu": "İzleme Durumu",
        "kanal": "Kanal:",
        "aktif_drop": "Drop:",
        # Kontroller
        "baslat": "Başlat",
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
        "drop_talep_hatasi": "Drop talep hatası: {hata}",
        "once_giris": "Önce giriş yapın.",
        "zaten_calisiyor": "Mining zaten çalışıyor.",
        # Ayarlar penceresi
        "ayarlar_baslik": "Ayarlar",
        "ayarlar_hesap": "Hesap",
        "ayarlar_gorunum": "Görünüm",
        "ayarlar_izleme": "İzleme",
        "ayarlar_genel": "Genel",
        "tema_aciklama": "Uygulama renk teması",
        "dil_aciklama": "Arayüz dili (uygulanınca arayüz yenilenir)",
        "istek_araligi_aciklama": "Twitch'e izleme sinyali gönderme sıklığı (saniye). Küçük değer daha sık istek, büyük değer daha yavaş ilerleme demektir.",
        "otomatik_baslat_aciklama": "Uygulama açılıp bağlandığında madenciliği kendiliğinden başlat",
        "otomatik_talep_aciklama": "%100 olan dropları otomatik talep et",
        "bildirim_aciklama": "Drop tamamlandığında sesli/titreşimli bildirim göster",
        "arka_plan_aciklama": "Pencere kapanınca uygulama görev çubuğu bildirim alanında (yukarı ok) çalışmaya devam eder. Simgeye tıklayarak geri açabilirsiniz.",
        "bildirimler": "Bildirimleri göster",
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
        "uygulama_baslik": "TKdropminer v0.3",
        "tamam": "OK",
        "iptal": "Cancel",
        "kaydet": "Save",
        "uyari": "Warning",
        "hata": "Error",
        "yok": "None",
        "ayarlar": "Settings",
        "tema": "Theme",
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
        "hesaplar": "Accounts",
        "ayarlar_token_ipucu": "Enter your Twitch auth-token and Kick session_token here. They are verified automatically when saved.",
        "ayarlar_talep_baslik": "Claim info",
        "ayarlar_talep_bilgi": "If Twitch bot protection (integrity) blocks automatic claiming, the inventory page opens; click 'Claim' there once. If Kick rejects a reward, the reason is shown in the log; Rust rewards require linking your account at kick.facepunch.com.",
        "talep_rehberi": "Step-by-Step Claim Guide",
        "talep_rehberi_baslik": "Drop claim guide",
        "talep_rehberi_mesaj": (
            "The app tries to claim automatically at 100%; if Twitch bot protection blocks it, one click is needed.\n\n"
            "TWITCH (including Rust):\n"
            "1) Open https://twitch.facepunch.com and link your Steam and Twitch accounts.\n"
            "2) Open https://www.twitch.tv/drops/inventory.\n"
            "3) Click 'Claim'; the reward lands in your Steam inventory within minutes.\n\n"
            "KICK:\n"
            "1) Open https://kick.facepunch.com and link your Steam and Kick accounts.\n"
            "2) Open kick.com/drops or the relevant campaign page.\n"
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
        "envanter": "Inventory",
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
        "kick_talep_baslatildi": "Claiming Kick drops...",
        "token_gerekli": "A Twitch or Kick token is required. Enter one in Settings and press 'Save'.",
        "token_gerekli_tablo": "No token entered. Drop campaigns are hidden; add a Twitch/Kick token in Settings.",
        "hesap_yeniden_baglaniyor": "Account changed; reconnecting...",
        "kick_token_gerekli": "A Kick session token is required. Enter it in Settings and press 'Save'.",
        "token_silme_onay": "Delete the Twitch token? Twitch will be disabled.",
        "kick_token_silme_onay": "Delete the Kick token? Kick will be disabled.",
        "token_silindi": "Twitch token removed; Twitch disabled.",
        "kick_token_silindi": "Kick token removed; Kick disabled.",
        "token_yok_uyari": "No token entered. Until you add one, the app shows no drops and cannot mine.",
        "hesap_ayarlari": "Account Settings",
        "yapistir": "Paste",
        "kick_token_nasil_baslik": "How to get a Kick token?",
        "kick_token_nasil_mesaj": "Log in at kick.com → F12 → Application → Cookies → https://kick.com → copy the session_token value.\n\nPaste it with the 'Paste' button on the Kick row and press 'Connect'.",
        # Login panel
        "giris": "Login",
        "auth_token": "Auth Token:",
        "kick_token": "Kick Token:",
        "kick_token_bos": "Please enter your Kick session token.",
        "kick_token_dogrulaniyor": "Verifying Kick token...",
        "kick_giris_basarili": "Kick login successful!",
        "kick_token_gecersiz": "Invalid Kick token. Refresh your kick.com session cookie.",
        "goster": "Show",
        "baglan": "Connect",
        "bagli_degil": "Not connected",
        "bagli_id": "Connected (ID: {id})",
        "dogrulaniyor": "Verifying...",
        "giris_basarisiz": "Login failed",
        "baglanti_hatasi": "Connection error",
        "token_bos": "Please enter an auth token.",
        "panodan_yapistir": "Paste from Clipboard",
        "token_nasil": "How to get a token?",
        "degistir": "Change",
        "hesap_girili_degil": "Account not logged in",
        "hesap_girili_degil_ipucu": "No token found. Use the '?' button to see how to get one, write it into token.txt, or set the TWITCH_AUTH_TOKEN environment variable.",
        "token_otomatik_bulundu": "Token found automatically ({kaynak}).",
        "token_nasil_baslik": "How to get an auth token?",
        "token_nasil_mesaj": (
            "1) Log in to twitch.tv in your browser\n"
            "2) F12 (DevTools) → Application → Local Storage → https://www.twitch.tv\n"
            "3) Copy the value of the 'auth-token' key\n"
            "4) Click 'Paste from Clipboard' in the app\n\n"
            "Other ways to auto-find it:\n"
            "- Write the token into token.txt in the app folder\n"
            "- Set the TWITCH_AUTH_TOKEN environment variable\n"
            "- Copy the token to the clipboard; the app checks it on startup\n\n"
            "Note: never share your token with anyone."
        ),
        "twitch_token_al": "Get Token from Twitch",
        "twitch_ile_giris": "Log in with Twitch",
        "client_id": "Twitch Client ID:",
        "client_id_aciklama": "Create your own app at dev.twitch.tv/console/apps and enter its Client ID here. Required to link your Twitch account directly.",
        "client_id_gerekli": "To log in with Twitch, first enter a Twitch Client ID in Settings.",
        "cihaz_kodu_baslik": "Link Twitch Account",
        "cihaz_kodu_mesaj": "Enter this code on Twitch: {kod}\n\nAddress: {adres}\n\nThe browser has been opened; enter the code and approve. The app will continue automatically.",
        "cihaz_kodu_bekleniyor": "Waiting for Twitch approval... (code: {kod})",
        "cihaz_giris_basarili": "Twitch account linked, token received.",
        "cihaz_giris_hata": "Twitch login failed: {hata}",
        "cihaz_kodu_alinamadi": "Could not get a device code from Twitch. Check the Client ID.",
        "token_dogrulaniyor_log": "Verifying token...",
        "giris_basarili_log": "Login successful! User ID: {id}",
        "kampanya_ag_hatasi": "Temporary network error while fetching campaigns: {hata}",
        "baslat_ipucu": "Click 'Start' to begin mining.",
        "token_gecersiz": "Invalid token. Get a new auth-token from Twitch.",
        "baglanti_hatasi_log": "Connection error: {hata}",
        "pano_bos": "Clipboard looks empty. Copy your Twitch token and try again.",
        "token_panodan_alindi": "Auth token pasted from clipboard.",
        "twitch_acildi": "Twitch opened. Once you copy the token, click 'Paste from Clipboard'.",
        "otomatik_bekleme": "Looking for a token in the clipboard (30s)...",
        "token_bulundu_pano": "Token found in clipboard and pasted.",
        # Campaign table
        "drop_kampanyalari": "Drop Campaigns",
        "oyun": "Game",
        "kampanya": "Campaign",
        "drop": "Drop",
        "ilerleme": "Progress",
        "durum": "Status",
        "general_drops": "General Drops",
        "streamer_drops": "Streamer Drops",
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
        "bagli": "Connected",
        # Watch status
        "izleme_durumu": "Watch Status",
        "kanal": "Channel:",
        "aktif_drop": "Drop:",
        # Controls
        "baslat": "Start",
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
        "drop_talep_hatasi": "Drop claim error: {hata}",
        "once_giris": "Please log in first.",
        "zaten_calisiyor": "Mining is already running.",
        # Settings window
        "ayarlar_baslik": "Settings",
        "ayarlar_hesap": "Account",
        "ayarlar_gorunum": "Appearance",
        "ayarlar_izleme": "Watching",
        "ayarlar_genel": "General",
        "tema_aciklama": "Application color theme",
        "dil_aciklama": "Interface language (the window refreshes when applied)",
        "istek_araligi_aciklama": "How often a watch signal is sent to Twitch (seconds). Lower means more frequent requests, higher means slower progress.",
        "otomatik_baslat_aciklama": "Start mining automatically once connected on launch",
        "otomatik_talep_aciklama": "Automatically claim drops that reach 100%",
        "bildirim_aciklama": "Show a sound/flash notification when a drop completes",
        "arka_plan_aciklama": "When the window is closed the app keeps running in the taskbar notification area (up arrow). Click the icon to reopen it.",
        "bildirimler": "Show notifications",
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


def dil_ayarla(kod: str) -> None:
    """Aktif dili değiştirir."""
    global _aktif_dil
    if kod in METINLER:
        _aktif_dil = kod


def aktif_dil() -> str:
    return _aktif_dil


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
