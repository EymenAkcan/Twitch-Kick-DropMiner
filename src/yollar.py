import sys
from pathlib import Path


def uygulama_klasoru() -> Path:
    """Kalıcı dosyaların (auth, ayarlar, önbellek) yeri.
    PyInstaller onefile exe'de __file__ her açılışta silinen geçici klasörü gösterir;
    bu yüzden exe çalışıyorsa exe'nin bulunduğu klasör kullanılır.
    Geliştirme sırasında ise src/ değil, projenin kök klasörü kullanılır."""
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent.parent


def kaynak_dosyasi(ad: str) -> Path:
    """Paketle birlikte gelen salt-okunur bir dosyanın yolunu bulur.

    Onefile exe'de veri dosyaları geçici `_MEIPASS` klasörüne açılır; kullanıcı
    dosyayı exe'nin yanına koyduysa önce oraya bakılır. Geliştirme sırasında
    proje kökündeki `veri/` klasörü kullanılır."""
    adaylar: list[Path] = []
    if getattr(sys, "frozen", False):
        adaylar.append(Path(sys.executable).resolve().parent / ad)
        meipass = getattr(sys, "_MEIPASS", None)
        if meipass:
            adaylar.append(Path(meipass) / ad)
    else:
        adaylar.append(Path(__file__).resolve().parent.parent / ad)
    for yol in adaylar:
        if yol.exists():
            return yol
    return adaylar[0]
