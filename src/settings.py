import json
import logging
from yollar import uygulama_klasoru
from typing import Any

logger = logging.getLogger("DropMiner.settings")

SETTINGS_FILE = uygulama_klasoru() / "settings.json"

# Ayar dosyası sürümü. Eski sürümlerde kapatınca arka planda çalışma varsayılan
# olarak kapalıydı; sürüm 2 ile tepside çalışma varsayılan hale geldi.
AYAR_SURUMU = 2


def sistem_dili() -> str:
    """Windows arayüz diline göre varsayılan uygulama dili (Türkçe ise 'tr')."""
    try:
        import ctypes

        langid = ctypes.windll.kernel32.GetUserDefaultUILanguage()
        if (langid & 0x3FF) == 0x1F:  # LANG_TURKISH
            return "tr"
    except Exception:  # noqa: BLE001
        pass
    return "en"


VARSAYILAN_AYARLAR: dict[str, Any] = {
    "istek_araligi_saniye": 20,
    "otomatik_baslat": True,
    "otomatik_talep": False,
    "tema": "karanlik",          # karanlik | acik | sistem
    "vurgu_rengi": "mavi",       # mavi | mor | yesil | turuncu | kirmizi
    "dil": "en",                 # tr | en
    "kapatinca_arka_planda": True,
    "pencere_boyut": "1480x780",
    "pencere_tam_ekran": True,
    "platform_filtre": "hepsi",  # hepsi | twitch | kick
    "kategoriler": ["rust"],     # izlenecek oyun slug/ad listesi (varsayilan: Rust)
}


class Ayarlar:
    """Uygulama ayarlarını settings.json üzerinden yönetir."""

    def __init__(self) -> None:
        self.istek_araligi_saniye: int = VARSAYILAN_AYARLAR["istek_araligi_saniye"]
        self.otomatik_baslat: bool = VARSAYILAN_AYARLAR["otomatik_baslat"]
        self.otomatik_talep: bool = VARSAYILAN_AYARLAR["otomatik_talep"]
        self.tema: str = VARSAYILAN_AYARLAR["tema"]
        self.vurgu_rengi: str = VARSAYILAN_AYARLAR["vurgu_rengi"]
        self.dil: str = VARSAYILAN_AYARLAR["dil"]
        self.kapatinca_arka_planda: bool = VARSAYILAN_AYARLAR["kapatinca_arka_planda"]
        self.pencere_boyut: str = VARSAYILAN_AYARLAR["pencere_boyut"]
        self.pencere_tam_ekran: bool = VARSAYILAN_AYARLAR["pencere_tam_ekran"]
        self.platform_filtre: str = VARSAYILAN_AYARLAR["platform_filtre"]
        self.kategoriler: list[str] = list(VARSAYILAN_AYARLAR["kategoriler"])
        self.yukle()

    def yukle(self) -> None:
        """settings.json dosyasından ayarları okur. Dosya yoksa veya bozuksa varsayılanları kullanır."""
        if not SETTINGS_FILE.exists():
            logger.info("settings.json bulunamadı, varsayılan ayarlar kullanılıyor.")
            # İlk çalıştırmada arayüz dili PC'nin Windows dilinden seçilir
            self.dil = sistem_dili()
            self.kaydet()
            return
        try:
            with open(SETTINGS_FILE, "r", encoding="utf-8-sig") as f:
                veri = json.load(f)
            self.istek_araligi_saniye = int(veri.get(
                "istek_araligi_saniye", VARSAYILAN_AYARLAR["istek_araligi_saniye"]
            ))
            self.otomatik_baslat = bool(veri.get(
                "otomatik_baslat", VARSAYILAN_AYARLAR["otomatik_baslat"]
            ))
            self.otomatik_talep = bool(veri.get(
                "otomatik_talep", VARSAYILAN_AYARLAR["otomatik_talep"]
            ))
            tema = str(veri.get("tema", VARSAYILAN_AYARLAR["tema"]))
            self.tema = tema if tema in ("karanlik", "acik", "sistem") else "karanlik"
            vurgu = str(veri.get("vurgu_rengi", VARSAYILAN_AYARLAR["vurgu_rengi"]))
            self.vurgu_rengi = vurgu if vurgu in ("mavi", "mor", "yesil", "turuncu", "kirmizi") else "mavi"
            dil = str(veri.get("dil", VARSAYILAN_AYARLAR["dil"]))
            self.dil = dil if dil in ("tr", "en") else VARSAYILAN_AYARLAR["dil"]
            try:
                surum = int(veri.get("surum", 1))
            except (TypeError, ValueError):
                surum = 1
            if surum < AYAR_SURUMU:
                # Eski ayar dosyası: kapatınca sistem tepsisinde çalışmayı aç
                self.kapatinca_arka_planda = True
            else:
                self.kapatinca_arka_planda = bool(veri.get(
                    "kapatinca_arka_planda", VARSAYILAN_AYARLAR["kapatinca_arka_planda"]
                ))
            boyut = str(veri.get("pencere_boyut", VARSAYILAN_AYARLAR["pencere_boyut"]))
            if "x" in boyut:
                self.pencere_boyut = boyut
            self.pencere_tam_ekran = bool(veri.get(
                "pencere_tam_ekran", VARSAYILAN_AYARLAR["pencere_tam_ekran"]
            ))
            filtre = str(veri.get("platform_filtre", VARSAYILAN_AYARLAR["platform_filtre"]))
            self.platform_filtre = filtre if filtre in ("hepsi", "twitch", "kick") else "hepsi"
            ham_kategoriler = veri.get("kategoriler", VARSAYILAN_AYARLAR["kategoriler"])
            if isinstance(ham_kategoriler, str):
                ham_kategoriler = [ham_kategoriler]
            if isinstance(ham_kategoriler, list):
                temiz = []
                for k in ham_kategoriler:
                    k = str(k).strip().lower()
                    if k and k not in temiz:
                        temiz.append(k)
                self.kategoriler = temiz or list(VARSAYILAN_AYARLAR["kategoriler"])
            else:
                self.kategoriler = list(VARSAYILAN_AYARLAR["kategoriler"])
            self.istek_araligi_saniye = max(1, min(120, self.istek_araligi_saniye))
            logger.info(
                f"Ayarlar yüklendi: aralık={self.istek_araligi_saniye}s, otomatik={self.otomatik_baslat}, "
                f"tema={self.tema}, dil={self.dil}"
            )
        except (json.JSONDecodeError, OSError, ValueError) as e:
            logger.error(f"settings.json okunurken hata: {e}. Varsayılanlar kullanılıyor.")
            self.istek_araligi_saniye = VARSAYILAN_AYARLAR["istek_araligi_saniye"]
            self.otomatik_baslat = VARSAYILAN_AYARLAR["otomatik_baslat"]
            self.otomatik_talep = VARSAYILAN_AYARLAR["otomatik_talep"]
            self.tema = VARSAYILAN_AYARLAR["tema"]
            self.dil = VARSAYILAN_AYARLAR["dil"]
            self.kaydet()

    def kaydet(self) -> None:
        """Mevcut ayarları settings.json dosyasına yazar."""
        try:
            veri = {
                "surum": AYAR_SURUMU,
                "istek_araligi_saniye": self.istek_araligi_saniye,
                "otomatik_baslat": self.otomatik_baslat,
                "otomatik_talep": self.otomatik_talep,
                "tema": self.tema,
                "vurgu_rengi": self.vurgu_rengi,
                "dil": self.dil,
                "kapatinca_arka_planda": self.kapatinca_arka_planda,
                "pencere_boyut": self.pencere_boyut,
                "pencere_tam_ekran": self.pencere_tam_ekran,
                "platform_filtre": self.platform_filtre,
                "kategoriler": self.kategoriler,
            }
            with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
                json.dump(veri, f, indent=2, ensure_ascii=False)
            logger.info("Ayarlar kaydedildi.")
        except OSError as e:
            logger.error(f"settings.json yazılırken hata: {e}")
