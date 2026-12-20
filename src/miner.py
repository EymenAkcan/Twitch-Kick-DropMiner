import asyncio
import json
import random
import re
import sys
import time
import logging
from datetime import datetime, timezone
from typing import Any, Optional, Callable, TYPE_CHECKING
from dataclasses import dataclass, field
from pathlib import Path
from yollar import uygulama_klasoru

from api import TwitchAPI
from dil import t

if TYPE_CHECKING:
    from kick_api import KickAPI

_UUID_RE = re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}")


def kategori_anahtari(kampanya: "KampanyaOzet") -> str:
    """Kampanyanın kategori anahtarını (oyun adı, yoksa slug) döndürür."""
    ad = (kampanya.oyun_adi or "").strip().lower()
    if ad:
        return ad
    return (kampanya.oyun_slug or "").strip().lower()


def kategori_uygun(kampanya: "KampanyaOzet", kategoriler: set[str]) -> bool:
    """Kampanyanın oyunu seçili kategorilerden biri mi?

    Oyun adı önceliklidir; slug yalnızca gerçek bir slug ise (eski hatalı
    "rust" varsayılanı değilse) dikkate alınır. Böylece "World of Warcraft"
    gibi kampanyalar Rust seçiliyken listeye sızmaz.
    """
    if not kategoriler:
        return True
    # Kick sandık görevleri oyuna bağlı değildir; her zaman gösterilir.
    if kampanya.platform == "kick" and kampanya.oyun_slug == "kick-odulleri":
        return True
    ad = (kampanya.oyun_adi or "").strip().lower()
    slug = (kampanya.oyun_slug or "").strip().lower()
    for anahtar in kategoriler:
        anahtar = (anahtar or "").strip().lower()
        if not anahtar:
            continue
        if ad:
            # Oyun adı varsa yalnızca ad eşleşir. Eski sürümlerin her oyuna
            # yazdığı hatalı "rust" slug'ı böylece listeye sızamaz.
            if ad == anahtar or ad.startswith(anahtar + " "):
                return True
        elif slug == anahtar:
            return True
    return False

logger = logging.getLogger("DropMiner.miner")


@dataclass
class DropBilgisi:
    """Bir drop hakkındaki bilgileri tutar."""
    drop_id: str
    drop_adi: str
    kampanya_adi: str
    oyun_adi: str
    gereken_dakika: int
    mevcut_dakika: int
    talep_edilebilir: bool
    talep_id: Optional[str]
    talep_edildi: bool
    izlenen_saniye: int = 0
    benefit_idleri: list = field(default_factory=list)
    platform: str = "twitch"

    @property
    def ilerleme_yuzdesi(self) -> float:
        if self.gereken_dakika <= 0:
            return 0.0
        return min(100.0, (self.mevcut_dakika / self.gereken_dakika) * 100.0)

    @property
    def resmi_yuzde(self) -> int:
        if self.gereken_dakika <= 0:
            return 0
        return min(100, int((self.mevcut_dakika / self.gereken_dakika) * 100))

    @property
    def ilerleme_metni(self) -> str:
        if self.tamamlandi:
            return f"%100 ({self.gereken_dakika}/{self.gereken_dakika} dk)"
        return f"%{self.resmi_yuzde} ({self.mevcut_dakika}/{self.gereken_dakika} dk)"

    @property
    def tamamlandi(self) -> bool:
        return self.gereken_dakika > 0 and self.mevcut_dakika >= self.gereken_dakika


@dataclass
class KanalBilgisi:
    """Canlı bir kanal hakkında bilgi tutar."""
    kanal_id: str
    kanal_login: str
    kanal_adi: str
    broadcast_id: str
    oyun_adi: str
    oyun_id: str
    izleyici_sayisi: int
    canli: bool = True
    platform: str = "twitch"


@dataclass
class KampanyaOzet:
    """Kampanya özet bilgisi."""
    kampanya_id: str
    kampanya_adi: str
    oyun_adi: str
    oyun_slug: str
    oyun_id: str
    baslangic: str
    bitis: str
    droplar: list[DropBilgisi] = field(default_factory=list)
    hesap_bagli: bool = False
    kaynak_kanal_id: str = ""
    kaynak_kanal_login: str = ""
    kaynak_kanal_adi: str = ""
    streamer_drop: bool = False
    izinli_kanallar: list[dict[str, str]] = field(default_factory=list)
    platform: str = "twitch"
    # twitch.facepunch.com HTML'inden üretilen geçici kayıt (gerçek drop id'si yok)
    sentetik: bool = False

    @property
    def baslangic_dt(self) -> Optional[datetime]:
        """Kampanya başlangıç zamanı (UTC) veya ayrıştırılamıyorsa None."""
        if not self.baslangic:
            return None
        try:
            bas = datetime.fromisoformat(str(self.baslangic).replace("Z", "+00:00"))
        except ValueError:
            return None
        if bas.tzinfo is None:
            bas = bas.replace(tzinfo=timezone.utc)
        return bas

    @property
    def kilitli(self) -> bool:
        """Kampanya henüz başlamadı mı? (başlangıç tarihi gelecekteyse kilitli)"""
        bas = self.baslangic_dt
        return bas is not None and bas > datetime.now(timezone.utc)

    @property
    def kilit_kalan_saniye(self) -> Optional[float]:
        """Kilitli kampanyanın açılışına kalan saniye; açık veya tarihsizse None."""
        bas = self.baslangic_dt
        if bas is None:
            return None
        kalan = (bas - datetime.now(timezone.utc)).total_seconds()
        return kalan if kalan > 0 else None

    @property
    def tamamlanmamis_droplar(self) -> list[DropBilgisi]:
        return [
            d for d in self.droplar
            if not d.talep_edildi and not d.tamamlandi and d.gereken_dakika > 0
        ]

    @property
    def en_yuksek_ilerleme(self) -> float:
        droplar = self.tamamlanmamis_droplar
        if not droplar:
            return 0.0
        return max(d.ilerleme_yuzdesi for d in droplar)

    @property
    def hedef_drop(self) -> Optional[DropBilgisi]:
        if self.kilitli:
            return None
        droplar = self.tamamlanmamis_droplar
        if not droplar:
            return None
        # Aynı yüzdede en kısa süreli drop önce gelsin (60 dk -> 120 dk -> 180 dk ...)
        return max(droplar, key=lambda d: (d.ilerleme_yuzdesi, -d.gereken_dakika))


class DropMiner:
    """Drop mining arka plan döngüsünü yönetir."""

    def __init__(
        self,
        api: Optional[TwitchAPI],
        istek_araligi: int = 20,
        otomatik_talep: bool = True,
        kick_api: "Optional[KickAPI]" = None,
        log_callback: Optional[Callable[[str], None]] = None,
        ilerleme_callback: Optional[Callable[[float, str], None]] = None,
        kanal_callback: Optional[Callable[[str], None]] = None,
        kampanya_callback: Optional[Callable[[list[KampanyaOzet]], None]] = None,
    ) -> None:
        self.api = api
        self.kick_api = kick_api
        self.istek_araligi = max(1, istek_araligi)
        self.otomatik_talep = otomatik_talep
        self.hedef_platform = "hepsi"
        self._calisma_durumu = False
        self._gorev: Optional[asyncio.Task[None]] = None
        self._log_cb = log_callback
        self._ilerleme_cb = ilerleme_callback
        self._kanal_cb = kanal_callback
        self._kampanya_cb = kampanya_callback
        self.kampanyalar: list[KampanyaOzet] = []
        self.izlenen_kanal: Optional[KanalBilgisi] = None
        self.aktif_drop: Optional[DropBilgisi] = None
        self.bildirilen_kesif_ids: set[str] = set()
        self.alinan_benefit_idleri: set[str] = set()
        self.alinan_isimler: set[str] = set()
        self.aktif_kampanya_id: Optional[str] = None
        self.tur_override: dict[str, str] = {}
        self.kara_liste: dict[str, float] = {}
        self.canli_durum: dict[str, tuple[bool, float]] = {}
        self.manuel_alinanlar: set[str] = set()
        self._yukleme_kilidi = asyncio.Lock()
        self._son_tarama = 0.0
        # İzleme sırasında kampanya listesini sessizce yenileme aralığı (saniye).
        self._kampanya_yenileme_araligi = 300.0
        self._dashboard_atla_bitis = 0.0
        self._dashboard_bos_loglandi = False
        self._son_alinan_sayi = -1
        self._son_facepunch_sayi = -1
        self._son_sandik_sayisi: Optional[int] = None
        self._son_gorev_zamani = 0.0
        self._son_gorevler: list[dict] = []
        self._kick_genel_kanal: Optional["KanalBilgisi"] = None
        self._kick_genel_kanal_bitis = 0.0
        self._kick_ws_gorevi: Optional[asyncio.Task[None]] = None
        self._kick_ws_anahtar: tuple[str, str, str] = ("", "", "")
        self._cache_dosyasi = uygulama_klasoru() / "kampanya_cache.json"
        self._cache_yukle()
        # Kategori filtresi (oyun slug/ad, kucuk harf). Bos ise tum kategoriler.
        self.kategoriler: set[str] = {"rust"}
        # Kullanicinin listeden sectigi drop id'leri (oncelikli izleme)
        self.secili_drop_idleri: list[str] = []
        # Aynı drop için görülen en yüksek dakika; yenilemelerde geri düşmesini önler.
        self._en_yuksek_ilerleme: dict[str, int] = {}
        self._hedef_degisti = False
        # Integrity nedeniyle talep edilemeyen droplar icin tarayici bir kez acilir
        self._talep_engel: dict[str, float] = {}
        self._talep_engel_bildirildi: set[str] = set()

    def kategori_uygun(self, kampanya: "KampanyaOzet") -> bool:
        """Kampanyanin oyunu secili kategorilerden biri mi?"""
        return kategori_uygun(kampanya, self.kategoriler)

    def hedef_drop_al(self, kampanya: "KampanyaOzet") -> Optional[DropBilgisi]:
        """Kampanya icin izlenecek drop'u dondurur; kullanici secimi varsa ona oncelik verir."""
        if kampanya.kilitli or kampanya.sentetik:
            return None
        adaylar = kampanya.tamamlanmamis_droplar
        if not adaylar:
            return None
        for drop in adaylar:
            if drop.drop_id in self.secili_drop_idleri:
                return drop
        return max(adaylar, key=lambda d: (d.ilerleme_yuzdesi, -d.gereken_dakika))

    def drop_bul(self, drop_id: str) -> Optional[DropBilgisi]:
        """Tüm kampanyalar içinde drop_id ile eşleşen drop'u bulur."""
        for kamp in self.kampanyalar:
            for d in kamp.droplar:
                if d.drop_id == drop_id:
                    return d
        return None

    def _cache_veri_okuma(self) -> dict:
        """Önbellek dosyasını okur ve veri sözlüğü döndürür."""
        if self._cache_dosyasi.exists():
            try:
                with open(self._cache_dosyasi, "r", encoding="utf-8") as f:
                    return json.load(f)
            except Exception:
                return {}
        return {}

    def _facepunch_kampanyalari_yukle(self) -> list[dict]:
        """Yerel facepunch_campaigns.json dosyasından kampanya verilerini yükler."""
        # PyInstaller onefile modda __file__ geçici klasörü gösterir, bu yüzden
        # hem uygulama klasörünü hem de exe ile gelen veriyi kontrol ediyoruz.
        aday_yollar = []
        if getattr(sys, "frozen", False):
            # Kullanıcı exe yanındaki dosyayı güncelleyebilsin diye önce o kontrol edilir
            aday_yollar.append(Path(sys.executable).parent / "facepunch_campaigns.json")
            meipass = getattr(sys, "_MEIPASS", None)
            if meipass:
                aday_yollar.append(Path(meipass) / "facepunch_campaigns.json")
        aday_yollar.append(Path(__file__).parent / "facepunch_campaigns.json")
        aday_yollar.append(Path.cwd() / "facepunch_campaigns.json")
        for dosya in aday_yollar:
            if not dosya.exists():
                continue
            try:
                with open(dosya, "r", encoding="utf-8") as f:
                    veri = json.load(f)
                kampanyalar = veri.get("campaigns") or []
                if len(kampanyalar) != self._son_facepunch_sayi:
                    self._log(t("log_fp_yuklendi", sayi=len(kampanyalar)))
                    self._son_facepunch_sayi = len(kampanyalar)
                return [k for k in kampanyalar if isinstance(k, dict)]
            except Exception as e:
                self._log(t("log_fp_hata", hata=e))
                return []
        self._log(t("log_fp_yok"))
        return []

    def _facepunch_verisi_normalize(self, kampanyalar: list[dict]) -> list[dict]:
        """Yerel facepunch_campaigns.json verisini API formatına (camelCase) normalize eder."""
        normalized = []
        for kamp in kampanyalar:
            # campaign_id -> id
            if "campaign_id" in kamp:
                kamp["id"] = kamp["campaign_id"]
            # time_based_drops -> timeBasedDrops
            if "time_based_drops" in kamp:
                kamp["timeBasedDrops"] = []
                for d in kamp["time_based_drops"]:
                    normalized_drop = {
                        "id": d.get("drop_id", ""),
                        "name": d.get("name", ""),
                        "requiredMinutesWatched": d.get("required_minutes", 0),
                        "requiredSubs": d.get("required_subs", 0),
                        "benefitEdges": [],
                    }
                    if "benefit_id" in d and "benefit_name" in d:
                        benefit_edges = [{
                            "benefit": {
                                "id": d["benefit_id"],
                                "name": d["benefit_name"],
                                "distributionType": "DIRECT_ENTITLEMENT"
                            },
                            "entitlementLimit": 1,
                        }]
                        normalized_drop["benefitEdges"] = benefit_edges
                    kamp["timeBasedDrops"].append(normalized_drop)
            
            # allow_channels -> allow.channels
            if "allow_channels" in kamp:
                kamp["allow"] = {"channels": []}
                for ch in kamp["allow_channels"]:
                    kamp["allow"]["channels"].append({
                        "id": ch.get("id", ""),
                        "name": ch.get("name", ""),
                        "displayName": ch.get("display_name", ch.get("name", ""))
                    })
            
            # start_at / end_at -> startAt / endAt
            if "start_at" in kamp and "startAt" not in kamp:
                kamp["startAt"] = kamp["start_at"]
            if "end_at" in kamp and "endAt" not in kamp:
                kamp["endAt"] = kamp["end_at"]

            # game object
            if "game" in kamp and isinstance(kamp["game"], str):
                kamp["game"] = {"name": kamp["game"], "displayName": kamp["game"], "id": kamp.get("game_id", ""), "slug": kamp.get("slug") or ""}
            
            normalized.append(kamp)
        return normalized

    def kick_bagla(self, kick_api: "Optional[KickAPI]") -> None:
        """Kick oturumunu bağlar veya kaldırır (None)."""
        self.kick_api = kick_api

    def _kick_ws_durdur(self) -> None:
        """Kick izleme websocket görevini durdurur."""
        gorev = self._kick_ws_gorevi
        self._kick_ws_gorevi = None
        self._kick_ws_anahtar = ("", "", "")
        if gorev is not None and not gorev.done():
            gorev.cancel()

    async def _kick_ws_baslat(self, kanal: KanalBilgisi) -> bool:
        """Kick izleme websocket'ini (yeniden) başlatır."""
        if self.kick_api is None:
            return False
        bilgi = await self.kick_api.izleme_bilgisi(kanal.kanal_login)
        yayin_uuid = str((bilgi or {}).get("livestream_id") or "")
        if not yayin_uuid:
            # Farklı kanala geçildiyse eski kanalın oturumu arkada kalmasın
            if self._kick_ws_anahtar[0] != str(kanal.kanal_id):
                self._kick_ws_durdur()
            return False
        # Gerçek oynatıcı gibi üç kimlik de gönderilir: sayısal yayın id'si
        # livestream_id, yayının UUID'si vod_id alanında.
        yayin_id = str(kanal.broadcast_id or yayin_uuid)
        anahtar = (str(kanal.kanal_id), yayin_id, yayin_uuid)
        if (
            self._kick_ws_gorevi is not None
            and not self._kick_ws_gorevi.done()
            and self._kick_ws_anahtar == anahtar
        ):
            return True
        onceki = self._kick_ws_anahtar
        self._kick_ws_durdur()
        self._kick_ws_anahtar = anahtar
        self._kick_ws_gorevi = asyncio.create_task(
            self.kick_api.izleme_oturumu(*anahtar)
        )
        # Aynı hedef için yeniden başlatmalarda log'u tekrarlama
        if onceki != anahtar:
            self._log(t("log_kick_ws", kanal=kanal.kanal_adi))
        return True

    async def _kick_kampanyalari_ekle(
        self,
        sonuclar: list["KampanyaOzet"],
        bilinen_ids: set[str],
        eski_hafiza: Optional[dict[str, "DropBilgisi"]] = None,
    ) -> None:
        """Kick hesabı bağlıysa kampanyalarını ve ilerlemelerini listeye ekler."""
        if self.kick_api is None:
            return
        try:
            kampanyalar = await self.kick_api.hepsini_getir()
        except Exception as e:
            logger.warning(f"Kick kampanyalari alinamadi: {e}")
            return

        simdi = datetime.now(timezone.utc)
        for ham in kampanyalar:
            kampanya_id = str(ham.get("id") or "")
            if not kampanya_id or kampanya_id in bilinen_ids:
                continue

            bitis = str(ham.get("end_at") or "")
            if bitis:
                try:
                    if datetime.fromisoformat(bitis.replace("Z", "+00:00")) < simdi:
                        continue
                except ValueError:
                    pass

            oduller = [r for r in (ham.get("rewards") or []) if int(r.get("required_minutes") or 0) > 0]
            if not oduller:
                continue

            oyun_adi = ham.get("game") or "Kick"
            oyun_slug = str(ham.get("game_slug") or "").strip().lower()
            rust_mu = "rust" in oyun_adi.lower()
            if rust_mu and not oyun_slug:
                oyun_slug = "rust"
            ozet = KampanyaOzet(
                kampanya_id=kampanya_id,
                kampanya_adi=str(ham.get("name") or "Kick Campaign"),
                oyun_adi=oyun_adi,
                oyun_slug=oyun_slug,
                oyun_id="263490" if rust_mu else "",
                baslangic=str(ham.get("start_at") or ""),
                bitis=bitis,
                hesap_bagli=True,
                platform="kick",
            )

            for ch in ham.get("channels") or []:
                login = str(ch.get("login") or "")
                if not login:
                    continue
                ozet.izinli_kanallar.append({
                    "id": str(ch.get("id") or ""),
                    "login": login,
                    "name": str(ch.get("name") or login),
                })
                if not ozet.kaynak_kanal_login:
                    ozet.kaynak_kanal_id = str(ch.get("id") or "")
                    ozet.kaynak_kanal_login = login
                    ozet.kaynak_kanal_adi = str(ch.get("name") or login)
            ozet.streamer_drop = bool(ozet.izinli_kanallar)

            ilerleme = int(ham.get("progress_units") or 0)
            for odul in oduller:
                gereken = int(odul.get("required_minutes") or 0)
                drop = DropBilgisi(
                    drop_id=str(odul.get("id") or ""),
                    drop_adi=str(odul.get("name") or "Kick Drop"),
                    kampanya_adi=ozet.kampanya_adi,
                    oyun_adi=oyun_adi,
                    gereken_dakika=gereken,
                    mevcut_dakika=min(ilerleme, gereken),
                    talep_edilebilir=bool(not odul.get("claimed") and ilerleme >= gereken),
                    talep_id=str(odul.get("id") or ""),
                    talep_edildi=bool(odul.get("claimed")),
                    platform="kick",
                )
                if eski_hafiza:
                    eski = eski_hafiza.get(drop.drop_id)
                    if eski and eski.mevcut_dakika > drop.mevcut_dakika:
                        drop.mevcut_dakika = min(eski.mevcut_dakika, gereken) if gereken > 0 else eski.mevcut_dakika
                ozet.droplar.append(drop)

            sonuclar.append(ozet)
            bilinen_ids.add(kampanya_id)

        # Kick görevleri / sandık ilerlemeleri (alınmış olanlar gösterilmez)
        if time.monotonic() - self._son_gorev_zamani > 20:
            try:
                self._son_gorevler = await self.kick_api.challenge_getir()
                self._son_gorev_zamani = time.monotonic()
            except Exception as e:  # noqa: BLE001
                logger.debug(f"Kick gorevleri alinamadi: {e}")

        for gorev in self._son_gorevler:
            gorev_id = str(gorev.get("id") or "")
            if not gorev_id or str(gorev.get("status") or "") == "claimed":
                continue
            kosul = gorev.get("condition") or {}
            try:
                gereken = int(kosul.get("threshold") or 0)
                ilerleme = int(kosul.get("progress") or 0)
            except (TypeError, ValueError):
                continue
            if gereken <= 0:
                continue
            kampanya_id = f"kick-gorev-{gorev_id}"
            if kampanya_id in bilinen_ids:
                continue
            gorev_adi = str(gorev.get("name") or "Kick Görevi")
            ozet = KampanyaOzet(
                kampanya_id=kampanya_id,
                kampanya_adi=f"{gorev_adi} (Kick Sandık)",
                oyun_adi="Kick Ödülleri",
                oyun_slug="kick-odulleri",
                oyun_id="",
                baslangic="",
                bitis="",
                hesap_bagli=True,
                platform="kick",
            )
            drop = DropBilgisi(
                drop_id=f"kick-gorev-drop-{gorev_id}",
                drop_adi=gorev_adi,
                kampanya_adi=ozet.kampanya_adi,
                oyun_adi=ozet.oyun_adi,
                gereken_dakika=gereken,
                mevcut_dakika=min(ilerleme, gereken),
                talep_edilebilir=ilerleme >= gereken,
                talep_id=gorev_id,
                talep_edildi=False,
                platform="kick",
            )
            ozet.droplar.append(drop)
            sonuclar.append(ozet)
            bilinen_ids.add(kampanya_id)

    def _cache_yukle(self) -> None:
        """Yerel önbellekten kampanya verilerini yükler."""
        if self._cache_dosyasi.exists():
            try:
                with open(self._cache_dosyasi, "r", encoding="utf-8") as f:
                    cache_veri = json.load(f)
                if int(cache_veri.get("surum") or 1) < 2:
                    # Sürüm 1'de drop ilerlemesi gereken dakikanın çok üzerine çıkabiliyordu
                    # (ör. 1278/180) ve bu değer her yeniden açılışta geri yükleniyordu.
                    # Şüpheli ilerlemeler temizlenir; gerçek değer sunucudan saniyeler
                    # içinde yeniden gelir. Alınmış ödül işaretleri korunur.
                    for _k in cache_veri.get("kampanyalar", []) or []:
                        for _d in _k.get("droplar", []) or []:
                            if not _d.get("talep_edildi"):
                                _d["mevcut_dakika"] = 0
                                _d["talep_edilebilir"] = False
                                _d["izlenen_saniye"] = 0
                    cache_veri["surum"] = 2
                    try:
                        with open(self._cache_dosyasi, "w", encoding="utf-8") as f:
                            json.dump(cache_veri, f, indent=2, ensure_ascii=False)
                    except Exception as e:  # noqa: BLE001
                        logger.debug(f"Onbellek surum yukseltme yazilamadi: {e}")
                self.bildirilen_kesif_ids = set(cache_veri.get("kesif_ids", []))
                self.alinan_benefit_idleri = set(cache_veri.get("alinan_benefit_idleri", []))
                self.alinan_isimler = set(cache_veri.get("alinan_isimler", []))
                self.manuel_alinanlar = set(cache_veri.get("manuel_alinanlar", []))
                self.tur_override = dict(cache_veri.get("tur_override", {}))
                self._log(t("log_cache_yuklendi", sayi=len(cache_veri.get('kampanyalar', []))))
            except Exception as e:
                self._log(t("log_cache_yukleme_hatasi", hata=e))

    @staticmethod
    def _cache_platform_tahmin(k: dict) -> str:
        """Önbellek kaydının platformunu döndürür (eski kayıtlarda id/slug'dan çıkarır)."""
        plat = k.get("platform")
        if plat in ("twitch", "kick"):
            return plat
        kid = str(k.get("kampanya_id") or "")
        if (
            kid.startswith("kick-gorev-")
            or k.get("oyun_slug") == "kick-odulleri"
            or (not k.get("oyun_id") and bool(re.match(r"^01[A-Z0-9]{24}$", kid)))
        ):
            return "kick"
        return "twitch"

    def _cache_kaydet(self) -> None:
        """Mevcut kampanyaları yerel önbelleğe kaydeder."""
        try:
            mevcut_cache = self._cache_veri_okuma()
            diger_kampanyalar: list[dict] = []
            if self.hedef_platform in ("twitch", "kick"):
                for ek in mevcut_cache.get("kampanyalar", []):
                    if isinstance(ek, dict) and self._cache_platform_tahmin(ek) != self.hedef_platform:
                        if "platform" not in ek:
                            ek = dict(ek)
                            ek["platform"] = self._cache_platform_tahmin(ek)
                        diger_kampanyalar.append(ek)

            kendi_kampanyalar = [
                k for k in self.kampanyalar
                if self.hedef_platform == "hepsi" or k.platform == self.hedef_platform
            ]
            cache_veri = {
                "surum": 2,
                "kesif_ids": sorted(set(mevcut_cache.get("kesif_ids", [])) | self.bildirilen_kesif_ids),
                "alinan_benefit_idleri": sorted(
                    set(mevcut_cache.get("alinan_benefit_idleri", [])) | self.alinan_benefit_idleri
                ),
                "alinan_isimler": sorted(
                    set(mevcut_cache.get("alinan_isimler", [])) | self.alinan_isimler
                ),
                # Twitch ve Kick miner'ları aynı dosyayı paylaşır; diğer platformun
                # elle işaretlemeleri ezilmesin diye diskteki kayıtlarla birleştirilir.
                "manuel_alinanlar": sorted(
                    set(mevcut_cache.get("manuel_alinanlar", [])) | self.manuel_alinanlar
                ),
                "tur_override": {
                    **{
                        str(k): str(v)
                        for k, v in (mevcut_cache.get("tur_override") or {}).items()
                        if isinstance(k, str) and v in ("genel", "streamer")
                    },
                    **self.tur_override,
                },
                "kampanyalar": diger_kampanyalar + [
                    {
                        "kampanya_id": k.kampanya_id,
                        "kampanya_adi": k.kampanya_adi,
                        "oyun_adi": k.oyun_adi,
                        "oyun_slug": k.oyun_slug,
                        "oyun_id": k.oyun_id,
                        "baslangic": k.baslangic,
                        "bitis": k.bitis,
                        "hesap_bagli": k.hesap_bagli,
                        "streamer_drop": k.streamer_drop,
                        "kaynak_kanal_id": k.kaynak_kanal_id,
                        "kaynak_kanal_login": k.kaynak_kanal_login,
                        "kaynak_kanal_adi": k.kaynak_kanal_adi,
                        "izinli_kanallar": k.izinli_kanallar,
                        "platform": k.platform,
                        "sentetik": k.sentetik,
                        "droplar": [
                            {
                                "drop_id": d.drop_id,
                                "drop_adi": d.drop_adi,
                                "kampanya_adi": d.kampanya_adi,
                                "oyun_adi": d.oyun_adi,
                                "gereken_dakika": d.gereken_dakika,
                                "mevcut_dakika": d.mevcut_dakika,
                                "talep_edilebilir": d.talep_edilebilir,
                                "talep_id": d.talep_id,
                                "talep_edildi": d.talep_edildi,
                                "izlenen_saniye": d.izlenen_saniye,
                                "benefit_idleri": d.benefit_idleri,
                                "platform": d.platform,
                            }
                            for d in k.droplar
                        ],
                    }
                    for k in kendi_kampanyalar
                ],
            }
            with open(self._cache_dosyasi, "w", encoding="utf-8") as f:
                json.dump(cache_veri, f, indent=2, ensure_ascii=False)
        except Exception as e:
            self._log(t("log_cache_kaydetme_hatasi", hata=e))

    def _cache_kampanyalari_olustur(self, cache_kampanyalar: list[dict]) -> list[KampanyaOzet]:
        """Önbellek verisinden KampanyaOzet nesneleri oluşturur."""
        sonuclar = []
        for k in cache_kampanyalar:
            plat = self._cache_platform_tahmin(k)
            ozet = KampanyaOzet(
                kampanya_id=k["kampanya_id"],
                kampanya_adi=k["kampanya_adi"],
                oyun_adi=k["oyun_adi"],
                oyun_slug=k["oyun_slug"],
                oyun_id=k["oyun_id"],
                baslangic=k["baslangic"],
                bitis=k["bitis"],
                hesap_bagli=k["hesap_bagli"],
                streamer_drop=k["streamer_drop"],
                kaynak_kanal_id=k["kaynak_kanal_id"],
                kaynak_kanal_login=k["kaynak_kanal_login"],
                kaynak_kanal_adi=k["kaynak_kanal_adi"],
                izinli_kanallar=k["izinli_kanallar"],
                platform=plat,
                sentetik=bool(k.get("sentetik", False)) or str(k.get("kampanya_id", "")).startswith("fp-twitch-"),
            )
            for d in k["droplar"]:
                drop = DropBilgisi(
                    drop_id=d["drop_id"],
                    drop_adi=d["drop_adi"],
                    kampanya_adi=d["kampanya_adi"],
                    oyun_adi=d["oyun_adi"],
                    gereken_dakika=d["gereken_dakika"],
                    mevcut_dakika=d["mevcut_dakika"],
                    talep_edilebilir=d["talep_edilebilir"],
                    talep_id=d["talep_id"],
                    talep_edildi=d["talep_edildi"],
                    platform=d.get("platform") or plat,
                )
                drop.izlenen_saniye = d.get("izlenen_saniye", 0)
                drop.benefit_idleri = d.get("benefit_idleri", [])
                ozet.droplar.append(drop)
            sonuclar.append(ozet)
        return sonuclar

    def _log(self, mesaj: str) -> None:
        logger.info(mesaj)
        if self._log_cb:
            self._log_cb(mesaj)

    def _ilerleme_guncelle(self, yuzde: float, metin: str) -> None:
        if self._ilerleme_cb:
            self._ilerleme_cb(yuzde, metin)

    def _kanal_guncelle(self, metin: str) -> None:
        if self._kanal_cb:
            self._kanal_cb(metin)

    def _canli_isaretle(self, kampanya_id: str, canli: bool) -> None:
        self.canli_durum[kampanya_id] = (canli, time.monotonic())

    def canli_mi(self, kampanya_id: str) -> Optional[bool]:
        """Kampanyanın izinli kanalları son 10 dk içinde kontrol edildiyse canlı/değil, yoksa None."""
        kayit = self.canli_durum.get(kampanya_id)
        if not kayit or time.monotonic() - kayit[1] > 600:
            return None
        return kayit[0]

    @staticmethod
    def _manuel_anahtar(kamp: "KampanyaOzet", drop: "DropBilgisi") -> str:
        return f"{kamp.kampanya_adi.strip().lower()}|{(kamp.kaynak_kanal_login or '').lower()}|{drop.drop_adi.strip().lower()}"

    def _alinanlari_isaretle(self, kampanyalar: list["KampanyaOzet"]) -> None:
        """Hesapta alınmış (benefit id / ödül adı) veya elle işaretlenmiş drop'ları 'alındı' yapar."""
        for k in kampanyalar:
            for d in k.droplar:
                if d.talep_edildi:
                    continue
                id_eslesti = bool(d.benefit_idleri) and all(
                    b in self.alinan_benefit_idleri for b in d.benefit_idleri
                )
                gercek_id = any(_UUID_RE.match(b) for b in d.benefit_idleri)
                # Gerçek benefit id'si olan drop'ta ad eşleşmesi yanlış gizlemeye yol açabilir; sadece id'ye güven
                isim_eslesti = (not gercek_id) and d.drop_adi.strip().lower() in self.alinan_isimler
                manuel = self._manuel_anahtar(k, d) in self.manuel_alinanlar
                if id_eslesti or isim_eslesti or manuel:
                    d.talep_edildi = True
                    d.talep_edilebilir = False

    def alindi_isaretle(self, kampanya_adi: str, kanal_login: str, drop_adi: str) -> None:
        """Elle 'alındı' işaretle; kalıcıdır ve tablodan gizler."""
        self.manuel_alinanlar.add(f"{kampanya_adi.strip().lower()}|{(kanal_login or '').lower()}|{drop_adi.strip().lower()}")
        self._alinanlari_isaretle(self.kampanyalar)
        self._cache_kaydet()
        if self._kampanya_cb:
            self._kampanya_cb(self.kampanyalar)

    def _turleri_uygula(self, kampanyalar: list["KampanyaOzet"]) -> None:
        """Elle verilen Genel/Streamer seçimlerini kampanyalara uygular."""
        for k in kampanyalar:
            tur = self.tur_override.get(k.kampanya_adi.strip().lower())
            if tur == "genel":
                k.streamer_drop = False
                k.izinli_kanallar = []
                k.kaynak_kanal_id = k.kaynak_kanal_login = k.kaynak_kanal_adi = ""
            elif tur == "streamer":
                k.streamer_drop = True

    def tur_isaretle(self, kampanya_adi: str, tur: str) -> None:
        """Kampanyayı elle 'genel' veya 'streamer' olarak işaretler (kalıcı)."""
        self.tur_override[kampanya_adi.strip().lower()] = tur
        self._turleri_uygula(self.kampanyalar)
        self._cache_kaydet()
        if self._kampanya_cb:
            self._kampanya_cb(self.kampanyalar)

    def isaretleri_sifirla(self) -> None:
        """Elle yapılan 'alındı' ve Genel/Streamer işaretlerini temizler."""
        self.manuel_alinanlar.clear()
        self.tur_override.clear()
        self._log(t("log_isaretler_sifirlandi"))
        self._cache_kaydet()

    async def kampanyalari_yukle(self, sessiz: bool = False) -> list[KampanyaOzet]:
        """Aynı anda tek yükleme çalışır; sürerken gelen çağrılar bitmesini bekler."""
        if self._yukleme_kilidi.locked():
            if not sessiz:
                self._log(t("log_yukleme_suruyor"))
            async with self._yukleme_kilidi:
                pass
            # Beklemenin ardından istenen güncel veriyi yükle (eski sonucu döndürme).
        async with self._yukleme_kilidi:
            return await self._kampanyalari_yukle_ic(sessiz)

    async def _kampanyalari_yukle_ic(self, sessiz: bool = False) -> list[KampanyaOzet]:
        """Twitch'ten kampanya ve drop bilgilerini çeker.
        Inventory + ViewerDropsDashboard + AvailableDrops ile calisir.
        Hafızadaki kampanyalar (offline olsa bile) korunur.
        Önbellek (cache) kullanarak offline yayıncılar da listelenir."""
        if not sessiz:
            self._log(t("log_kampanyalar_yukleniyor"))

        # Önbellekten kampanyaları yükle (yalnızca bu miner'ın platformuna ait olanlar)
        cache_kampanyalar = self._cache_kampanyalari_olustur(
            self._cache_veri_okuma().get("kampanyalar", [])
        )
        if self.hedef_platform in ("twitch", "kick"):
            cache_kampanyalar = [k for k in cache_kampanyalar if k.platform == self.hedef_platform]
        # Sadece ilk açılışta (liste boşken) önbellekle doldur. Her yenilemede eklemek
        # yükleme sürerken tabloda kampanyaların ikiye katlanmasına yol açıyordu.
        if not self.kampanyalar:
            self.kampanyalar = list(cache_kampanyalar)

        envanter: dict = {}
        tum_kampanyalar: list = []
        if self.api is not None:
            envanter = await self.api.envanter_getir()
            # Dashboard integrity check'e takılıyorsa her 30 sn'de tekrar denemek yerine 10 dk bekle
            if time.monotonic() >= self._dashboard_atla_bitis:
                tum_kampanyalar = await self.api.tum_kampanyalari_getir()
                if tum_kampanyalar:
                    self._dashboard_bos_loglandi = False
                else:
                    self._dashboard_atla_bitis = time.monotonic() + 600
                    if not self._dashboard_bos_loglandi:
                        self._log(t("log_dashboard_bos"))
                        self._dashboard_bos_loglandi = True

            # Yerel facepunch_campaigns.json her zaman birleştirilir (offline yayıncılar için);
            # aynı id varsa API'den gelen veri önceliklidir.
            tum_kampanyalar = list(tum_kampanyalar or [])
            api_idleri = {k.get("id") for k in tum_kampanyalar if isinstance(k, dict)}
            for k in self._facepunch_kampanyalari_yukle():
                kid = k.get("id") or k.get("campaign_id")
                if kid and kid not in api_idleri:
                    tum_kampanyalar.append(k)

            # twitch.facepunch.com sayfasındaki güncel/yaklaşan kampanyalar (kilitli olanlar
            # dahil). Twitch API'si henüz başlamamış kampanyaları döndürmez.
            try:
                fp_online = await self.api.facepunch_twitch_kampanyalari_getir()
            except Exception as e:  # noqa: BLE001
                logger.debug(f"facepunch twitch sayfa hatasi: {e}")
                fp_online = []
            for k in fp_online:
                kid = k.get("id")
                if kid and kid not in api_idleri:
                    tum_kampanyalar.append(k)
                    api_idleri.add(kid)

            # Hem API hem yerel dosyadan gelen listeyi normalize et ve None/geçersiz elemanları temizle
            tum_kampanyalar = [
                k for k in self._facepunch_verisi_normalize(tum_kampanyalar or [])
                if isinstance(k, dict) and k.get("id")
            ]

        sonuclar: list[KampanyaOzet] = []
        bilinen_ids: set[str] = set()
        envanter_ilklenen: dict[str, dict] = {}

        # Hesabın daha önce aldığı (claim edilmiş) ödüller: Inventory > gameEventDrops
        if envanter:
            olaylar = envanter.get("gameEventDrops")
            for e in olaylar or []:
                if isinstance(e, dict):
                    if e.get("id"):
                        self.alinan_benefit_idleri.add(e["id"])
                    if e.get("name"):
                        self.alinan_isimler.add(str(e["name"]).strip().lower())
            if olaylar is not None and len(olaylar) == self._son_alinan_sayi:
                pass
            elif not sessiz or olaylar is not None:
                self._son_alinan_sayi = len(olaylar) if olaylar is not None else self._son_alinan_sayi
                if olaylar is None:
                    self._log(t("log_gameevent_yok"))
                else:
                    ornek = ", ".join(str(e.get("name")) for e in olaylar[:3] if isinstance(e, dict))
                    self._log(t("log_alinanlar", sayi=len(olaylar), ornek=t("log_ornek", ornek=ornek) if ornek else ""))

        if envanter:
            ilerleyen = envanter.get("dropCampaignsInProgress") or []
            if not sessiz:
                self._log(t("log_devam_eden", sayi=len(ilerleyen)))
            for k in ilerleyen:
                envanter_ilklenen[k["id"]] = k

        # Tum kampanya ID'lerini bir set olarak topla
        tum_ids = set()
        for k in envanter_ilklenen.values():
            tum_ids.add(k["id"])
        for k in tum_kampanyalar:
            if isinstance(k, dict) and k.get("id"):
                tum_ids.add(k["id"])

        # Hafızadaki (daha önce keşfedilmiş) kampanyaları koru
        hafiza_kampanyalar: dict[str, KampanyaOzet] = {}
        for k in self.kampanyalar:
            if self.hedef_platform in ("twitch", "kick") and k.platform != self.hedef_platform:
                continue
            # Kick görevleri canlı API'den gelir; alınan/biten görev önbellekten dirilmesin.
            if k.kampanya_id.startswith("kick-gorev-") and self.kick_api is not None and self._son_gorev_zamani > 0:
                continue
            if k.kampanya_id not in tum_ids:
                hafiza_kampanyalar[k.kampanya_id] = k

        # Hafızadaki mevcut drop ilerlemelerini topla (yenilemede 2/60 olan sürenin 0/60'a düşmemesi için)
        eski_hafiza: dict[str, "DropBilgisi"] = {}
        for k in self.kampanyalar:
            for d in k.droplar:
                if d.drop_id:
                    eski_hafiza[d.drop_id] = d
                eski_hafiza[f"{k.kampanya_adi.strip().lower()}|{d.drop_adi.strip().lower()}"] = d
        if self.aktif_drop:
            if self.aktif_drop.drop_id:
                eski_hafiza[self.aktif_drop.drop_id] = self.aktif_drop
            eski_hafiza[f"{self.aktif_drop.kampanya_adi.strip().lower()}|{self.aktif_drop.drop_adi.strip().lower()}"] = self.aktif_drop
        self._eski_hafiza = eski_hafiza

        # Önce envanterden (devam eden) kampanyaları işle
        for kamp_id, kamp in envanter_ilklenen.items():
            oyun = kamp.get("game")
            if oyun is None:
                continue

            oyun_adi = oyun.get("displayName", oyun.get("name", "Bilinmiyor"))
            oyun_id = str(oyun.get("id", ""))
            oyun_slug = oyun.get("slug", "")

            bagli = True
            self_data = kamp.get("self")
            if self_data:
                bagli = self_data.get("isAccountConnected", True)

            ozet = KampanyaOzet(
                kampanya_id=kamp["id"],
                kampanya_adi=kamp.get("name", ""),
                oyun_adi=oyun_adi,
                oyun_slug=oyun_slug,
                oyun_id=oyun_id,
                baslangic=kamp.get("startAt", ""),
                bitis=kamp.get("endAt", ""),
                hesap_bagli=bagli,
            )

            allow_data = kamp.get("allow") or {}
            channels = allow_data.get("channels") or []
            if channels:
                ozet.streamer_drop = True
                for ch in channels:
                    ch_id = str(ch.get("id", ""))
                    ch_login = ch.get("name", "")
                    if ch_login:
                        ozet.izinli_kanallar.append({"id": ch_id, "login": ch_login, "name": ch_login})
                        if not ozet.kaynak_kanal_login:
                            ozet.kaynak_kanal_id = ch_id
                            ozet.kaynak_kanal_login = ch_login
                            ozet.kaynak_kanal_adi = ch_login

            drop_listesi_raw = kamp.get("timeBasedDrops") or []
            for drop_raw in drop_listesi_raw:
                self._drop_parse_et(drop_raw, ozet, oyun_adi, eski_hafiza=eski_hafiza)

            sonuclar.append(ozet)
            bilinen_ids.add(kamp["id"])

        # ViewerDropsDashboard'tan gelen (henüz izlenmemiş, offline) kampanyaları ekle
        for kamp in tum_kampanyalar:
            if not isinstance(kamp, dict):
                continue
            camp_id = kamp.get("id", "")
            if not camp_id or camp_id in bilinen_ids:
                continue

            oyun = kamp.get("game")
            if oyun is None:
                continue

            oyun_adi = oyun.get("displayName", oyun.get("name", "Bilinmiyor"))
            oyun_id = str(oyun.get("id", ""))
            oyun_slug = oyun.get("slug", "")

            bagli = True
            self_data = kamp.get("self")
            if self_data:
                bagli = self_data.get("isAccountConnected", True)

            ozet = KampanyaOzet(
                kampanya_id=camp_id,
                kampanya_adi=kamp.get("name", ""),
                oyun_adi=oyun_adi,
                oyun_slug=oyun_slug,
                oyun_id=oyun_id,
                baslangic=kamp.get("startAt", ""),
                bitis=kamp.get("endAt", ""),
                hesap_bagli=bagli,
                sentetik=str(camp_id).startswith("fp-twitch-"),
            )

            allow_data = kamp.get("allow") or {}
            channels = allow_data.get("channels") or []
            if channels:
                ozet.streamer_drop = True
                for ch in channels:
                    ch_id = str(ch.get("id", ""))
                    ch_login = ch.get("name", "")
                    if ch_login:
                        ozet.izinli_kanallar.append({"id": ch_id, "login": ch_login, "name": ch_login})
                        if not ozet.kaynak_kanal_login:
                            ozet.kaynak_kanal_id = ch_id
                            ozet.kaynak_kanal_login = ch_login
                            ozet.kaynak_kanal_adi = ch_login

            # Drop'lar henüz izlenmediği için self edge olmayabilir
            # Ama requiredMinutesWatched bilgisi varsa tabloda gösterelim
            drop_listesi_raw = kamp.get("timeBasedDrops") or []
            valid_drops = [
                d for d in drop_listesi_raw
                if d.get("requiredSubs", 0) == 0 and d.get("requiredMinutesWatched", 0) > 0
            ]
            for drop_raw in valid_drops:
                self._drop_parse_et(drop_raw, ozet, oyun_adi, eski_hafiza=eski_hafiza)

            sonuclar.append(ozet)
            bilinen_ids.add(camp_id)

        # Kick kampanyaları (Kick hesabı bağlıysa)
        await self._kick_kampanyalari_ekle(sonuclar, bilinen_ids, eski_hafiza)
        if self.kick_api is not None and not sessiz:
            await self._kick_sandik_kontrol()

        # Canli kanal taraması ile yeni streamer droplarini kesfet
        # Kanal taraması pahalı: sessiz (otomatik) yenilemelerde en fazla 5 dk'da bir yapılır.
        # Daha önce keşfedilenler hafızadan korunur; elle yenilemede her zaman taranır.
        if self.api is not None and (not sessiz or time.monotonic() - self._son_tarama >= 300):
            if not sessiz:
                self._log(t("log_kesif_basladi"))
            await self._kanallardan_kesfet(sonuclar, bilinen_ids, sessiz=sessiz)
            self._son_tarama = time.monotonic()

        # Hafızadaki (offline olsa bile) keşfedilmiş kampanyaları tabloya ekle
        for kamp_id, kamp in hafiza_kampanyalar.items():
            if kamp_id not in bilinen_ids:
                sonuclar.append(kamp)
                bilinen_ids.add(kamp_id)

        self._alinanlari_isaretle(sonuclar + list(hafiza_kampanyalar.values()))
        self._turleri_uygula(sonuclar + list(hafiza_kampanyalar.values()))

        # Aynı kampanya + yayıncı çiftini tekilleştir (tarihi dolu olan kayıt öncelikli)
        # ve süresi bitmiş kampanyaları ele.
        simdi = datetime.now(timezone.utc)
        def _kanal_seti(k: "KampanyaOzet") -> set[str]:
            kanallar = {str(c.get("login") or c.get("name") or "").lower() for c in k.izinli_kanallar}
            if k.kaynak_kanal_login:
                kanallar.add(k.kaynak_kanal_login.lower())
            kanallar.discard("")
            return kanallar

        def _kalite(k: "KampanyaOzet") -> tuple:
            # Gerçek API kaydı her zaman sentetik HTML kaydından iyidir
            return (not k.sentetik, bool(k.bitis), len(_kanal_seti(k)), k.en_yuksek_ilerleme)

        def _ad_anahtar(ad: str) -> str:
            """Aynı etkinliğin 'Twitch X' / 'X' gibi ad farklarını eşitler."""
            a = " ".join(str(ad or "").strip().lower().split())
            for onek in ("twitch ", "kick "):
                if a.startswith(onek):
                    a = a[len(onek):].strip()
                    break
            return a

        # Aynı adlı kampanyalarda yayıncı listeleri kesişiyorsa (ör. "fancyorb, ledoo" ile "ledoo")
        # aynı kampanya sayılır: tek satıra indirilir, yayıncı listeleri birleştirilir.
        gruplar: list[KampanyaOzet] = []
        for k in sonuclar:
            # Facepunch sayfası kaydı yalnızca yaklaşan etkinliği göstermek için:
            # etkinlik başladıysa gerçek API kaydı geçerlidir, sahte ilerleme satırı
            # (%0) göstermenin anlamı yok.
            if k.sentetik and k.baslangic_dt is not None and k.baslangic_dt <= simdi:
                continue
            if k.bitis:
                try:
                    bitis_dt = datetime.fromisoformat(k.bitis.replace("Z", "+00:00"))
                    # Kullanıcı offline olan streamer droplarını da görmek istediği için
                    # streamer dropları veya yakın tarihli etkinlikleri silme
                    if bitis_dt < simdi and not k.streamer_drop and (simdi - bitis_dt).total_seconds() > 86400 * 30:
                        continue
                except ValueError:
                    pass
            ad = _ad_anahtar(k.kampanya_adi)
            kanallar = _kanal_seti(k)
            hedef = None
            for g in gruplar:
                if g.platform != k.platform:
                    continue
                gk = _kanal_seti(g)
                ayni_ad = _ad_anahtar(g.kampanya_adi) == ad
                kanal_ortak = bool(kanallar & gk)
                if ayni_ad:
                    if (not kanallar and not gk) or kanal_ortak:
                        hedef = g
                        break
                elif kanallar and gk and kanal_ortak and k.streamer_drop and g.streamer_drop:
                    # Aynı yayıncıya ait streamer drop'ları, Twitch'teki kampanya adı
                    # yerel veritabanındaki adla birebir aynı olmasa da tek satırda birleştir.
                    hedef = g
                    break
            if hedef is None:
                gruplar.append(k)
                continue
            # daha iyi kaydı tut, yayıncıları birleştir
            iyi, diger = (k, hedef) if _kalite(k) > _kalite(hedef) else (hedef, k)
            mevcut_loginler = {str(c.get("login") or c.get("name") or "").lower() for c in iyi.izinli_kanallar}
            for c in diger.izinli_kanallar:
                login = str(c.get("login") or c.get("name") or "").lower()
                if login and login not in mevcut_loginler:
                    iyi.izinli_kanallar.append(c)
                    mevcut_loginler.add(login)
            gruplar[gruplar.index(hedef)] = iyi
        sonuclar = gruplar

        if not sonuclar and not sessiz:
            self._log(t("log_kampanya_yok"))

        self.kampanyalar = sonuclar

        # Aktif drop referansını yeni oluşturulan kampanya listesiyle senkronize et (dakika korunur)
        if self.aktif_drop:
            guncel_aktif = self.drop_bul(self.aktif_drop.drop_id)
            if guncel_aktif:
                if self.aktif_drop.mevcut_dakika > guncel_aktif.mevcut_dakika:
                    guncel_aktif.mevcut_dakika = self._en_yuksek_kaydet(
                        guncel_aktif.drop_id, self.aktif_drop.mevcut_dakika, guncel_aktif.gereken_dakika
                    )
                    guncel_aktif.izlenen_saniye = self.aktif_drop.izlenen_saniye
                self.aktif_drop = guncel_aktif
        if not sessiz:
            self._log(t("log_kampanya_sayisi", sayi=len(sonuclar)))
        if self._kampanya_cb:
            self._kampanya_cb(sonuclar)
        
        # Önbelleği güncelle ve kaydet
        self._cache_kaydet()
        return sonuclar

    async def hizli_envanter_guncelle(self) -> None:
        """Devam eden drop dakikalarını platformdan ve canlı drop oturumundan anında senkronize eder."""
        try:
            # 1. Öncelik: İzlenen kanalın canlı drop oturumunu anlık (0 gecikme) kontrol et (Twitch)
            if (
                self.api is not None
                and self.izlenen_kanal
                and self.izlenen_kanal.kanal_id
                and self.izlenen_kanal.platform != "kick"
            ):
                try:
                    oturum_bilgi = await self.api.drop_ilerlemesi(self.izlenen_kanal.kanal_id)
                    if oturum_bilgi and isinstance(oturum_bilgi, dict):
                        d_id = oturum_bilgi.get("dropID")
                        dakika = int(oturum_bilgi.get("currentMinutesWatched") or 0)
                        # Yalnızca gerçek drop id'siyle eşleşen oturum ilerlemesi uygulanır.
                        # Oturum değeri drop/oturum toplamı olabildiği için aktif drop'a körü
                        # körüne yazılmaz ve makul olmayan sıçramalar (ör. 4 iken 1278)
                        # envanterden doğrulanana kadar yok sayılır.
                        target_drop = self.drop_bul(d_id) if d_id else None
                        if (
                            target_drop
                            and not target_drop.talep_edildi
                            and dakika > target_drop.mevcut_dakika
                            and dakika - target_drop.mevcut_dakika <= 15
                        ):
                            target_drop.mevcut_dakika = self._en_yuksek_kaydet(
                                target_drop.drop_id, dakika, target_drop.gereken_dakika
                            )
                            target_drop.izlenen_saniye = 0
                            if target_drop.mevcut_dakika >= target_drop.gereken_dakika and target_drop.gereken_dakika > 0:
                                target_drop.talep_edilebilir = not target_drop.talep_edildi
                except Exception as e:
                    logger.debug(f"Canlı oturum kontrol hatası: {e}")

            # 2. Tüm drop kampanyalarını Twitch envanterinden hızlıca güncelle
            if self.api is not None:
                envanter = await self.api.envanter_getir()
                if envanter:
                    ilerleyen = envanter.get("dropCampaignsInProgress") or []
                    for kamp_raw in ilerleyen:
                        drops_raw = kamp_raw.get("timeBasedDrops") or []
                        for d_raw in drops_raw:
                            d_id = d_raw.get("id")
                            self_edge = d_raw.get("self")
                            if self_edge and d_id:
                                dakika = self_edge.get("currentMinutesWatched", 0)
                                is_claimed = self_edge.get("isClaimed", False)
                                drop_inst_id = self_edge.get("dropInstanceID")

                                target_drop = self.drop_bul(d_id)
                                if target_drop is None:
                                    # Sayfadan alınan kampanyanın drop id'si geçici olabilir;
                                    # kampanya + drop adıyla gerçek ilerlemeye eşle.
                                    k_adi = str(kamp_raw.get("name") or "").strip().lower()
                                    d_adi = str(d_raw.get("name") or "").strip().lower()
                                    if k_adi and d_adi:
                                        for _k in self.kampanyalar:
                                            if _k.platform != "twitch" or _k.kampanya_adi.strip().lower() != k_adi:
                                                continue
                                            for _d in _k.droplar:
                                                if _d.drop_adi.strip().lower() == d_adi:
                                                    target_drop = _d
                                                    break
                                            if target_drop is not None:
                                                break
                                if target_drop:
                                    if dakika > target_drop.mevcut_dakika:
                                        target_drop.mevcut_dakika = self._en_yuksek_kaydet(
                                            target_drop.drop_id, dakika, target_drop.gereken_dakika
                                        )
                                        target_drop.izlenen_saniye = 0
                                    if is_claimed:
                                        target_drop.talep_edildi = True
                                    if drop_inst_id:
                                        target_drop.talep_id = drop_inst_id
                                    if target_drop.mevcut_dakika >= target_drop.gereken_dakika and target_drop.gereken_dakika > 0:
                                        target_drop.talep_edilebilir = not target_drop.talep_edildi

            # 3. Kick ilerlemelerini senkronize et
            if self.kick_api is not None:
                await self._kick_ilerleme_guncelle()
        except Exception as e:
            logger.debug(f"Hızlı envanter güncelleme hatası: {e}")

    async def _kick_sandik_kontrol(self) -> None:
        """Açılmamış Kick sandığı sayısı artınca loglar."""
        if self.kick_api is None:
            return
        try:
            sandiklar = await self.kick_api.kutulu_odulleri_getir()
        except Exception as e:  # noqa: BLE001
            logger.debug(f"Kick sandik kontrolu hatasi: {e}")
            return
        sayi = len(sandiklar)
        onceki = self._son_sandik_sayisi
        self._son_sandik_sayisi = sayi
        if onceki is not None and sayi > onceki:
            self._log(t("log_kick_sandik_var", sayi=sayi))

    async def _kick_ilerleme_guncelle(self) -> None:
        """Kick drop ilerlemelerini /drops/progress'ten çekip yerel droplara işler."""
        if self.kick_api is None:
            return
        try:
            ilerlemeler = await self.kick_api.ilerleme_getir()
        except Exception as e:
            logger.debug(f"Kick ilerleme hatası: {e}")
            return
        kilitli_drop_idleri = {
            d.drop_id for k in self.kampanyalar if k.kilitli for d in k.droplar
        }
        for kamp_raw in ilerlemeler:
            ilerleme = int(kamp_raw.get("progress_units") or 0)
            for reward in kamp_raw.get("rewards") or []:
                d_id = reward.get("id")
                if not d_id:
                    continue
                target_drop = self.drop_bul(d_id)
                if not target_drop or target_drop.drop_id in kilitli_drop_idleri:
                    continue
                if ilerleme > target_drop.mevcut_dakika:
                    target_drop.mevcut_dakika = self._en_yuksek_kaydet(
                        target_drop.drop_id, ilerleme, target_drop.gereken_dakika
                    )
                    target_drop.izlenen_saniye = 0
                if reward.get("claimed"):
                    target_drop.talep_edildi = True
                    target_drop.talep_edilebilir = False
                elif target_drop.mevcut_dakika >= target_drop.gereken_dakika and target_drop.gereken_dakika > 0:
                    target_drop.talep_edilebilir = True

        # Kick sandık görevlerinin ilerlemesini yerel satırlara işle
        if time.monotonic() - self._son_gorev_zamani > 20:
            self._son_gorev_zamani = time.monotonic()
            try:
                self._son_gorevler = await self.kick_api.challenge_getir()
            except Exception as e:  # noqa: BLE001
                logger.debug(f"Kick gorev ilerlemesi alinamadi: {e}")
        for gorev in self._son_gorevler:
            gorev_id = str(gorev.get("id") or "")
            kosul = gorev.get("condition") or {}
            target_drop = self.drop_bul(f"kick-gorev-drop-{gorev_id}")
            if not target_drop:
                continue
            try:
                ilerleme = int(kosul.get("progress") or 0)
            except (TypeError, ValueError):
                continue
            target_drop.mevcut_dakika = min(ilerleme, target_drop.gereken_dakika)
            if str(gorev.get("status") or "") == "claimed":
                target_drop.talep_edildi = True
                target_drop.talep_edilebilir = False
            elif target_drop.mevcut_dakika >= target_drop.gereken_dakika > 0:
                target_drop.talep_edilebilir = True

    async def tum_droplari_talep_et(self, zorla_log: bool = False) -> None:
        """Tüm talep edilebilir durumdaki veya tamamlanmış olan drop'ları talep eder."""
        for kamp in self.kampanyalar:
            for drop in kamp.droplar:
                if (drop.talep_edilebilir or (drop.mevcut_dakika >= drop.gereken_dakika and drop.gereken_dakika > 0)) and not drop.talep_edildi:
                    if kamp.platform == "kick" or drop.platform == "kick":
                        if self.kick_api is None:
                            continue
                        if str(kamp.kampanya_id).startswith("kick-gorev-"):
                            self._log(t("log_kick_sandik_talep", drop=drop.drop_adi))
                            sonuc = await self.kick_api.challenge_talep_et(str(drop.talep_id or ""))
                            if sonuc:
                                drop.talep_edildi = True
                                drop.talep_edilebilir = False
                                self._son_gorev_zamani = 0.0
                                self._log(t("log_kick_sandik_alindi", drop=drop.drop_adi))
                            else:
                                hata = getattr(self.kick_api, "son_talep_hatasi", "")
                                ek = f" — {hata}" if hata else ""
                                self._log(t("log_kick_sandik_alinamadi", drop=drop.drop_adi, ek=ek))
                            continue
                        if zorla_log or not getattr(drop, "_integrity_loglandi", False):
                            self._log(t("log_kick_talep", drop=drop.drop_adi, kampanya=kamp.kampanya_adi))
                        sonuc = await self.kick_api.drop_talep_et(kamp.kampanya_id, drop.talep_id or drop.drop_id)
                        if sonuc:
                            drop.talep_edildi = True
                            drop.talep_edilebilir = False
                            self._log(t("log_kick_talep_ok", drop=drop.drop_adi))
                        else:
                            setattr(drop, "_integrity_loglandi", True)
                            hata = getattr(self.kick_api, "son_talep_hatasi", "")
                            ek = f" — {hata}" if hata else ""
                            self._log(t("log_kick_talep_hata", drop=drop.drop_adi, ek=ek))
                        continue

                    claim_id = drop.talep_id
                    if not claim_id and self.api is not None and self.api.kullanici_id:
                        claim_id = f"{self.api.kullanici_id}#{kamp.kampanya_id}#{drop.drop_id}"

                    if claim_id and self.api is not None:
                        # Integrity engeline takilan droplari her turda tekrar denemeyiz
                        if time.monotonic() < self._talep_engel.get(drop.drop_id, 0.0):
                            continue
                        if zorla_log or drop.drop_id not in self._talep_engel_bildirildi:
                            self._log(t("log_talep", drop=drop.drop_adi, kampanya=kamp.kampanya_adi))
                        sonuc = await self.api.drop_talep_et(claim_id)
                        if sonuc == "INTEGRITY_REQUIRED":
                            drop.talep_edilebilir = True
                            self._talep_engel[drop.drop_id] = time.monotonic() + 1800
                            if zorla_log or drop.drop_id not in self._talep_engel_bildirildi:
                                self._talep_engel_bildirildi.add(drop.drop_id)
                                self._log(t("log_integrity", drop=drop.drop_adi))
                        elif sonuc is True:
                            drop.talep_edildi = True
                            drop.talep_edilebilir = False
                            self._log(t("log_talep_ok", drop=drop.drop_adi))
                        else:
                            if zorla_log or not getattr(drop, "_integrity_loglandi", False):
                                setattr(drop, "_integrity_loglandi", True)
                                self._log(t("log_talep_hata", drop=drop.drop_adi))

    def _en_yuksek_kaydet(self, drop_id: str, dakika: int, gereken: int = 0) -> int:
        """Bir drop için görülen en yüksek dakikayı saklar ve döndürür.

        gereken verilirse değer gereken dakikayla sınırlanır ve hafızadaki
        gereken'den büyük (bozuk) kayıtlar atılır. Böylece oturum/kampanya
        toplamı gibi yanlış değerler drop'u anında %100 yapamaz.
        """
        deger = int(dakika or 0)
        if not drop_id or drop_id.startswith("kick-gorev-drop-"):
            return deger
        eski = self._en_yuksek_ilerleme.get(drop_id, 0)
        if gereken and gereken > 0:
            deger = min(deger, gereken)
            if eski > gereken:
                eski = 0
        en_yuksek = max(eski, deger)
        self._en_yuksek_ilerleme[drop_id] = en_yuksek
        return en_yuksek

    def _drop_parse_et(
        self,
        drop_raw: dict[str, Any],
        ozet: "KampanyaOzet",
        oyun_adi: str,
        eski_hafiza: Optional[dict[str, "DropBilgisi"]] = None,
    ) -> None:
        mevcut = 0
        talep_id = None
        talep_edildi = False
        talep_edilebilir = False

        self_edge = drop_raw.get("self")
        if self_edge:
            mevcut = self_edge.get("currentMinutesWatched", 0)
            talep_id = self_edge.get("dropInstanceID")
            talep_edildi = self_edge.get("isClaimed", False)

        gereken = drop_raw.get("requiredMinutesWatched", 0)

        benefits = drop_raw.get("benefitEdges") or []
        drop_adi = drop_raw.get("name", "")
        if not drop_adi and benefits:
            isimler = [b.get("benefit", {}).get("name", "") for b in benefits]
            drop_adi = ", ".join(filter(None, isimler)) or "Bilinmeyen Drop"

        drop_id = drop_raw.get("id", "")
        izlenen_saniye = 0

        # Kampanya yenilendiğinde sürenin (ör. 2/60 iken 0/60) bozulmaması için
        # API henüz ilerlemeyi yansıtmadıysa veya 0 döndürdüyse hafızadaki dakikayı koru
        if eski_hafiza:
            eski = eski_hafiza.get(drop_id) or eski_hafiza.get(f"{ozet.kampanya_adi.strip().lower()}|{drop_adi.strip().lower()}")
            if eski:
                if eski.mevcut_dakika > mevcut:
                    mevcut = min(eski.mevcut_dakika, gereken) if gereken > 0 else eski.mevcut_dakika
                    izlenen_saniye = eski.izlenen_saniye
                elif eski.mevcut_dakika == mevcut:
                    izlenen_saniye = max(izlenen_saniye, eski.izlenen_saniye)
                if eski.talep_edilebilir:
                    talep_edilebilir = True
                if eski.talep_edildi:
                    talep_edildi = True
                if not talep_id and eski.talep_id:
                    talep_id = eski.talep_id

        # Hafızadaki en yüksek dakika asla silinmez: talep bayrağı yanlışlıkla
        # işaretlense bile ilerleme bir sonraki yenilemede geri düşmez.
        mevcut = self._en_yuksek_kaydet(drop_id, mevcut, gereken)

        # Henüz başlamamış kampanyada hiçbir drop talep edilebilir/tamamlanmış sayılmaz.
        if ozet.kilitli:
            talep_edilebilir = False
        elif not talep_edildi and mevcut >= gereken and gereken > 0:
            talep_edilebilir = True

        ozet.droplar.append(DropBilgisi(
            drop_id=drop_id,
            drop_adi=drop_adi,
            kampanya_adi=ozet.kampanya_adi,
            oyun_adi=oyun_adi,
            gereken_dakika=gereken,
            mevcut_dakika=mevcut,
            talep_edilebilir=talep_edilebilir,
            talep_id=talep_id,
            talep_edildi=talep_edildi,
            izlenen_saniye=izlenen_saniye,
            benefit_idleri=[
                b.get("benefit", {}).get("id") for b in benefits
                if b.get("benefit", {}).get("id")
            ],
        ))

    async def _kanallardan_kesfet(
        self, sonuclar: list["KampanyaOzet"], bilinen_ids: set[str], sessiz: bool = False
    ) -> None:
        """Canli kanallardan AvailableDrops ile yeni kampanyalari kesfeder.
        Inventory'de gorunnmeyen streamer-specific drop'lari bu sekilde bulur."""
        oyun_sluglar: set[str] = set()
        oyun_bilgi: dict[str, tuple[str, str]] = {}
        kategoriler = {
            str(k).strip().lower()
            for k in getattr(self, "kategoriler", set())
            if str(k).strip()
        }
        if not kategoriler:
            kategoriler = {"rust"}
        for kategori in kategoriler:
            slug = kategori if " " not in kategori else ""
            if not slug:
                try:
                    slug = await self.api.oyun_slug_bul(kategori) or ""
                except Exception:
                    slug = ""
            if not slug:
                continue
            oyun_sluglar.add(slug)
            if slug == "rust":
                oyun_bilgi[slug] = ("Rust", "263490")
        for k in sonuclar:
            if k.oyun_slug:
                oyun_sluglar.add(k.oyun_slug)
                oyun_bilgi[k.oyun_slug] = (k.oyun_adi, k.oyun_id)

        if not oyun_sluglar:
            return

        taranan_kanal = 0
        bulunan_yeni = 0
        kesif_idler: set[str] = set()
        kesif_sayac: dict[str, int] = {}
        atlananlar: dict[str, str] = {}

        for slug in list(oyun_sluglar):
            try:
                kanallar = await self.api.canli_kanallar(slug, limit=60)
            except Exception as e:
                if not sessiz:
                    self._log(t("log_kanal_cekme_hatasi", slug=slug, hata=e))
                continue

            sem = asyncio.Semaphore(5)

            async def _kanal_getir(node: dict):
                broadcaster = node.get("broadcaster")
                if not broadcaster or not broadcaster.get("id"):
                    return node, None
                async with sem:
                    try:
                        return node, await self.api.kanal_droplari(str(broadcaster["id"]))
                    except Exception as e:
                        if not sessiz:
                            self._log(t("log_available_hatasi", kanal=broadcaster.get('login', ''), hata=e))
                        return node, None

            # 30 kanalı tek tek beklemek ~8 sn sürüyordu; 5'li paralel çekiyoruz
            for node, kampanyalar in await asyncio.gather(*[_kanal_getir(n) for n in kanallar]):
                if kampanyalar is None:
                    continue
                broadcaster = node["broadcaster"]
                kanal_id = str(broadcaster.get("id", ""))
                kanal_login = broadcaster.get("login", "")

                taranan_kanal += 1

                for camp in kampanyalar:
                    camp_id = camp.get("id", "")
                    if not camp_id:
                        continue

                    # Oyun bilgisi yoksa veya sub-badge / abonelik kampanyasıysa atla
                    oyun_data = camp.get("game") or {}
                    if not oyun_data or not (oyun_data.get("id") or oyun_data.get("name")):
                        atlananlar.setdefault(camp.get("name") or camp_id, "oyun bilgisi yok")
                        continue

                    time_drops = camp.get("timeBasedDrops") or []
                    valid_time_drops = [
                        d for d in time_drops
                        if d.get("requiredSubs", 0) == 0 and d.get("requiredMinutesWatched", 0) > 0
                    ]
                    if not valid_time_drops:
                        atlananlar.setdefault(camp.get("name") or camp_id, "süreye bağlı drop yok (abonelik/rozet kampanyası olabilir)")
                        continue

                    if camp_id in kesif_idler:
                        kesif_sayac[camp_id] = kesif_sayac.get(camp_id, 0) + 1

                    if camp_id in bilinen_ids:
                        for existing_k in sonuclar:
                            if existing_k.kampanya_id == camp_id:
                                if existing_k.streamer_drop and not any(x["login"] == kanal_login for x in existing_k.izinli_kanallar):
                                    existing_k.izinli_kanallar.append({
                                        "id": kanal_id,
                                        "login": kanal_login,
                                        "name": broadcaster.get("displayName", kanal_login),
                                    })
                        continue

                    camp_name = camp.get("name", "")

                    c_oyun_adi = oyun_data.get("displayName", oyun_data.get("name", ""))
                    c_oyun_id = str(oyun_data.get("id", ""))
                    c_oyun_slug = oyun_data.get("slug", slug)

                    if not c_oyun_adi:
                        if slug in oyun_bilgi:
                            c_oyun_adi, c_oyun_id = oyun_bilgi[slug]
                        else:
                            c_oyun_adi = slug

                    ozet = KampanyaOzet(
                        kampanya_id=camp_id,
                        kampanya_adi=camp_name,
                        oyun_adi=c_oyun_adi,
                        oyun_slug=c_oyun_slug,
                        oyun_id=c_oyun_id,
                        baslangic=camp.get("startAt", ""),
                        bitis=camp.get("endAt", ""),
                        hesap_bagli=True,
                        streamer_drop=True,
                        kaynak_kanal_id=kanal_id,
                        kaynak_kanal_login=kanal_login,
                        kaynak_kanal_adi=broadcaster.get("displayName", kanal_login),
                        izinli_kanallar=[{
                            "id": kanal_id,
                            "login": kanal_login,
                            "name": broadcaster.get("displayName", kanal_login),
                        }]
                    )

                    for drop_raw in valid_time_drops:
                        self._drop_parse_et(drop_raw, ozet, c_oyun_adi, eski_hafiza=getattr(self, '_eski_hafiza', None))

                    sonuclar.append(ozet)
                    bilinen_ids.add(camp_id)
                    kesif_idler.add(camp_id)
                    kesif_sayac[camp_id] = 1
                    bulunan_yeni += 1
                    if camp_id not in self.bildirilen_kesif_ids:
                        self.bildirilen_kesif_ids.add(camp_id)
                        if not sessiz:
                            self._log(t("log_yeni_kampanya", kampanya=camp_name, kanal=kanal_login))

        # Taranan kanalların neredeyse hepsinde görünen kampanya belirli yayıncılara özel değil,
        # genel drop'tur: izinli kanal listesini kaldır, herhangi bir canlı kanalda izlenebilsin.
        for k in sonuclar:
            if k.kampanya_id not in kesif_idler or not k.streamer_drop:
                continue
            sayi = kesif_sayac.get(k.kampanya_id, 0)
            dakikalar = sorted(d.gereken_dakika for d in k.droplar)
            # Genel drop'lar saat saat artan bir merdiven olur (60, 120, 180 ...)
            merdiven = (len(dakikalar) >= 4 and len(set(dakikalar)) == len(dakikalar)
                        and all(m % 60 == 0 for m in dakikalar))
            if sayi >= 4 or merdiven:
                k.streamer_drop = False
                k.izinli_kanallar = []
                k.kaynak_kanal_id = k.kaynak_kanal_login = k.kaynak_kanal_adi = ""
                if not sessiz:
                    neden = f"{sayi} kanalda göründü" if sayi >= 4 else "saat saat artan drop sırası var"
                    self._log(t("log_genel_drop", kampanya=k.kampanya_adi, neden=neden))

        if not sessiz:
            for ad, neden in atlananlar.items():
                self._log(t("log_atlanan", kampanya=ad, neden=neden))
            self._log(t("log_tarama", kanal=taranan_kanal, yeni=bulunan_yeni))

    async def _canli_kanal_bul(self, kampanya: KampanyaOzet) -> Optional[KanalBilgisi]:
        """Kampanyanın oyunu için canlı bir kanal bulur.
        Streamer drop'ları için SADECE o kampanyaya izinli olan canlı kanalları kontrol eder."""

        if kampanya.platform == "kick":
            return await self._kick_canli_kanal_bul(kampanya)

        if self.api is None:
            return None

        # 1. Streamer Drop ise: SADECE izinli kanalları denemeliyiz!
        if kampanya.streamer_drop or kampanya.izinli_kanallar or kampanya.kaynak_kanal_login:
            hedef_kanallar: list[dict[str, str]] = list(kampanya.izinli_kanallar)
            if not hedef_kanallar and kampanya.kaynak_kanal_login:
                hedef_kanallar = [{
                    "id": kampanya.kaynak_kanal_id,
                    "login": kampanya.kaynak_kanal_login,
                    "name": kampanya.kaynak_kanal_adi or kampanya.kaynak_kanal_login
                }]

            for ch in hedef_kanallar:
                ch_login = ch.get("login", "")
                ch_id = ch.get("id", "")
                ch_name = ch.get("name", ch_login)
                if not ch_login:
                    continue

                bilgi = await self.api.kanal_bilgisi(ch_login)
                if bilgi is not None and bilgi.get("stream") is not None:
                    stream_data = bilgi["stream"]
                    broadcast_settings = bilgi.get("broadcastSettings", {})
                    oyun_data = broadcast_settings.get("game") or {}
                    return KanalBilgisi(
                        kanal_id=ch_id or str(bilgi.get("id", "")),
                        kanal_login=ch_login,
                        kanal_adi=ch_name,
                        broadcast_id=str(stream_data.get("id", "")),
                        oyun_adi=oyun_data.get("displayName", oyun_data.get("name", kampanya.oyun_adi)),
                        oyun_id=str(oyun_data.get("id", kampanya.oyun_id)),
                        izleyici_sayisi=stream_data.get("viewersCount", 0),
                    )

            # İzinli kanalların HİÇBİRİ canlı değilse: Streamer drop için canlı kanal yok demektir!
            return None

        # 2. General Drops ise (ACL yok): Herhangi canlı Rust kanalını izleyebiliriz!
        slug = (kampanya.oyun_slug or "").strip()
        if not slug:
            slug_sonuc = await self.api.oyun_slug_bul(kampanya.oyun_adi)
            if slug_sonuc:
                slug = slug_sonuc
                kampanya.oyun_slug = slug
            else:
                self._log(t("log_slug_yok", oyun=kampanya.oyun_adi))
                return None

        # Drops etiketli ve filtresiz kanalları çek
        kanallar = await self.api.canli_kanallar(slug, limit=60, sadece_drops=False)
        if not kanallar:
            return None

        simdi_ts = time.monotonic()
        aday_kanallar = []
        for node in kanallar:
            broadcaster = node.get("broadcaster")
            if not broadcaster:
                continue
            kanal_login = broadcaster.get("login", "")
            if not kanal_login or self.kara_liste.get(kanal_login.lower(), 0) > simdi_ts:
                continue
            aday_kanallar.append(node)

        # General drop: Türkçe etiketli kanallar önce, her grup kendi içinde rastgele.
        turkce_kanallar = [n for n in aday_kanallar if self._twitch_turkce_mi(n)]
        diger_kanallar = [n for n in aday_kanallar if not self._twitch_turkce_mi(n)]
        random.shuffle(turkce_kanallar)
        random.shuffle(diger_kanallar)

        for node in turkce_kanallar + diger_kanallar:
            broadcaster = node.get("broadcaster")
            if not broadcaster:
                continue
            kanal_login = broadcaster.get("login", "")
            if not kanal_login:
                continue

            bilgi = await self.api.kanal_bilgisi(kanal_login)
            if bilgi is None or bilgi.get("stream") is None:
                continue

            stream_data = bilgi["stream"]
            broadcast_settings = bilgi.get("broadcastSettings", {})
            oyun_data = broadcast_settings.get("game") or {}

            return KanalBilgisi(
                kanal_id=str(broadcaster.get("id", "")),
                kanal_login=kanal_login,
                kanal_adi=broadcaster.get("displayName", kanal_login),
                broadcast_id=str(stream_data.get("id", "")),
                oyun_adi=oyun_data.get("displayName", oyun_data.get("name", kampanya.oyun_adi)),
                oyun_id=str(oyun_data.get("id", kampanya.oyun_id)),
                izleyici_sayisi=stream_data.get("viewersCount", 0),
            )

        return None

    @staticmethod
    def _twitch_turkce_mi(node: dict) -> bool:
        """Twitch kanalının etiketlerinde Türkçe işareti var mı?"""
        etiketler = list(node.get("freeformTags") or []) + list(node.get("curatedTags") or [])
        for etiket in etiketler:
            if isinstance(etiket, dict):
                ad = str(etiket.get("name") or etiket.get("id") or "")
            else:
                ad = str(etiket or "")
            ad = ad.strip().lower()
            if not ad:
                continue
            if ad in ("tr", "turkish", "türkçe", "turkce", "türkiye", "turkiye"):
                return True
            if "türk" in ad or "turk" in ad:
                return True
        return False

    @staticmethod
    def _kick_turkce_mi(kanal: dict) -> bool:
        """Kick kanalı Türkçe mi (dil veya etiketlerden)?"""
        dil = str(kanal.get("language") or "").strip().lower()
        if dil in ("tr", "turkish", "türkçe", "turkce"):
            return True
        for etiket in kanal.get("tags") or []:
            etiket = str(etiket).strip().lower()
            if etiket in ("tr", "turkish", "türkçe", "turkce"):
                return True
            if "türk" in etiket or "turk" in etiket:
                return True
        return False

    async def _kick_genel_kanal_bul(self) -> Optional[KanalBilgisi]:
        """Kick sandık görevleri için herhangi bir canlı Kick kanalı bulur."""
        if self.kick_api is None:
            return None
        if self._kick_genel_kanal is not None and time.monotonic() < self._kick_genel_kanal_bitis:
            return self._kick_genel_kanal

        gorulen: set[str] = set()
        adaylar: list[dict] = []
        for kampanya in self.kampanyalar:
            if kampanya.platform != "kick" or kampanya.oyun_slug == "kick-odulleri":
                continue
            for ch in kampanya.izinli_kanallar:
                login = str(ch.get("login") or "")
                if login and login not in gorulen:
                    gorulen.add(login)
                    adaylar.append(ch)

        en_iyi: Optional[KanalBilgisi] = None
        denenen = 0
        turkce_adaylar = [ch for ch in adaylar if self._kick_turkce_mi(ch)]
        diger_adaylar = [ch for ch in adaylar if not self._kick_turkce_mi(ch)]
        random.shuffle(turkce_adaylar)
        random.shuffle(diger_adaylar)
        adaylar = turkce_adaylar + diger_adaylar
        for ch in adaylar:
            login = str(ch.get("login") or "")
            if not login:
                continue
            if self.kara_liste.get(login.lower(), 0) > time.monotonic():
                continue
            canli = await self.kick_api.canli_kanal(login)
            denenen += 1
            if canli:
                kanal = KanalBilgisi(
                    kanal_id=str(canli.get("id") or ch.get("id") or ""),
                    kanal_login=str(canli.get("slug") or login),
                    kanal_adi=str(canli.get("name") or ch.get("name") or login),
                    broadcast_id=str(canli.get("livestream_id") or ""),
                    oyun_adi=str(canli.get("category") or "Kick"),
                    oyun_id="",
                    izleyici_sayisi=int(canli.get("viewer_count") or 0),
                    platform="kick",
                )
                if self._kick_turkce_mi(canli):
                    en_iyi = kanal
                    break
                if en_iyi is None:
                    en_iyi = kanal
            if denenen >= 100:
                break

        if en_iyi is None:
            # Kampanya kanalları canlı değilse kategori yayınlarına düş: sandık
            # ilerlemesi herhangi bir Kick yayınında sayılır.
            for slug in sorted({str(s).strip().lower() for s in (self.kategoriler or {"rust"}) if str(s).strip()}):
                try:
                    kategori_kanallari = await self.kick_api.kategori_canli_kanallari(slug)
                except Exception:  # noqa: BLE001
                    continue
                for canli in kategori_kanallari:
                    login = str(canli.get("slug") or "")
                    if not login or self.kara_liste.get(login.lower(), 0) > time.monotonic():
                        continue
                    dogrulanan = await self.kick_api.canli_kanal(login)
                    if not dogrulanan:
                        continue
                    en_iyi = KanalBilgisi(
                        kanal_id=str(dogrulanan.get("id") or canli.get("listing_channel_id") or ""),
                        kanal_login=str(dogrulanan.get("slug") or login),
                        kanal_adi=str(dogrulanan.get("name") or canli.get("name") or login),
                        broadcast_id=str(dogrulanan.get("livestream_id") or canli.get("livestream_id") or ""),
                        oyun_adi=str(dogrulanan.get("category") or "Kick"),
                        oyun_id="",
                        izleyici_sayisi=int(dogrulanan.get("viewer_count") or canli.get("viewer_count") or 0),
                        platform="kick",
                    )
                    break
                if en_iyi is not None:
                    break

        if en_iyi is not None:
            self._kick_genel_kanal = en_iyi
            self._kick_genel_kanal_bitis = time.monotonic() + 300
        return en_iyi

    async def _kick_canli_kanal_bul(self, kampanya: KampanyaOzet) -> Optional[KanalBilgisi]:
        """Kick kampanyası için canlı bir kanal bulur."""
        if self.kick_api is None:
            return None
        if kampanya.oyun_slug == "kick-odulleri":
            return await self._kick_genel_kanal_bul()

        adaylar = list(kampanya.izinli_kanallar)
        if not adaylar and kampanya.kaynak_kanal_login:
            adaylar = [{
                "id": kampanya.kaynak_kanal_id,
                "login": kampanya.kaynak_kanal_login,
                "name": kampanya.kaynak_kanal_adi or kampanya.kaynak_kanal_login,
            }]

        if adaylar:
            en_iyi: Optional[KanalBilgisi] = None
            denenen = 0
            for ch in adaylar:
                login = str(ch.get("login") or "")
                if not login:
                    continue
                # İlerleme saymayan kanal kısa süre kara listede kalır
                if self.kara_liste.get(login.lower(), 0) > time.monotonic():
                    continue
                canli = await self.kick_api.canli_kanal(login)
                if not canli:
                    continue
                kanal = KanalBilgisi(
                    kanal_id=str(canli.get("id") or ch.get("id") or ""),
                    kanal_login=str(canli.get("slug") or login),
                    kanal_adi=str(canli.get("name") or ch.get("name") or login),
                    broadcast_id=str(canli.get("livestream_id") or ""),
                    oyun_adi=str(canli.get("category") or kampanya.oyun_adi),
                    oyun_id=kampanya.oyun_id,
                    izleyici_sayisi=int(canli.get("viewer_count") or 0),
                    platform="kick",
                )
                # Türkçe yayın yapan kanallar öncelikli
                if self._kick_turkce_mi(canli):
                    return kanal
                if en_iyi is None:
                    en_iyi = kanal
                denenen += 1
                if denenen >= 8:
                    break
            return en_iyi

        # Genel Kick drop: kategori altındaki canlı kanallardan seçim yap
        slug = (kampanya.oyun_slug or kampanya.oyun_adi or "rust").strip().lower()
        kanallar = await self.kick_api.kategori_canli_kanallari(slug)
        if not kanallar:
            return None

        # Türkçe kanallar öncelikli, gruplar içi rastgele
        turkce_kanallar = [ch for ch in kanallar if self._kick_turkce_mi(ch)]
        diger_kanallar = [ch for ch in kanallar if not self._kick_turkce_mi(ch)]
        random.shuffle(turkce_kanallar)
        random.shuffle(diger_kanallar)

        for canli in turkce_kanallar + diger_kanallar:
            login = str(canli.get("slug") or "")
            if not login or self.kara_liste.get(login.lower(), 0) > time.monotonic():
                continue
            try:
                dogrulanan = await self.kick_api.canli_kanal(login)
            except Exception as e:  # noqa: BLE001
                logger.debug(f"Kick kanalı doğrulanamadı ({login}): {e}")
                dogrulanan = None
            if dogrulanan:
                canli = {**canli, **dogrulanan}
            elif not canli.get("listing_channel_id") or not canli.get("livestream_id"):
                continue
            return KanalBilgisi(
                kanal_id=str(canli.get("listing_channel_id") or canli.get("id") or ""),
                kanal_login=str(canli.get("slug") or ""),
                kanal_adi=str(canli.get("name") or canli.get("slug") or ""),
                broadcast_id=str(canli.get("livestream_id") or ""),
                oyun_adi=kampanya.oyun_adi,
                oyun_id=kampanya.oyun_id,
                izleyici_sayisi=int(canli.get("viewer_count") or 0),
                platform="kick",
            )
        return None

    async def _bekle_ile_kontrol(self, saniye: float) -> None:
        """Belirtilen süre kadar bekler, durdurma kontrolü yapar."""
        adim = 1.0
        kalan = saniye
        while kalan > 0 and self._calisma_durumu:
            await asyncio.sleep(min(adim, kalan))
            kalan -= adim

    def _hedef_korumali(self) -> bool:
        """Manüel seçim veya Kick sandık hedefi varken otomatik öncelik değiştirmez."""
        return bool(self.secili_drop_idleri) or str(
            self.aktif_kampanya_id or ""
        ).startswith("kick-gorev-")

    async def _oncelikli_sec(
        self, kampanyalar: list[KampanyaOzet]
    ) -> tuple[Optional[KampanyaOzet], Optional[KanalBilgisi]]:
        """
        Kampanyalari oncelige gore siralar:
        Sadece hedef_drop'u (henuz tamamlanmamis izleme dakikasi olan drop'u) olan kampanyalari hedefler.
        1) Yayinda olan Streamer Drop'lari (ilerleme yuzdesi yuksek olan once)
        2) Yayinda olan Genel Drop'lar (ilerleme yuzdesi yuksek olan once)
        3) Kick sandik gorevleri en sona: herhangi bir Kick yayini izlemek sandik
           ilerlemesini zaten artirdigi icin asil odul (skin) kampanyasi onceliklidir.
        """
        gecerli_kampanyalar = [k for k in kampanyalar if self.hedef_drop_al(k) is not None]

        def _secili_mi(k: "KampanyaOzet") -> bool:
            return any(d.drop_id in self.secili_drop_idleri for d in k.tamamlanmamis_droplar)

        def _sandik_gorevi_mi(k: "KampanyaOzet") -> bool:
            return k.kampanya_id.startswith("kick-gorev-")

        streamer_droplar = sorted(
            [k for k in gecerli_kampanyalar if k.streamer_drop],
            key=lambda x: (_secili_mi(x), x.en_yuksek_ilerleme),
            reverse=True
        )
        genel_droplar = sorted(
            [k for k in gecerli_kampanyalar if not k.streamer_drop],
            key=lambda x: (_secili_mi(x), x.en_yuksek_ilerleme),
            reverse=True
        )

        # Kullanıcının seçtiği drop'un kampanyası, drop türünden bağımsız olarak önce denenir
        siralanmis = streamer_droplar + genel_droplar
        # Sandık görevleri sona (kararlı sıralama, diğer kampanyaların sırasını bozmaz)
        siralanmis.sort(key=_sandik_gorevi_mi)
        secili_kampanyalar = [k for k in siralanmis if _secili_mi(k)]
        diger_kampanyalar = [k for k in siralanmis if not _secili_mi(k)]

        for k in secili_kampanyalar + diger_kampanyalar:
            kanal = await self._canli_kanal_bul(k)
            self._canli_isaretle(k.kampanya_id, kanal is not None)
            if kanal:
                # Kullanıcı seçimi yalnızca tamamlanan/artık var olmayan drop için
                # temizlenir; seçili kampanyanın kanalı çevrimdışıyken başka bir
                # kampanyaya geçilse bile kullanıcı seçimi korunur.
                if self.secili_drop_idleri:
                    self.secili_drop_idleri = [
                        did for did in self.secili_drop_idleri
                        if self.drop_bul(did) is not None
                    ]
                return k, kanal

        return None, None

    async def _mining_dongusu(self) -> None:
        """Ana mining döngüsü."""
        hata_sayaci = 0
        maks_hata = 10
        bekleme_suresi = 2.0

        while self._calisma_durumu:
            try:
                await self.kampanyalari_yukle(sessiz=False)

                # Artik var olmayan / tamamlanan secili droplari temizle
                if self.secili_drop_idleri:
                    temiz = []
                    for did in self.secili_drop_idleri:
                        d = self.drop_bul(did)
                        if d and not d.talep_edildi and not d.tamamlandi:
                            temiz.append(did)
                    if temiz != self.secili_drop_idleri:
                        self.secili_drop_idleri = temiz

                aktif_kampanyalar = [
                    k for k in self.kampanyalar
                    if self.kategori_uygun(k)
                    and self.hedef_platform in ("hepsi", k.platform)
                    and self.hedef_drop_al(k) is not None
                ]

                if not aktif_kampanyalar:
                    self._log(t("log_aktif_yok"))
                    self._ilerleme_guncelle(0, "Beklemede")
                    self._kanal_guncelle("")
                    # Yakında açılacak (kilitli) kampanya varsa tam açılış anında uyan.
                    bekleme = 300.0
                    for _k in self.kampanyalar:
                        kalan = _k.kilit_kalan_saniye
                        if kalan is not None:
                            bekleme = min(bekleme, kalan + 2.0)
                    await self._bekle_ile_kontrol(max(1.0, bekleme))
                    if self._hedef_degisti:
                        self._hedef_degisti = False
                        self.aktif_kampanya_id = None
                        self._kick_genel_kanal = None
                        self._kick_genel_kanal_bitis = 0.0
                    continue

                if self.otomatik_talep:
                    await self.tum_droplari_talep_et()

                # Öncelikli kampanya ve kanal bul
                kampanya, kanal = await self._oncelikli_sec(aktif_kampanyalar)
                if not kampanya or not kanal:
                    self._log(t("log_canli_yok"))
                    self._ilerleme_guncelle(0, "Canlı kanal yok")
                    self._kanal_guncelle("")
                    await self._bekle_ile_kontrol(60)
                    if self._hedef_degisti:
                        self._hedef_degisti = False
                        self.aktif_kampanya_id = None
                        self._kick_genel_kanal = None
                        self._kick_genel_kanal_bitis = 0.0
                    continue

                self.aktif_drop = self.hedef_drop_al(kampanya)
                if not self.aktif_drop:
                    continue
                self.aktif_kampanya_id = kampanya.kampanya_id
                self._canli_isaretle(kampanya.kampanya_id, True)
                if self._hedef_degisti:
                    self._hedef_degisti = False

                self._log(t("log_hedef", drop=self.aktif_drop.drop_adi, kampanya=kampanya.kampanya_adi))
                self.izlenen_kanal = kanal
                self._hedef_degisti = False
                tip_metin = "Streamer Drops" if kampanya.streamer_drop else "General Drops"
                self._kanal_guncelle(f"{kanal.kanal_adi} ({kanal.izleyici_sayisi} izleyici) [{tip_metin}]")
                self._log(t("log_izleniyor", tip=tip_metin, kanal=kanal.kanal_adi))

                dongu_sayaci = 0
                son_sunucu_dk = self.aktif_drop.mevcut_dakika
                son_artis = time.monotonic()
                son_uyari = 0.0
                son_kampanya_yenileme = time.monotonic()

                while self._calisma_durumu:
                    if self._hedef_degisti:
                        self._hedef_degisti = False
                        self._log(t("log_secim_degisti"))
                        break
                    if kanal.platform == "kick" and self.kick_api is not None:
                        basarili = await self._kick_ws_baslat(kanal)
                    elif self.api is not None:
                        basarili = await self.api.izleme_gonder(
                            kanal_id=kanal.kanal_id,
                            kanal_login=kanal.kanal_login,
                            broadcast_id=kanal.broadcast_id,
                            oyun_adi=kanal.oyun_adi,
                            oyun_id=kanal.oyun_id,
                        )
                    else:
                        basarili = False

                    if not basarili:
                        self._log(t("log_sinyal_hata"))

                    # Saniye saniye anlık yerel sayaç ve sıfır gecikmeli ilerleme
                    dongu_saniye = 0
                    bekleme_kalan = float(max(1, self.istek_araligi))
                    while bekleme_kalan > 0 and self._calisma_durumu:
                        await asyncio.sleep(min(1.0, bekleme_kalan))
                        bekleme_kalan -= 1.0
                        dongu_saniye += 1

                        if self._hedef_degisti:
                            break

                        # Her 10 saniyede bir hızlı kontrol yaparak dakika artışını gecikmesiz algıla
                        if dongu_saniye % 10 == 0:
                            await self.hizli_envanter_guncelle()
                            guncel_drop = self.drop_bul(self.aktif_drop.drop_id)
                            if guncel_drop and guncel_drop.mevcut_dakika > son_sunucu_dk:
                                platform_adi = "Kick" if kanal.platform == "kick" else "Twitch"
                                self._log(t("log_ilerleme", platform=platform_adi, drop=guncel_drop.drop_adi, mevcut=guncel_drop.mevcut_dakika, gerekli=guncel_drop.gereken_dakika))
                                son_sunucu_dk = guncel_drop.mevcut_dakika
                                son_artis = time.monotonic()
                                self.aktif_drop = guncel_drop
                            if self._kampanya_cb:
                                self._kampanya_cb(self.kampanyalar)

                        if self.aktif_drop and not self.aktif_drop.tamamlandi:
                            self._ilerleme_guncelle(
                                self.aktif_drop.ilerleme_yuzdesi,
                                self.aktif_drop.ilerleme_metni
                            )

                    if not self._calisma_durumu:
                        break

                    if self._hedef_degisti:
                        self._hedef_degisti = False
                        self._log(t("log_secim_degisti"))
                        break

                    # İzleme sürerken yeni kampanyaları da keşfet (varsayılan 5 dakikada bir
                    # sessiz yenileme). Böylece yeni gelen droplar beklemeden listeye girer.
                    if time.monotonic() - son_kampanya_yenileme >= self._kampanya_yenileme_araligi:
                        son_kampanya_yenileme = time.monotonic()
                        await self.kampanyalari_yukle(sessiz=True)
                        kampanya = next(
                            (k for k in self.kampanyalar if k.kampanya_id == kampanya.kampanya_id),
                            kampanya,
                        )
                        aktif_kampanyalar = [
                            k for k in self.kampanyalar
                            if self.kategori_uygun(k)
                            and self.hedef_platform in ("hepsi", k.platform)
                            and self.hedef_drop_al(k) is not None
                        ]

                    # Twitch envanterinden dakikayı anında (50ms) senkronize et
                    await self.hizli_envanter_guncelle()

                    guncel_drop = self.drop_bul(self.aktif_drop.drop_id)
                    if guncel_drop:
                        if guncel_drop.mevcut_dakika > son_sunucu_dk:
                            platform_adi = "Kick" if kanal.platform == "kick" else "Twitch"
                            self._log(t("log_ilerleme", platform=platform_adi, drop=guncel_drop.drop_adi, mevcut=guncel_drop.mevcut_dakika, gerekli=guncel_drop.gereken_dakika))
                            son_sunucu_dk = guncel_drop.mevcut_dakika
                            son_artis = time.monotonic()
                            self.aktif_drop = guncel_drop
                        else:
                            guncel_drop.mevcut_dakika = self._en_yuksek_kaydet(
                                guncel_drop.drop_id,
                                max(guncel_drop.mevcut_dakika, self.aktif_drop.mevcut_dakika),
                                guncel_drop.gereken_dakika,
                            )
                            self.aktif_drop = guncel_drop

                    self._ilerleme_guncelle(
                        self.aktif_drop.ilerleme_yuzdesi,
                        self.aktif_drop.ilerleme_metni
                    )
                    if self._kampanya_cb:
                        self._kampanya_cb(self.kampanyalar)

                    # Platformun gerçekten saydığı dakikayı kontrol et.
                    # Kick ilerlemeyi 2 dakikalık parçalar hâlinde gecikmeli işler;
                    # 4 dakika çok erken olduğu için Kick'te daha sabırlıyız.
                    saymiyor_sinir = 480 if kanal.platform == "kick" else 240
                    if time.monotonic() - son_artis > saymiyor_sinir:
                        platform_adi = "Kick" if kanal.platform == "kick" else "Twitch"
                        if not kampanya.streamer_drop:
                            self.kara_liste[kanal.kanal_login.lower()] = time.monotonic() + 1800
                            if kanal.platform == "kick":
                                self._kick_genel_kanal = None
                                self._kick_genel_kanal_bitis = 0.0
                            self._log(t("log_saymiyor", kanal=kanal.kanal_adi, platform=platform_adi, dakika=int(saymiyor_sinir // 60)))
                            break
                        if time.monotonic() - son_uyari > 300:
                            son_uyari = time.monotonic()
                            baglanti = "kick.facepunch.com" if kanal.platform == "kick" else "twitch.facepunch.com"
                            self._log(t("log_bagli_mi", kanal=kanal.kanal_adi, platform=platform_adi, baglanti=baglanti))

                    mevcut_aktif = self.aktif_drop.mevcut_dakika
                    gereken = self.aktif_drop.gereken_dakika
                    yuzde = self.aktif_drop.ilerleme_yuzdesi

                    self._ilerleme_guncelle(
                        yuzde,
                        f"%{yuzde:.1f} ({mevcut_aktif}/{gereken} dk)"
                    )
                    if self._kampanya_cb:
                        self._kampanya_cb(self.kampanyalar)

                    # Drop Tamamlanma İşlemi (%100 veya talep edilebilir)
                    if self.aktif_drop.tamamlandi or self.aktif_drop.talep_edilebilir:
                        self._ilerleme_guncelle(
                            100.0,
                            f"%100.0 ({gereken}/{gereken} dk)"
                        )
                        self._log(t("log_drop_tamam", drop=self.aktif_drop.drop_adi, kampanya=kampanya.kampanya_adi))

                        claim_id = self.aktif_drop.talep_id
                        if not claim_id and self.api is not None and self.api.kullanici_id:
                            claim_id = f"{self.api.kullanici_id}#{kampanya.kampanya_id}#{self.aktif_drop.drop_id}"

                        if kampanya.platform == "kick" or self.aktif_drop.platform == "kick":
                            if self.kick_api is not None and not self.aktif_drop.talep_edildi:
                                if str(kampanya.kampanya_id).startswith("kick-gorev-"):
                                    self._log(t("log_kick_sandik_talep", drop=self.aktif_drop.drop_adi))
                                    if await self.kick_api.challenge_talep_et(str(self.aktif_drop.talep_id or "")):
                                        self.aktif_drop.talep_edildi = True
                                        self.aktif_drop.talep_edilebilir = False
                                        self._son_gorev_zamani = 0.0
                                        self._log(t("log_kick_sandik_alindi", drop=self.aktif_drop.drop_adi))
                                    else:
                                        hata = getattr(self.kick_api, "son_talep_hatasi", "")
                                        ek = f" — {hata}" if hata else ""
                                        self._log(t("log_kick_sandik_alinamadi", drop=self.aktif_drop.drop_adi, ek=ek))
                                else:
                                    self._log(t("log_kick_talep_kisa", drop=self.aktif_drop.drop_adi))
                                    if await self.kick_api.drop_talep_et(
                                        kampanya.kampanya_id,
                                        self.aktif_drop.talep_id or self.aktif_drop.drop_id,
                                    ):
                                        self.aktif_drop.talep_edildi = True
                                        self.aktif_drop.talep_edilebilir = False
                                        self._log(t("log_kick_talep_ok", drop=self.aktif_drop.drop_adi))
                                    else:
                                        self._log(t("log_kick_talep_hata", drop=self.aktif_drop.drop_adi, ek=""))
                        elif claim_id and self.api is not None and not self.aktif_drop.talep_edildi:
                            self._log(t("log_talep_kisa", drop=self.aktif_drop.drop_adi))
                            sonuc = await self.api.drop_talep_et(claim_id)
                            if sonuc == "INTEGRITY_REQUIRED":
                                self.aktif_drop.talep_edilebilir = True
                                self._talep_engel[self.aktif_drop.drop_id] = time.monotonic() + 1800
                                self._talep_engel_bildirildi.add(self.aktif_drop.drop_id)
                                self._log(t("log_integrity", drop=self.aktif_drop.drop_adi))
                            elif sonuc is True:
                                self.aktif_drop.talep_edildi = True
                                self.aktif_drop.talep_edilebilir = False
                                self._log(t("log_talep_ok", drop=self.aktif_drop.drop_adi))
                            else:
                                self._log(t("log_talep_hata", drop=self.aktif_drop.drop_adi))

                        self._log(t("log_sonraki"))
                        await self.kampanyalari_yukle(sessiz=False)
                        break

                    # Kanal yayın kapatmış mı kontrolü
                    if kanal.platform == "kick":
                        kanal_kontrol = await self.kick_api.canli_kanal(kanal.kanal_login) if self.kick_api else None
                        if not kanal_kontrol:
                            self._log(t("log_offline", kanal=kanal.kanal_adi))
                            break
                    else:
                        kanal_kontrol = await self.api.kanal_bilgisi(kanal.kanal_login) if self.api else None
                        if kanal_kontrol is None or kanal_kontrol.get("stream") is None:
                            self._log(t("log_offline", kanal=kanal.kanal_adi))
                            break

                    dongu_sayaci += 1
                    # Manüel seçim veya Kick sandık hedefi varken hedefi değiştirme.
                    if not self._hedef_korumali():
                        # Genel drop izlenirken, ara sıra öncelikli streamer yayın açmış mı kontrol et (~15 sn)
                        periyodik_limit = max(1, int(15 / max(1, self.istek_araligi)))
                        if not kampanya.streamer_drop and dongu_sayaci >= periyodik_limit:
                            dongu_sayaci = 0
                            streamer_kamp, streamer_kanal = await self._oncelikli_sec(aktif_kampanyalar)
                            if streamer_kamp and streamer_kamp.streamer_drop and streamer_kanal:
                                self._log(t("log_oncelikli", kanal=streamer_kanal.kanal_adi, kampanya=streamer_kamp.kampanya_adi))
                                break

                        # Genel drop izlenirken, ara sıra öncelikli streamer yayın açmış mı kontrol et
                        if not kampanya.streamer_drop and dongu_sayaci == 0:
                            streamer_kamp, streamer_kanal = await self._oncelikli_sec(aktif_kampanyalar)
                            if streamer_kamp and streamer_kamp.streamer_drop and streamer_kanal:
                                self._log(t("log_oncelikli", kanal=streamer_kanal.kanal_adi, kampanya=streamer_kamp.kampanya_adi))
                                break

                self._kick_ws_durdur()
                hata_sayaci = 0
                bekleme_suresi = 2.0

            except asyncio.CancelledError:
                raise
            except Exception as e:
                hata_sayaci += 1
                self._log(t("log_hata", sayi=hata_sayaci, maks=maks_hata, hata=e))
                if hata_sayaci >= maks_hata:
                    self._log(t("log_maks_hata"))
                    self._calisma_durumu = False
                    break
                bekleme_suresi = min(bekleme_suresi * 2, 300)
                self._log(t("log_bekleme", saniye=f"{bekleme_suresi:.0f}"))
                await self._bekle_ile_kontrol(bekleme_suresi)

        self._log(t("log_dongu_bitti"))
        self._ilerleme_guncelle(0, "Durduruldu")
        self._kanal_guncelle("")

    def baslat(self, loop: asyncio.AbstractEventLoop) -> None:
        """Mining döngüsünü başlatır."""
        if self._calisma_durumu:
            self._log(t("log_zaten"))
            return
        self._calisma_durumu = True
        self._gorev = asyncio.run_coroutine_threadsafe(
            self._mining_dongusu(), loop
        )
        self._log(t("log_basladi"))

    def durdur(self) -> None:
        """Mining döngüsünü durdurur."""
        self._kick_ws_durdur()
        if not self._calisma_durumu:
            return
        self._calisma_durumu = False
        if self._gorev is not None:
            self._gorev.cancel()
            self._gorev = None
        self._log(t("log_durdu"))
        self.izlenen_kanal = None
        self.aktif_drop = None
        self.aktif_kampanya_id = None

    @property
    def calisiyor(self) -> bool:
        return self._calisma_durumu
