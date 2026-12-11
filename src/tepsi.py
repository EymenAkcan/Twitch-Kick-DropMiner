"""Windows sistem tepsisi (görev çubuğu bildirim alanı) desteği.

Pencere kapatıldığında uygulama arka planda çalışmaya devam eder ve görev
çubuğunun sağ altındaki simge alanında (yukarı ok) görünür. Simgeye tıklamak
pencereyi geri getirir; sağ tık menüsünden ayarlar açılabilir veya uygulamadan
tamamen çıkılabilir.

pystray bulunamazsa uygulama çalışmaya devam eder, yalnızca tepsi desteği
devre dışı kalır (gui tarafı bunu `tepsi_destekleniyor()` ile kontrol eder).
"""

from __future__ import annotations

import logging
import threading
from pathlib import Path
from typing import Callable, Optional

logger = logging.getLogger("DropMiner.tepsi")

try:  # pragma: no cover - ortama bağlı
    import pystray
    from PIL import Image, ImageDraw

    DESTEKLENIYOR = True
except Exception as hata:  # noqa: BLE001
    pystray = None  # type: ignore[assignment]
    Image = None  # type: ignore[assignment]
    ImageDraw = None  # type: ignore[assignment]
    DESTEKLENIYOR = False
    logger.warning("Sistem tepsisi kullanılamıyor: %s", hata)


def tepsi_destekleniyor() -> bool:
    """Tepsi simgesi bu ortamda oluşturulabilir mi?"""
    return DESTEKLENIYOR


class Tepsi:
    """Sistem tepsisi simgesini ve sağ tık menüsünü yönetir.

    Geri çağrılar tepsi thread'inden gelir; GUI tarafı bunları tkinter
    kuyruğuna aktarmalıdır.
    """

    def __init__(
        self,
        baslik: str,
        ikon_yolu: Optional[Path],
        goster_cb: Callable[[], None],
        ayarlar_cb: Callable[[], None],
        cikis_cb: Callable[[], None],
    ) -> None:
        self.baslik = baslik
        self._ikon_yolu = Path(ikon_yolu) if ikon_yolu else None
        self._goster_cb = goster_cb
        self._ayarlar_cb = ayarlar_cb
        self._cikis_cb = cikis_cb
        self._metinler = {"goster": "Aç", "ayarlar": "Ayarlar", "cikis": "Çıkış"}
        self._icon = None
        self._thread: Optional[threading.Thread] = None
        self._hazir = threading.Event()
        self._hata: Optional[BaseException] = None

    # ------------------------------------------------------------------ genel
    def metinleri_ayarla(self, goster: str, ayarlar: str, cikis: str) -> None:
        """Menü metinlerini (dil değişince) günceller."""
        self._metinler = {"goster": goster, "ayarlar": ayarlar, "cikis": cikis}
        if self._icon is not None:
            try:
                self._icon.menu = self._menu()
                self._icon.update_menu()
            except Exception as hata:  # noqa: BLE001
                logger.debug("Tepsi menüsü güncellenemedi: %s", hata)

    def basla(self, bekleme: float = 4.0) -> bool:
        """Tepsi simgesini oluşturup kendi thread'inde çalıştırır."""
        if not DESTEKLENIYOR:
            return False
        if self._icon is not None:
            return True
        try:
            gorsel = self._gorsel()
            self._icon = pystray.Icon("TKdropminer", gorsel, self.baslik, self._menu())
        except Exception as hata:  # noqa: BLE001
            logger.error("Tepsi simgesi oluşturulamadı: %s", hata)
            self._icon = None
            return False

        def _calistir() -> None:
            try:
                self._icon.run(setup=self._kurulum)
            except Exception as hata:  # noqa: BLE001
                self._hata = hata
                logger.error("Tepsi döngüsü başlatılamadı: %s", hata)
            finally:
                self._hazir.set()

        self._thread = threading.Thread(
            target=_calistir, name="tkdropminer-tepsi", daemon=True
        )
        self._thread.start()
        if not self._hazir.wait(bekleme):
            logger.warning("Tepsi simgesi zamanında hazır olmadı.")
        if self._hata is not None:
            self._icon = None
            return False
        logger.info("Sistem tepsisi simgesi hazır.")
        return True

    def durdur(self) -> None:
        """Tepsi simgesini kaldırır ve thread'i kapatır."""
        icon = self._icon
        self._icon = None
        if icon is not None:
            try:
                icon.stop()
            except Exception as hata:  # noqa: BLE001
                logger.debug("Tepsi simgesi durdurulamadı: %s", hata)
        thread = self._thread
        self._thread = None
        if thread is not None and thread.is_alive() and thread is not threading.current_thread():
            thread.join(timeout=2)

    def bildir(self, mesaj: str, baslik: Optional[str] = None) -> bool:
        """Tepsi balonu (bildirim) gösterir. Simge yoksa sessizce False döner."""
        icon = self._icon
        if icon is None:
            return False
        try:
            icon.notify(mesaj, baslik or self.baslik)
            return True
        except Exception as hata:  # noqa: BLE001
            logger.debug("Tepsi bildirimi gösterilemedi: %s", hata)
            return False

    def gorunur_mu(self) -> bool:
        """Simge bildirim alanında görünüyor mu?"""
        icon = self._icon
        if icon is None:
            return False
        try:
            return bool(icon.visible)
        except Exception:  # noqa: BLE001
            return False

    # ------------------------------------------------------------------ iç işler
    def _menu(self):
        return pystray.Menu(
            pystray.MenuItem(
                self._metinler["goster"],
                lambda *a: self._tetikle(self._goster_cb, *a),
                default=True,
            ),
            pystray.MenuItem(
                self._metinler["ayarlar"],
                lambda *a: self._tetikle(self._ayarlar_cb, *a),
            ),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem(
                self._metinler["cikis"],
                lambda *a: self._tetikle(self._cikis_cb, *a),
            ),
        )

    def _tetikle(self, geri_cagri: Callable[[], None], *_args) -> None:
        try:
            geri_cagri()
        except Exception:  # noqa: BLE001
            logger.exception("Tepsi menü eylemi çalıştırılamadı.")

    def _kurulum(self, icon) -> None:
        icon.visible = True
        self._hazir.set()

    def _gorsel(self):
        """İkon dosyasını yükler; bulunamazsa yeşil damla simgesi çizer."""
        if self._ikon_yolu is not None and self._ikon_yolu.exists():
            try:
                with Image.open(self._ikon_yolu) as dosya:
                    gorsel = dosya.convert("RGBA")
                return gorsel.copy()
            except Exception as hata:  # noqa: BLE001
                logger.debug("Tepsi ikonu okunamadı (%s): %s", self._ikon_yolu, hata)
        return self._varsayilan_gorsel()

    @staticmethod
    def _varsayilan_gorsel():
        boy = 64
        gorsel = Image.new("RGBA", (boy, boy), (0, 0, 0, 0))
        cizim = ImageDraw.Draw(gorsel)
        cizim.rounded_rectangle([1, 1, boy - 2, boy - 2], radius=14, fill=(31, 157, 77, 255))
        cizim.ellipse([18, 10, 46, 38], fill=(255, 255, 255, 255))
        cizim.polygon([(22, 30), (42, 30), (32, 55)], fill=(255, 255, 255, 255))
        return gorsel
