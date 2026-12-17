import queue
import asyncio
import logging
import threading
import webbrowser
import tkinter as tk
from tkinter import ttk, scrolledtext, messagebox, simpledialog
from typing import Optional, Callable
from datetime import datetime

from auth import (
    token_yukle, token_kaydet, token_kaldir,
    kick_token_yukle, kick_token_kaydet, kick_token_kaldir,
)
from settings import Ayarlar
from api import TwitchAPI
from kick_api import KickAPI
from miner import DropMiner, KampanyaOzet, kategori_anahtari, kategori_uygun
from dil import t, dil_ayarla, DILLER
from tepsi import Tepsi, tepsi_destekleniyor
from yollar import kaynak_dosyasi

logger = logging.getLogger("DropMiner.gui")


class DropMinerGUI:
    """DropMiner tkinter tabanlı masaüstü arayüzü."""

    # Koyu tema renkleri
    Kuyu_BG = "#1e1e1e"
    Kuyu_FG = "#e0e0e0"
    Kuyu_ENTRY_BG = "#2d2d2d"
    Kuyu_ENTRY_FG = "#ffffff"
    Kuyu_LISTBG = "#252525"
    Kuyu_LISTFG = "#e0e0e0"
    Kuyu_BTN_BG = "#007acc"
    Kuyu_BTN_FG = "#ffffff"
    Kuyu_LOG_BG = "#1a1a1a"
    Kuyu_LOG_FG = "#4ec9b0"

    # Açık tema renkleri
    Acik_BG = "#f5f5f5"
    Acik_FG = "#1e1e1e"
    Acik_ENTRY_BG = "#ffffff"
    Acik_ENTRY_FG = "#1e1e1e"
    Acik_LISTBG = "#ffffff"
    Acik_LISTFG = "#1e1e1e"
    Acik_BTN_BG = "#007acc"
    Acik_BTN_FG = "#ffffff"
    Acik_LOG_BG = "#ffffff"
    Acik_LOG_FG = "#1e1e1e"

    # Vurgu rengi seçenekleri: (normal, açık/aktif)
    VURGU_RENKLERI: dict[str, tuple[str, str]] = {
        "mavi": ("#1f6feb", "#58a6ff"),
        "mor": ("#8957e5", "#a371f7"),
        "yesil": ("#2ea043", "#3fb950"),
        "turuncu": ("#d29922", "#e3b341"),
        "kirmizi": ("#da3633", "#f85149"),
    }

    def __init__(self) -> None:
        self.ayarlar = Ayarlar()
        dil_ayarla(self.ayarlar.dil)
        self._karanlik_tema = self._tema_karanlik_mi(self.ayarlar.tema)

        self.root = tk.Tk()
        self.root.title(t("uygulama_baslik"))
        self.root.geometry(self.ayarlar.pencere_boyut)
        self.root.minsize(1720, 600)
        if self.ayarlar.pencere_tam_ekran:
            try:
                self.root.state("zoomed")
            except tk.TclError:
                pass

        self.api: Optional[TwitchAPI] = None
        self.kick_api: Optional[KickAPI] = None
        self.miner: Optional[DropMiner] = None
        self.kick_miner: Optional[DropMiner] = None
        self._twitch_kampanyalar: list[KampanyaOzet] = []
        self._kick_kampanyalar: list[KampanyaOzet] = []
        self._async_loop: Optional[asyncio.AbstractEventLoop] = None
        self._async_thread: Optional[threading.Thread] = None
        self._gui_kuyruk: queue.Queue[Callable[[], None]] = queue.Queue()
        self._giris_yapildi = False
        self._hesap_nesli = 0
        self._kuyruk_after: Optional[str] = None
        self._senkron_after: Optional[str] = None
        self._bildirilen_drops: set[str] = set()
        self._ayar_penceresi: Optional[tk.Toplevel] = None
        self._kick_odul_penceresi: Optional[tk.Toplevel] = None
        self._son_tamamlanan: dict[str, int] = {}
        self._tepsi: Optional[Tepsi] = None
        self._tepsi_ipucu_gosterildi = False
        # Tepsiye küçültmeden önceki pencere durumu (zoomed/normal); geri açarken korunur.
        self._tepsi_oncesi_durum = "zoomed" if self.ayarlar.pencere_tam_ekran else "normal"
        self._topmost_after: Optional[str] = None
        self._kapaniyor = False
        self._platform_filtre = self.ayarlar.platform_filtre
        self._son_kampanyalar: list[KampanyaOzet] = []
        # Hesap durum etiketleri: metin yerine çeviri anahtarı saklanır ki dil
        # değişince yeniden çevrilebilsin. Varsayılan: bağlı değil.
        self._durum_anahtari: dict[str, str] = {"twitch": "bagli_degil", "kick": "bagli_degil"}

        self._pencere_simgesi_ayarla()
        self._tema_uygula()
        self._arayuz_olustur()
        self._tepsi_kur()
        self._async_dongu_baslat()
        self._gui_kuyruk_isle()
        self._anlik_senkronizasyon_dongusu()

        kayitli_token = token_yukle()
        if kayitli_token:
            # Kayıtlı token her açılışta kendiliğinden doğrulanır; mining'in başlaması "Otomatik başlat" ayarına bağlı
            self.root.after(500, self._token_dogrula)
        else:
            self._durum_ayarla("twitch", "bagli_degil", "red")
            self._log_yaz(t("hesap_girili_degil_ipucu"))
            self._log_yaz(t("token_gerekli"))

        kayitli_kick = kick_token_yukle()
        if kayitli_kick:
            self.root.after(1200, self._kick_dogrula)

        if not kayitli_token and not kayitli_kick:
            self._tabloyu_bosalt(t("token_gerekli_tablo"))

    def _pencere_simgesi_ayarla(self) -> None:
        """Pencere ve görev çubuğu simgesini ayarlar."""
        try:
            ikon = kaynak_dosyasi("tkdropminer.ico")
            if ikon.exists():
                self.root.iconbitmap(default=str(ikon))
        except (tk.TclError, OSError) as hata:
            logger.debug("Pencere simgesi ayarlanamadı: %s", hata)

    def _tepsi_kur(self) -> None:
        """Sistem tepsisi simgesini oluşturur (kullanılabiliyorsa)."""
        if not tepsi_destekleniyor():
            logger.warning("Tepsi desteği yok; kapatınca uygulama tamamen kapanacak.")
            return
        try:
            ikon = kaynak_dosyasi("tkdropminer.ico")
            self._tepsi = Tepsi(
                baslik=t("uygulama_baslik"),
                ikon_yolu=ikon if ikon.exists() else None,
                goster_cb=lambda: self._gui_kuyruk.put(self._tepsi_goster),
                ayarlar_cb=lambda: self._gui_kuyruk.put(self._tepsi_ayarlar),
                cikis_cb=lambda: self._gui_kuyruk.put(self._tam_kapat),
            )
            self._tepsi.metinleri_ayarla(t("tepsi_ac"), t("ayarlar"), t("tepsi_cikis"))
            if not self._tepsi.basla():
                self._tepsi = None
                logger.warning("Tepsi simgesi başlatılamadı; kapatınca uygulama tamamen kapanacak.")
        except Exception as hata:  # noqa: BLE001
            self._tepsi = None
            logger.error("Sistem tepsisi kurulamadı: %s", hata)

    def _tepsi_goster(self) -> None:
        """Tepsi simgesine tıklanınca pencereyi geri getirir (önceki pencere durumu korunur)."""
        try:
            durum = self._tepsi_oncesi_durum
            if self.ayarlar.pencere_tam_ekran:
                durum = "zoomed"
            self.root.deiconify()
            # Önce normal duruma alıp sonra hedeflenen duruma geçmek Windows'ta
            # tam ekran (zoomed) geri yüklemesini güvenilir kılar.
            self.root.state("normal")
            if durum == "zoomed":
                self.root.state("zoomed")
            self.root.lift()
            self.root.focus_force()
            try:
                self.root.attributes("-topmost", True)
                if self._topmost_after:
                    self.root.after_cancel(self._topmost_after)
                self._topmost_after = self.root.after(
                    200, self._topmost_kapat
                )
            except tk.TclError:
                pass
        except tk.TclError:
            pass

    def _topmost_kapat(self) -> None:
        """Geçici 'her zaman üstte' bayrağını kaldırır."""
        self._topmost_after = None
        if self._kapaniyor:
            return
        try:
            self.root.attributes("-topmost", False)
        except tk.TclError:
            pass

    def _tepsi_metinleri_guncelle(self) -> None:
        """Dil değişince tepsi menüsündeki metinleri günceller."""
        if self._tepsi is not None:
            self._tepsi.metinleri_ayarla(t("tepsi_ac"), t("ayarlar"), t("tepsi_cikis"))

    def _tepsi_ayarlar(self) -> None:
        """Tepsideki 'Ayarlar' menüsü: pencereyi geri açıp ayarları gösterir."""
        self._tepsi_goster()
        self._ayarlar_penceresi()

    @staticmethod
    def _tema_karanlik_mi(tema: str) -> bool:
        """Seçilen tema adına göre karanlık mı açık mı olduğunu döndürür (sistem teması dahil)."""
        if tema == "acik":
            return False
        if tema == "karanlik":
            return True
        try:
            import winreg
            anahtar = winreg.OpenKey(
                winreg.HKEY_CURRENT_USER,
                r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize",
            )
            deger, _ = winreg.QueryValueEx(anahtar, "AppsUseLightTheme")
            winreg.CloseKey(anahtar)
            return deger == 0
        except Exception:
            return True

    def _tema_uygula(self) -> None:
        """Karanlık veya açık temayı uygular."""
        vurgu, vurgu_acik = self.VURGU_RENKLERI.get(
            self.ayarlar.vurgu_rengi, self.VURGU_RENKLERI["mavi"]
        )
        if self._karanlik_tema:
            self.root.configure(bg=self.Kuyu_BG)
            self._style = ttk.Style()
            self._style.theme_use("clam")
            self._style.configure(".", background=self.Kuyu_BG, foreground=self.Kuyu_FG, fieldbackground=self.Kuyu_ENTRY_BG, foreground_=self.Kuyu_ENTRY_FG)
            self._style.configure("TFrame", background=self.Kuyu_BG)
            self._style.configure("TLabel", background=self.Kuyu_BG, foreground=self.Kuyu_FG)
            self._style.configure("TLabelframe", background=self.Kuyu_BG, foreground=self.Kuyu_FG)
            self._style.configure("TLabelframe.Label", background=self.Kuyu_BG, foreground=self.Kuyu_FG)
            self._style.configure("TButton", background=vurgu, foreground="#ffffff")
            self._style.map("TButton", background=[("active", vurgu_acik)], foreground=[("active", "#ffffff")])
            self._style.configure("TEntry", fieldbackground=self.Kuyu_ENTRY_BG, foreground=self.Kuyu_ENTRY_FG)
            self._style.configure("TCheckbutton", background=self.Kuyu_BG, foreground=self.Kuyu_FG)
            self._style.map("TCheckbutton", background=[("active", self.Kuyu_BG)])
            self._style.configure("TSpinbox", fieldbackground=self.Kuyu_ENTRY_BG, foreground=self.Kuyu_ENTRY_FG)
            self._style.configure("Treeview", background=self.Kuyu_LISTBG, foreground=self.Kuyu_LISTFG, fieldbackground=self.Kuyu_LISTBG, rowheight=25)
            self._style.configure("Treeview.Heading", background=self.Kuyu_ENTRY_BG, foreground=self.Kuyu_FG)
            self._style.map("Treeview", background=[("selected", vurgu)], foreground=[("selected", "#ffffff")])
            # Platform filtresi (segment düğmeleri)
            self._style.configure(
                "Filtre.Toolbutton",
                background=self.Kuyu_ENTRY_BG,
                foreground=self.Kuyu_FG,
                padding=(12, 4),
                borderwidth=0,
            )
            self._style.map(
                "Filtre.Toolbutton",
                background=[("selected", vurgu), ("active", "#3a3a3a")],
                foreground=[("selected", "#ffffff")],
            )
            self._style.configure(
                "TwitchRozet.TLabel", foreground="#a970ff", font=("TkDefaultFont", 9, "bold")
            )
            self._style.configure(
                "KickRozet.TLabel", foreground="#53fc18", font=("TkDefaultFont", 9, "bold")
            )
            self._style.configure("Twitch.TButton", foreground="#e0ccff", background="#4b2a7a")
            self._style.map(
                "Twitch.TButton",
                background=[("active", "#6a3dab")],
                foreground=[("active", "#ffffff")],
            )
            self._style.configure("Kick.TButton", foreground="#d4ffdd", background="#1c4a26")
            self._style.map(
                "Kick.TButton",
                background=[("active", "#2a6b36")],
                foreground=[("active", "#ffffff")],
            )
            for ad, renk in (("Twitch", "#9146ff"), ("Kick", "#53fc18")):
                self._style.configure(
                    f"{ad}.Horizontal.TProgressbar",
                    troughcolor=self.Kuyu_ENTRY_BG,
                    background=renk, lightcolor=renk, darkcolor=renk,
                    bordercolor=self.Kuyu_ENTRY_BG,
                )
        else:
            self.root.configure(bg=self.Acik_BG)
            self._style = ttk.Style()
            self._style.theme_use("clam")
            self._style.configure(".", background=self.Acik_BG, foreground=self.Acik_FG, fieldbackground=self.Acik_ENTRY_BG, foreground_=self.Acik_ENTRY_FG)
            self._style.configure("TFrame", background=self.Acik_BG)
            self._style.configure("TLabel", background=self.Acik_BG, foreground=self.Acik_FG)
            self._style.configure("TLabelframe", background=self.Acik_BG, foreground=self.Acik_FG)
            self._style.configure("TLabelframe.Label", background=self.Acik_BG, foreground=self.Acik_FG)
            self._style.configure("TButton", background=vurgu, foreground="#ffffff")
            self._style.map("TButton", background=[("active", vurgu_acik)], foreground=[("active", "#ffffff")])
            self._style.configure("TEntry", fieldbackground=self.Acik_ENTRY_BG, foreground=self.Acik_ENTRY_FG)
            self._style.configure("TCheckbutton", background=self.Acik_BG, foreground=self.Acik_FG)
            self._style.map("TCheckbutton", background=[("active", self.Acik_BG)])
            self._style.configure("TSpinbox", fieldbackground=self.Acik_ENTRY_BG, foreground=self.Acik_ENTRY_FG)
            self._style.configure("Treeview", background=self.Acik_LISTBG, foreground=self.Acik_LISTFG, fieldbackground=self.Acik_LISTBG, rowheight=25)
            self._style.configure("Treeview.Heading", background=self.Acik_ENTRY_BG, foreground=self.Acik_FG)
            self._style.map("Treeview", background=[("selected", vurgu)], foreground=[("selected", "#ffffff")])
            self._style.configure(
                "Filtre.Toolbutton",
                background="#e9e9e9",
                foreground=self.Acik_FG,
                padding=(12, 4),
                borderwidth=0,
            )
            self._style.map(
                "Filtre.Toolbutton",
                background=[("selected", vurgu), ("active", "#dcdcdc")],
                foreground=[("selected", "#ffffff")],
            )
            self._style.configure(
                "TwitchRozet.TLabel", foreground="#772ce8", font=("TkDefaultFont", 9, "bold")
            )
            self._style.configure(
                "KickRozet.TLabel", foreground="#1f9d4d", font=("TkDefaultFont", 9, "bold")
            )
            self._style.configure("Twitch.TButton", foreground="#4b1f8a", background="#e9dcff")
            self._style.map(
                "Twitch.TButton",
                background=[("active", "#d3b8ff")],
                foreground=[("active", "#2d1057")],
            )
            self._style.configure("Kick.TButton", foreground="#146c34", background="#dcf7e3")
            self._style.map(
                "Kick.TButton",
                background=[("active", "#b8ecc6")],
                foreground=[("active", "#0b4a22")],
            )
            for ad, renk in (("Twitch", "#772ce8"), ("Kick", "#1f9d4d")):
                self._style.configure(
                    f"{ad}.Horizontal.TProgressbar",
                    troughcolor="#d9d9d9",
                    background=renk, lightcolor=renk, darkcolor=renk,
                    bordercolor="#d9d9d9",
                )

        # Yeşil ilerleme çubuğu (drop ilerlemesi tamamlandıkça yeşil dolar)
        self._style.configure(
            "Yesil.Horizontal.TProgressbar",
            troughcolor=self.Kuyu_ENTRY_BG if self._karanlik_tema else "#d9d9d9",
            background="#2ecc71",
            lightcolor="#2ecc71",
            darkcolor="#27ae60",
            bordercolor=self.Kuyu_BG if self._karanlik_tema else self.Acik_BG,
        )

        # ComboBox renkleri: tema ile uyumlu olmazsa içindeki yazı görünmez.
        giris_bg = self.Kuyu_ENTRY_BG if self._karanlik_tema else self.Acik_ENTRY_BG
        giris_fg = self.Kuyu_ENTRY_FG if self._karanlik_tema else self.Acik_ENTRY_FG
        ok_renk = self.Kuyu_FG if self._karanlik_tema else self.Acik_FG
        self._style.configure(
            "TCombobox",
            fieldbackground=giris_bg,
            background=giris_bg,
            foreground=giris_fg,
            arrowcolor=ok_renk,
            selectbackground=giris_bg,
            selectforeground=giris_fg,
        )
        self._style.map(
            "TCombobox",
            fieldbackground=[("readonly", giris_bg), ("disabled", giris_bg), ("active", giris_bg)],
            foreground=[("readonly", giris_fg), ("disabled", "#808080"), ("active", giris_fg)],
            selectbackground=[("readonly", giris_bg), ("active", giris_bg)],
            selectforeground=[("readonly", giris_fg), ("active", giris_fg)],
            background=[("active", giris_bg), ("pressed", giris_bg)],
            arrowcolor=[("active", ok_renk), ("pressed", ok_renk)],
        )
        # Açılır listenin renkleri (dropdown)
        self.root.option_add("*TCombobox*Listbox.background", giris_bg)
        self.root.option_add("*TCombobox*Listbox.foreground", giris_fg)
        self.root.option_add("*TCombobox*Listbox.selectBackground", vurgu)
        self.root.option_add("*TCombobox*Listbox.selectForeground", "#ffffff")

        self._liste_kutulari_temasi()
        self._tablo_etiketlerini_ayarla()

    def _log_alani_temasini_uygula(self) -> None:
        """Log alanını mevcut temaya göre renklendirir."""
        if not hasattr(self, 'log_alani'):
            return
        if self._karanlik_tema:
            self.log_alani.configure(bg=self.Kuyu_LOG_BG, fg=self.Kuyu_LOG_FG, insertbackground=self.Kuyu_FG)
        else:
            self.log_alani.configure(bg=self.Acik_LOG_BG, fg=self.Acik_LOG_FG, insertbackground=self.Acik_FG)

    def _arayuz_olustur(self) -> None:
        """Ana arayüz bileşenlerini oluşturur."""
        # Üst çubuk (önce paketlenir ki üstte kalsın): ayarlar düğmesi
        tema_cerceve = ttk.Frame(self.root)
        tema_cerceve.pack(side=tk.TOP, fill=tk.X, padx=5, pady=(2, 0))
        self.ayarlar_btn = ttk.Button(
            tema_cerceve, text="⚙ " + t("ayarlar"), command=self._ayarlar_penceresi
        )
        self.ayarlar_btn.pack(side=tk.RIGHT)

        self.calisma_etiketi = ttk.Label(
            tema_cerceve, text="● " + t("durum_durduruldu"), foreground="#e67e22"
        )
        self.calisma_etiketi.pack(side=tk.LEFT)

        ana_cerceve = ttk.Frame(self.root, padding=5)
        ana_cerceve.pack(fill=tk.BOTH, expand=True)

        self._giris_paneli_olustur(ana_cerceve)
        self._kampanya_tablosu_olustur(ana_cerceve)
        self._durum_paneli_olustur(ana_cerceve)
        self._kontrol_paneli_olustur(ana_cerceve)
        self._log_paneli_olustur(ana_cerceve)

    def _giris_paneli_olustur(self, parent: ttk.Frame) -> None:
        """Twitch ve Kick hesaplarını ayrı kartlar halinde oluşturur."""
        for platform in ("Twitch", "Kick"):
            kart = ttk.LabelFrame(parent, text=platform, padding=(8, 5))
            kart.pack(fill=tk.X, pady=(0, 4))
            self._hesap_satiri_olustur(kart, platform)

        self.hesap_uyari = ttk.Label(
            parent, text="", foreground="#e67e22", wraplength=760,
        )
        self.hesap_uyari.pack(anchor="w", pady=(2, 4))
        self._hesap_uyarisini_guncelle()

    def _hesap_satiri_olustur(self, parent: ttk.Frame, platform: str) -> None:
        """Tek platform için token girişi ve hesap düğmelerini oluşturur.

        Düğmeler sağdan paketlenir; pencere daralsa bile "Bağlan" düğmesi
        görünür kalır, yalnızca token alanı daralır.
        """
        kick = platform.lower() == "kick"
        satir = ttk.Frame(parent)
        satir.pack(fill=tk.X, pady=1)
        ttk.Label(
            satir, text=platform, width=7,
            style="KickRozet.TLabel" if kick else "TwitchRozet.TLabel",
        ).pack(side=tk.LEFT)

        if kick:
            self.kick_durumu = ttk.Label(
                satir, text=t("bagli_degil"), foreground="red", width=24, anchor="w"
            )
            self.kick_durumu.pack(side=tk.RIGHT)
            self.kick_btn = ttk.Button(
                satir, text=t("baglan"), width=9, command=self._kick_dogrula
            )
            self.kick_btn.pack(side=tk.RIGHT, padx=(6, 10))
            self.kick_nasil_btn = ttk.Button(
                satir, text="?", width=3, command=self._kick_token_nasil_alinir
            )
            self.kick_nasil_btn.pack(side=tk.RIGHT, padx=(4, 0))
            self.kick_pano_btn = ttk.Button(
                satir, text=t("yapistir"), width=9, command=self._kick_panodan_yapistir
            )
            self.kick_pano_btn.pack(side=tk.RIGHT, padx=(4, 0))
            self.kick_goster_var = tk.BooleanVar(value=False)
            self.kick_goster_btn = ttk.Checkbutton(
                satir, text=t("goster"), variable=self.kick_goster_var,
                command=self._kick_goster_gizle,
            )
            self.kick_goster_btn.pack(side=tk.RIGHT, padx=(6, 0))
            self.kick_token_girdi = ttk.Entry(satir, show="*")
            self.kick_token_girdi.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 4))
            kayitli_kick = kick_token_yukle()
            if kayitli_kick:
                self.kick_token_girdi.insert(0, kayitli_kick)
        else:
            self.giris_durumu = ttk.Label(
                satir, text=t("bagli_degil"), foreground="red", width=24, anchor="w"
            )
            self.giris_durumu.pack(side=tk.RIGHT)
            self.dogrula_btn = ttk.Button(
                satir, text=t("baglan"), width=9, command=self._token_dogrula
            )
            self.dogrula_btn.pack(side=tk.RIGHT, padx=(6, 10))
            self.nasil_btn = ttk.Button(
                satir, text="?", width=3, command=self._token_nasil_alinir
            )
            self.nasil_btn.pack(side=tk.RIGHT, padx=(4, 0))
            self.pano_btn = ttk.Button(
                satir, text=t("yapistir"), width=9, command=self._panodan_yapistir
            )
            self.pano_btn.pack(side=tk.RIGHT, padx=(4, 0))
            self.goster_gizle_var = tk.BooleanVar(value=False)
            self.goster_btn = ttk.Checkbutton(
                satir, text=t("goster"), variable=self.goster_gizle_var,
                command=self._token_goster_gizle,
            )
            self.goster_btn.pack(side=tk.RIGHT, padx=(6, 0))
            self.token_girdi = ttk.Entry(satir, show="*")
            self.token_girdi.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 4))
            kayitli = token_yukle()
            if kayitli:
                self.token_girdi.insert(0, kayitli)

    def _durum_ayarla(self, platform: str, anahtar: str, renk: str) -> None:
        """Hesap durum etiketini anahtar+renkle ayarlar; dil değişince yeniden çevrilir."""
        self._durum_anahtari[platform] = anahtar
        try:
            etiket = self.giris_durumu if platform == "twitch" else self.kick_durumu
            if etiket is not None and etiket.winfo_exists():
                etiket.configure(text=t(anahtar), foreground=renk)
        except (tk.TclError, AttributeError):
            pass

    def _durumlari_yenile(self) -> None:
        """Durum etiketlerini aktif dile göre yeniden yazar (dil değişiminde)."""
        renkler = {
            "bagli": "green",
            "dogrulaniyor": "orange",
            "bagli_degil": "red",
            "hesap_girili_degil": "orange",
            "giris_basarisiz": "red",
            "baglanti_hatasi": "red",
        }
        for platform in ("twitch", "kick"):
            anahtar = self._durum_anahtari.get(platform, "bagli_degil")
            self._durum_ayarla(platform, anahtar, renkler.get(anahtar, "red"))

    def _hesap_uyarisini_guncelle(self) -> None:
        """Token eksikse hesap panelinde uyarı gösterir."""
        if not hasattr(self, "hesap_uyari"):
            return
        twitch_var = bool(self.api) or bool(token_yukle())
        kick_var = bool(self.kick_api) or bool(kick_token_yukle())
        if twitch_var or kick_var:
            self.hesap_uyari.configure(text="")
        else:
            self.hesap_uyari.configure(text=t("token_gerekli"))

    def _tablo_etiketlerini_ayarla(self) -> None:
        """Drop tablosunun platform ve ilerleme renklerini temaya göre ayarlar."""
        if not hasattr(self, "tablo") or not self.tablo.winfo_exists():
            return
        if self._karanlik_tema:
            platform_renkleri = {
                "twitch": ("#2b1b40", "#d7c2ff"),
                "kick": ("#16301b", "#c8ffd4"),
            }
            hazir_bg, hazir_fg = "#14532d", "#86efac"
            izle_fg, offline_fg = "#58d68d", "#9aa0a6"
        else:
            platform_renkleri = {
                "twitch": ("#f3ecff", "#4b1f8a"),
                "kick": ("#eafaef", "#146c34"),
            }
            hazir_bg, hazir_fg = "#dcfce7", "#166534"
            izle_fg, offline_fg = "#1e8449", "#6b7280"
        for platform, (bg, fg) in platform_renkleri.items():
            self.tablo.tag_configure(platform, background=bg, foreground=fg)
            self.tablo.tag_configure(
                f"{platform}_izleniyor", background=bg, foreground=izle_fg,
                font=("TkDefaultFont", 9, "bold"),
            )
            self.tablo.tag_configure(f"{platform}_offline", background=bg, foreground=offline_fg)
            self.tablo.tag_configure(
                f"{platform}_hazir", background=hazir_bg, foreground=hazir_fg,
                font=("TkDefaultFont", 9, "bold"),
            )

    def _kampanya_tablosu_olustur(self, parent: ttk.Frame) -> None:
        """Kampanya tablosu, kategori ve drop seçim listelerini oluşturur."""
        cerceve = ttk.LabelFrame(parent, text=t("drop_kampanyalari"), padding=5)
        cerceve.pack(fill=tk.BOTH, expand=True, pady=(0, 6))

        filtre_cerceve = ttk.Frame(cerceve)
        filtre_cerceve.pack(fill=tk.X, pady=(0, 5))

        self.filtre_var = tk.StringVar(value=self._platform_filtre)
        for deger, metin in (
            ("hepsi", t("filtre_hepsi")),
            ("twitch", "Twitch"),
            ("kick", "Kick"),
        ):
            ttk.Radiobutton(
                filtre_cerceve, text=metin, value=deger, variable=self.filtre_var,
                style="Filtre.Toolbutton", command=self._filtre_degisti,
            ).pack(side=tk.LEFT, padx=(0, 4))

        self.ozet_etiketi = ttk.Label(filtre_cerceve, text="", font=("TkDefaultFont", 9))
        self.ozet_etiketi.pack(side=tk.RIGHT)

        ic = ttk.Frame(cerceve)
        ic.pack(fill=tk.BOTH, expand=True)

        # --- Sol: kampanya tablosu ---
        sol = ttk.Frame(ic)
        sol.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        kolonlar = ("platform", "oyun", "kampanya", "drop", "ilerleme", "durum")
        self.tablo = ttk.Treeview(sol, columns=kolonlar, show="headings", height=8)

        self.tablo.heading("platform", text=t("platform"))
        self.tablo.heading("oyun", text=t("oyun"))
        self.tablo.heading("kampanya", text=t("kampanya"))
        self.tablo.heading("drop", text=t("drop"))
        self.tablo.heading("ilerleme", text=t("ilerleme"))
        self.tablo.heading("durum", text=t("durum"))

        self.tablo.column("platform", width=70, minwidth=60)
        self.tablo.column("oyun", width=110, minwidth=80)
        self.tablo.column("kampanya", width=260, minwidth=140)
        self.tablo.column("drop", width=200, minwidth=120)
        self.tablo.column("ilerleme", width=120, minwidth=90)
        self.tablo.column("durum", width=170, minwidth=100)

        scrollbar = ttk.Scrollbar(sol, orient=tk.VERTICAL, command=self.tablo.yview)
        self.tablo.configure(yscrollcommand=scrollbar.set)
        self.tablo.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        self._satir_drop: dict[str, tuple] = {}
        self._tablo_menu = tk.Menu(self.tablo, tearoff=0)
        self._tablo_menu.add_command(label=t("menu_alindi"), command=self._secili_alindi_isaretle)
        self._tablo_menu.add_separator()
        self._tablo_menu.add_command(label=t("menu_general"), command=lambda: self._secili_tur_isaretle("genel"))
        self._tablo_menu.add_command(label=t("menu_streamer"), command=lambda: self._secili_tur_isaretle("streamer"))
        self._tablo_menu.add_separator()
        self._tablo_menu.add_command(label=t("menu_sifirla"), command=self._isaretleri_sifirla)
        self.tablo.bind("<Button-3>", self._tablo_sag_tik)
        self.tablo.tag_configure("bolum", foreground="#9aa0a6", font=("TkDefaultFont", 9, "bold"))
        self._tablo_etiketlerini_ayarla()

        # --- Sağ: kategori ve drop seçimi ---
        sag = ttk.Frame(ic, width=400)
        sag.pack(side=tk.RIGHT, fill=tk.Y, padx=(8, 0))
        sag.pack_propagate(False)

        # Kategoriler (sağ tık: kategori ekle)
        kat = ttk.LabelFrame(sag, text=t("kategoriler_baslik"), padding=5)
        kat.pack(fill=tk.X)

        kat_kutu = ttk.Frame(kat)
        kat_kutu.pack(fill=tk.X)
        self.kategori_listesi = tk.Listbox(
            kat_kutu, height=8, selectmode=tk.MULTIPLE, exportselection=False,
            activestyle="none", highlightthickness=0,
        )
        kat_scroll = ttk.Scrollbar(kat_kutu, orient=tk.VERTICAL, command=self.kategori_listesi.yview)
        self.kategori_listesi.configure(yscrollcommand=kat_scroll.set)
        self.kategori_listesi.pack(side=tk.LEFT, fill=tk.X, expand=True)
        kat_scroll.pack(side=tk.RIGHT, fill=tk.Y)
        self.kategori_listesi.bind("<<ListboxSelect>>", self._kategori_secimi_degisti)
        self.kategori_listesi.bind("<Button-3>", self._kategori_sag_tik)

        # Drop seçimi
        drop_kutu = ttk.LabelFrame(sag, text=t("drop_secimi"), padding=5)
        drop_kutu.pack(fill=tk.BOTH, expand=True, pady=(6, 0))

        drop_btn = ttk.Frame(drop_kutu)
        drop_btn.pack(side=tk.BOTTOM, fill=tk.X, pady=(5, 0))
        # Önce sağdaki düğmeyi ayır, kalan alanı "Seçileni İzle" doldursun
        ttk.Button(drop_btn, text=t("otomatik_sec"), command=self._otomatik_sec).pack(side=tk.RIGHT)
        self.izle_btn = ttk.Button(drop_btn, text=t("sec_izle"), command=self._secili_dropu_izle)
        self.izle_btn.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 4))

        liste_cerceve = ttk.Frame(drop_kutu)
        liste_cerceve.pack(fill=tk.BOTH, expand=True)
        self.drop_listesi = tk.Listbox(
            liste_cerceve, height=10, selectmode=tk.BROWSE, exportselection=False,
            activestyle="none", highlightthickness=0,
        )
        drop_scroll = ttk.Scrollbar(liste_cerceve, orient=tk.VERTICAL, command=self.drop_listesi.yview)
        drop_xscroll = ttk.Scrollbar(liste_cerceve, orient=tk.HORIZONTAL, command=self.drop_listesi.xview)
        self.drop_listesi.configure(yscrollcommand=drop_scroll.set, xscrollcommand=drop_xscroll.set)
        drop_scroll.pack(side=tk.RIGHT, fill=tk.Y)
        drop_xscroll.pack(side=tk.BOTTOM, fill=tk.X)
        self.drop_listesi.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        self.drop_listesi.bind("<Double-Button-1>", lambda _e: self._secili_dropu_izle())

        self._kategori_satirlari: list[tuple[str, str]] = []
        self._drop_satirlari: list[tuple[str, str, str, str]] = []
        self._liste_guncelleniyor = False
        self._kategori_imza: tuple = ()
        self._drop_imza: tuple = ()
        # Tablo yeniden çizimini gereksiz yere tetiklememek için son içerik imzası.
        self._tablo_imza: tuple = ()
        self._liste_kutulari_temasi()

    def _liste_kutulari_temasi(self) -> None:
        """Tk Listbox'ları seçili temaya uyarlar."""
        if not hasattr(self, "kategori_listesi"):
            return
        if self._karanlik_tema:
            bg, fg = self.Kuyu_ENTRY_BG, self.Kuyu_FG
        else:
            bg, fg = "#ffffff", self.Acik_ENTRY_FG
        secim_rengi = self.VURGU_RENKLERI.get(
            self.ayarlar.vurgu_rengi, self.VURGU_RENKLERI["mavi"]
        )[0]
        for liste in (self.kategori_listesi, self.drop_listesi):
            if not liste.winfo_exists():
                continue
            liste.configure(
                bg=bg, fg=fg, selectbackground=secim_rengi, selectforeground="#ffffff",
                highlightbackground=bg, highlightcolor=bg,
            )

    def _kategori_uygun_gui(self, kamp: KampanyaOzet) -> bool:
        """Kampanyanın oyunu seçili kategorilerden biri mi?"""
        hedef = self._miner_platform(kamp.platform)
        if hedef is not None:
            return hedef.kategori_uygun(kamp)
        return kategori_uygun(kamp, set(self.ayarlar.kategoriler))

    def _kategori_listesini_guncelle(self) -> None:
        """Kategori listbox'ını mevcut kampanyalara göre doldurur."""
        if not hasattr(self, "kategori_listesi"):
            return
        secili = set(self.ayarlar.kategoriler)
        kategoriler: dict[str, str] = {"rust": "Rust"}
        for k in self._son_kampanyalar:
            # Kategori anahtarı oyun adıdır; seçimler de aynı anahtarla yapılır.
            if k.oyun_slug == "kick-odulleri":
                continue
            anahtar = kategori_anahtari(k)
            if anahtar:
                kategoriler.setdefault(anahtar, k.oyun_adi or anahtar)
        for anahtar in secili:
            kategoriler.setdefault(anahtar, anahtar.title())
        satirlar = sorted(kategoriler.items(), key=lambda x: (x[0] != "rust", x[1].lower()))
        imza = tuple(satirlar)
        if imza == self._kategori_imza:
            return
        self._kategori_imza = imza

        self._liste_guncelleniyor = True
        try:
            self.kategori_listesi.delete(0, tk.END)
            self._kategori_satirlari = []
            for i, (anahtar, ad) in enumerate(satirlar):
                self.kategori_listesi.insert(tk.END, ad)
                self._kategori_satirlari.append((anahtar, ad))
                if anahtar in secili:
                    self.kategori_listesi.selection_set(i)
        finally:
            self._liste_guncelleniyor = False

    def _kategori_secimi_degisti(self, _event=None) -> None:
        """Kategori seçimi değişince ayarları, tabloyu ve madenciliği günceller."""
        if getattr(self, "_liste_guncelleniyor", False):
            return
        secili = [
            self._kategori_satirlari[i][0]
            for i in self.kategori_listesi.curselection()
            if i < len(self._kategori_satirlari)
        ]
        if not secili:
            # En az bir kategori seçili kalsın: Rust
            for i, (anahtar, _ad) in enumerate(self._kategori_satirlari):
                if anahtar == "rust":
                    self._liste_guncelleniyor = True
                    self.kategori_listesi.selection_set(i)
                    self._liste_guncelleniyor = False
                    secili = ["rust"]
                    break
            if not secili:
                return
        if secili == self.ayarlar.kategoriler:
            return
        self.ayarlar.kategoriler = secili
        self.ayarlar.kaydet()
        for miner in self._minerler():
            miner.kategoriler = set(secili)
            miner._hedef_degisti = True
        if self._son_kampanyalar:
            self._kampanyalari_guncelle(self._son_kampanyalar)
        self._drop_listesini_guncelle()

    def _kategori_sag_tik(self, event) -> None:
        """Kategori listesine sağ tıklayınca ekleme menüsü açar."""
        menu = tk.Menu(self.root, tearoff=0)
        menu.add_command(label=t("menu_kategori_ekle"), command=self._kategori_ekle)
        try:
            menu.tk_popup(event.x_root, event.y_root)
        finally:
            menu.grab_release()

    def _kategori_ekle(self) -> None:
        """Listeye yeni bir kategori adı ekler ve seçer."""
        ad = simpledialog.askstring(
            t("menu_kategori_ekle"), t("kategori_ekle_mesaj"), parent=self.root
        )
        ad = (ad or "").strip()
        if not ad:
            return
        anahtar = ad.lower()
        if anahtar not in self.ayarlar.kategoriler:
            self.ayarlar.kategoriler.append(anahtar)
            self.ayarlar.kaydet()
        for miner in self._minerler():
            miner.kategoriler = set(self.ayarlar.kategoriler)
            miner._hedef_degisti = True
        self._kategori_imza = ()
        self._kategori_listesini_guncelle()
        if self._son_kampanyalar:
            self._kampanyalari_guncelle(self._son_kampanyalar)
        self._drop_listesini_guncelle()
        self._log_yaz(t("kategori_eklendi", kategori=ad))

    def _drop_listesini_guncelle(self) -> None:
        """İzlenebilir dropları seçim listbox'ında gösterir."""
        if not hasattr(self, "drop_listesi"):
            return
        secili_id = None
        for miner in self._minerler():
            if miner.secili_drop_idleri:
                secili_id = miner.secili_drop_idleri[0]
                break
        if secili_id is None and self.drop_listesi.curselection():
            idx = self.drop_listesi.curselection()[0]
            if idx < len(self._drop_satirlari):
                secili_id = self._drop_satirlari[idx][0]

        satirlar: list[tuple[str, str, str, str]] = []
        for kamp in self._son_kampanyalar:
            if self._platform_filtre != "hepsi" and kamp.platform != self._platform_filtre:
                continue
            if not self._kategori_uygun_gui(kamp):
                continue
            for d in kamp.droplar:
                if d.talep_edildi or d.tamamlandi or d.gereken_dakika <= 0:
                    continue
                etiket = "Kick" if kamp.platform == "kick" else "Twitch"
                metin = (
                    f"[{etiket}] {d.drop_adi} · {d.mevcut_dakika}/{d.gereken_dakika} dk"
                )
                satirlar.append((d.drop_id, kamp.kampanya_id, kamp.platform, metin))

        imza = tuple((s[0], s[3]) for s in satirlar)
        if imza == self._drop_imza:
            return
        self._drop_imza = imza

        self._liste_guncelleniyor = True
        try:
            self.drop_listesi.delete(0, tk.END)
            self._drop_satirlari = satirlar
            for i, (did, _kid, _plat, metin) in enumerate(satirlar):
                self.drop_listesi.insert(tk.END, metin)
                if secili_id and did == secili_id:
                    self.drop_listesi.selection_set(i)
                    self.drop_listesi.see(i)
        finally:
            self._liste_guncelleniyor = False

    def _secili_dropu_izle(self) -> None:
        """Listeden seçilen drop'u ilgili platformda öncelikli izleme hedefi yapar."""
        if not hasattr(self, "drop_listesi"):
            return
        secim = self.drop_listesi.curselection()
        if not secim or secim[0] >= len(self._drop_satirlari):
            self._log_yaz(t("drop_sec_once"))
            return
        drop_id, _kamp_id, platform, metin = self._drop_satirlari[secim[0]]
        miner = self._miner_platform(platform)
        if miner is None:
            self._log_yaz(t("once_giris"))
            return
        for diger in self._minerler():
            if diger is not miner:
                diger.secili_drop_idleri = []
        miner.secili_drop_idleri = [drop_id]
        miner._hedef_degisti = True
        self._log_yaz(t("drop_secildi", drop=metin))

    def _otomatik_sec(self) -> None:
        """Öncelikli drop seçimini kaldırır, otomatik seçime döner."""
        if not self._minerler():
            return
        for miner in self._minerler():
            miner.secili_drop_idleri = []
            miner._hedef_degisti = True
        if hasattr(self, "drop_listesi"):
            self.drop_listesi.selection_clear(0, tk.END)
        self._log_yaz(t("otomatik_secildi"))

    def _durum_paneli_olustur(self, parent: ttk.Frame) -> None:
        """Platform başına izleme durumu ve ilerleme çubuklarını oluşturur."""
        cerceve = ttk.LabelFrame(parent, text=t("izleme_durumu"), padding=5)
        cerceve.pack(fill=tk.X, pady=(0, 5))

        self._platform_kanal: dict[str, ttk.Label] = {}
        self._platform_bar: dict[str, ttk.Progressbar] = {}
        self._platform_yuzde: dict[str, ttk.Label] = {}

        govde = ttk.Frame(cerceve)
        govde.pack(fill=tk.X, expand=True)

        # Rehber düğmesi satırların karşısında (sağda), altında değil.
        self.rehber_btn = ttk.Button(
            govde, text=t("talep_rehberi"), command=self._talep_rehberi_goster
        )
        self.rehber_btn.pack(side=tk.RIGHT, padx=(16, 0))

        sol = ttk.Frame(govde)
        sol.pack(side=tk.LEFT, fill=tk.X, expand=True)

        for platform, ad, rozet_stil, bar_stil in (
            ("twitch", "Twitch", "TwitchRozet.TLabel", "Twitch.Horizontal.TProgressbar"),
            ("kick", "Kick", "KickRozet.TLabel", "Kick.Horizontal.TProgressbar"),
        ):
            satir = ttk.Frame(sol)
            satir.pack(fill=tk.X, pady=1)
            ttk.Label(satir, text=ad, style=rozet_stil, width=8).pack(side=tk.LEFT)
            kanal = ttk.Label(satir, text="", anchor="w")
            kanal.pack(side=tk.LEFT, fill=tk.X, expand=True)
            bar = ttk.Progressbar(
                satir, mode="determinate", maximum=100, style=bar_stil, length=900
            )
            bar.pack(side=tk.LEFT, padx=(100, 8))
            yuzde = ttk.Label(satir, text="%0", width=20, anchor="w")
            yuzde.pack(side=tk.LEFT)
            self._platform_kanal[platform] = kanal
            self._platform_bar[platform] = bar
            self._platform_yuzde[platform] = yuzde

        # Eski kodla uyumluluk için Twitch bileşenleri
        self.kanal_etiketi = self._platform_kanal["twitch"]
        self.ilerleme_cubugu = self._platform_bar["twitch"]
        self.ilerleme_etiketi = self._platform_yuzde["twitch"]

    def _kontrol_paneli_olustur(self, parent: ttk.Frame) -> None:
        """Platforma özel ve genel denetim düğmelerini tek sırada oluşturur."""
        cerceve = ttk.Frame(parent)
        cerceve.pack(fill=tk.X, pady=(0, 5))

        satir = ttk.Frame(cerceve)
        satir.pack(fill=tk.X)

        # --- İzleme: platform başına ayrı başlat ---
        izleme = ttk.LabelFrame(satir, text=t("ayarlar_izleme"), padding=(6, 4))
        izleme.pack(side=tk.LEFT, fill=tk.Y, padx=(0, 6))

        self.baslat_btn = ttk.Button(
            izleme, text=t("twitch_baslat"), style="Twitch.TButton",
            command=lambda: self._mining_baslat("twitch"), state="disabled",
        )
        self.baslat_btn.pack(side=tk.LEFT, padx=(0, 4))

        self.kick_baslat_btn = ttk.Button(
            izleme, text=t("kick_baslat"), style="Kick.TButton",
            command=lambda: self._mining_baslat("kick"), state="disabled",
        )
        self.kick_baslat_btn.pack(side=tk.LEFT, padx=(0, 4))

        self.durdur_btn = ttk.Button(
            izleme, text=t("durdur"), command=self._mining_durdur, state="disabled"
        )
        self.durdur_btn.pack(side=tk.LEFT)

        # --- Genel: tüm platformlar ---
        genel = ttk.LabelFrame(satir, text=t("ayarlar_genel"), padding=(6, 4))
        genel.pack(side=tk.LEFT, fill=tk.Y, padx=(0, 6))

        self.yenile_btn = ttk.Button(
            genel, text=t("kampanyalari_yenile"), command=self._kampanyalari_yenile,
            state="disabled",
        )
        self.yenile_btn.pack(side=tk.LEFT, padx=(0, 4))

        self.aktif_btn = ttk.Button(
            genel, text=t("aktif_drop_bul"), command=self._aktif_droplari_bul,
            state="disabled",
        )
        self.aktif_btn.pack(side=tk.LEFT, padx=(0, 4))

        # --- Twitch işlemleri ---
        twitch = ttk.LabelFrame(satir, text="Twitch", padding=(6, 4))
        twitch.pack(side=tk.LEFT, fill=tk.Y, padx=(0, 6))
        self.twitch_drop_btn = ttk.Button(
            twitch, text=t("drop_sayfasi"), style="Twitch.TButton",
            command=self._twitch_envanteri_ac
        )
        self.twitch_drop_btn.pack(side=tk.LEFT, padx=(0, 4))
        self.twitch_talep_btn = ttk.Button(
            twitch, text=t("drops_talep"), style="Twitch.TButton",
            command=lambda: self._facepunch_talep_ac("twitch")
        )
        self.twitch_talep_btn.pack(side=tk.LEFT)

        # --- Kick işlemleri ---
        kick = ttk.LabelFrame(satir, text="Kick", padding=(6, 4))
        kick.pack(side=tk.LEFT, fill=tk.Y, padx=(0, 6))
        self.kick_odul_btn = ttk.Button(
            kick, text=t("kick_sandik_oduller"), style="Kick.TButton",
            command=self._kick_odulleri_penceresi
        )
        self.kick_odul_btn.pack(side=tk.LEFT, padx=(0, 4))
        self.kick_drop_btn = ttk.Button(
            kick, text=t("drop_sayfasi"), style="Kick.TButton",
            command=self._kick_drop_sayfasini_ac
        )
        self.kick_drop_btn.pack(side=tk.LEFT, padx=(0, 4))
        self.kick_talep_btn = ttk.Button(
            kick, text=t("drops_talep"), style="Kick.TButton",
            command=lambda: self._facepunch_talep_ac("kick")
        )
        self.kick_talep_btn.pack(side=tk.LEFT)

        # --- İstek aralığı / otomatik başlat ---
        ayar = ttk.LabelFrame(satir, text=t("ayarlar"), padding=(6, 4))
        ayar.pack(side=tk.LEFT, fill=tk.Y)
        ttk.Label(ayar, text=t("istek_araligi")).pack(side=tk.LEFT, padx=(0, 5))
        self.aralik_var = tk.StringVar(value=str(self.ayarlar.istek_araligi_saniye))
        self.aralik_girdi = ttk.Spinbox(
            ayar, from_=1, to=120, width=5, textvariable=self.aralik_var,
            command=self._aralik_degisti,
        )
        self.aralik_girdi.pack(side=tk.LEFT, padx=(0, 12))

        self.otomatik_var = tk.BooleanVar(value=self.ayarlar.otomatik_baslat)
        ttk.Checkbutton(
            ayar, text=t("otomatik_baslat"), variable=self.otomatik_var,
            command=self._otomatik_degisti,
        ).pack(side=tk.LEFT)

    def _log_paneli_olustur(self, parent: ttk.Frame) -> None:
        """Log/durum alanını oluşturur."""
        cerceve = ttk.LabelFrame(parent, text=t("log"), padding=5)
        cerceve.pack(fill=tk.BOTH, expand=True)

        log_bg = self.Kuyu_LOG_BG if self._karanlik_tema else self.Acik_LOG_BG
        log_fg = self.Kuyu_LOG_FG if self._karanlik_tema else self.Acik_LOG_FG
        log_insert = self.Kuyu_FG if self._karanlik_tema else self.Acik_FG

        self.log_alani = scrolledtext.ScrolledText(
            cerceve, height=8, state="disabled", wrap=tk.WORD,
            font=("Consolas", 9),
            bg=log_bg, fg=log_fg, insertbackground=log_insert,
        )
        self.log_alani.pack(fill=tk.BOTH, expand=True)

    @staticmethod
    def _token_temizle(ham: str) -> str:
        """Panodan gelen token'daki tırnak ve oauth: önekini temizler."""
        token = (ham or "").strip().strip('"').strip("'")
        if token.lower().startswith("oauth:"):
            token = token[6:].strip()
        return token

    def _panodan_token_oku(self) -> str:
        """Panodaki token'ı temizleyerek döndürür (ana ekran token alanları kullanır)."""
        try:
            ham = self.root.clipboard_get()
        except tk.TclError:
            ham = ""
        return self._token_temizle(ham)

    def _token_goster_gizle(self) -> None:
        """Twitch token'ını göster/gizle."""
        self.token_girdi.configure(show="" if self.goster_gizle_var.get() else "*")

    def _panodan_yapistir(self) -> None:
        """Panodaki metni Twitch token alanına yapıştırır."""
        token = self._panodan_token_oku()
        if not token:
            self._log_yaz(t("pano_bos"))
            return
        self.token_girdi.delete(0, tk.END)
        self.token_girdi.insert(0, token)
        self._log_yaz(t("token_panodan_alindi"))

    def _kick_goster_gizle(self) -> None:
        """Kick token'ını göster/gizle."""
        self.kick_token_girdi.configure(show="" if self.kick_goster_var.get() else "*")

    def _kick_panodan_yapistir(self) -> None:
        """Panodaki token'ı Kick token alanına yapıştırır."""
        token = self._panodan_token_oku()
        if not token:
            self._log_yaz(t("pano_bos"))
            return
        self.kick_token_girdi.delete(0, tk.END)
        self.kick_token_girdi.insert(0, token)

    def _token_nasil_alinir(self) -> None:
        """Auth token'ın nasıl alınacağını açıklar (tarayıcıda sekme açmaz)."""
        messagebox.showinfo(t("token_nasil_baslik"), t("token_nasil_mesaj"))

    def _kick_token_nasil_alinir(self) -> None:
        """Kick oturum token'ının nasıl alınacağını açıklar."""
        messagebox.showinfo(t("kick_token_nasil_baslik"), t("kick_token_nasil_mesaj"))

    def _miner_olustur(self) -> None:
        """Bağlı platformlar için DropMiner oturumlarını oluşturur/günceller."""
        aralik = self.ayarlar.istek_araligi_saniye
        if self.api is not None:
            if self.miner is None:
                self.miner = DropMiner(
                    api=self.api,
                    istek_araligi=aralik,
                    otomatik_talep=False,
                    kick_api=None,
                    log_callback=self._log_yaz,
                    ilerleme_callback=lambda y, m: self._ilerleme_guncelle(y, m, "twitch"),
                    kanal_callback=lambda m: self._kanal_guncelle(m, "twitch"),
                    kampanya_callback=self._twitch_kampanyalari_guncelle,
                )
            else:
                self.miner.api = self.api
                self.miner.istek_araligi = aralik
        if self.kick_api is not None:
            if self.kick_miner is None:
                self.kick_miner = DropMiner(
                    api=None,
                    istek_araligi=aralik,
                    otomatik_talep=False,
                    kick_api=self.kick_api,
                    log_callback=self._log_yaz,
                    ilerleme_callback=lambda y, m: self._ilerleme_guncelle(y, m, "kick"),
                    kanal_callback=lambda m: self._kanal_guncelle(m, "kick"),
                    kampanya_callback=self._kick_kampanyalari_guncelle,
                )
            else:
                self.kick_miner.kick_bagla(self.kick_api)
                self.kick_miner.istek_araligi = aralik
        if self.miner is not None:
            self.miner.hedef_platform = "twitch"
        if self.kick_miner is not None:
            self.kick_miner.hedef_platform = "kick"
        for m in self._minerler():
            m.kategoriler = set(self.ayarlar.kategoriler)

    def _minerler(self) -> list[DropMiner]:
        """Bağlı miner oturumlarını döndürür."""
        return [m for m in (self.miner, self.kick_miner) if m is not None]

    def _herhangi_calisiyor(self) -> bool:
        """Twitch veya Kick oturumlarından biri çalışıyor mu?"""
        return any(m.calisiyor for m in self._minerler())

    def _miner_platform(self, platform: str) -> Optional[DropMiner]:
        """Platforma ait miner oturumunu döndürür."""
        return self.kick_miner if platform == "kick" else self.miner

    def _twitch_kampanyalari_guncelle(self, kampanyalar: list[KampanyaOzet]) -> None:
        """Twitch miner'ından gelen kampanyaları saklar ve birleşik listeyi çizer."""
        self._twitch_kampanyalar = list(kampanyalar or [])
        self._kampanyalari_birlestir()

    def _kick_kampanyalari_guncelle(self, kampanyalar: list[KampanyaOzet]) -> None:
        """Kick miner'ından gelen kampanyaları saklar ve birleşik listeyi çizer."""
        self._kick_kampanyalar = list(kampanyalar or [])
        self._kampanyalari_birlestir()

    @staticmethod
    def _kampanya_skoru(kamp: KampanyaOzet) -> float:
        """Kampanyanın en yüksek drop ilerlemesi (tamamlanmış droplar dahil).

        ``en_yuksek_ilerleme`` tamamlanmış dropları 0 saydığı için %100'e ulaşan
        canlı kopya, önbellekteki bayat kopyaya yenik düşebiliyordu.
        """
        return max(
            (d.ilerleme_yuzdesi for d in kamp.droplar if d.gereken_dakika > 0),
            default=0.0,
        )

    def _kampanyalari_birlestir(self) -> None:
        """Twitch ve Kick kampanyalarını tek listede birleştirip tabloyu günceller."""
        birlesik: dict[str, KampanyaOzet] = {}
        kaynak: dict[str, str] = {}
        for sahip, kampanyalar in (
            ("twitch", self._twitch_kampanyalar),
            ("kick", self._kick_kampanyalar),
        ):
            for kamp in kampanyalar:
                if kamp.platform != sahip:
                    continue
                eski = birlesik.get(kamp.kampanya_id)
                if eski is None:
                    birlesik[kamp.kampanya_id] = kamp
                    kaynak[kamp.kampanya_id] = sahip
                    continue
                yeni_skor = self._kampanya_skoru(kamp)
                eski_skor = self._kampanya_skoru(eski)
                # Daha ilerlemiş kopya kazanır; eşitlikte kendi platformunun
                # miner'ından gelen kopya tercih edilir.
                if yeni_skor > eski_skor or (
                    yeni_skor == eski_skor
                    and kamp.platform == sahip
                    and kaynak.get(kamp.kampanya_id) != sahip
                ):
                    birlesik[kamp.kampanya_id] = kamp
                    kaynak[kamp.kampanya_id] = sahip
        self._kampanyalari_guncelle(list(birlesik.values()))

    def _tabloyu_bosalt(self, mesaj: str = "") -> None:
        """Tablo, kategori/drop listeleri ve özeti temizler."""
        if hasattr(self, "tablo"):
            for item in self.tablo.get_children():
                self.tablo.delete(item)
            self._satir_drop.clear()
            self._tablo_imza = ()
            if mesaj:
                self.tablo.insert(
                    "", tk.END,
                    values=("", "", mesaj, "", "", ""),
                    tags=("bolum",),
                )
        if hasattr(self, "kategori_listesi") and self.kategori_listesi.winfo_exists():
            self.kategori_listesi.delete(0, tk.END)
            self._kategori_satirlari = []
            self._kategori_imza = ()
        if hasattr(self, "drop_listesi") and self.drop_listesi.winfo_exists():
            self.drop_listesi.delete(0, tk.END)
            self._drop_satirlari = []
            # İmza sıfırlanmazsa liste temizlendikten sonra aynı içerikle
            # yeniden doldurulmaz (hesap değişiminde liste boş kalıyordu).
            self._drop_imza = ()
        if hasattr(self, "ozet_etiketi"):
            self.ozet_etiketi.configure(text="")
        # Kategori listesi token yokken de seçili kategorileri göstermeli.
        self._kategori_listesini_guncelle()

    def _hesaplari_sifirla(self) -> None:
        """Token değişince eski oturumları kapatır ve listeyi temizler."""
        eski_api, eski_kick = self.api, self.kick_api
        for miner in self._minerler():
            try:
                miner.durdur()
            except Exception:  # noqa: BLE001
                pass
        self.miner = None
        self.kick_miner = None
        self.api = None
        self.kick_api = None
        # Eski HTTP oturumlarını sızdırmadan kapat.
        if self._async_loop is not None:
            if eski_api is not None:
                asyncio.run_coroutine_threadsafe(eski_api.kapat(), self._async_loop)
            if eski_kick is not None:
                asyncio.run_coroutine_threadsafe(eski_kick.kapat(), self._async_loop)
        self._giris_yapildi = False
        self._hesap_nesli += 1
        self._son_kampanyalar = []
        self._twitch_kampanyalar = []
        self._kick_kampanyalar = []
        kalan_var = bool(token_yukle()) or bool(kick_token_yukle())
        self._tabloyu_bosalt(
            t("hesap_yeniden_baglaniyor") if kalan_var else t("token_gerekli_tablo")
        )
        twitch_var = bool(token_yukle())
        kick_var = bool(kick_token_yukle())
        self._durum_ayarla(
            "twitch", "dogrulaniyor" if twitch_var else "bagli_degil",
            "orange" if twitch_var else "red",
        )
        self._durum_ayarla(
            "kick", "dogrulaniyor" if kick_var else "bagli_degil",
            "orange" if kick_var else "red",
        )
        for platform in ("twitch", "kick"):
            if platform in self._platform_kanal:
                self._platform_kanal[platform].configure(text="")
                self._platform_bar[platform]["value"] = 0
                self._platform_yuzde[platform].configure(text="%0")
        for btn in (
            self.baslat_btn, self.kick_baslat_btn, self.durdur_btn,
            self.yenile_btn, self.aktif_btn,
        ):
            btn.configure(state="disabled")
        self._calisma_durumu_goster(False)
        self._hesap_uyarisini_guncelle()

    def _kick_dogrula(self) -> None:
        """Ana ekrandaki Kick token'ını doğrular; alan boşsa kayıtlı token'ı siler."""
        token = self._token_temizle(self.kick_token_girdi.get())
        if not token:
            if kick_token_yukle():
                if not messagebox.askyesno(t("uyari"), t("kick_token_silme_onay")):
                    return
                kick_token_kaldir()
                self._log_yaz(t("kick_token_silindi"))
                self._hesaplari_sifirla()
                if token_yukle():
                    self.root.after(300, self._token_dogrula)
            else:
                messagebox.showwarning(t("uyari"), t("kick_token_gerekli"))
                self.kick_token_girdi.focus_set()
            return
        if self._async_loop is None:
            return

        self.kick_btn.configure(state="disabled")
        self._durum_ayarla("kick", "dogrulaniyor", "orange")
        self._log_yaz(t("kick_token_dogrulaniyor"))

        nesil = self._hesap_nesli

        async def _dogrula() -> None:
            kick = KickAPI(token)
            gecerli, hata = await kick.token_dogrula()
            if nesil != self._hesap_nesli:
                await kick.kapat()
                return
            if gecerli:
                self.kick_api = kick
                kick_token_kaydet(token)

                def _basari() -> None:
                    self._giris_yapildi = True
                    self._durum_ayarla("kick", "bagli", "green")
                    self.kick_btn.configure(state="normal")
                    self._baslat_dugmeleri_guncelle()
                    self.yenile_btn.configure(state="normal")
                    self.aktif_btn.configure(state="normal")
                    self._hesap_uyarisini_guncelle()
                self._gui_kuyruk.put(_basari)
                self._log_yaz(t("kick_giris_basarili"))

                def _uygula() -> None:
                    self._miner_olustur()
                    if self._async_loop is not None and self.kick_miner is not None:
                        asyncio.run_coroutine_threadsafe(
                            self.kick_miner.kampanyalari_yukle(sessiz=True), self._async_loop
                        )
                        if self.ayarlar.otomatik_baslat:
                            self.root.after(800, lambda: self._mining_baslat("kick"))
                self._gui_kuyruk.put(_uygula)
            else:
                await kick.kapat()

                def _hata() -> None:
                    self._durum_ayarla("kick", "giris_basarisiz", "red")
                    self.kick_btn.configure(state="normal")
                self._gui_kuyruk.put(_hata)
                self._log_yaz(hata or t("kick_token_gecersiz"))

        asyncio.run_coroutine_threadsafe(_dogrula(), self._async_loop)

    def _log_yaz(self, mesaj: str) -> None:
        """Log alanına thread-safe mesaj yazar."""
        zaman = datetime.now().strftime("%H:%M:%S")
        satirli = f"[{zaman}] {mesaj}\n"

        def _guncelle() -> None:
            self.log_alani.configure(state="normal")
            self.log_alani.insert(tk.END, satirli)
            self.log_alani.see(tk.END)
            self.log_alani.yview_moveto(1.0)
            self.log_alani.configure(state="disabled")

        self._gui_kuyruk.put(_guncelle)

    def _ilerleme_guncelle(self, yuzde: float, metin: str, platform: str = "twitch") -> None:
        """Platform ilerleme çubuğunu thread-safe günceller."""
        def _guncelle() -> None:
            cubuk = self._platform_bar.get(platform)
            etiket = self._platform_yuzde.get(platform)
            if cubuk is not None and cubuk.winfo_exists():
                cubuk["value"] = yuzde
            if etiket is not None and etiket.winfo_exists():
                etiket.configure(text=metin)
        self._gui_kuyruk.put(_guncelle)

    def _kanal_guncelle(self, metin: str, platform: str = "twitch") -> None:
        """İzlenen kanal etiketini thread-safe günceller."""
        def _guncelle() -> None:
            etiket = self._platform_kanal.get(platform)
            if etiket is not None and etiket.winfo_exists():
                etiket.configure(text=metin)
        self._gui_kuyruk.put(_guncelle)

    def _filtre_degisti(self) -> None:
        """Platform filtresi değişince tabloyu yeniden çizer."""
        self._platform_filtre = self.filtre_var.get()
        self.ayarlar.platform_filtre = self._platform_filtre
        self.ayarlar.kaydet()
        if self._platform_filtre == "twitch" and self.api is None:
            self._log_yaz(t("token_gerekli"))
        elif self._platform_filtre == "kick" and self.kick_api is None:
            self._log_yaz(t("kick_token_gerekli"))
        if self._son_kampanyalar:
            self._kampanyalari_guncelle(self._son_kampanyalar)
        self._drop_listesini_guncelle()

    def _platform_ozeti(self, kampanyalar: list[KampanyaOzet]) -> str:
        """Platform başına görünür ve hazır drop sayısını özetler."""
        sayim = {"twitch": [0, 0], "kick": [0, 0]}
        for kamp in kampanyalar:
            anahtar = "kick" if kamp.platform == "kick" else "twitch"
            for drop in kamp.droplar:
                if drop.talep_edildi:
                    continue
                sayim[anahtar][0] += 1
                if drop.talep_edilebilir:
                    sayim[anahtar][1] += 1

        def _metin(anahtar: str) -> str:
            toplam, hazir = sayim[anahtar]
            metin = t("drop_sayi", sayi=toplam)
            if hazir:
                metin += f" · {t('hazir_ek', sayi=hazir)}"
            return metin

        return t("ozet_satir", twitch=_metin("twitch"), kick=_metin("kick"))

    def _kampanyalari_guncelle(self, kampanyalar: list[KampanyaOzet]) -> None:
        """Kampanya tablosunu platform filtresine göre thread-safe günceller."""
        def _guncelle() -> None:
            if self.api is None and self.kick_api is None:
                self._son_kampanyalar = []
                self._tabloyu_bosalt(t("token_gerekli_tablo"))
                return
            self._son_kampanyalar = list(kampanyalar)

            filtre = self._platform_filtre
            gorunen = [
                k for k in kampanyalar
                if (filtre == "hepsi" or k.platform == filtre)
                and self._kategori_uygun_gui(k)
                and (not k.droplar or any(not d.talep_edildi for d in k.droplar))
            ]

            # Streamer droplari ve Genel droplari ayir ve en_yuksek_ilerleme'ye gore sirala
            streamer_droplar = sorted(
                [k for k in gorunen if k.streamer_drop],
                key=lambda x: x.en_yuksek_ilerleme,
                reverse=True
            )
            genel_droplar = sorted(
                [k for k in gorunen if not k.streamer_drop],
                key=lambda x: x.en_yuksek_ilerleme,
                reverse=True
            )

            sirali_kampanyalar = genel_droplar + streamer_droplar
            kategori_gorunen = [k for k in kampanyalar if self._kategori_uygun_gui(k)]
            ozet_metni = self._platform_ozeti(kategori_gorunen)

            aktif_drop_idleri: set[str] = set()
            aktif_kamp_idleri: set[str] = set()
            for m in self._minerler():
                if m.aktif_drop:
                    aktif_drop_idleri.add(m.aktif_drop.drop_id)
                if m.aktif_kampanya_id:
                    aktif_kamp_idleri.add(m.aktif_kampanya_id)

            # Önce satırları (değer, etiket) olarak hazırla; Tk tarafına dokunmadan
            # imza çıkar. İçerik değişmediyse tabloyu yeniden çizmeye gerek yok.
            satirlar: list[tuple[tuple, tuple, Optional[tuple]]] = []
            onceki_tur = None
            if not sirali_kampanyalar:
                satirlar.append((("", "", t("filtre_bos"), "", "", ""), ("bolum",), None))
            for kamp in sirali_kampanyalar:
                platform_adi = "Kick" if kamp.platform == "kick" else "Twitch"
                kilitli = kamp.kilitli
                if kamp.streamer_drop != onceki_tur:
                    onceki_tur = kamp.streamer_drop
                    baslik = "Streamer Drops" if onceki_tur else "General Drops"
                    satirlar.append((("", "", f"── {baslik} ──", "", "", ""), ("bolum",), None))
                tip = "Streamer Drops" if kamp.streamer_drop else "General Drops"
                kanallar_str = ""
                if kamp.izinli_kanallar:
                    kanallar_str = ", ".join(ch["name"] for ch in kamp.izinli_kanallar[:2])
                    if len(kamp.izinli_kanallar) > 2:
                        kanallar_str += f" (+{len(kamp.izinli_kanallar)-2})"
                elif kamp.kaynak_kanal_login:
                    kanallar_str = kamp.kaynak_kanal_login

                if kanallar_str:
                    kamp_metin = f"[{tip}] {kamp.kampanya_adi} ({kanallar_str})"
                else:
                    kamp_metin = f"[{tip}] {kamp.kampanya_adi}"

                if not kamp.droplar:
                    satirlar.append(((
                        platform_adi,
                        kamp.oyun_adi,
                        kamp_metin,
                        "-",
                        "-",
                        t("bagli") if kamp.hesap_bagli else t("bagli_degil"),
                    ), (kamp.platform,), None))
                else:
                    # Drop'lar süreye göre sıralı: 60 dk, 120 dk, 180 dk ...
                    for drop in sorted(kamp.droplar, key=lambda d: d.gereken_dakika):
                        # Zaten talep edilen drop'ları tabloda gösterme
                        if drop.talep_edildi:
                            continue
                        ilerleme_str = drop.ilerleme_metni

                        hedef_miner = self._miner_platform(kamp.platform)
                        canli = hedef_miner.canli_mi(kamp.kampanya_id) if hedef_miner else None
                        if kamp.streamer_drop:
                            canli_ek = t("yayinda") if canli is True else t("offline")
                        else:
                            canli_ek = t("yayinda") if canli is True else t("canli_aranıyor")

                        if kilitli:
                            durum = t("kilitli")
                        elif drop.talep_edilebilir:
                            durum = t("simdi_al")
                        elif drop.tamamlandi or drop.resmi_yuzde >= 100:
                            durum = t("tamamlandi")
                        elif drop.drop_id in aktif_drop_idleri:
                            durum = t("izleniyor", yuzde=drop.resmi_yuzde)
                        elif kamp.kampanya_id in aktif_kamp_idleri:
                            durum = t("sirada")
                        elif kamp.streamer_drop and canli is not True:
                            # Streamer offline olduğunda açıkça göster
                            durum = t("offline") + (f" (%{drop.resmi_yuzde})" if drop.mevcut_dakika > 0 else "")
                        elif drop.mevcut_dakika > 0:
                            durum = t("devam_ediyor", yuzde=drop.resmi_yuzde, canli=canli_ek)
                        elif not kamp.hesap_bagli:
                            durum = t("hesap_bagli_degil")
                        else:
                            durum = t("bekliyor", canli=canli_ek)

                        # Satır rengi: platform rengi + hazır/izleniyor/offline durumu
                        if kilitli:
                            etiketler = (f"{kamp.platform}_offline",)
                        elif drop.talep_edilebilir or drop.tamamlandi or drop.resmi_yuzde >= 100:
                            etiketler = (f"{kamp.platform}_hazir",)
                        elif drop.drop_id in aktif_drop_idleri:
                            etiketler = (f"{kamp.platform}_izleniyor",)
                        elif kamp.streamer_drop and canli is not True:
                            etiketler = (f"{kamp.platform}_offline",)
                        else:
                            etiketler = (kamp.platform,)

                        satirlar.append(((
                            platform_adi,
                            kamp.oyun_adi,
                            kamp_metin,
                            drop.drop_adi,
                            ilerleme_str,
                            durum,
                        ), etiketler, (
                            kamp.platform, kamp.kampanya_adi,
                            kamp.kaynak_kanal_login, drop.drop_adi,
                        )))

            imza = (tuple((s[0], s[1]) for s in satirlar), ozet_metni)
            if imza != self._tablo_imza:
                self._tablo_imza = imza
                y_pos = self.tablo.yview()[0] if self.tablo.get_children() else 0.0
                for item in self.tablo.get_children():
                    self.tablo.delete(item)
                self._satir_drop.clear()
                for deger, etiketler, satir_drop in satirlar:
                    iid = self.tablo.insert("", tk.END, values=deger, tags=etiketler)
                    if satir_drop is not None:
                        self._satir_drop[iid] = satir_drop
                try:
                    self.tablo.yview_moveto(y_pos)
                except Exception:
                    pass
                self.ozet_etiketi.configure(text=ozet_metni)

            self._kategori_listesini_guncelle()
            self._drop_listesini_guncelle()

        self._gui_kuyruk.put(_guncelle)

    def _tablo_sag_tik(self, event) -> None:
        satir = self.tablo.identify_row(event.y)
        if satir:
            self.tablo.selection_set(satir)
            try:
                self._tablo_menu.tk_popup(event.x_root, event.y_root)
            finally:
                self._tablo_menu.grab_release()

    def _secili_alindi_isaretle(self) -> None:
        for iid in self.tablo.selection():
            bilgi = self._satir_drop.get(iid)
            if bilgi:
                miner = self._miner_platform(bilgi[0])
                if miner:
                    miner.alindi_isaretle(*bilgi[1:])

    def _secili_tur_isaretle(self, tur: str) -> None:
        for iid in self.tablo.selection():
            bilgi = self._satir_drop.get(iid)
            if bilgi:
                miner = self._miner_platform(bilgi[0])
                if miner:
                    miner.tur_isaretle(bilgi[1], tur)

    def _isaretleri_sifirla(self) -> None:
        for miner in self._minerler():
            miner.isaretleri_sifirla()

    def _anlik_senkronizasyon_dongusu(self) -> None:
        """Her 1 saniyede bir GUI tablosunu ve ilerleme çubuklarını canlı günceller."""
        if self._kapaniyor:
            return
        for platform, miner in (("twitch", self.miner), ("kick", self.kick_miner)):
            if miner and miner.aktif_drop and not miner.aktif_drop.tamamlandi:
                drop = miner.aktif_drop
                self._platform_bar[platform]["value"] = drop.ilerleme_yuzdesi
                self._platform_yuzde[platform].configure(text=drop.ilerleme_metni)
        if self._twitch_kampanyalar or self._kick_kampanyalar:
            self._tamamlananlari_bildir()
            self._kampanyalari_birlestir()
        self._senkron_after = self.root.after(1000, self._anlik_senkronizasyon_dongusu)

    def _tamamlananlari_bildir(self) -> None:
        """Yeni tamamlanan droplar için bir kez sesli/log bildirimi gösterir."""
        for miner in self._minerler():
            for kamp in miner.kampanyalar:
                for drop in kamp.droplar:
                    if not (drop.talep_edilebilir or drop.tamamlandi) or not drop.drop_id:
                        continue
                    if drop.drop_id in self._bildirilen_drops:
                        continue
                    self._bildirilen_drops.add(drop.drop_id)
                    self._log_yaz(t("bildirim_drop_tamam", drop=drop.drop_adi))
                    try:
                        self.root.bell()
                    except tk.TclError:
                        pass
                    # Pencere tepsideyken Windows bildirimi de göster
                    try:
                        if self._tepsi is not None and not self.root.winfo_viewable():
                            self._tepsi.bildir(
                                t("bildirim_drop_tamam", drop=drop.drop_adi),
                                t("uygulama_baslik"),
                            )
                    except tk.TclError:
                        pass

    def _async_dongu_baslat(self) -> None:
        """Asyncio döngüsünü ayrı bir thread'de başlatır."""
        def _calistir() -> None:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            self._async_loop = loop
            loop.run_forever()

        self._async_thread = threading.Thread(target=_calistir, daemon=True)
        self._async_thread.start()

    def _gui_kuyruk_isle(self) -> None:
        """GUI thread'inde kuyruktaki güncellemeleri işler."""
        if self._kapaniyor:
            return
        try:
            while True:
                gorev = self._gui_kuyruk.get_nowait()
                gorev()
        except queue.Empty:
            pass
        self._kuyruk_after = self.root.after(50, self._gui_kuyruk_isle)

    def _token_dogrula(self) -> None:
        """Ana ekrandaki Twitch token'ını doğrular; alan boşsa kayıtlı token'ı siler."""
        token = self._token_temizle(self.token_girdi.get())
        if not token:
            if token_yukle():
                if not messagebox.askyesno(t("uyari"), t("token_silme_onay")):
                    return
                token_kaldir()
                self._log_yaz(t("token_silindi"))
                self._hesaplari_sifirla()
                if kick_token_yukle():
                    self.root.after(300, self._kick_dogrula)
            else:
                messagebox.showwarning(t("uyari"), t("token_gerekli"))
                self.token_girdi.focus_set()
            return

        self.dogrula_btn.configure(state="disabled")
        self._durum_ayarla("twitch", "dogrulaniyor", "orange")
        self._log_yaz(t("token_dogrulaniyor_log"))

        nesil = self._hesap_nesli

        async def _dogrula() -> None:
            try:
                api = TwitchAPI(token)
                gecerli, hata_mesaji = await api.token_dogrula()
                if nesil != self._hesap_nesli:
                    await api.kapat()
                    return
                if gecerli:
                    self.api = api
                    token_kaydet(token)

                    def _basari() -> None:
                        self._giris_yapildi = True
                        self._durum_ayarla("twitch", "bagli", "green")
                        self.dogrula_btn.configure(state="normal")
                        self._baslat_dugmeleri_guncelle()
                        self.yenile_btn.configure(state="normal")
                        self.aktif_btn.configure(state="normal")
                        self._hesap_uyarisini_guncelle()
                    self._gui_kuyruk.put(_basari)
                    self._log_yaz(t("giris_basarili_log", id=api.kullanici_id))

                    self._miner_olustur()

                    try:
                        await self.miner.kampanyalari_yukle()
                    except Exception as ke:
                        self._log_yaz(t("kampanya_ag_hatasi", hata=ke))

                    if self.ayarlar.otomatik_baslat and self._async_loop:
                        def _oto_baslat() -> None:
                            self._mining_baslat("twitch")
                        self._gui_kuyruk.put(_oto_baslat)
                    else:
                        self._log_yaz(t("baslat_ipucu"))
                else:
                    await api.kapat()
                    def _hata() -> None:
                        self._durum_ayarla("twitch", "giris_basarisiz", "red")
                        self.dogrula_btn.configure(state="normal")
                    self._gui_kuyruk.put(_hata)
                    self._log_yaz(hata_mesaji or t("token_gecersiz"))
            except Exception as e:
                def _istisna() -> None:
                    self._durum_ayarla("twitch", "baglanti_hatasi", "red")
                    self.dogrula_btn.configure(state="normal")
                self._gui_kuyruk.put(_istisna)
                self._log_yaz(t("baglanti_hatasi_log", hata=e))

        if self._async_loop:
            asyncio.run_coroutine_threadsafe(_dogrula(), self._async_loop)

    def _aktif_droplari_bul(self) -> None:
        """Canlı kanalları ve seçili kategorileri tarayarak aktif dropları bulur."""
        minerler = self._minerler()
        if not minerler or self._async_loop is None:
            messagebox.showwarning(t("uyari"), t("token_gerekli"))
            self._ayarlar_penceresi()
            return
        self._log_yaz(t("aktif_drop_taraniyor"))

        async def _tara() -> None:
            try:
                await asyncio.gather(
                    *(m.kampanyalari_yukle(sessiz=False) for m in minerler)
                )
                tum = [k for m in minerler for k in m.kampanyalar]
                uygun = [
                    k for k in tum
                    if (self._platform_filtre == "hepsi" or k.platform == self._platform_filtre)
                    and self._kategori_uygun_gui(k)
                ]
                if not uygun:
                    self._log_yaz(t("drop_bulunamadi"))
                if self.kick_api is not None:
                    kick_toplam = sum(1 for k in tum if k.platform == "kick")
                    kick_uygun = sum(1 for k in uygun if k.platform == "kick")
                    self._log_yaz(t("kick_tarama_ozeti", toplam=kick_toplam, uygun=kick_uygun))
            except Exception as e:
                self._log_yaz(t("kampanya_yenileme_hatasi", hata=e))

        asyncio.run_coroutine_threadsafe(_tara(), self._async_loop)

    def _talep_rehberi_goster(self) -> None:
        """Twitch/Kick/Facepunch üzerinden drop talep etme adımlarını gösterir."""
        messagebox.showinfo(t("talep_rehberi_baslik"), t("talep_rehberi_mesaj"))

    def _twitch_envanteri_ac(self) -> None:
        """Twitch drop envanterini tarayıcıda açar."""
        if self.api is None:
            messagebox.showwarning(t("uyari"), t("token_gerekli"))
            self.token_girdi.focus_set()
            return
        webbrowser.open("https://www.twitch.tv/drops/inventory")
        self._log_yaz(t("envanter_acildi"))

    def _facepunch_talep_ac(self, platform: str) -> None:
        """Facepunch hesap bağlama / drop talep sayfasını açar."""
        if platform == "kick":
            if self.kick_api is None:
                messagebox.showwarning(t("uyari"), t("kick_token_gerekli"))
                self.kick_token_girdi.focus_set()
                return
            webbrowser.open("https://kick.facepunch.com/connect#account")
            self._log_yaz(t("kick_talep_sayfasi_acildi"))
            return
        if self.api is None:
            messagebox.showwarning(t("uyari"), t("token_gerekli"))
            self.token_girdi.focus_set()
            return
        webbrowser.open("https://twitch.facepunch.com/connect#account")
        self._log_yaz(t("twitch_talep_sayfasi_acildi"))

    def _kick_drop_sayfasini_ac(self) -> None:
        """Kick drop kampanyaları sayfasını açar."""
        webbrowser.open("https://kick.com/drops/campaigns")
        self._log_yaz(t("kick_drop_sayfasi_acildi"))

    def _kick_odulleri_penceresi(self) -> None:
        """Kick görev/sandık ve kazanılmış ödülleri gösteren pencereyi açar."""
        if self.kick_api is None:
            if kick_token_yukle():
                self._log_yaz(t("kick_bekleniyor"))
                return
            messagebox.showwarning(t("uyari"), t("kick_token_gerekli"))
            self.kick_token_girdi.focus_set()
            return
        if self._kick_odul_penceresi is not None and self._kick_odul_penceresi.winfo_exists():
            self._kick_odul_penceresi.lift()
            return
        if self._async_loop is None:
            return

        pencere = tk.Toplevel(self.root)
        self._kick_odul_penceresi = pencere
        pencere.title(t("kick_odul_baslik"))
        pencere.geometry("880x760")
        pencere.minsize(780, 620)
        pencere.resizable(True, True)
        pencere.transient(self.root)
        arka = self.Kuyu_BG if self._karanlik_tema else self.Acik_BG
        pencere.configure(bg=arka)
        try:
            self.root.update_idletasks()
            x = self.root.winfo_x() + max(0, (self.root.winfo_width() - 880) // 2)
            y = self.root.winfo_y() + max(0, (self.root.winfo_height() - 760) // 2)
            pencere.geometry(f"880x760+{x}+{y}")
        except tk.TclError:
            pass

        # Alt düğmeler her zaman görünsün: içerikten önce alta yerleştirilir.
        alt = ttk.Frame(pencere, padding=(10, 0, 10, 10))
        alt.pack(side=tk.BOTTOM, fill=tk.X)

        icerik = ttk.Frame(pencere, padding=10)
        icerik.pack(fill=tk.BOTH, expand=True)
        ttk.Label(
            icerik, text=t("kick_odul_aciklama"), wraplength=780,
        ).pack(anchor="w", pady=(0, 6))
        durum_etiketi = ttk.Label(icerik, text="", foreground="#e67e22")
        durum_etiketi.pack(anchor="w", pady=(0, 4))

        # --- Görevler / günlük sandık ---
        gorev_cerceve = ttk.LabelFrame(icerik, text=t("kick_gorevler"), padding=6)
        gorev_cerceve.pack(fill=tk.X, pady=(0, 6))
        gorev_agaci = ttk.Treeview(
            gorev_cerceve, columns=("ad", "durum", "ilerleme"),
            show="headings", height=3, selectmode="browse",
        )
        for kolon, anahtar, genislik in (
            ("ad", "kick_gorev_adi", 320),
            ("durum", "kick_gorev_durum", 130),
            ("ilerleme", "kick_gorev_ilerleme", 150),
        ):
            gorev_agaci.heading(kolon, text=t(anahtar))
            gorev_agaci.column(kolon, width=genislik, anchor="w")
        gorev_agaci.pack(fill=tk.X)
        gorev_talep_btn = ttk.Button(
            gorev_cerceve, text=t("kick_gorev_talep"), command=lambda: _gorev_talep(),
            state="disabled",
        )
        gorev_talep_btn.pack(anchor="w", pady=(4, 0))

        # --- Açılmamış sandıklar ---
        sandik_cerceve = ttk.LabelFrame(icerik, text=t("kick_sandiklar"), padding=6)
        sandik_cerceve.pack(fill=tk.BOTH, expand=True, pady=(0, 6))
        sandik_agaci = ttk.Treeview(
            sandik_cerceve, columns=("ad", "tur", "nadirlik", "kaynak"),
            show="headings", height=4, selectmode="extended",
        )
        for kolon, anahtar, genislik in (
            ("ad", "kick_sandik_adi", 300),
            ("tur", "kick_sandik_tur", 110),
            ("nadirlik", "kick_sandik_nadirlik", 110),
            ("kaynak", "kick_sandik_kaynak", 240),
        ):
            sandik_agaci.heading(kolon, text=t(anahtar))
            sandik_agaci.column(kolon, width=genislik, anchor="w")
        sandik_agaci.pack(fill=tk.BOTH, expand=True)
        sandik_dugme = ttk.Frame(sandik_cerceve)
        sandik_dugme.pack(fill=tk.X, pady=(4, 0))
        ttk.Button(
            sandik_dugme, text=t("kick_sandik_ac"), command=lambda: _sandik_ac(False)
        ).pack(side=tk.LEFT, padx=(0, 4))
        ttk.Button(
            sandik_dugme, text=t("kick_sandik_tumunu_ac"), command=lambda: _sandik_ac(True)
        ).pack(side=tk.LEFT)

        # --- Kazanılmış ödüller ---
        odul_cerceve = ttk.LabelFrame(icerik, text=t("kick_oduller"), padding=6)
        odul_cerceve.pack(fill=tk.BOTH, expand=True)
        odul_agaci = ttk.Treeview(
            odul_cerceve, columns=("ad", "tur", "kaynak", "tarih"),
            show="headings", height=4, selectmode="browse",
        )
        for kolon, anahtar, genislik in (
            ("ad", "kick_odul_adi", 280),
            ("tur", "kick_odul_tur", 110),
            ("kaynak", "kick_odul_kaynak", 280),
            ("tarih", "kick_odul_tarih", 100),
        ):
            odul_agaci.heading(kolon, text=t(anahtar))
            odul_agaci.column(kolon, width=genislik, anchor="w")
        odul_agaci.pack(fill=tk.BOTH, expand=True)

        # --- Alt düğmeler ---
        ttk.Button(alt, text=t("yenile"), command=lambda: _yukle()).pack(side=tk.LEFT, padx=(0, 4))
        ttk.Button(
            alt, text=t("kick_drop_sayfasi"), command=self._kick_drop_sayfasini_ac
        ).pack(side=tk.LEFT, padx=(0, 4))
        ttk.Button(
            alt, text=t("kick_odul_sayfasi"),
            command=lambda: webbrowser.open("https://kick.com/drops/rewards"),
        ).pack(side=tk.LEFT)
        ttk.Button(alt, text=t("kapat"), command=lambda: _kapat()).pack(side=tk.RIGHT)

        def _kapat() -> None:
            pencere.destroy()
            self._kick_odul_penceresi = None

        pencere.protocol("WM_DELETE_WINDOW", _kapat)

        gorev_talep_edilebilir: dict[str, bool] = {}

        def _gorev_secim_guncelle(*_args: object) -> None:
            secili = gorev_agaci.selection()
            uygun = bool(secili and gorev_talep_edilebilir.get(secili[0]))
            gorev_talep_btn.configure(state="normal" if uygun else "disabled")

        gorev_agaci.bind("<<TreeviewSelect>>", _gorev_secim_guncelle)

        def _doldur_gorevler(gorevler: list[dict]) -> None:
            gorev_agaci.delete(*gorev_agaci.get_children())
            gorev_talep_edilebilir.clear()
            for gorev in gorevler:
                gid = str(gorev.get("id") or "")
                if not gid:
                    continue
                kosul = gorev.get("condition") or {}
                ilerleme = f"{kosul.get('progress', 0)}/{kosul.get('threshold', 0)}"
                if kosul.get("type") == "watch_time_minutes":
                    ilerleme += " " + t("dakika")
                durum = str(gorev.get("status") or "")
                try:
                    ilerleme_degeri = int(kosul.get("progress") or 0)
                    esik = int(kosul.get("threshold") or 0)
                except (TypeError, ValueError):
                    ilerleme_degeri = esik = 0
                gorev_talep_edilebilir[gid] = (
                    durum != "claimed" and esik > 0 and ilerleme_degeri >= esik
                )
                durum = {
                    "claimed": t("kick_durum_alindi"),
                    "in_progress": t("kick_durum_devam"),
                }.get(durum, durum)
                gorev_agaci.insert(
                    "", tk.END, iid=gid,
                    values=(gorev.get("name") or "", durum, ilerleme),
                )
            _gorev_secim_guncelle()

        def _doldur_sandiklar(sandiklar: list[dict]) -> None:
            sandik_agaci.delete(*sandik_agaci.get_children())
            for sandik in sandiklar:
                sid = str(sandik.get("id") or "")
                if not sid:
                    continue
                sandik_agaci.insert(
                    "", tk.END, iid=sid,
                    values=(
                        sandik.get("display_label") or sandik.get("name") or "",
                        sandik.get("type") or "",
                        sandik.get("rarity") or "",
                        sandik.get("source_label") or sandik.get("source") or "",
                    ),
                )

        def _doldur_oduller(oduller: list[dict]) -> None:
            odul_agaci.delete(*odul_agaci.get_children())
            for odul in oduller[:100]:
                odul_agaci.insert(
                    "", tk.END,
                    values=(
                        odul.get("display_label") or "",
                        odul.get("type") or "",
                        odul.get("source_label") or "",
                        str(odul.get("obtained_at") or "")[:10],
                    ),
                )

        def _yukle() -> None:
            kick = self.kick_api
            if kick is None or self._async_loop is None:
                return
            durum_etiketi.configure(text=t("kick_odul_yukleniyor"), foreground="#e67e22")

            async def _getir() -> None:
                try:
                    gorevler = await kick.challenge_getir()
                    sandiklar = await kick.kutulu_odulleri_getir()
                    oduller = await kick.odulleri_getir()
                except Exception as e:  # noqa: BLE001
                    hata_metni = t("kick_odul_hata", hata=e)

                    def _hata_goster(mesaj: str = hata_metni) -> None:
                        self._log_yaz(mesaj)
                        if pencere.winfo_exists():
                            durum_etiketi.configure(text=mesaj, foreground="red")

                    self._gui_kuyruk.put(_hata_goster)
                    return

                def _uygula() -> None:
                    if not pencere.winfo_exists():
                        return
                    _doldur_gorevler(gorevler)
                    _doldur_sandiklar(sandiklar)
                    _doldur_oduller(oduller)
                    durum_etiketi.configure(
                        text=t(
                            "kick_odul_ozet",
                            sandik=len(sandiklar), odul=len(oduller),
                        ),
                        foreground="",
                    )

                self._gui_kuyruk.put(_uygula)

            asyncio.run_coroutine_threadsafe(_getir(), self._async_loop)

        def _gorev_talep() -> None:
            secili = gorev_agaci.selection()
            kick = self.kick_api
            if not secili or kick is None:
                return
            challenge_id = secili[0]
            if not gorev_talep_edilebilir.get(challenge_id):
                self._log_yaz(t("kick_gorev_talep_yok"))
                return
            if not messagebox.askyesno(t("uyari"), t("kick_gorev_talep_onay")):
                return

            async def _talep() -> None:
                basarili = await kick.challenge_talep_et(challenge_id)
                hata = kick.son_talep_hatasi

                def _sonuc() -> None:
                    if basarili:
                        self._log_yaz(t("kick_gorev_alindi"))
                    else:
                        self._log_yaz(t("kick_gorev_alinamadi", hata=hata))
                    _yukle()

                self._gui_kuyruk.put(_sonuc)

            asyncio.run_coroutine_threadsafe(_talep(), self._async_loop)

        def _sandik_ac(tumu: bool) -> None:
            kick = self.kick_api
            if kick is None:
                return
            idler = list(sandik_agaci.get_children()) if tumu else list(sandik_agaci.selection())
            if not idler:
                return
            soru = t("kick_sandik_tumunu_ac_onay") if tumu else t("kick_sandik_ac_onay")
            if not messagebox.askyesno(t("uyari"), soru):
                return

            async def _ac() -> None:
                basarili = await kick.sandiklari_ac(idler)
                hata = kick.son_talep_hatasi

                def _sonuc() -> None:
                    if basarili:
                        self._log_yaz(t("kick_sandik_acildi"))
                    else:
                        self._log_yaz(t("kick_sandik_acilamadi", hata=hata))
                    _yukle()

                self._gui_kuyruk.put(_sonuc)

            asyncio.run_coroutine_threadsafe(_ac(), self._async_loop)

        _yukle()

    def _kampanyalari_yenile(self) -> None:
        """Kampanya listesini yeniden yükler."""
        minerler = self._minerler()
        if not minerler or self._async_loop is None:
            messagebox.showwarning(t("uyari"), t("token_gerekli"))
            self._ayarlar_penceresi()
            return
        self._log_yaz(t("kampanyalar_yenileniyor"))

        async def _yenile() -> None:
            try:
                await asyncio.gather(
                    *(m.kampanyalari_yukle(sessiz=False) for m in minerler)
                )
                if self.kick_api is not None:
                    tum = [k for m in minerler for k in m.kampanyalar]
                    kick_toplam = sum(1 for k in tum if k.platform == "kick")
                    kick_uygun = sum(
                        1 for k in tum
                        if k.platform == "kick" and self._kategori_uygun_gui(k)
                    )
                    self._log_yaz(t("kick_tarama_ozeti", toplam=kick_toplam, uygun=kick_uygun))
            except Exception as e:
                self._log_yaz(t("kampanya_yenileme_hatasi", hata=e))

        asyncio.run_coroutine_threadsafe(_yenile(), self._async_loop)

    def _calisma_durumu_goster(self, calisiyor: bool) -> None:
        """Üst çubuktaki çalışma durumu göstergesini günceller."""
        if not hasattr(self, "calisma_etiketi"):
            return
        if calisiyor:
            self.calisma_etiketi.configure(
                text="● " + t("durum_calisiyor"), foreground="#2ecc71"
            )
        else:
            self.calisma_etiketi.configure(
                text="● " + t("durum_durduruldu"), foreground="#e67e22"
            )

    def _baslat_dugmeleri_guncelle(self) -> None:
        """Twitch/Kick başlat düğmelerini bağlı hesaplara ve çalışma durumuna göre ayarlar."""
        twitch_calisiyor = bool(self.miner and self.miner.calisiyor)
        kick_calisiyor = bool(self.kick_miner and self.kick_miner.calisiyor)
        self.baslat_btn.configure(
            state="disabled" if twitch_calisiyor else ("normal" if self.api else "disabled")
        )
        self.kick_baslat_btn.configure(
            state="disabled" if kick_calisiyor else ("normal" if self.kick_api else "disabled")
        )
        self.durdur_btn.configure(
            state="normal" if (twitch_calisiyor or kick_calisiyor) else "disabled"
        )

    def _mining_baslat(self, platform: str = "twitch") -> None:
        """Belirtilen platformun mining oturumunu başlatır; diğeri çalışmaya devam eder."""
        miner = self._miner_platform(platform)
        if miner is None or self._async_loop is None:
            self._log_yaz(t("once_giris"))
            messagebox.showwarning(t("uyari"), t("token_gerekli"))
            self._ayarlar_penceresi()
            return
        if platform == "twitch" and self.api is None:
            messagebox.showwarning(t("uyari"), t("token_gerekli"))
            self.token_girdi.focus_set()
            return
        if platform == "kick" and self.kick_api is None:
            messagebox.showwarning(t("uyari"), t("kick_token_gerekli"))
            self.kick_token_girdi.focus_set()
            return
        uygun_kategori = [k for k in miner.kampanyalar if miner.kategori_uygun(k)]
        if not uygun_kategori:
            anahtar = "kick_kategori_ipucu" if platform == "kick" else "twitch_kategori_ipucu"
            self._log_yaz(t(anahtar))
        if miner.calisiyor:
            self._log_yaz(t("zaten_calisiyor"))
            return

        try:
            aralik = int(self.aralik_var.get())
            miner.istek_araligi = max(1, min(120, aralik))
        except ValueError:
            pass

        miner.hedef_platform = platform
        miner.baslat(self._async_loop)
        self._log_yaz(t("izleme_basladi", platform=platform.upper()))
        self._baslat_dugmeleri_guncelle()
        self._calisma_durumu_goster(True)

    def _mining_durdur(self) -> None:
        """Tüm mining oturumlarını durdurur."""
        for miner in self._minerler():
            if miner.calisiyor:
                miner.durdur()
        for platform in ("twitch", "kick"):
            self._platform_kanal[platform].configure(text="")
            self._platform_bar[platform]["value"] = 0
            self._platform_yuzde[platform].configure(text="%0")
        self._baslat_dugmeleri_guncelle()
        self._calisma_durumu_goster(False)

    def _aralik_degisti(self) -> None:
        """İstek aralığı değiştiğinde ayarları günceller."""
        try:
            deger = int(self.aralik_var.get())
            deger = max(1, min(120, deger))
            self.ayarlar.istek_araligi_saniye = deger
            self.ayarlar.kaydet()
            for miner in self._minerler():
                miner.istek_araligi = deger
        except ValueError:
            pass

    def _otomatik_degisti(self) -> None:
        """Otomatik başlat ayarını günceller."""
        self.ayarlar.otomatik_baslat = self.otomatik_var.get()
        self.ayarlar.kaydet()

    def _ayarlar_penceresi(self) -> None:
        """Tema, dil, tepsi davranışı ve talep bilgisini içeren pencere."""
        if self._ayar_penceresi is not None and self._ayar_penceresi.winfo_exists():
            self._ayar_penceresi.lift()
            return

        pencere = tk.Toplevel(self.root)
        self._ayar_penceresi = pencere
        pencere.title(t("ayarlar_baslik"))
        pencere.geometry("620x470")
        pencere.transient(self.root)
        pencere.grab_set()
        pencere.resizable(False, False)
        arka = self.Kuyu_BG if self._karanlik_tema else self.Acik_BG
        pencere.configure(bg=arka)
        try:
            self.root.update_idletasks()
            x = self.root.winfo_x() + max(0, (self.root.winfo_width() - 620) // 2)
            y = self.root.winfo_y() + max(0, (self.root.winfo_height() - 470) // 2)
            pencere.geometry(f"620x470+{x}+{y}")
        except tk.TclError:
            pass

        tema_secim = tk.StringVar(value=t(self.ayarlar.tema))
        dil_secim = tk.StringVar(value=DILLER[self.ayarlar.dil])
        vurgu_secim = tk.StringVar(value=t(self.ayarlar.vurgu_rengi))
        arka_plan = tk.BooleanVar(value=self.ayarlar.kapatinca_arka_planda)
        tam_ekran = tk.BooleanVar(value=self.ayarlar.pencere_tam_ekran)

        icerik = ttk.Frame(pencere, padding=12)
        icerik.pack(fill=tk.BOTH, expand=True)

        # --- Görünüm ---
        gorunum = ttk.LabelFrame(icerik, text=t("ayarlar_gorunum"), padding=8)
        gorunum.pack(fill=tk.X, pady=(0, 10))

        ttk.Label(gorunum, text=t("tema") + ":").grid(row=0, column=0, sticky="w", pady=2)
        ttk.Combobox(
            gorunum, textvariable=tema_secim, state="readonly", width=18,
            values=[t("karanlik"), t("acik"), t("sistem")],
        ).grid(row=0, column=1, sticky="w", padx=(8, 0), pady=2)

        ttk.Label(gorunum, text=t("dil") + ":").grid(row=1, column=0, sticky="w", pady=2)
        ttk.Combobox(
            gorunum, textvariable=dil_secim, state="readonly", width=18,
            values=[DILLER["tr"], DILLER["en"]],
        ).grid(row=1, column=1, sticky="w", padx=(8, 0), pady=2)

        ttk.Label(gorunum, text=t("vurgu_rengi") + ":").grid(row=2, column=0, sticky="w", pady=2)
        ttk.Combobox(
            gorunum, textvariable=vurgu_secim, state="readonly", width=18,
            values=[t("mavi"), t("mor"), t("yesil"), t("turuncu"), t("kirmizi")],
        ).grid(row=2, column=1, sticky="w", padx=(8, 0), pady=2)

        # --- Davranış ---
        davranis = ttk.LabelFrame(icerik, text=t("ayarlar_genel"), padding=8)
        davranis.pack(fill=tk.X)

        ttk.Checkbutton(
            davranis, text=t("arka_planda_calis"), variable=arka_plan
        ).grid(row=0, column=0, sticky="w")
        ttk.Label(davranis, text=t("arka_plan_aciklama"), wraplength=610).grid(
            row=1, column=0, sticky="w", pady=(2, 0)
        )
        ttk.Checkbutton(
            davranis, text=t("tam_ekran"), variable=tam_ekran
        ).grid(row=2, column=0, sticky="w", pady=(8, 0))

        # --- Talep bilgisi ---
        bilgi = ttk.LabelFrame(icerik, text=t("ayarlar_talep_baslik"), padding=8)
        bilgi.pack(fill=tk.X, pady=(10, 0))
        ttk.Label(bilgi, text=t("ayarlar_talep_bilgi"), wraplength=620).pack(anchor="w")
        ttk.Button(
            bilgi, text=t("talep_rehberi"), command=self._talep_rehberi_goster
        ).pack(anchor="w", pady=(6, 0))

        dugmeler = ttk.Frame(icerik)
        dugmeler.pack(fill=tk.X, pady=(10, 0))

        def _iptal() -> None:
            pencere.destroy()
            self._ayar_penceresi = None

        def _kaydet() -> None:
            secili_tema = {
                t("karanlik"): "karanlik",
                t("acik"): "acik",
                t("sistem"): "sistem",
            }.get(tema_secim.get(), "karanlik")
            dil_kodu = {v: k for k, v in DILLER.items()}.get(dil_secim.get(), "en")
            dil_degisti = dil_kodu != self.ayarlar.dil
            vurgu_kodu = {
                t("mavi"): "mavi",
                t("mor"): "mor",
                t("yesil"): "yesil",
                t("turuncu"): "turuncu",
                t("kirmizi"): "kirmizi",
            }.get(vurgu_secim.get(), "mavi")

            self.ayarlar.tema = secili_tema
            self.ayarlar.dil = dil_kodu
            self.ayarlar.vurgu_rengi = vurgu_kodu
            self.ayarlar.kapatinca_arka_planda = arka_plan.get()
            self.ayarlar.pencere_tam_ekran = tam_ekran.get()
            self.ayarlar.kaydet()
            try:
                self.root.state("zoomed" if self.ayarlar.pencere_tam_ekran else "normal")
            except tk.TclError:
                pass

            pencere.destroy()
            self._ayar_penceresi = None

            self._karanlik_tema = self._tema_karanlik_mi(self.ayarlar.tema)
            if dil_degisti:
                dil_ayarla(self.ayarlar.dil)
                self._arayuzu_yenile()
            else:
                self._tema_uygula()
                self._log_alani_temasini_uygula()
            self._log_yaz(t("ayarlar_kaydedildi"))

        ttk.Button(dugmeler, text=t("kaydet"), command=_kaydet).pack(side=tk.RIGHT)
        ttk.Button(dugmeler, text=t("iptal"), command=_iptal).pack(side=tk.RIGHT, padx=(0, 5))

    def _arayuzu_yenile(self) -> None:
        """Dil değiştiğinde arayüzü mevcut durumu koruyarak yeniden kurar."""
        twitch_girdi = self.token_girdi.get()
        kick_girdi = self.kick_token_girdi.get()
        for bilesen in self.root.winfo_children():
            bilesen.destroy()
        self._arayuz_olustur()
        self._tema_uygula()
        self._log_alani_temasini_uygula()
        for girdi, deger in ((self.token_girdi, twitch_girdi), (self.kick_token_girdi, kick_girdi)):
            girdi.delete(0, tk.END)
            if deger:
                girdi.insert(0, deger)
        # Durum metinlerini ham metin olarak kopyalamak yerine aktif dilde yeniden çevir.
        self._durumlari_yenile()
        self._hesap_uyarisini_guncelle()
        self._baslat_dugmeleri_guncelle()
        if self.api is not None or self.kick_api is not None:
            self.yenile_btn.configure(state="normal")
            self.aktif_btn.configure(state="normal")
        if self.api is None and self.kick_api is None:
            self._tabloyu_bosalt(t("token_gerekli_tablo"))
        elif self._son_kampanyalar:
            self._kampanyalari_guncelle(self._son_kampanyalar)
        else:
            self._kategori_listesini_guncelle()
            self._drop_listesini_guncelle()
        self._calisma_durumu_goster(self._herhangi_calisiyor())
        self._tepsi_metinleri_guncelle()
        self._log_yaz(t("dil_degisti", dil=DILLER[self.ayarlar.dil]))

    def _kapatma(self) -> None:
        """Kapat düğmesi: ayar açıksa pencereyi sistem tepsisine küçültür."""
        if self.ayarlar.kapatinca_arka_planda and self._tepsi is not None:
            if self._ayar_penceresi is not None and self._ayar_penceresi.winfo_exists():
                self._ayar_penceresi.destroy()
                self._ayar_penceresi = None

            try:
                self._tepsi_oncesi_durum = self.root.state()
            except tk.TclError:
                self._tepsi_oncesi_durum = "normal"

            self.root.withdraw()
            self._log_yaz(t("arka_planda_log"))
            if not self._tepsi_ipucu_gosterildi:
                self._tepsi_ipucu_gosterildi = True
                self._tepsi.bildir(t("tepsi_bildirim"), t("uygulama_baslik"))
            return
        self._tam_kapat()

    def _tam_kapat(self) -> None:
        """Uygulamayı tamamen kapatır ve temizlik yapar."""
        if self._kapaniyor:
            return
        self._kapaniyor = True
        for kimlik in (self._kuyruk_after, self._senkron_after, self._topmost_after):
            if kimlik:
                try:
                    self.root.after_cancel(kimlik)
                except tk.TclError:
                    pass
        self._kuyruk_after = None
        self._senkron_after = None
        self._topmost_after = None

        if self._tepsi is not None:
            self._tepsi.durdur()
            self._tepsi = None

        for miner in self._minerler():
            if miner.calisiyor:
                miner.durdur()

        if self.api and self._async_loop:
            future = asyncio.run_coroutine_threadsafe(self.api.kapat(), self._async_loop)
            try:
                future.result(timeout=3)
            except Exception:
                pass

        if self.kick_api and self._async_loop:
            future = asyncio.run_coroutine_threadsafe(self.kick_api.kapat(), self._async_loop)
            try:
                future.result(timeout=3)
            except Exception:
                pass

        if self._async_loop:
            self._async_loop.call_soon_threadsafe(self._async_loop.stop)

        # Pencere boyutunu hatırla
        try:
            boyut = self.root.geometry().split("+")[0]
            if "x" in boyut:
                self.ayarlar.pencere_boyut = boyut
                self.ayarlar.kaydet()
        except Exception:
            pass

        try:
            self.root.destroy()
        except tk.TclError:
            # Pencere başka bir yoldan (ör. tepsi menüsü) zaten kapatıldıysa yok say.
            pass

    def calistir(self) -> None:
        """Uygulamayı başlatır."""
        self.root.protocol("WM_DELETE_WINDOW", self._kapatma)
        self.root.bind("<Control-q>", lambda _e: self._tam_kapat())
        self.root.mainloop()
