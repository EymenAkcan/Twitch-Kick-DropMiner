import asyncio
import gzip
import json
import random
import re
import logging
import ssl
from base64 import b64encode
from datetime import datetime, timezone
from html import unescape
from typing import Any, Optional

import aiohttp
try:
    import certifi
except ImportError:
    certifi = None

logger = logging.getLogger("DropMiner.api")

GQL_URL = "https://gql.twitch.tv/gql"
CLIENT_ID = "kimne78kx3ncx6brgo4mv6wki5h1ko"
USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/130.0.0.0 Safari/537.36"
)


def vds_uyumlu_ssl_context() -> ssl.SSLContext:
    """VDS ve Windows Server ortamlarında eksik kök sertifika hatalarını (SSLCertVerificationError) çözer."""
    try:
        if certifi:
            ctx = ssl.create_default_context(cafile=certifi.where())
        else:
            ctx = ssl.create_default_context()
    except Exception:
        ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE
    return ctx


def _rastgele_hex(uzunluk: int = 32) -> str:
    return "".join(random.choices("0123456789abcdef", k=uzunluk))


# Twitch'in "Drops Enabled" yayın etiketi (Rust wiki'deki dizin bağlantısındaki kimlik)
DROPS_ETIKETI = "c2542d6d-cd10-4532-919b-3d19f30a768b"


def _gql_basliklar(auth_token: str, device_id: str, session_id: str) -> dict[str, str]:
    return {
        "Accept": "*/*",
        "Accept-Encoding": "gzip",
        "Accept-Language": "en-US",
        "Pragma": "no-cache",
        "Cache-Control": "no-cache",
        "Client-Id": CLIENT_ID,
        "Client-Session-Id": session_id,
        "X-Device-Id": device_id,
        "Authorization": f"OAuth {auth_token}",
        "Origin": "https://www.twitch.tv",
        "Referer": "https://www.twitch.tv",
        "User-Agent": USER_AGENT,
    }


def _persisted_query(
    operation_name: str,
    sha256: str,
    variables: Optional[dict[str, Any]] = None,
) -> dict[str, Any]:
    sorgu: dict[str, Any] = {
        "operationName": operation_name,
        "extensions": {
            "persistedQuery": {
                "version": 1,
                "sha256Hash": sha256,
            }
        },
    }
    if variables is not None:
        sorgu["variables"] = variables
    return sorgu


_FP_TWITCH_URL = "https://twitch.facepunch.com/"


def _fp_sure_dakika(metin: str) -> int:
    """'1 Hour', '30 Minutes', '1 Day' gibi süreleri dakikaya çevirir."""
    eslesme = re.search(r"(\d+(?:[.,]\d+)?)\s*(day|hour|minute|min|hr)", (metin or "").lower())
    if not eslesme:
        return 0
    try:
        sayi = float(eslesme.group(1).replace(",", "."))
    except ValueError:
        return 0
    birim = eslesme.group(2)
    if birim == "day":
        return int(sayi * 1440)
    if birim.startswith("h"):
        return int(round(sayi * 60))
    return int(round(sayi))


def _fp_slug(metin: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", (metin or "").lower()).strip("-")
    return slug or "campaign"


def facepunch_twitch_html_ayikla(html: str) -> list[dict[str, Any]]:
    """twitch.facepunch.com sayfasından kampanya ve drop bilgilerini çıkarır.

    Sayfa Rust Twitch drop'larının tamamını (başlamamış/kilitli olanlar dahil)
    listeler; Twitch API'si ise henüz başlamamış kampanyaları döndürmez.
    """
    if not html:
        return []
    baslik_m = re.search(r'<h2 class="event-title"[^>]*>(.*?)</h2>', html, re.S)
    if not baslik_m:
        return []
    baslik = unescape(re.sub(r"<[^>]+>", "", baslik_m.group(1))).strip()
    if not baslik:
        return []

    tarihler = re.findall(r'class="date"[^>]*data-date-id="[^"]*-(\d{10,})"', html)
    baslangic = bitis = ""
    if tarihler:
        try:
            baslangic = datetime.fromtimestamp(int(tarihler[0]), tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        except (ValueError, OSError, OverflowError):
            baslangic = ""
    if len(tarihler) > 1:
        try:
            bitis = datetime.fromtimestamp(int(tarihler[1]), tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        except (ValueError, OSError, OverflowError):
            bitis = ""

    kampanya_id = f"fp-twitch-{_fp_slug(baslik)}"
    droplar: list[dict[str, Any]] = []
    for i, blok in enumerate(re.findall(r'<a\b[^>]*class="drop-box"[^>]*>(.*?)</a>', html, re.S)):
        ad_m = re.search(r'class="drop-type"[^>]*>(.*?)</span>', blok, re.S)
        if not ad_m:
            continue
        ad = unescape(re.sub(r"<[^>]+>", "", ad_m.group(1))).strip()
        if not ad:
            continue
        sure_m = re.search(r'class="drop-time"[^>]*>.*?<span>(.*?)</span>', blok, re.S)
        sure = unescape(re.sub(r"<[^>]+>", "", sure_m.group(1))).strip() if sure_m else ""
        dakika = _fp_sure_dakika(sure)
        if dakika <= 0:
            continue
        droplar.append({
            "id": f"{kampanya_id}-drop-{i}-{_fp_slug(ad)}",
            "name": ad,
            "requiredMinutesWatched": dakika,
            "requiredSubs": 0,
            "benefitEdges": [],
        })
    if not droplar:
        return []
    return [{
        "id": kampanya_id,
        "name": baslik,
        "game": {"displayName": "Rust", "name": "Rust", "id": "263490", "slug": "rust"},
        "startAt": baslangic,
        "endAt": bitis,
        "allow": {"channels": []},
        "timeBasedDrops": droplar,
    }]


class TwitchAPI:

    def __init__(self, auth_token: str) -> None:
        auth_token = (auth_token or "").strip().strip('"').strip("'")
        if auth_token.lower().startswith("oauth:"):
            auth_token = auth_token[6:].strip()
        self.auth_token: str = auth_token
        self._oturum: Optional[aiohttp.ClientSession] = None
        self.kullanici_id: Optional[int] = None
        self.device_id: str = _rastgele_hex(32)
        self.session_id: str = _rastgele_hex(16)
        self.play_session_id: Optional[str] = None
        self.stream_m3u8_url: Optional[str] = None
        self.minutes_logged: int = 0
        self.mevcut_izlenen_kanal: Optional[str] = None

    async def oturum_al(self) -> aiohttp.ClientSession:
        if self._oturum is None or self._oturum.closed:
            zaman_asimi = aiohttp.ClientTimeout(total=20, sock_connect=8)
            resolver = aiohttp.ThreadedResolver()
            connector = aiohttp.TCPConnector(
                ssl=vds_uyumlu_ssl_context(),
                resolver=resolver,
                ttl_dns_cache=300,
                enable_cleanup_closed=True,
                force_close=False,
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

    async def _gql_istek(
        self, payload: dict[str, Any] | list[dict[str, Any]]
    ) -> Any:
        son_hata = None
        for deneme in range(3):
            try:
                oturum = await self.oturum_al()
                basliklar = _gql_basliklar(self.auth_token, self.device_id, self.session_id)
                async with oturum.post(GQL_URL, json=payload, headers=basliklar) as yanit:
                    yanit.raise_for_status()
                    sonuc = await yanit.json()
                    op_name = ""
                    if isinstance(payload, dict):
                        op_name = payload.get("operationName", "")
                    logger.debug(f"GQL yanit ({op_name}): {sonuc}")
                    return sonuc
            except (aiohttp.ClientConnectorError, aiohttp.ServerDisconnectedError, asyncio.TimeoutError) as e:
                son_hata = e
                logger.warning(f"GQL istek baglanti hatasi ({deneme+1}/3), tekrar deneniyor: {e}")
                if self._oturum and not self._oturum.closed:
                    await self._oturum.close()
                self._oturum = None
                await asyncio.sleep(1.0)
            except Exception:
                raise
        if son_hata:
            raise son_hata

    async def token_dogrula(self) -> tuple[bool, str]:
        if not self.auth_token:
            return False, "Auth token boş olamaz."
        basliklar = {"Authorization": f"OAuth {self.auth_token}"}
        son_hata = None
        for deneme in range(3):
            try:
                oturum = await self.oturum_al()
                async with oturum.get(
                    "https://id.twitch.tv/oauth2/validate", headers=basliklar
                ) as yanit:
                    if yanit.status == 200:
                        veri = await yanit.json()
                        self.kullanici_id = int(veri["user_id"])
                        logger.info(f"Token gecerli. Kullanici ID: {self.kullanici_id}")
                        return True, ""
                    elif yanit.status == 401:
                        logger.error("Token gecersiz (HTTP 401).")
                        return False, "Token süresi dolmuş veya geçersiz (HTTP 401). Twitch'ten yeni bir auth-token alın."
                    elif yanit.status == 403:
                        logger.error("Erisim engellendi (HTTP 403).")
                        return False, "Twitch erişimi engelledi (HTTP 403). VDS IP adresiniz kısıtlanmış olabilir."
                    else:
                        logger.error(f"Beklenmeyen HTTP durumu: {yanit.status}")
                        return False, f"Twitch beklenmeyen yanıt verdi (HTTP {yanit.status})."
            except (aiohttp.ClientConnectorError, aiohttp.ServerDisconnectedError, asyncio.TimeoutError) as e:
                son_hata = e
                logger.warning(f"Token dogrulama baglanti hatasi ({deneme+1}/3): {e}")
                if self._oturum and not self._oturum.closed:
                    await self._oturum.close()
                self._oturum = None
                await asyncio.sleep(1.0)
            except Exception as e:
                logger.error(f"Token dogrulama hatasi: {e}")
                return False, f"Bağlantı hatası: {e}"
        if son_hata:
            return False, f"Twitch sunucusuna bağlanılamadı ({son_hata}). Lütfen VDS internet bağlantısını kontrol edin."
        return False, "Bilinmeyen bir hata oluştu."

    async def facepunch_twitch_kampanyalari_getir(self) -> list[dict[str, Any]]:
        """twitch.facepunch.com sayfasındaki güncel/yaklaşan kampanyaları döndürür.

        Hata durumunda boş liste döner; çağıran taraf diğer kaynaklarla devam eder.
        """
        try:
            oturum = await self.oturum_al()
            async with oturum.get(
                _FP_TWITCH_URL, timeout=aiohttp.ClientTimeout(total=12)
            ) as yanit:
                if yanit.status != 200:
                    return []
                html = await yanit.text()
        except Exception as e:  # noqa: BLE001
            logger.debug(f"twitch.facepunch.com alinamadi: {e}")
            return []
        try:
            return facepunch_twitch_html_ayikla(html)
        except Exception as e:  # noqa: BLE001
            logger.debug(f"twitch.facepunch.com ayristirilamadi: {e}")
            return []

    async def envanter_getir(self) -> dict[str, Any]:
        """Inventory sorgusunu kullanarak devam eden kampanyalari getirir.
        Bu sorgu integrity check'ten etkilenmez."""
        payload = _persisted_query(
            "Inventory",
            "8337eb8541b314040b0edde0c09c5c7a2783ba1960aa9edfbf3bac16d0fec404",
            variables={"fetchRewardCampaigns": False},
        )
        try:
            yanit = await self._gql_istek(payload)
        except aiohttp.ClientResponseError as e:
            logger.error(f"Envanter HTTP hatasi: {e.status}")
            return {}
        if "errors" in yanit:
            logger.error(f"Envanter GQL hatasi: {yanit['errors']}")
            return {}
        try:
            return yanit["data"]["currentUser"]["inventory"] or {}
        except (KeyError, TypeError) as e:
            logger.error(f"Envanter parse hatasi: {e}")
            return {}

    async def tum_kampanyalari_getir(self) -> list[dict[str, Any]]:
        """ViewerDropsDashboard sorgusu ile tum kullanilabilir kampanyalari getirir.
        Integrity check takilursa bos liste doner (catch edilir).
        Detayli drop bilgileri icin her kampanya icin DropCampaignDetails de cekilir."""
        payload = _persisted_query(
            "ViewerDropsDashboard",
            "c16bb890cc8ce7647a96ee69cd313d423a378a3dedadf630a1017cde18975feb",
            variables={"fetchRewardCampaigns": False},
        )
        try:
            yanit = await self._gql_istek(payload)
        except aiohttp.ClientResponseError:
            return []
        if "errors" in yanit:
            logger.warning(f"ViewerDropsDashboard hatasi (integrity?): {yanit['errors']}")
            return []
        try:
            data = yanit.get("data")
            if data is None:
                return []
            current_user = data.get("currentUser")
            if current_user is None:
                return []
            kampanyalar = current_user.get("dropCampaigns")
            if kampanyalar is None:
                return []
            
            aktif_kampanyalar = [k for k in kampanyalar if k.get("status") in ("ACTIVE", "UPCOMING")]
            
            # Her kampanya icin detayli drop bilgisini cek (timeBasedDrops + self edge)
            if self.kullanici_id is not None:
                detayli_kampanyalar = []
                for kamp in aktif_kampanyalar:
                    camp_id = kamp.get("id", "")
                    if not camp_id:
                        detayli_kampanyalar.append(kamp)
                        continue
                    try:
                        detay_payload = _persisted_query(
                            "DropCampaignDetails",
                            "039277bf98f3130929262cc7c6efd9c141ca3749cb6dca442fc8ead9a53f77c1",
                            variables={
                                "channelLogin": str(self.kullanici_id),
                                "dropID": camp_id,
                            },
                        )
                        detay_yanit = await self._gql_istek(detay_payload)
                        if "errors" not in detay_yanit:
                            detay_data = detay_yanit.get("data", {}).get("user", {}).get("dropCampaign")
                            if detay_data is not None:
                                detayli_kampanyalar.append(detay_data)
                                continue
                    except Exception as e:
                        logger.debug(f"DropCampaignDetails hatasi ({camp_id}): {e}")
                    detayli_kampanyalar.append(kamp)
                
                return detayli_kampanyalar
            
            return aktif_kampanyalar
        except (KeyError, TypeError) as e:
            logger.error(f"ViewerDropsDashboard parse hatasi: {e}")
            return []

    async def kanal_droplari(self, kanal_id: str) -> list[dict[str, Any]]:
        """AvailableDrops - belirli bir kanaldaki mevcut drop kampanyalarini getirir.
        Bu sorgu integrity check'ten etkilenmez."""
        payload = _persisted_query(
            "DropsHighlightService_AvailableDrops",
            "782dad0f032942260171d2d80a654f88bdd0c5a9dddc392e9bc92218a0f42d20",
            variables={"channelID": kanal_id},
        )
        try:
            yanit = await self._gql_istek(payload)
        except aiohttp.ClientResponseError as e:
            logger.error(f"AvailableDrops HTTP hatasi: {e.status}")
            return []
        if "errors" in yanit:
            logger.error(f"AvailableDrops GQL hatasi: {yanit['errors']}")
            return []
        try:
            channel_data = yanit["data"]["channel"]
            if channel_data is None:
                return []
            campaigns = channel_data.get("viewerDropCampaigns")
            return campaigns if campaigns else []
        except (KeyError, TypeError) as e:
            logger.error(f"AvailableDrops parse hatasi: {e}")
            return []

    async def canli_kanallar(self, oyun_slug: str, limit: int = 30, sadece_drops: bool = True) -> list[dict[str, Any]]:
        """Canlı kanalları izleyici sayısına göre getirir. sadece_drops=True iken yalnızca
        "Drops Enabled" etiketli yayınlar gelir (drop kazandıran yayınlar bunlardır)."""
        sonuc = await self._canli_kanallar_ham(oyun_slug, limit, [DROPS_ETIKETI] if sadece_drops else [])
        if not sonuc and sadece_drops:
            # Etiket filtresi hiç yayın döndürmediyse filtresiz dene (etiket kimliği değişmiş olabilir)
            sonuc = await self._canli_kanallar_ham(oyun_slug, limit, [])
        return sonuc

    async def _canli_kanallar_ham(self, oyun_slug: str, limit: int, etiketler: list[str]) -> list[dict[str, Any]]:
        payload = _persisted_query(
            "DirectoryPage_Game",
            "86bcceb4e8b1a51256ff8eed8bd8aae4acacf80d737efe904f84f3aeadf8cafd",
            variables={
                "limit": limit,
                "slug": oyun_slug,
                "imageWidth": 50,
                "includeCostreaming": False,
                "options": {
                    "broadcasterLanguages": [],
                    "freeformTags": None,
                    "includeRestricted": ["SUB_ONLY_LIVE"],
                    "recommendationsContext": {"platform": "web"},
                    "sort": "VIEWER_COUNT",
                    "systemFilters": [],
                    "tags": etiketler,
                    "requestID": "JIRA-VXP-2397",
                },
                "sortTypeIsRecency": False,
            },
        )
        try:
            yanit = await self._gql_istek(payload)
        except aiohttp.ClientResponseError as e:
            logger.error(f"Canli kanal HTTP hatasi: {e.status}")
            return []
        if "errors" in yanit:
            logger.error(f"Canli kanal GQL hatasi: {yanit['errors']}")
            return []
        try:
            game_data = yanit["data"].get("game")
            if game_data is None:
                return []
            streams = game_data.get("streams")
            if streams is None:
                return []
            edges = streams.get("edges", [])
            return [edge["node"] for edge in edges if edge.get("node")]
        except (KeyError, TypeError) as e:
            logger.error(f"Canli kanal parse hatasi: {e}")
            return []

    async def drop_ilerlemesi(self, kanal_id: str) -> Optional[dict[str, Any]]:
        payload = _persisted_query(
            "DropCurrentSessionContext",
            "4d06b702d25d652afb9ef835d2a550031f1cf762b193523a92166f40ea3d142b",
            variables={
                "channelID": kanal_id,
                "channelLogin": "",
            },
        )
        try:
            yanit = await self._gql_istek(payload)
        except aiohttp.ClientResponseError:
            return None
        if "errors" in yanit:
            return None
        try:
            return yanit["data"]["currentUser"]["dropCurrentSession"]
        except (KeyError, TypeError):
            return None

    async def drop_talep_et(self, drop_instance_id: str) -> bool | str:
        payload = _persisted_query(
            "DropsPage_ClaimDropRewards",
            "a455deea71bdc9015b78eb49f4acfbce8baa7ccbedd28e549bb025bd0f751930",
            variables={
                "input": {
                    "dropInstanceID": drop_instance_id,
                },
            },
        )
        try:
            yanit = await self._gql_istek(payload)
            if "errors" in yanit:
                for err in yanit["errors"]:
                    if err.get("message") == "failed integrity check" or err.get("extensions", {}).get("code") == "IntegrityCheckFailed":
                        logger.warning(f"Drop talep integrity engeline takildi: {drop_instance_id}")
                        return "INTEGRITY_REQUIRED"
                logger.error(f"Drop talep GQL hatasi: {yanit['errors']}")
                return False
            veri = yanit.get("data", {})
            claim_data = veri.get("claimDropRewards")
            if claim_data is None:
                return False
            durum = claim_data.get("status", "")
            if durum in ("ELIGIBLE_FOR_ALL", "DROP_INSTANCE_ALREADY_CLAIMED"):
                logger.info(f"Drop talep basarili: {drop_instance_id} (durum={durum})")
                return True
            logger.warning(f"Drop talep beklenmeyen durum: {durum}")
            return False
        except (aiohttp.ClientError, KeyError, TypeError) as e:
            logger.error(f"Drop talep hatasi: {e}")
            return False

    async def get_stream_url(self, kanal_login: str) -> Optional[str]:
        """Kanalın HLS stream playlist URL'sini döndürür."""
        if self.stream_m3u8_url and self.mevcut_izlenen_kanal == kanal_login:
            return self.stream_m3u8_url

        oturum = await self.oturum_al()
        basliklar = _gql_basliklar(self.auth_token, self.device_id, self.session_id)
        token_gql = {
            "query": """
            query PlaybackAccessToken($login: String!, $playerType: String!) {
              streamPlaybackAccessToken(channelName: $login, params: {platform: "web", playerBackend: "mediaplayer", playerType: $playerType}) {
                value
                signature
              }
            }
            """,
            "variables": {"login": kanal_login, "playerType": "site"}
        }
        try:
            async with oturum.post(GQL_URL, json=token_gql, headers=basliklar) as r:
                res = await r.json()
                sig_data = res.get("data", {}).get("streamPlaybackAccessToken") or {}
                sig = sig_data.get("signature")
                token_val = sig_data.get("value")
                if not sig or not token_val:
                    return None

                import urllib.parse
                usher_url = (
                    f"https://usher.ttvnw.net/api/channel/hls/{kanal_login}.m3u8?"
                    f"client_id={CLIENT_ID}&token={urllib.parse.quote(token_val)}&sig={sig}"
                    f"&allow_source=true&allow_audio_only=true"
                )
                async with oturum.get(usher_url, headers=basliklar) as ur:
                    if ur.status != 200:
                        return None
                    m3u8 = await ur.text()
                    stream_urls = [l.strip() for l in m3u8.splitlines() if l.strip().startswith("http")]
                    if stream_urls:
                        # En düşük kalite / son kaliteyi seç (hafif ve hızlıdır)
                        self.stream_m3u8_url = stream_urls[-1]
                        self.mevcut_izlenen_kanal = kanal_login
                        return self.stream_m3u8_url
        except Exception as e:
            logger.debug(f"Stream URL alma hatasi: {e}")
            return None
        return None

    async def izleme_gonder(
        self,
        kanal_id: str,
        kanal_login: str,
        broadcast_id: str,
        oyun_adi: str,
        oyun_id: str,
    ) -> bool:
        if self.kullanici_id is None:
            logger.error("Kullanici ID bilinmiyor, izleme gonderilemez.")
            return False

        oturum = await self.oturum_al()

        # 1. HLS Stream Video Chunk'larına HEAD isteği göndererek Twitch Drop sayacını anında ilerlet
        stream_url = await self.get_stream_url(kanal_login)
        hls_basarili = False
        if stream_url:
            try:
                zaman_asimi = aiohttp.ClientTimeout(total=8)
                async with oturum.get(stream_url, headers={"Connection": "close"}, timeout=zaman_asimi) as r:
                    if r.status == 200:
                        chunks_text = await r.text()
                        import re
                        chunks_text = re.sub(r'"url": ?".+}",', '', chunks_text)
                        chunks = [c.strip() for c in chunks_text.splitlines() if c.strip().startswith("http")]
                        if chunks:
                            for c_url in chunks:
                                try:
                                    async with oturum.head(c_url, timeout=aiohttp.ClientTimeout(total=3)):
                                        pass
                                except Exception:
                                    pass
                            hls_basarili = True
                    elif r.status in (404, 403):
                        self.stream_m3u8_url = None
            except Exception as e:
                logger.debug(f"Chunk HEAD hatasi: {e}")
                self.stream_m3u8_url = None

        # 2. Aynı anda Spade minute-watched event'i de gönder (çift güvenlik)
        self.minutes_logged += 1
        if not self.play_session_id:
            self.play_session_id = _rastgele_hex(32)

        simdi = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        watch_payload = [
            {
                "event": "minute-watched",
                "properties": {
                    "broadcast_id": str(broadcast_id),
                    "channel": str(kanal_login),
                    "channel_id": str(kanal_id),
                    "client_time": simdi,
                    "game": str(oyun_adi),
                    "game_id": str(oyun_id),
                    "hidden": False,
                    "is_live": True,
                    "live": True,
                    "logged_in": True,
                    "minutes_logged": self.minutes_logged,
                    "muted": False,
                    "player": "site",
                    "play_session_id": self.play_session_id,
                    "quality": "auto",
                    "user_id": str(self.kullanici_id),
                },
            }
        ]

        try:
            compressed = gzip.compress(json.dumps(watch_payload, separators=(",", ":")).encode("utf-8"))
            encoded = b64encode(compressed).decode("utf-8")
            gql_payload = {
                "query": "\n mutation SendEvents($input: SendSpadeEventsInput!) {\n sendSpadeEvents(input: $input) {\n statusCode\n}\n}\n",
                "variables": {"input": {"data": encoded, "repository": "twilight", "encoding": "GZIP_B64"}},
            }
            basliklar = _gql_basliklar(self.auth_token, self.device_id, self.session_id)
            basliklar["Referer"] = f"https://www.twitch.tv/{kanal_login}"
            async with oturum.post(GQL_URL, json=gql_payload, headers=basliklar):
                pass
        except Exception:
            pass

        return hls_basarili or True

    async def kanal_bilgisi(self, kanal_login: str) -> Optional[dict[str, Any]]:
        payload = _persisted_query(
            "VideoPlayerStreamInfoOverlayChannel",
            "198492e0857f6aedead9665c81c5a06d67b25b58034649687124083ff288597d",
            variables={"channel": kanal_login},
        )
        try:
            yanit = await self._gql_istek(payload)
        except aiohttp.ClientResponseError:
            return None
        if "errors" in yanit:
            return None
        try:
            return yanit["data"]["user"]
        except (KeyError, TypeError):
            return None

    async def oyun_slug_bul(self, oyun_adi: str) -> Optional[str]:
        payload = _persisted_query(
            "DirectoryGameRedirect",
            "1f0300090caceec51f33c5e20647aceff9017f740f223c3c532ba6fa59f6b6cc",
            variables={"name": oyun_adi},
        )
        try:
            yanit = await self._gql_istek(payload)
            if "errors" in yanit:
                return None
            game_data = yanit["data"]["game"]
            if game_data is None:
                return None
            return game_data.get("slug")
        except (aiohttp.ClientError, KeyError, TypeError):
            return None
