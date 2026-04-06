import platform

_WIN = platform.system() == "Windows"
_F   = "Segoe UI" if _WIN else "Helvetica"
_SER = "Georgia" if _WIN else "Georgia"

_THEMES = {
    "dark": {
        "C": {
            "bg":      "#0C0C0C",
            "hdr":     "#050505",
            "hdr_fg":  "#F7F4ED",
            "acc":     "#C9A227",
            "acc_h":   "#D4B33D",
            "acc_l":   "#2A2618",
            "btn_on_acc": "#0A0A0A",
            "fg":      "#ECEAE6",
            "fg_m":    "#9C9890",
            "fg_l":    "#6B6760",
            "card":    "#121212",
            "brd":     "#2A2A2A",
            "brd_l":   "#1A1A1A",
            "row":     "#121212",
            "row_a":   "#181818",
            "row_h":   "#222222",
            "row_s":   "#2A2618",
            "bar":     "#0F0F0F",
            "ok":      "#9CB862",
            "ok_bg":   "#161C12",
            "warn":    "#D4A534",
            "warn_bg": "#241E10",
            "err":     "#C45C52",
            "err_bg":  "#221312",
            "nil_fg":  "#8A857C",
            "nil_bg":  "#1C1C1C",
            "sep":     "#2A2A2A",
            "inp_bg":  "#0A0A0A",
            "inp_brd": "#3A3A3A",
            "inp_foc": "#C9A227",
            "pop_bg":  "#141414",
            "pop_brd": "#C9A227",
        },
        "STATUS": {
            "Ouvert":                        {"bg": "#1E2A18", "fg": "#C6D98C"},
            "En dormance":                   {"bg": "#222222", "fg": "#A8A29E"},
            "Fixé avec formalité à remplir": {"bg": "#2A2410", "fg": "#E8C547"},
            "Fixé sans formalité à remplir": {"bg": "#152218", "fg": "#8FB896"},
            "Signé":                         {"bg": "#1A2215", "fg": "#A3C948"},
        },
    },
    "light": {
        "C": {
            "bg":      "#F3F4F6",
            "hdr":     "#E8EAEE",
            "hdr_fg":  "#171717",
            "acc":     "#4B5563",
            "acc_h":   "#374151",
            "acc_l":   "#E5E7EB",
            "btn_on_acc": "#FFFFFF",
            "fg":      "#1A1A1A",
            "fg_m":    "#4B5563",
            "fg_l":    "#6B7280",
            "card":    "#FFFFFF",
            "brd":     "#D1D5DB",
            "brd_l":   "#E5E7EB",
            "row":     "#FFFFFF",
            "row_a":   "#F8FAFC",
            "row_h":   "#EEF1F5",
            "row_s":   "#ECEFF3",
            "bar":     "#EDEFF3",
            "ok":      "#2F6B31",
            "ok_bg":   "#EAF5EA",
            "warn":    "#4B5563",
            "warn_bg": "#EEF1F5",
            "err":     "#9F2D2D",
            "err_bg":  "#FDECEC",
            "nil_fg":  "#6B7280",
            "nil_bg":  "#EEF1F5",
            "sep":     "#D1D5DB",
            "inp_bg":  "#FFFFFF",
            "inp_brd": "#C5CCD6",
            "inp_foc": "#6B7280",
            "pop_bg":  "#FFFFFF",
            "pop_brd": "#9CA3AF",
        },
        "STATUS": {
            "Ouvert":                        {"bg": "#E8F5E9", "fg": "#2F6B31"},
            "En dormance":                   {"bg": "#EEF1F5", "fg": "#4B5563"},
            "Fixé avec formalité à remplir": {"bg": "#EEF1F5", "fg": "#4B5563"},
            "Fixé sans formalité à remplir": {"bg": "#E6F4EC", "fg": "#1F6A4A"},
            "Signé":                         {"bg": "#EAF4E2", "fg": "#3B6A1E"},
        },
    },
}

_CURRENT_MODE = "dark"
C = {}
STATUS = {}


def apply_theme(mode: str) -> str:
    global _CURRENT_MODE
    mode = mode if mode in _THEMES else "dark"
    _CURRENT_MODE = mode
    C.clear()
    C.update(_THEMES[mode]["C"])
    STATUS.clear()
    STATUS.update(_THEMES[mode]["STATUS"])
    return _CURRENT_MODE


def current_theme_mode() -> str:
    return _CURRENT_MODE


# initialize default mode
apply_theme("dark")

Fs = {
    "sm":      (_F,  10),
    "base":    (_F, 11),
    "med":     (_F, 12),
    "bold":    (_F, 11, "bold"),
    "mbold":   (_F, 12, "bold"),
    "title":   (_SER, 17, "bold"),
    "sec":     (_F, 12, "bold"),
    "lg":      (_SER, 18, "bold"),
    "xl":      (_SER, 24, "bold"),
    "mono":    ("Consolas" if _WIN else "Monospace", 11),
    "strike":  (_F, 11, "overstrike"),
    "sm_str":  (_F, 10, "overstrike"),
}
