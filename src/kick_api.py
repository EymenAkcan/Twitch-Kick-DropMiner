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
import time
from typing import Any, Optional
from urllib.parse import urljoin

import aiohttp

from api import USER_AGENT, vds_uyumlu_ssl_context

logger = logging.getLogger("DropMiner.kick")

KICK_BASE = "https://web.kick.com/api/v1"
KICK_BASE_V2 = "https://web.kick.com/api/v2"
KICK_CHANNEL_URL = "https://kick.com/api/v2/channels/{slug}"
VIEWER_TOKEN_URL = "https://websockets.kick.com/viewer/v1/token"
VIEWER_WS_URL = "wss://websockets.kick.com/viewer/v1/connect"
VIEWER_CLIENT_TOKEN = "e1393935a959b4020a4491574f6490129f678acdaa92760471263db43487f823"
VIEWER_OLAY_ARALIGI = 120
VIEWER_HANDSHAKE_ARALIGI = 15
VIEWER_PING_ARALIGI = 30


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
        kullanici = bilgi.get("user") or {}
        etiketler = kullanici.get("tags") or livestream.get("tags") or []
        if not isinstance(etiketler, list):
            etiketler = []
        return {
            "id": str(bilgi.get("id") or ""),
            "listing_channel_id": str(bilgi.get("id") or ""),
            "slug": str(bilgi.get("slug") or slug),
            "name": str(kullanici.get("username") or bilgi.get("slug") or slug),
            "livestream_id": str(livestream.get("id") or ""),
            "viewer_count": int(livestream.get("viewer_count") or 0),
            "playback_url": livestream.get("playback_url") or bilgi.get("playback_url") or "",
            "category": ((livestream.get("categories") or [{}])[0]).get("name", ""),
            "language": str(kullanici.get("language") or livestream.get("language") or ""),
            "tags": [str(etiket) for etiket in etiketler],
        }

    async def kategori_canli_kanallari(self, slug: str, limit: int = 25) -> list[dict]:
        """Bir oyun/kategori altındaki canlı Kick kanallarını döndürür."""
        oturum = await self.oturum_al()
        url = f"https://kick.com/stream/livestreams/en?subcategory={slug}&sort=desc&limit={limit}"
        try:
            async with oturum.get(
                url,
                headers={
                    "Accept": "application/json",
                    "Referer": "https://kick.com/",
                },
            ) as yanit:
                if yanit.status != 200:
                    return []
                veri = await yanit.json(content_type=None)
        except (aiohttp.ClientError, asyncio.TimeoutError):
            return []

        adaylar = (veri or {}).get("data") if isinstance(veri, dict) else []
        if not isinstance(adaylar, list):
            return []

        sonuc = []
        for item in adaylar:
            if not isinstance(item, dict):
                continue
            kanal = item.get("channel") if isinstance(item.get("channel"), dict) else {}
            slug_adi = kanal.get("slug") or item.get("slug") or ""
            if not slug_adi:
                continue
            kullanici = kanal.get("user") if isinstance(kanal.get("user"), dict) else {}
            etiketler = item.get("tags") or []
            if not isinstance(etiketler, list):
                etiketler = []
            sonuc.append({
                "id": str(kanal.get("id") or item.get("channel_id") or ""),
                "listing_channel_id": str(item.get("channel_id") or ""),
                "slug": str(slug_adi),
                "name": str(kanal.get("username") or kullanici.get("username") or slug_adi),
                "livestream_id": str(item.get("id") or ""),
                "viewer_count": int(item.get("viewer_count") or item.get("viewers") or 0),
                "playback_url": item.get("playback_url") or kanal.get("playback_url") or "",
                "language": str(item.get("language") or kullanici.get("language") or ""),
                "tags": [str(etiket) for etiket in etiketler],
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

    async def izleme_bilgisi(self, slug: str) -> Optional[dict]:
        """Viewer websocket için livestream UUID'si ve dil bilgisini döndürür."""
        durum, veri = await self._istek("GET", f"{KICK_BASE}/channels/{slug}/livestream")
        if durum != 200 or not isinstance(veri, dict):
            return None
        veri = veri.get("data") if isinstance(veri.get("data"), dict) else {}
        ls = veri.get("livestream") if isinstance(veri.get("livestream"), dict) else {}
        if not ls:
            return None
        kategori = ls.get("category") if isinstance(ls.get("category"), dict) else {}
        return {
            "livestream_id": str(ls.get("id") or ""),
            "vod_id": str(ls.get("vod_id") or ""),
            "language": str(ls.get("language") or ""),
            "category_slug": str(kategori.get("slug") or ""),
        }

    async def viewer_token_al(self) -> Optional[str]:
        """Kick viewer websocket'i için kısa ömürlü token alır."""
        oturum = await self.oturum_al()
        basliklar = dict(self._basliklar())
        basliklar["X-CLIENT-TOKEN"] = VIEWER_CLIENT_TOKEN
        try:
            async with oturum.get(VIEWER_TOKEN_URL, headers=basliklar) as yanit:
                if yanit.status != 200:
                    logger.warning(f"Kick viewer token alinamadi (HTTP {yanit.status})")
                    return None
                veri = await yanit.json(content_type=None)
        except (aiohttp.ClientError, asyncio.TimeoutError) as e:
            logger.debug(f"Kick viewer token hatasi: {e}")
            return None
        token = ((veri or {}).get("data") or {}).get("token")
        return str(token) if token else None

    async def izleme_oturumu(
        self, channel_id: str, livestream_id: str, vod_id: str = ""
    ) -> None:
        """Viewer websocket'ine bağlanıp Kick'e düzenli izleme olayı gönderir.

        Kick izleme süresini bu olaylarla sayar; yalnızca HLS parçası indirmek
        süre saydırmaz. Bağlantı koparsa üstel geri çekilmeyle yeniden bağlanır;
        görev iptal edilene kadar çalışır.
        """
        kanal_id: Any = int(channel_id) if str(channel_id).isdigit() else channel_id
        yayin_id: Any = int(livestream_id) if str(livestream_id).isdigit() else livestream_id
        oturum = await self.oturum_al()
        bekleme = 2.0
        while True:
            baslama = time.monotonic()
            token = await self.viewer_token_al()
            if token:
                url = f"{VIEWER_WS_URL}?token={token}"
                try:
                    async with oturum.ws_connect(
                        url,
                        headers={"Origin": "https://kick.com", "User-Agent": USER_AGENT},
                        heartbeat=None,
                    ) as ws:
                        try:
                            # Gerçek oynatıcı el sıkışmayı 15 sn'de bir tekrarlar;
                            # izleme olayı ~2 dakikada bir gönderilir.
                            son_handshake = 0.0
                            son_ping = 0.0
                            son_olay = -VIEWER_OLAY_ARALIGI
                            while True:
                                simdi = time.monotonic()
                                if simdi - son_handshake >= VIEWER_HANDSHAKE_ARALIGI:
                                    await ws.send_json({
                                        "type": "channel_handshake",
                                        "data": {"message": {"channelId": kanal_id}},
                                    })
                                    son_handshake = simdi
                                if simdi - son_ping >= VIEWER_PING_ARALIGI:
                                    await ws.send_json({"type": "ping"})
                                    son_ping = simdi
                                if simdi - son_olay >= VIEWER_OLAY_ARALIGI:
                                    await ws.send_json({
                                        "type": "user_event",
                                        "data": {"message": {
                                            "name": "tracking.user.watch.livestream",
                                            "channel_id": kanal_id,
                                            "livestream_id": yayin_id,
                                            "vod_id": vod_id,
                                        }},
                                    })
                                    son_olay = simdi
                                try:
                                    mesaj = await asyncio.wait_for(ws.receive(), timeout=1)
                                except asyncio.TimeoutError:
                                    continue
                                if mesaj.type in (
                                    aiohttp.WSMsgType.CLOSE,
                                    aiohttp.WSMsgType.CLOSING,
                                    aiohttp.WSMsgType.CLOSED,
                                    aiohttp.WSMsgType.ERROR,
                                ):
                                    break
                        finally:
                            # Kanal değişirken eski oturumu düzgün kapat: Kick aynı
                            # anda tek yayını saydığı için yarım oturum yeniyi
                            # engelleyebilir.
                            try:
                                await ws.send_json({
                                    "type": "channel_disconnect",
                                    "data": {"message": {"channelId": kanal_id}},
                                })
                            except BaseException:  # noqa: BLE001
                                pass
                except asyncio.CancelledError:
                    raise
                except Exception as e:  # noqa: BLE001
                    logger.debug(f"Kick izleme oturumu hatasi: {e}")
            # Uzun süre ayakta kalan oturumdan sonra bekleme sıfırlanır; kısa
            # ömürlü bağlantılarda artan beklemeyle sunucu yorulmaz.
            if time.monotonic() - baslama > 120:
                bekleme = 2.0
            await asyncio.sleep(bekleme)
            bekleme = min(bekleme * 1.6, 60.0)
