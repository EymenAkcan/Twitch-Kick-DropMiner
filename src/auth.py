import json
import logging
from pathlib import Path
from yollar import uygulama_klasoru
from typing import Any, Optional

logger = logging.getLogger("DropMiner.auth")

AUTH_FILE = uygulama_klasoru() / "auth.json"


def _auth_oku() -> dict[str, Any]:
    """auth.json içeriğini okur (bozuksa boş sözlük)."""
    if not AUTH_FILE.exists():
        return {}
    try:
        with open(AUTH_FILE, "r", encoding="utf-8-sig") as f:
            veri = json.load(f)
        return veri if isinstance(veri, dict) else {}
    except (json.JSONDecodeError, OSError) as e:
        logger.error(f"auth.json okunurken hata: {e}")
        return {}


def _auth_yaz(veri: dict[str, Any]) -> bool:
    try:
        with open(AUTH_FILE, "w", encoding="utf-8") as f:
            json.dump(veri, f, indent=2)
        return True
    except OSError as e:
        logger.error(f"auth.json yazılırken hata: {e}")
        return False


def token_yukle() -> Optional[str]:
    """auth.json dosyasından Twitch token'ını okur. Dosya yoksa veya bozuksa None döner."""
    token = str(_auth_oku().get("auth_token", "")).strip()
    if not token:
        logger.info("auth.json içinde auth_token yok.")
        return None
    return token


def token_kaydet(token: str) -> bool:
    """Twitch token'ını auth.json dosyasına kaydeder (Kick token'ı koruyarak)."""
    token = token.strip()
    if not token:
        logger.warning("Boş token kaydedilemez.")
        return False
    veri = _auth_oku()
    veri["auth_token"] = token
    if _auth_yaz(veri):
        logger.info("Twitch token auth.json dosyasına kaydedildi.")
        return True
    return False


def kick_token_yukle() -> Optional[str]:
    """auth.json dosyasından Kick oturum token'ını okur."""
    token = str(_auth_oku().get("kick_token", "")).strip()
    return token or None


def kick_token_kaydet(token: str) -> bool:
    """Kick oturum token'ını auth.json dosyasına kaydeder (Twitch token'ını koruyarak)."""
    token = token.strip()
    if not token:
        return False
    veri = _auth_oku()
    veri["kick_token"] = token
    return _auth_yaz(veri)


def token_sil() -> None:
    """auth.json dosyasını siler."""
    if AUTH_FILE.exists():
        try:
            AUTH_FILE.unlink()
            logger.info("auth.json silindi.")
        except OSError as e:
            logger.error(f"auth.json silinirken hata: {e}")


def token_kaldir() -> bool:
    """Twitch token'ını auth.json'dan kaldırır (Kick token'ını korur)."""
    veri = _auth_oku()
    if "auth_token" not in veri:
        return True
    veri.pop("auth_token", None)
    if _auth_yaz(veri):
        logger.info("Twitch token auth.json'dan kaldirildi.")
        return True
    return False


def kick_token_kaldir() -> bool:
    """Kick token'ını auth.json'dan kaldırır (Twitch token'ını korur)."""
    veri = _auth_oku()
    if "kick_token" not in veri:
        return True
    veri.pop("kick_token", None)
    if _auth_yaz(veri):
        logger.info("Kick token auth.json'dan kaldirildi.")
        return True
    return False
