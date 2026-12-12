"""Kick.com drop desteği.

Kick'in herkese açık resmî bir drop API'si yok; burada web arayüzünün kullandığı
uç noktalar kullanılır:

    GET  https://web.kick.com/api/v1/drops/campaigns
    GET  https://web.kick.com/api/v1/drops/progress
    POST https://web.kick.com/api/v1/drops/claim   {"reward_id": ..., "campaign_id": ...}

Kimlik doğrulama: oturum çerezindeki ``session_token`` değeri
``Authorization: Bearer <token>`` ve çerez olarak gönderilir.
"""

import asyncio
import logging
from typing import Any, Optional
from urllib.parse import urljoin

import aiohttp

from api import USER_AGENT, vds_uyumlu_ssl_context

logger = logging.getLogger("DropMiner.kick")

KICK_BASE = "https://web.kick.com/api/v1"
KICK_BASE_V2 = "https://web.kick.com/api/v2"
KICK_CHANNEL_URL = "https://kick.com/api/v2/channels/{slug}"


class KickAPI:
    """Kick web API'si üzerinden oturum, kampanya, ilerleme ve talep işlemleri."""

    platform = "kick"

    def __init__(self, session_token: str) -> None:
        token = (session_token or "").strip().strip('"').strip("'")
        if token.lower().startswith("bearer "):
            token = token[7:].strip()
        self.session_token: str = token
        self.kullanici_adi: str = ""
        self.son_talep_hatasi: str = ""
        self._oturum: Optional[aiohttp.ClientSession] = None

    # ------------------------------------------------------------------ oturum
    async def oturum_al(self) -> aiohttp.ClientSession:
        if self._oturum is None or self._oturum.closed:
            zaman_asimi = aiohttp.ClientTimeout(total=20, sock_connect=8)
            connector = aiohttp.TCPConnector(
                ssl=vds_uyumlu_ssl_context(),
                ttl_dns_cache=300,
                enable_cleanup_closed=True,
            )
            self._oturum = aiohttp.ClientSession(
                timeout=zaman_asimi,
                connector=connector,
                headers={"User-Agent": USER_AGENT},
            )
        return self._oturum

    async def kapat(self) -> None:
        if self._oturum is not None and not self._oturum.closed:
            await self._oturum.close()
        self._oturum = None

    def _basliklar(self) -> dict[str, str]:
        return {
            "Accept": "application/json",
            "Authorization": f"Bearer {self.session_token}",
            "x-app-platform": "web",
            "Origin": "https://kick.com",
            "Referer": "https://kick.com/",
            "Cookie": f"session_token={self.session_token}",
        }

    async def _istek(
        self, yontem: str, url: str, json_veri: Optional[dict] = None
    ) -> tuple[int, Any]:
        oturum = await self.oturum_al()
        try:
            async with oturum.request(
                yontem, url, headers=self._basliklar(), json=json_veri
            ) as yanit:
                try:
                    veri = await yanit.json(content_type=None)
                except Exception:
                    veri = None
                return yanit.status, veri
        except (aiohttp.ClientError, asyncio.TimeoutError) as e:
            logger.warning(f"Kick baglanti hatasi ({url}): {e}")
            return 0, None

    # ------------------------------------------------------------------ giriş
    async def token_dogrula(self) -> tuple[bool, str]:
        """Token'ı /drops/progress çağrısıyla doğrular."""
        if not self.session_token:
            return False, "Kick token boş olamaz."
        durum, veri = await self._istek("GET", f"{KICK_BASE}/drops/progress")
        if durum == 200:
            return True, ""
        if durum in (401, 403):
            return False, (
                f"Kick oturumu geçersiz (HTTP {durum}). kick.com'daki session_token "
                "çerezini yeniden alın."
            )
        if durum == 0:
            return False, "Kick sunucusuna bağlanılamadı. İnternet bağlantısını kontrol edin."
        return False, f"Kick beklenmeyen yanıt verdi (HTTP {durum})."

    # ------------------------------------------------------------------ veriler
    @staticmethod
    def _liste_al(veri: Any) -> list[dict]:
        """Farklı sarmalayıcılardan (data / campaigns / rewards) listeyi çıkarır."""
        if isinstance(veri, list):
            return [x for x in veri if isinstance(x, dict)]
        if isinstance(veri, dict):
            for anahtar in ("data", "campaigns", "rewards", "challenges", "items"):
                deger = veri.get(anahtar)
                if isinstance(deger, list):
                    return [x for x in deger if isinstance(x, dict)]
                if isinstance(deger, dict):
                    ic = KickAPI._liste_al(deger)
                    if ic:
                        return ic
            if "id" in veri or "name" in veri:
                return [veri]
        return []

    @staticmethod
    def kampanya_normalize(ham: dict) -> Optional[dict]:
        """Kick kampanya/ilerleme kaydını ortak bir sözlük biçimine çevirir."""
        kampanya_id = str(ham.get("id") or "")
        if not kampanya_id:
            return None
        rewards = []
        for r in ham.get("rewards") or []:
            if not isinstance(r, dict):
                continue
            reward_id = str(r.get("id") or "")
            if not reward_id:
                continue
            gereken = r.get("required_units", r.get("required_minutes", 0))
            try:
                gereken = int(gereken or 0)
            except (TypeError, ValueError):
                gereken = 0
            rewards.append({
                "id": reward_id,
                "name": r.get("name") or "Kick Drop",
                "required_minutes": gereken,
                "claimed": bool(r.get("claimed", False)),
            })
        kanallar = []
        for ch in ham.get("channels") or []:
            if not isinstance(ch, dict):
                continue
            slug = ch.get("slug") or ch.get("name") or ""
            if slug:
                kanallar.append({
                    "id": str(ch.get("id") or ""),
                    "login": str(slug),
                    "name": str(ch.get("name") or slug),
                })
        try:
            ilerleme = int(ham.get("progress_units") or 0)
        except (TypeError, ValueError):
            ilerleme = 0
        oyun = ham.get("game") or ham.get("category")
        oyun_slug = ""
        if isinstance(oyun, dict):
            oyun_slug = str(oyun.get("slug") or "")
            oyun = oyun.get("name") or oyun_slug or ""
        return {
            "id": kampanya_id,
            "name": ham.get("name") or "Kick Campaign",
            "status": str(ham.get("status") or ""),
            "start_at": ham.get("starts_at") or "",
            "end_at": ham.get("ends_at") or "",
            "progress_units": ilerleme,
            "rewards": rewards,
            "channels": kanallar,
            "game": str(oyun or ""),
            "game_slug": oyun_slug,
        }

    async def kampanyalari_getir(self) -> list[dict]:
        """Aktif Kick drop kampanyalarını (kanal bilgileriyle) döndürür."""
        durum, veri = await self._istek("GET", f"{KICK_BASE}/drops/campaigns")
        if durum != 200:
            logger.warning(f"Kick kampanyalari alinamadi (HTTP {durum})")
            return []
        sonuc = []
        for ham in self._liste_al(veri):
            normal = self.kampanya_normalize(ham)
            if normal:
                sonuc.append(normal)
        return sonuc

    async def ilerleme_getir(self) -> list[dict]:
        """Kick drop ilerlemelerini döndürür (progress_units + talep durumu)."""
        durum, veri = await self._istek("GET", f"{KICK_BASE}/drops/progress")
        if durum != 200:
            return []
        sonuc = []
        for ham in self._liste_al(veri):
            normal = self.kampanya_normalize(ham)
            if normal:
                sonuc.append(normal)
        return sonuc

    async def hepsini_getir(self) -> list[dict]:
        """Kampanya listesi ile ilerlemeyi kampanya id'sine göre birleştirir."""
        kampanyalar = await self.kampanyalari_getir()
        ilerlemeler = await self.ilerleme_getir()
        ilerleme_map = {k["id"]: k for k in ilerlemeler}
        birlesik: dict[str, dict] = {}
        for k in kampanyalar:
            birlesik[k["id"]] = dict(k)
        for k in ilerlemeler:
            if k["id"] in birlesik:
                hedef = birlesik[k["id"]]
                hedef["progress_units"] = max(hedef.get("progress_units", 0), k["progress_units"])
                if k.get("rewards"):
                    hedef["rewards"] = k["rewards"]
                if k.get("status"):
                    hedef["status"] = k["status"]
            else:
                birlesik[k["id"]] = dict(k)
        return list(birlesik.values())

    # ------------------------------------------------------------------ talep
    async def drop_talep_et(self, kampanya_id: str, reward_id: str) -> bool:
        """Kazanılmış bir Kick drop ödülünü talep eder."""
        self.son_talep_hatasi = ""
        durum, veri = await self._istek(
            "POST",
            f"{KICK_BASE}/drops/claim",
            json_veri={"reward_id": reward_id, "campaign_id": kampanya_id},
        )
        if durum in (200, 201, 204):
            return True
        detay = ""
        if isinstance(veri, dict):
            veri_d = veri.get("data") if isinstance(veri.get("data"), dict) else {}
            detay = str(
                veri_d.get("details") or veri_d.get("error") or veri.get("message") or ""
            ).strip()
        if "accounts" in detay.lower() and "connect" in detay.lower():
            detay += " — Kick hesabını oyun hesabına bağla (kick.facepunch.com)."
        self.son_talep_hatasi = detay or f"HTTP {durum}"
        logger.warning(f"Kick drop talebi basarisiz (HTTP {durum}): {veri}")
        return False

    # ------------------------------------------------------- oduller / sandiklar
    @staticmethod
    def _hata_detayi(veri: Any) -> str:
        if not isinstance(veri, dict):
            return ""
        veri_d = veri.get("data") if isinstance(veri.get("data"), dict) else {}
        return str(
            veri_d.get("details") or veri_d.get("error") or veri_d.get("message")
            or veri.get("message") or ""
        ).strip()

    async def odulleri_getir(self) -> list[dict]:
        """Hesapta kazanılmış (açılmış) Kick ödüllerini döndürür."""
        durum, veri = await self._istek("GET", f"{KICK_BASE_V2}/rewards")
        if durum != 200:
            logger.warning(f"Kick odulleri alinamadi (HTTP {durum})")
            return []
        return self._liste_al(veri)

    async def kutulu_odulleri_getir(self) -> list[dict]:
        """Henüz açılmamış (kutulu) Kick sandık ödüllerini döndürür."""
        durum, veri = await self._istek("GET", f"{KICK_BASE}/rewards/boxed")
        if durum != 200:
            logger.warning(f"Kick kutulu odulleri alinamadi (HTTP {durum})")
            return []
        return self._liste_al(veri)

    async def sandiklari_ac(self, odul_idleri: list[str]) -> bool:
        """Kutulu sandıkları açar (mark-unboxed)."""
        self.son_talep_hatasi = ""
        if not odul_idleri:
            return False
        durum, veri = await self._istek(
            "POST", f"{KICK_BASE}/rewards/mark-unboxed",
            json_veri={"ids": odul_idleri},
        )
        if durum in (200, 201, 204):
            return True
        self.son_talep_hatasi = self._hata_detayi(veri) or f"HTTP {durum}"
        logger.warning(f"Kick sandik acma basarisiz (HTTP {durum}): {veri}")
        return False

    async def challenge_getir(self) -> list[dict]:
        """Günlük ödül / seri gibi Kick görevlerini döndürür."""
        durum, veri = await self._istek("GET", f"{KICK_BASE}/gamification/challenges")
        if durum != 200:
            logger.warning(f"Kick gorevleri alinamadi (HTTP {durum})")
            return []
        return self._liste_al(veri)

    async def challenge_talep_et(self, challenge_id: str) -> bool:
        """Tamamlanmış bir Kick görevinin (ör. günlük sandık) ödülünü talep eder."""
        self.son_talep_hatasi = ""
        if not challenge_id:
            return False
        durum, veri = await self._istek(
            "POST", f"{KICK_BASE}/gamification/challenges/{challenge_id}/claim"
        )
        if durum in (200, 201, 204):
            return True
        self.son_talep_hatasi = self._hata_detayi(veri) or f"HTTP {durum}"
        logger.warning(f"Kick gorev talebi basarisiz (HTTP {durum}): {veri}")
        return False

    # ------------------------------------------------------------------ kanal
    async def kanal_bilgisi(self, slug: str) -> Optional[dict]:
        """Kick kanal bilgisi (canlıysa livestream dahil) döndürür."""
        oturum = await self.oturum_al()
        try:
            async with oturum.get(
                KICK_CHANNEL_URL.format(slug=slug),
                headers={
                    "Accept": "application/json",
                    "Accept-Language": "en-US,en;q=0.9",
                    "Referer": "https://kick.com/",
                },
            ) as yanit:
                if yanit.status != 200:
                    logger.debug(f"Kick kanal bilgisi alinamadi ({slug}): HTTP {yanit.status}")
                    return None
                veri = await yanit.json(content_type=None)
                return veri if isinstance(veri, dict) else None
        except (aiohttp.ClientError, asyncio.TimeoutError) as e:
            logger.debug(f"Kick kanal hatasi ({slug}): {e}")
            return None

    async def canli_kanal(self, slug: str) -> Optional[dict]:
        """Kanal canlıysa livestream bilgisini döndürür."""
        bilgi = await self.kanal_bilgisi(slug)
        if not bilgi:
            return None
        livestream = bilgi.get("livestream")
        if not livestream or livestream.get("is_live") is False:
            return None
        return {
            "id": str(bilgi.get("id") or ""),
            "slug": str(bilgi.get("slug") or slug),
            "name": str((bilgi.get("user") or {}).get("username") or bilgi.get("slug") or slug),
            "livestream_id": str(livestream.get("id") or ""),
            "viewer_count": int(livestream.get("viewer_count") or 0),
            "playback_url": livestream.get("playback_url") or bilgi.get("playback_url") or "",
            "category": ((livestream.get("categories") or [{}])[0]).get("name", ""),
        }

    async def kategori_canli_kanallari(self, slug: str, limit: int = 10) -> list[dict]:
        """Bir oyun/kategori altındaki canlı Kick kanallarını döndürür (en iyi çaba)."""
        oturum = await self.oturum_al()
        try:
            async with oturum.get(
                f"https://kick.com/api/v2/categories/{slug}",
                headers={"Accept": "application/json"},
            ) as yanit:
                if yanit.status != 200:
                    return []
                veri = await yanit.json(content_type=None)
        except (aiohttp.ClientError, asyncio.TimeoutError):
            return []

        adaylar: list = []
        if isinstance(veri, dict):
            for kaynak in (veri, veri.get("data") if isinstance(veri.get("data"), dict) else {}):
                if not isinstance(kaynak, dict):
                    continue
                for anahtar in ("livestreams", "streams"):
                    deger = kaynak.get(anahtar)
                    if isinstance(deger, list):
                        adaylar = deger
                        break
                if adaylar:
                    break

        sonuc = []
        for item in adaylar[:limit]:
            if not isinstance(item, dict):
                continue
            kanal = item.get("channel") if isinstance(item.get("channel"), dict) else {}
            slug_adi = kanal.get("slug") or item.get("slug") or ""
            if not slug_adi:
                continue
            sonuc.append({
                "id": str(kanal.get("id") or item.get("channel_id") or ""),
                "slug": str(slug_adi),
                "name": str(kanal.get("username") or kanal.get("slug") or slug_adi),
                "livestream_id": str(item.get("id") or ""),
                "viewer_count": int(item.get("viewer_count") or 0),
                "playback_url": item.get("playback_url") or "",
            })
        return sonuc

    # ------------------------------------------------------------------ izleme
    async def izleme_gonder(self, kanal_login: str) -> bool:
        """Kick yayınından HLS parçalarını indirir (izleme süresi sayılması için).

        Kick ilerlemesi gerçek oynatıcı oturumu gerektirebilir; bu yöntem
        deneyseldir. Sunucu ilerlemesi ayrıca /drops/progress'ten doğrulanır.
        """
        kanal = await self.canli_kanal(kanal_login)
        if not kanal:
            return False
        playback = str(kanal.get("playback_url") or "")
        if not playback:
            return False

        oturum = await self.oturum_al()
        try:
            async with oturum.get(playback) as yanit:
                if yanit.status != 200:
                    return False
                metin = await yanit.text()
            parcalar = [
                satir.strip()
                for satir in metin.splitlines()
                if satir.strip() and not satir.strip().startswith("#")
            ]
            indirilen = 0
            for parca in parcalar[:3]:
                tam_url = urljoin(playback, parca)
                async with oturum.get(
                    tam_url, headers={"Referer": "https://kick.com/"}
                ) as pr:
                    if pr.status == 200:
                        await pr.read()
                        indirilen += 1
            return indirilen > 0
        except (aiohttp.ClientError, asyncio.TimeoutError) as e:
            logger.debug(f"Kick izleme hatasi ({kanal_login}): {e}")
            return False
