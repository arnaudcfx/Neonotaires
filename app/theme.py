import platform

_WIN = platform.system() == "Windows"
_F   = "Segoe UI" if _WIN else "Helvetica"
_SER = "Georgia" if _WIN else "Georgia"

# Classy black & gold (cabinet / notaire)
C = {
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
}

STATUS = {
    "Ouvert":                        {"bg": "#1E2A18", "fg": "#C6D98C"},
    "En dormance":                   {"bg": "#222222", "fg": "#A8A29E"},
    "Fixé avec formalité à remplir": {"bg": "#2A2410", "fg": "#E8C547"},
    "Fixé sans formalité à remplir": {"bg": "#152218", "fg": "#8FB896"},
    "Signé":                         {"bg": "#1A2215", "fg": "#A3C948"},
}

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
