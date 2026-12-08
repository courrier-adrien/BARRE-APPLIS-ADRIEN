# -*- coding: utf-8 -*-
"""BARRE APPLIS ADRIEN : une barre avec les fenêtres ouvertes, sur un côté de
l'écran (en haut par défaut ; clic droit sur la partie vide, W ou ✕ :
« Placer la barre »).

Barre réservée (« appbar ») : Windows lui garde sa place, les fenêtres
agrandies et les moitiés d'écran s'arrêtent à côté. Un bouton par fenêtre :
    clic gauche  -> la fenêtre dans la moitié gauche de l'écran ;
    clic droit   -> dans la moitié droite ;
    molette      -> vers soi : affichée ; vers l'extérieur : réduite ;
    glisser      -> change l'ordre des boutons (gardé d'une fois à l'autre).

Copyright Stéphane Grannec-Besson (BARRE APPLIS ADRIEN)
Licence PolyForm Noncommercial 1.0.0 (fichier LICENSE) : code ouvert et
modifiable, usage commercial interdit.
"""

import os
import sys
import json
import ctypes

from PySide6.QtCore import Qt, QTimer, QSize, QFileInfo, QPoint
from PySide6.QtGui import QImage, QPixmap, QIcon
from PySide6.QtWidgets import (QApplication, QWidget, QBoxLayout, QPushButton, QMenu,
                               QFileIconProvider)

HAUTEUR = 40                 # en points Qt (convertie en pixels réels selon la mise à l'échelle)
LARGEUR_BOUTON = 160         # comme la barre des tâches de Windows : même largeur pour tous
LARGEUR_VERTICALE = 190      # barre à gauche ou à droite (en points Qt)
ROUGE, ROUGE_FONCE = "#A52A2A", "#6b1a1a"
OR, OR_FONCE = "#DAA520", "#8a6510"
MARRON, MARRON_FONCE = "#CD853F", "#8b5a2b"

def _couleur_systeme(index):
    c = ctypes.windll.user32.GetSysColor(index)
    return "#%02X%02X%02X" % (c & 255, (c >> 8) & 255, (c >> 16) & 255)


# Comme les boutons de la barre des tâches de Windows (06/12/2026, demandé) :
# couleurs du thème Windows (classique ou non), bouton en saillie,
# l'appli active enfoncée et plus claire.
FACE, TEXTE_W = _couleur_systeme(15), _couleur_systeme(18)
CLAIR, OMBRE, NOIR = _couleur_systeme(20), _couleur_systeme(16), _couleur_systeme(21)
STYLE = f"""
    QWidget#barre {{ background-color: {FACE}; border-top: 1px solid {CLAIR}; }}
    QPushButton {{
        background-color: {FACE}; color: {TEXTE_W}; text-align: left;
        border-top: 1px solid {CLAIR}; border-left: 1px solid {CLAIR};
        border-bottom: 1px solid {NOIR}; border-right: 1px solid {NOIR};
        padding: 1px 6px; font-family: Tahoma; font-size: 11px; font-weight: normal;
    }}
    QPushButton[etat="active"] {{ background-color: {CLAIR}; font-weight: bold;
        border-top: 1px solid {NOIR}; border-left: 1px solid {NOIR};
        border-bottom: 1px solid {CLAIR}; border-right: 1px solid {CLAIR}; }}
    QPushButton#barreW, QPushButton#fermer {{ text-align: center; padding: 0px; font-weight: bold; }}
"""

# --- Win32 (sans ctypes.wintypes, absent de certains Python embarqués) ---------
u32, k32, dwm, sh32 = ctypes.windll.user32, ctypes.windll.kernel32, ctypes.windll.dwmapi, ctypes.windll.shell32
vp = ctypes.c_void_p


class RECT(ctypes.Structure):
    _fields_ = [("left", ctypes.c_long), ("top", ctypes.c_long),
                ("right", ctypes.c_long), ("bottom", ctypes.c_long)]


class MONITORINFO(ctypes.Structure):
    _fields_ = [("cbSize", ctypes.c_ulong), ("rcMonitor", RECT), ("rcWork", RECT), ("dwFlags", ctypes.c_ulong)]


class APPBARDATA(ctypes.Structure):
    _fields_ = [("cbSize", ctypes.c_ulong), ("hWnd", vp), ("uCallbackMessage", ctypes.c_uint),
                ("uEdge", ctypes.c_uint), ("rc", RECT), ("lParam", ctypes.c_ssize_t)]


for nom, res, args in [
    ("MonitorFromWindow", vp, [vp, ctypes.c_ulong]), ("MonitorFromPoint", vp, [ctypes.c_int64, ctypes.c_ulong]),
    ("GetMonitorInfoW", ctypes.c_int, [vp, vp]), ("GetWindow", vp, [vp, ctypes.c_uint]),
    ("IsWindowVisible", ctypes.c_int, [vp]), ("IsIconic", ctypes.c_int, [vp]), ("IsZoomed", ctypes.c_int, [vp]),
    ("GetWindowTextLengthW", ctypes.c_int, [vp]), ("GetWindowTextW", ctypes.c_int, [vp, ctypes.c_wchar_p, ctypes.c_int]),
    ("GetWindowThreadProcessId", ctypes.c_ulong, [vp, vp]), ("GetWindowRect", ctypes.c_int, [vp, vp]),
    ("ShowWindow", ctypes.c_int, [vp, ctypes.c_int]), ("SetForegroundWindow", ctypes.c_int, [vp]),
    ("GetForegroundWindow", vp, []), ("GetWindowLongPtrW", ctypes.c_ssize_t, [vp, ctypes.c_int]),
    ("GetClassLongPtrW", ctypes.c_size_t, [vp, ctypes.c_int]),
    ("SendMessageTimeoutW", ctypes.c_ssize_t, [vp, ctypes.c_uint, ctypes.c_size_t, ctypes.c_ssize_t,
                                               ctypes.c_uint, ctypes.c_uint, ctypes.POINTER(ctypes.c_size_t)]),
    ("SetWindowPos", ctypes.c_int, [vp, vp, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_uint]),
]:
    f = getattr(u32, nom)
    f.restype, f.argtypes = res, args
k32.OpenProcess.restype = vp
k32.CloseHandle.argtypes = [vp]
k32.QueryFullProcessImageNameW.argtypes = [vp, ctypes.c_ulong, ctypes.c_wchar_p, vp]
dwm.DwmGetWindowAttribute.argtypes = [vp, ctypes.c_ulong, vp, ctypes.c_ulong]
sh32.SHAppBarMessage.restype = ctypes.c_size_t
sh32.SHAppBarMessage.argtypes = [ctypes.c_ulong, ctypes.POINTER(APPBARDATA)]
ENUM = ctypes.WINFUNCTYPE(ctypes.c_int, vp, ctypes.c_ssize_t)

ABM_NEW, ABM_REMOVE, ABM_QUERYPOS, ABM_SETPOS = 0, 1, 2, 3
u32.RegisterWindowMessageW.restype = ctypes.c_uint
u32.RegisterWindowMessageW.argtypes = [ctypes.c_wchar_p]
MSG_TASKBAR_CREATED = u32.RegisterWindowMessageW("TaskbarCreated")   # envoyé à chaque redémarrage de l'Explorateur
# Côté de l'écran (07/12/2026, demandé : comme la barre des tâches, sur les 4 côtés)
COTES = {"haut": 1, "bas": 3, "gauche": 0, "droite": 2}    # ABE_TOP, ABE_BOTTOM, ABE_LEFT, ABE_RIGHT
NOMS_COTES = {"haut": "En haut", "bas": "En bas", "gauche": "À gauche", "droite": "À droite"}
GWL_EXSTYLE, WS_EX_TOOLWINDOW, WS_EX_APPWINDOW, WS_EX_NOACTIVATE = -20, 0x80, 0x40000, 0x08000000


def texte_fenetre(h):
    n = u32.GetWindowTextLengthW(h)
    if n <= 0:
        return ""
    buf = ctypes.create_unicode_buffer(n + 1)
    u32.GetWindowTextW(h, buf, n + 1)
    return buf.value


u32.IsWindow.restype = ctypes.c_bool
u32.IsWindow.argtypes = [ctypes.c_void_p]

VERSION = "1.3"
NOM_APPLI = "BARRE APPLIS ADRIEN"
URL_GITHUB = "https://github.com/courrier-adrien/BARRE-APPLIS-ADRIEN"
if getattr(sys, "frozen", False):
    DOSSIER_PROG = getattr(sys, "_MEIPASS", os.path.dirname(sys.executable))
    DOSSIER_DONNEES = os.path.join(os.environ.get("LOCALAPPDATA", os.path.expanduser("~")), NOM_APPLI)
    os.makedirs(DOSSIER_DONNEES, exist_ok=True)
else:
    DOSSIER_PROG = DOSSIER_DONNEES = os.path.dirname(os.path.abspath(__file__))
FICHIER_ICONE = os.path.join(DOSSIER_PROG, "ICONES", "barre_applis.ico")
FICHIER_ORDRE = os.path.join(DOSSIER_DONNEES, "ordre_boutons.json")


FICHIER_REGLAGES = os.path.join(DOSSIER_DONNEES, "reglages.json")


def charger_reglages():
    try:
        with open(FICHIER_REGLAGES, encoding="utf-8") as f:
            d = json.load(f)
            return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def sauver_reglages(d):
    try:
        with open(FICHIER_REGLAGES, "w", encoding="utf-8") as f:
            json.dump(d, f, ensure_ascii=False, indent=1)
    except OSError:
        pass


def charger_ordre():
    """[(hwnd, exe), …] dans l'ordre des boutons à la dernière fermeture."""
    try:
        with open(FICHIER_ORDRE, encoding="utf-8") as f:
            return [(int(h), str(e)) for h, e in json.load(f)]
    except (OSError, ValueError, TypeError):
        return []


def exe_de(h):
    pid = ctypes.c_ulong()
    u32.GetWindowThreadProcessId(h, ctypes.byref(pid))
    hp = k32.OpenProcess(0x1000, False, pid.value)
    if not hp:
        return pid.value, ""
    try:
        taille = ctypes.c_ulong(1024)
        buf = ctypes.create_unicode_buffer(1024)
        ok = k32.QueryFullProcessImageNameW(hp, 0, buf, ctypes.byref(taille))
        return pid.value, buf.value if ok else ""
    finally:
        k32.CloseHandle(hp)


def masquee(h):
    """Fenêtre « cloaked » (applis du Store en veille, autres bureaux virtuels)."""
    val = ctypes.c_int(0)
    dwm.DwmGetWindowAttribute(h, 14, ctypes.byref(val), ctypes.sizeof(val))
    return val.value != 0


def fenetres_ouvertes(moi):
    """Mêmes règles que la barre des tâches : visibles, non masquées, sans
    propriétaire (sauf WS_EX_APPWINDOW), pas des fenêtres d'outils."""
    res = []

    def rappel(h, _):
        if h == moi or not u32.IsWindowVisible(h) or masquee(h):
            return True
        ex = u32.GetWindowLongPtrW(h, GWL_EXSTYLE)
        if not (ex & WS_EX_APPWINDOW):
            if u32.GetWindow(h, 4) or ex & (WS_EX_TOOLWINDOW | WS_EX_NOACTIVATE):
                return True
        titre = texte_fenetre(h)
        if titre:
            res.append((h, titre))
        return True

    u32.EnumWindows(ENUM(rappel), 0)
    return res


def hicon_fenetre(h):
    """Icône que la fenêtre déclare elle-même (WM_GETICON), 0 sinon."""
    hicon = ctypes.c_size_t(0)
    for type_icone in (2, 0, 1):                      # ICON_SMALL2, ICON_SMALL, ICON_BIG
        u32.SendMessageTimeoutW(h, 0x7F, type_icone, 0, 0x2, 100, ctypes.byref(hicon))   # SMTO_ABORTIFHUNG
        if hicon.value:
            break
    return hicon.value


def icone_de(h, cache):
    """Icône de la fenêtre : la sienne (WM_GETICON), sinon celle de son exe,
    sinon celle de sa classe. (L'icône de classe des fenêtres Qt est l'icône
    générique de Windows : elle ne doit pas passer avant celle de l'exe.)"""
    hv = hicon_fenetre(h)
    if hv:
        img = QImage.fromHICON(hv)
        if not img.isNull():
            return QIcon(QPixmap.fromImage(img))
    _, exe = exe_de(h)
    if exe and exe not in cache:
        cache[exe] = QFileIconProvider().icon(QFileInfo(exe))
    if exe and not cache[exe].isNull():
        return cache[exe]
    hv = u32.GetClassLongPtrW(h, -34) or u32.GetClassLongPtrW(h, -14)
    if hv:
        img = QImage.fromHICON(hv)
        if not img.isNull():
            return QIcon(QPixmap.fromImage(img))
    return QIcon()


def cadre_invisible(h):
    r, e = RECT(), RECT()
    u32.GetWindowRect(h, ctypes.byref(r))
    if dwm.DwmGetWindowAttribute(h, 9, ctypes.byref(e), ctypes.sizeof(e)) != 0:
        return 0, 0, 0, 0
    return e.left - r.left, e.top - r.top, r.right - e.right, r.bottom - e.bottom


def zone_utile(h):
    mi = MONITORINFO()
    mi.cbSize = ctypes.sizeof(mi)
    u32.GetMonitorInfoW(u32.MonitorFromWindow(h, 2), ctypes.byref(mi))
    return mi


def placer_rect(h, x, y, l, ht):
    u32.ShowWindow(h, 9)                              # SW_RESTORE
    g, hh, d, b = cadre_invisible(h)
    u32.SetWindowPos(h, None, x - g, y - hh, l + g + d, ht + hh + b, 0x0040)


u32.AttachThreadInput.argtypes = [ctypes.c_ulong, ctypes.c_ulong, ctypes.c_int]
u32.BringWindowToTop.argtypes = [vp]
u32.SwitchToThisWindow.argtypes = [vp, ctypes.c_int]


def premier_plan(h):
    """Met la fenêtre devant. Windows refuse SetForegroundWindow à un programme
    qui n'a pas reçu le dernier clic (molette tournée sur la barre : le bouton
    clignotait dans la barre des tâches, 06/12/2026). On se branche le temps
    d'un instant sur la file d'entrée de la fenêtre active, puis, en dernier
    recours, SwitchToThisWindow (comme Alt+Tab)."""
    if u32.IsIconic(h):
        u32.ShowWindow(h, 9)                          # SW_RESTORE : revient agrandie si elle l'était
    active = u32.GetForegroundWindow()
    if active == h:
        return
    t_active = u32.GetWindowThreadProcessId(active, None) if active else 0
    t_moi = k32.GetCurrentThreadId()
    branche = bool(t_active) and t_active != t_moi and u32.AttachThreadInput(t_moi, t_active, 1)
    try:
        u32.BringWindowToTop(h)
        u32.SetForegroundWindow(h)
    finally:
        if branche:
            u32.AttachThreadInput(t_moi, t_active, 0)
    if u32.GetForegroundWindow() != h:
        u32.SwitchToThisWindow(h, 1)


def afficher_barre_taches():
    """Fait apparaître la barre des tâches de Windows (même masquée) SANS
    ouvrir le menu Démarrer : on lui donne le premier plan, comme un clic
    dessus. (Win + T simulé ouvrait aussi le menu Démarrer, 06/12/2026.)"""
    u32.FindWindowW.restype = vp
    barre = u32.FindWindowW("Shell_TrayWnd", None)
    if barre:
        premier_plan(barre)


def rect_visible(h):
    r = RECT()
    u32.GetWindowRect(h, ctypes.byref(r))
    g, hh, d, b = cadre_invisible(h)
    return r.left + g, r.top + hh, r.right - d, r.bottom - b


class Barre(QWidget):
    def __init__(self):
        super().__init__(None, Qt.FramelessWindowHint | Qt.Tool | Qt.WindowStaysOnTopHint)
        self.setObjectName("barre")
        self.setAttribute(Qt.WA_StyledBackground)
        self.setStyleSheet(STYLE)
        self.setWindowTitle(f"{NOM_APPLI} {VERSION}")
        # Zone des boutons de fenêtres, puis une croix fixe tout à droite pour
        # fermer la barre (06/12/2026 : sinon il fallait fermer des applis
        # pour atteindre la partie vide)
        externe = QBoxLayout(QBoxLayout.LeftToRight, self)
        self.externe = externe
        # La taille de la barre est imposée par Windows (appbar), pas par ses
        # boutons : sans ça, au changement de côté, les anciens boutons
        # empêchaient la fenêtre de rétrécir
        externe.setSizeConstraint(QBoxLayout.SetNoConstraint)
        externe.setContentsMargins(4, 2, 4, 2)
        externe.setSpacing(6)
        # Bouton tout à gauche : fait apparaître la barre des tâches de Windows
        # quand elle est masquée (utile quand la souris ne peut pas la faire
        # revenir, par exemple avec un logiciel qui fait passer le curseur
        # d'un bord de l'écran à l'autre)
        self.btn_barre_w = QPushButton("W")
        self.btn_barre_w.setObjectName("barreW")
        self.btn_barre_w.setFixedSize(26, HAUTEUR - 4)      # mini, comme la croix
        self.btn_barre_w.setFocusPolicy(Qt.NoFocus)
        self.btn_barre_w.setToolTip("Afficher la barre des tâches de Windows (comme Win + T)\n"
                                    "Échap ou un clic ailleurs la cache de nouveau")
        self.btn_barre_w.clicked.connect(afficher_barre_taches)
        externe.addWidget(self.btn_barre_w)
        self.zone = QWidget()
        self.lay = QBoxLayout(QBoxLayout.LeftToRight, self.zone)
        self.lay.setContentsMargins(0, 0, 0, 0)
        self.lay.setSpacing(3)
        self.lay.addStretch(1)
        externe.addWidget(self.zone, 1)
        self.btn_fermer = QPushButton("✕")
        self.btn_fermer.setObjectName("fermer")
        self.btn_fermer.setFixedSize(26, HAUTEUR - 4)
        self.btn_fermer.setFocusPolicy(Qt.NoFocus)
        self.btn_fermer.setToolTip("Fermer BARRE APPLIS")
        self.btn_fermer.clicked.connect(QApplication.quit)
        externe.addWidget(self.btn_fermer)
        # Clic droit sur W ou ✕ : même menu que sur la partie vide (quand la
        # barre est pleine, il n'y a plus de partie vide)
        for btn in (self.btn_barre_w, self.btn_fermer):
            btn.setContextMenuPolicy(Qt.CustomContextMenu)
            btn.customContextMenuRequested.connect(
                lambda pos, w=btn: self.menu_barre(w.mapToGlobal(pos)))
        self.reglages = charger_reglages()
        self.cote = self.reglages.get("cote", "haut")
        if self.cote not in COTES:
            self.cote = "haut"
        self._orienter()
        self.boutons = {}                             # hwnd -> bouton
        self.cache_icones = {}
        self.ordre_memo = charger_ordre()
        self.inscrite = False
        self.minuteur = QTimer(self)
        self.minuteur.timeout.connect(self.actualiser)
        # Fichier glissé (depuis l'explorateur…) qui s'arrête sur le bouton d'une
        # fenêtre : elle passe au premier plan pour qu'on y dépose le fichier,
        # comme sur la barre des tâches de Windows (07/12/2026, demandé)
        self.setAcceptDrops(True)
        self._survol_glisse = None
        self.minuteur_survol = QTimer(self)
        self.minuteur_survol.setSingleShot(True)
        self.minuteur_survol.setInterval(500)
        self.minuteur_survol.timeout.connect(self._afficher_survolee)

    # -- barre réservée ------------------------------------------------------
    def inscrire(self):
        """Déclare la barre à Windows en haut de l'écran principal."""
        self.show()
        self.hwnd = int(self.winId())
        abd = APPBARDATA(cbSize=ctypes.sizeof(APPBARDATA), hWnd=self.hwnd, uCallbackMessage=0x8000 + 77)
        sh32.SHAppBarMessage(ABM_NEW, ctypes.byref(abd))
        self.inscrite = True
        self.positionner()
        self.minuteur.start(600)
        self.actualiser()

    def reinscrire(self):
        abd = APPBARDATA(cbSize=ctypes.sizeof(APPBARDATA), hWnd=self.hwnd)
        sh32.SHAppBarMessage(ABM_REMOVE, ctypes.byref(abd))
        abd = APPBARDATA(cbSize=ctypes.sizeof(APPBARDATA), hWnd=self.hwnd, uCallbackMessage=0x8000 + 77)
        sh32.SHAppBarMessage(ABM_NEW, ctypes.byref(abd))
        self.positionner()

    def positionner(self):
        mi = MONITORINFO()
        mi.cbSize = ctypes.sizeof(mi)
        u32.GetMonitorInfoW(u32.MonitorFromPoint(0, 1), ctypes.byref(mi))   # écran principal
        abd = APPBARDATA(cbSize=ctypes.sizeof(APPBARDATA), hWnd=self.hwnd, uEdge=COTES[self.cote])
        e = self.epaisseur_px()
        m = mi.rcMonitor
        # Dans l'autre sens, on s'arrête aux barres réservées des côtés
        # (une autre barre réservée à gauche…) : Windows ne le fait pas tout seul
        z = mi.rcWork
        abd.rc = {"haut": RECT(z.left, m.top, z.right, m.top + e),
                  "bas": RECT(z.left, m.bottom - e, z.right, m.bottom),
                  "gauche": RECT(m.left, z.top, m.left + e, z.bottom),
                  "droite": RECT(m.right - e, z.top, m.right, z.bottom)}[self.cote]
        # Windows la décale pour laisser la place aux autres barres (barre des
        # tâches, autres barres réservées…) ; on remet ensuite notre épaisseur
        sh32.SHAppBarMessage(ABM_QUERYPOS, ctypes.byref(abd))
        rc = abd.rc
        if self.cote == "haut":
            rc.bottom = rc.top + e
        elif self.cote == "bas":
            rc.top = rc.bottom - e
        elif self.cote == "gauche":
            rc.right = rc.left + e
        else:
            rc.left = rc.right - e
        sh32.SHAppBarMessage(ABM_SETPOS, ctypes.byref(abd))
        u32.SetWindowPos(self.hwnd, None, rc.left, rc.top, rc.right - rc.left,
                         rc.bottom - rc.top, 0x0010 | 0x0040)   # SWP_NOACTIVATE | SHOWWINDOW

    def hauteur_px(self):
        """Hauteur en pixels réels : à 125 % ou 150 %, 30 px réels rognaient les boutons."""
        return int(round(HAUTEUR * self.devicePixelRatioF()))

    def epaisseur_px(self):
        """Hauteur de la barre (haut, bas) ou largeur (gauche, droite), en pixels réels."""
        if self.vertical:
            return int(round(LARGEUR_VERTICALE * self.devicePixelRatioF()))
        return self.hauteur_px()

    @property
    def vertical(self):
        return self.cote in ("gauche", "droite")

    def _orienter(self):
        """Boutons côte à côte (haut, bas) ou les uns sous les autres (gauche, droite)."""
        sens = QBoxLayout.TopToBottom if self.vertical else QBoxLayout.LeftToRight
        self.externe.setDirection(sens)
        self.lay.setDirection(sens)
        bord = {"haut": "border-bottom", "bas": "border-top",
                "gauche": "border-right", "droite": "border-left"}[self.cote]
        self.setStyleSheet(STYLE + f"QWidget#barre {{ border: none; {bord}: 1px solid {OMBRE}; }}")
        if self.vertical:
            for btn in (self.btn_barre_w, self.btn_fermer):
                btn.setFixedSize(LARGEUR_VERTICALE - 8, 22)
        else:
            for btn in (self.btn_barre_w, self.btn_fermer):
                btn.setFixedSize(26, HAUTEUR - 4)
        for b in getattr(self, "boutons", {}).values():
            b.setMinimumSize(0, 0)
            b.setMaximumSize(16777215, 16777215)
            b.setFixedHeight(HAUTEUR - 4)
        QTimer.singleShot(0, self.repartir)

    def changer_cote(self, cote):
        if cote == self.cote:
            return
        self.cote = cote
        self.reglages["cote"] = cote
        sauver_reglages(self.reglages)
        self._orienter()
        if self.inscrite:
            self.positionner()
            # La zone utile gardait encore l'ancienne place : on recale
            QTimer.singleShot(300, self.positionner)

    def desinscrire(self):
        if self.inscrite:
            abd = APPBARDATA(cbSize=ctypes.sizeof(APPBARDATA), hWnd=self.hwnd)
            sh32.SHAppBarMessage(ABM_REMOVE, ctypes.byref(abd))
            self.inscrite = False

    def nativeEvent(self, type_evt, message):
        try:
            msg = ctypes.cast(int(message), ctypes.POINTER(ctypes.c_uint * 8)).contents
            # MSG : hwnd (8 octets) puis message (4 octets) en 64 bits
            if msg[2] == 0x8000 + 77 and self.inscrite:
                QTimer.singleShot(0, self.positionner)               # ABN_POSCHANGED et autres
            elif msg[2] == MSG_TASKBAR_CREATED and self.inscrite:
                # L'Explorateur de Windows a redémarré (08/12/2026) : il a oublié
                # les barres réservées, les fenêtres passaient sous la barre.
                # On se déclare de nouveau.
                QTimer.singleShot(1000, self.reinscrire)
        except Exception:
            pass
        return False, 0

    # -- fichier glissé au-dessus d'un bouton ---------------------------------
    def _bouton_sous(self, pos):
        w = self.childAt(pos.toPoint())
        while w is not None and not hasattr(w, "hwnd"):
            w = w.parentWidget() if w is not self else None
        return w

    def dragEnterEvent(self, ev):
        ev.acceptProposedAction()                 # sinon plus aucun mouvement n'arrive
        self._suivre_survol(ev.position())

    def dragMoveEvent(self, ev):
        self._suivre_survol(ev.position())
        ev.ignore()                               # rien ne se dépose sur la barre elle-même

    def dragLeaveEvent(self, ev):
        self._survol_glisse = None
        self.minuteur_survol.stop()

    def dropEvent(self, ev):
        self._survol_glisse = None
        self.minuteur_survol.stop()
        ev.ignore()

    def _suivre_survol(self, pos):
        b = self._bouton_sous(pos)
        if b is not self._survol_glisse:
            self._survol_glisse = b
            if b is None:
                self.minuteur_survol.stop()
            else:
                self.minuteur_survol.start()      # une demi-seconde sur le même bouton

    def _afficher_survolee(self):
        b = self._survol_glisse
        if b is not None and u32.IsWindow(b.hwnd):
            premier_plan(b.hwnd)
            QTimer.singleShot(150, self.actualiser)

    def contextMenuEvent(self, ev):
        """Clic droit sur la partie vide de la barre."""
        self.menu_barre(ev.globalPos())

    def menu_barre(self, pos):
        menu = QMenu(self)
        sous = menu.addMenu("Placer la barre")
        for cote in ("haut", "bas", "gauche", "droite"):
            a = sous.addAction(NOMS_COTES[cote], lambda c=cote: self.changer_cote(c))
            a.setCheckable(True)
            a.setChecked(cote == self.cote)
        menu.addSeparator()
        menu.addAction("À propos…", self.a_propos)
        menu.addAction("Fermer BARRE APPLIS", QApplication.quit)
        menu.exec(pos)

    def a_propos(self):
        from PySide6.QtWidgets import QMessageBox
        boite = QMessageBox(self)
        boite.setWindowTitle(f"À propos de {NOM_APPLI}")
        boite.setIconPixmap(QIcon(FICHIER_ICONE).pixmap(64, 64))
        boite.setTextFormat(Qt.RichText)
        boite.setText(
            f"<b>{NOM_APPLI}</b> — version {VERSION}<br><br>"
            "Une barre avec les fenêtres ouvertes :<br>"
            "clic gauche = moitié gauche de l'écran, clic droit = moitié droite,<br>"
            "molette vers soi = afficher, vers l'extérieur = réduire,<br>"
            "glisser un bouton = changer l'ordre.<br><br>"
            "Copyright Stéphane Grannec-Besson<br>"
            "Licence PolyForm Noncommercial 1.0.0 (usage commercial interdit)<br>"
            f'<a href="{URL_GITHUB}">{URL_GITHUB}</a>')
        boite.exec()

    def closeEvent(self, ev):
        self.desinscrire()
        super().closeEvent(ev)
        # Fenêtre « Tool » : Qt ne la compte pas comme dernière fenêtre, le
        # programme restait ouvert (et bloquait une relance) après un WM_CLOSE
        QTimer.singleShot(0, QApplication.quit)

    # -- boutons -------------------------------------------------------------
    def actualiser(self):
        if getattr(self, "_glisse", None):
            return                                    # un bouton est en train de glisser
        fenetres = fenetres_ouvertes(self.hwnd)
        presentes = {h for h, _ in fenetres}
        for h in list(self.boutons):
            if h not in presentes:
                self.boutons.pop(h).deleteLater()
        active = u32.GetForegroundWindow()
        for h, titre in fenetres:
            b = self.boutons.get(h)
            if b is None:
                b = QPushButton()
                b.setFixedHeight(HAUTEUR - 4)
                b.setFocusPolicy(Qt.NoFocus)
                b.setIcon(icone_de(h, self.cache_icones))
                b.hicon = hicon_fenetre(h)
                b.setIconSize(QSize(20, 20))
                b.hwnd = h
                b.installEventFilter(self)
                b.exe = exe_de(h)[1].lower()
                b.rang_memo = self._rang_memo(h, b.exe)
                self.lay.insertWidget(self._place_pour(b.rang_memo), b)
                self.boutons[h] = b
            b.titre = titre
            hv = hicon_fenetre(h)
            if hv and hv != getattr(b, "hicon", 0):
                b.hicon = hv
                b.setIcon(icone_de(h, self.cache_icones))
            b.setToolTip(titre + "\nClic : moitié gauche · Clic droit : moitié droite\n"
                         "Molette vers soi : afficher · vers l'extérieur : réduire · Glisser : changer l'ordre")
            etat = "active" if h == active else ("reduite" if u32.IsIconic(h) else "")
            if b.property("etat") != etat:
                b.setProperty("etat", etat)
                b.style().unpolish(b)
                b.style().polish(b)
        self.repartir()

    def resizeEvent(self, ev):
        super().resizeEvent(ev)
        self.repartir()

    def repartir(self):
        """Comme la barre des tâches de Windows : tous les boutons de la même
        largeur, titre coupé avec « … » ; s'ils ne tiennent pas, tous rétrécissent."""
        if getattr(self, "_glisse", None):
            return                                    # ne pas remettre les boutons en case
        boutons = [self.lay.itemAt(i).widget() for i in range(self.lay.count() - 1)]
        boutons = [b for b in boutons if b is not None and hasattr(b, "titre")]
        if not boutons:
            return
        fm = boutons[0].fontMetrics()
        marge = 20 + 6 + 16                        # icône, espace, bords et padding
        if self.vertical:
            # Les uns sous les autres, toute la largeur ; s'ils ne tiennent
            # pas en hauteur, ils s'aplatissent (24 au moins)
            l = LARGEUR_VERTICALE - 8
            dispo = self.height() - 4 - 2 * (22 + 6) - 3 * (len(boutons) - 1)
            h = max(24, min(HAUTEUR - 4, dispo // len(boutons)))
            for b in boutons:
                texte = " " + fm.elidedText(b.titre, Qt.ElideRight, l - marge)
                if b.text() != texte:
                    b.setText(texte)
                if b.width() != l or b.height() != h:
                    b.setFixedSize(l, h)
            return
        dispo = self.width() - 8 - 2 * (26 + 6) - 3 * (len(boutons) - 1)
        l = max(40, min(LARGEUR_BOUTON, dispo // len(boutons)))
        for b in boutons:
            texte = " " + fm.elidedText(b.titre, Qt.ElideRight, l - marge)
            if b.text() != texte:
                b.setText(texte)
            if b.width() != l:
                b.setFixedWidth(l)

    def eventFilter(self, obj, ev):
        h = getattr(obj, "hwnd", None)
        if h is None:
            return False
        t = ev.type()
        # Clic = placer (au RELÂCHEMENT) ; appui + glisser = faire coulisser
        # le bouton dans la barre pour changer l'ordre (06/12/2026)
        if t == ev.Type.MouseButtonPress and ev.button() in (Qt.LeftButton, Qt.RightButton):
            self._appui = (obj, ev.button(), self._axe_global(ev), False)
            import time
            self._dernier_appui = time.monotonic()
            return True
        if t == ev.Type.MouseMove and getattr(self, "_appui", None) and self._appui[0] is obj:
            b, bouton, x0, glisse = self._appui
            x = self._axe_global(ev)
            if not glisse and abs(x - x0) > 12:
                glisse = True
                self._appui = (b, bouton, x0, True)
                self._debut_glisse(b, x0)
            if glisse:
                self._glisser(x)
            return True
        if t == ev.Type.MouseButtonRelease and getattr(self, "_appui", None) and self._appui[0] is obj:
            b, bouton, x0, glisse = self._appui
            self._appui = None
            if not glisse:
                self.placer(h, "gauche" if bouton == Qt.LeftButton else "droite")
            else:
                self._fin_glisse()
            return True
        if t == ev.Type.Wheel:
            # Comme la barre des tâches (mod Windhawk) : molette tournée vers soi
            # (delta négatif) = afficher ; vers l'extérieur (positif) = réduire
            # Pavé tactile : un clic ou un effleurement envoie de petits bouts de
            # molette qui réduisaient la fenêtre (NAVIGATEUR, 06/12/2026) ; on
            # attend un cran entier (120) dans la même direction, juste après
            # un appui on ignore.
            import time
            maintenant = time.monotonic()
            if maintenant - getattr(self, "_dernier_appui", 0) < 0.5:
                return True
            cumul = getattr(self, "_cumul_molette", (None, 0, 0))
            if cumul[0] is not obj or maintenant - cumul[2] > 0.4:
                cumul = (obj, 0, maintenant)
            total = cumul[1] + ev.angleDelta().y()
            if abs(total) < 120:
                self._cumul_molette = (obj, total, maintenant)
                return True
            self._cumul_molette = (None, 0, 0)
            if total < 0:
                # SW_RESTORE seulement si elle est réduite : sur une fenêtre
                # agrandie restée derrière, il la remettait en petit (NAVIGATEUR)
                premier_plan(h)
            else:
                u32.ShowWindow(h, 6)                  # SW_MINIMIZE
            QTimer.singleShot(150, self.actualiser)
            return True
        if t == ev.Type.ContextMenu:
            return True
        return False

    # -- ordre gardé d'une ouverture à l'autre (07/12/2026, demandé) ------------
    def _boutons_dans_l_ordre(self):
        ws = [self.lay.itemAt(i).widget() for i in range(self.lay.count() - 1)]
        return [w for w in ws if w is not None and hasattr(w, "hwnd")]

    def _rang_memo(self, h, exe):
        """Rang de la fenêtre lors de la dernière fermeture : par son numéro
        de fenêtre (toujours ouverte), sinon par son programme (après un
        redémarrage du PC). Absente : à la fin."""
        for i, (hw, ex) in enumerate(self.ordre_memo):
            if hw == h:
                return i
        deja = {getattr(b, "rang_memo", None) for b in self.boutons.values()}
        for i, (hw, ex) in enumerate(self.ordre_memo):
            if ex and ex == exe and i not in deja and not u32.IsWindow(hw):
                return i
        return 10 ** 6

    def _place_pour(self, rang):
        """Indice où insérer un nouveau bouton pour respecter l'ordre mémorisé."""
        boutons = self._boutons_dans_l_ordre()
        for i, w in enumerate(boutons):
            if getattr(w, "rang_memo", 10 ** 6) > rang:
                return i
        return len(boutons)

    def sauver_ordre(self):
        """Ordre actuel, suivi des fenêtres mémorisées mais fermées depuis."""
        actuel = [(b.hwnd, getattr(b, "exe", "")) for b in self._boutons_dans_l_ordre()]
        vus = {h for h, _ in actuel}
        reste = [(h, e) for h, e in self.ordre_memo if h not in vus and not u32.IsWindow(h)]
        ordre = (actuel + reste)[:60]
        for i, b in enumerate(self._boutons_dans_l_ordre()):
            b.rang_memo = i
        self.ordre_memo = ordre
        try:
            with open(FICHIER_ORDRE, "w", encoding="utf-8") as f:
                json.dump(ordre, f)
        except OSError:
            pass

    # -- glisser un bouton comme dans la barre des tâches de Windows 7 ---------
    # (07/12/2026, demandé : avant, le bouton sautait de case en case) : le
    # bouton suit la souris au pixel près, par-dessus les autres, qui
    # s'écartent en glissant ; au lâcher il se pose en douceur dans sa case.
    # Pendant le glisser, le layout n'est plus touché (actualiser attend).
    def _axe_global(self, ev):
        """Position de la souris le long de la barre (x en haut/bas, y sur les côtés)."""
        p = ev.globalPosition()
        return p.y() if self.vertical else p.x()

    def _axe_local(self, v_global):
        p = self.zone.mapFromGlobal(QPoint(int(v_global), int(v_global)))
        return p.y() if self.vertical else p.x()

    def _coord(self, w):
        return w.y() if self.vertical else w.x()

    def _point(self, w, v):
        return QPoint(w.x(), v) if self.vertical else QPoint(v, w.y())

    def _debut_glisse(self, b, x0_global):
        ordre = self._boutons_dans_l_ordre()
        self._glisse = {
            "b": b,
            "ordre": ordre,
            "cases": [self._coord(w) for w in ordre],   # début de chaque case, dans l'ordre
            "decalage": self._axe_local(x0_global) - self._coord(b),
            "rang": ordre.index(b),
            "anims": {},
        }
        b.raise_()

    def _animer(self, w, x, duree=160):
        from PySide6.QtCore import QPropertyAnimation, QEasingCurve
        g = self._glisse
        ancienne = g["anims"].get(w)
        if ancienne is not None:
            if ancienne.endValue() == self._point(w, x):
                return
            ancienne.stop()
        a = QPropertyAnimation(w, b"pos", self)
        a.setDuration(duree)
        a.setEasingCurve(QEasingCurve.OutCubic)
        a.setStartValue(w.pos())
        a.setEndValue(self._point(w, x))
        a.start()
        g["anims"][w] = a
        return a

    def _glisser(self, x_global):
        g = self._glisse
        b, cases = g["b"], g["cases"]
        x = self._axe_local(x_global) - g["decalage"]
        x = max(cases[0], min(cases[-1], x))
        b.move(self._point(b, x))
        # case la plus proche du milieu du bouton
        rang = min(range(len(cases)), key=lambda i: abs(cases[i] - x))
        if rang != g["rang"]:
            g["rang"] = rang
            autres = [w for w in g["ordre"] if w is not b]
            autres.insert(rang, b)
            for i, w in enumerate(autres):
                if w is not b:
                    self._animer(w, cases[i])

    def _fin_glisse(self):
        g = self._glisse
        b, rang = g["b"], g["rang"]
        autres = [w for w in g["ordre"] if w is not b]
        autres.insert(rang, b)

        def poser():
            for a in g["anims"].values():
                a.stop()
            for w in autres:
                self.lay.removeWidget(w)
            for i, w in enumerate(autres):
                self.lay.insertWidget(i, w)
            self._glisse = None
            self.sauver_ordre()
            self.actualiser()

        a = self._animer(b, g["cases"][rang], 120)
        if a is None:
            poser()
        else:
            a.finished.connect(poser)

    def placer(self, h, cote):
        mi = zone_utile(h)
        z = mi.rcWork
        moitie = (z.right - z.left) // 2
        x = z.left if cote == "gauche" else z.left + moitie
        l = moitie if cote == "gauche" else z.right - z.left - moitie
        cible = (x, z.top, l, z.bottom - z.top)
        placer_rect(h, *cible)
        premier_plan(h)
        # Une appli trop large (largeur minimale) déborde : on la cale contre
        # son bord pour qu'elle reste à l'écran
        g, _, d, _ = rect_visible(h)
        if d - g > l and cote == "droite":
            placer_rect(h, z.right - (d - g), z.top, d - g, z.bottom - z.top)
        # Applis qui remettent ensuite leur taille mémorisée : replacées
        for delai in (600, 1500, 3000):
            QTimer.singleShot(delai, lambda: self._verifier(h, cible))
        QTimer.singleShot(150, self.actualiser)

    def _verifier(self, h, cible):
        if not u32.IsWindowVisible(h):
            return
        x, y, l, ht = cible
        g, _, d, _ = rect_visible(h)
        if u32.IsZoomed(h) or (abs(g - x) > 8 and d - g <= l):
            placer_rect(h, *cible)


def deja_lancee():
    """Vrai si une autre BARRE APPLIS tourne déjà (mutex nommé de Windows)."""
    k32.CreateMutexW.restype = vp
    k32.CreateMutexW.argtypes = [vp, ctypes.c_int, ctypes.c_wchar_p]
    global _MUTEX                                   # gardé tant que le programme tourne
    _MUTEX = k32.CreateMutexW(None, False, "Local\\BARRE_APPLIS_ADRIEN")
    return k32.GetLastError() == 183                # ERROR_ALREADY_EXISTS


def main():
    if deja_lancee():
        return
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(True)
    app.setWindowIcon(QIcon(FICHIER_ICONE))
    barre = Barre()
    app.aboutToQuit.connect(barre.sauver_ordre)      # ordre des boutons retrouvé à la réouverture
    app.aboutToQuit.connect(barre.desinscrire)       # sinon la place resterait réservée
    barre.inscrire()
    if os.environ.get("BARRE_APPLIS_ESSAI"):           # essai de démarrage de l'exe (build)
        QTimer.singleShot(3000, app.quit)
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
