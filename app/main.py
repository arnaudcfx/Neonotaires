"""Gestion des dossiers — Étude Notariale.
Single scrollable card list: every dossier is fully visible and editable inline.
"""
import tkinter as tk
import os
import sys
import json
from datetime import date
from tkinter import ttk, messagebox

import data as D
from detail import AppleCardFrame, CreateDossierDialog, DossierCard, RoundedChip, ScrollableFrame
from theme import C, Fs, apply_theme, current_theme_mode

_APP_DIR = os.path.dirname(os.path.abspath(__file__))
SETTINGS_FILE = os.path.join(_APP_DIR, "settings.json")
# Dock GNOME / KDE : doit correspondre à StartupWMClass dans le .desktop (voir build.py).
_APP_WM_CLASS = "GestionDossiers"


def _first_existing_asset(*names: str) -> str:
    """Fichier d’assets (icône) : bundle PyInstaller, dossier de l’exe, puis dev."""
    for name in names:
        seq: list[str] = []
        if getattr(sys, "frozen", False):
            meipass = getattr(sys, "_MEIPASS", None)
            if meipass:
                seq.append(os.path.join(meipass, name))
            seq.append(os.path.join(os.path.dirname(os.path.abspath(sys.executable)), name))
        seq.append(os.path.join(_APP_DIR, name))
        for p in seq:
            if os.path.isfile(p):
                return p
    return ""


def _apply_window_icon(root: tk.Tk) -> list:
    """Retient une liste de PhotoImage (toutes les tailles) pour éviter le GC.
    Linux : plusieurs tailles pour iconphoto ; Wayland ignore souvent iconphoto → utiliser le .desktop du build."""
    png = _first_existing_asset("neo-notaires-icon.png")
    ico = _first_existing_asset("neo-notaires-icon.ico", "icon.ico")

    if ico and sys.platform == "win32":
        try:
            root.iconbitmap(default=ico)
        except tk.TclError:
            pass

    def _pil_iconphoto_multi(path: str) -> list:
        from PIL import Image, ImageTk

        im = Image.open(path)
        if im.mode not in ("RGB", "RGBA"):
            im = im.convert("RGBA")
        out: list = []
        for s in (16, 24, 32, 48, 64, 128):
            layer = im.copy()
            resample = getattr(Image, "Resampling", Image).LANCZOS
            layer.thumbnail((s, s), resample)
            out.append(ImageTk.PhotoImage(layer))
        if out:
            root.iconphoto(True, *out)
        return out

    if png:
        try:
            mrefs = _pil_iconphoto_multi(png)
            if mrefs:
                return mrefs
        except Exception:
            pass
        try:
            r = tk.PhotoImage(file=png)
            root.iconphoto(True, r)
            return [r]
        except tk.TclError:
            pass

    if ico:
        try:
            mrefs = _pil_iconphoto_multi(ico)
            if mrefs:
                return mrefs
        except Exception:
            if sys.platform != "win32":
                try:
                    root.iconbitmap(default=ico)
                except tk.TclError:
                    pass
    return []


def _load_theme_mode() -> str:
    try:
        with open(SETTINGS_FILE, "r", encoding="utf-8") as fh:
            raw = json.load(fh)
        mode = str(raw.get("theme_mode", "dark"))
        return mode if mode in ("dark", "light") else "dark"
    except Exception:
        return "dark"


def _save_theme_mode(mode: str) -> None:
    try:
        with open(SETTINGS_FILE, "w", encoding="utf-8") as fh:
            json.dump({"theme_mode": mode}, fh, ensure_ascii=False, indent=2)
    except Exception:
        pass


# ── TTK style ─────────────────────────────────────────────────────────────────

def _configure_styles(root: tk.Tk):
    style = ttk.Style(root)
    try:
        style.theme_use("clam")
    except tk.TclError:
        pass
    style.configure("Treeview",
                    background=C["row"], fieldbackground=C["row"],
                    foreground=C["fg"], rowheight=40, font=Fs["base"], borderwidth=0)
    style.configure("Treeview.Heading",
                    background=C["hdr"], foreground=C["hdr_fg"],
                    font=Fs["bold"], relief="flat", padding=(8, 8))
    style.configure("Vertical.TScrollbar",   background=C["brd"], troughcolor=C["bg"])
    style.configure("Horizontal.TScrollbar", background=C["brd"], troughcolor=C["bg"])
    style.configure("Notaire.TCombobox",
                    fieldbackground=C["inp_bg"], background=C["inp_bg"],
                    foreground=C["fg"], arrowcolor=C["fg_m"], padding=5)


# ── Main application ──────────────────────────────────────────────────────────

class App(tk.Tk):
    def __init__(self):
        super().__init__()
        # Évite la classe X11 « Tk » → icône générique (engrenage) sous GNOME / docks.
        try:
            self.tk.call("wm", "class", self._w, _APP_WM_CLASS, _APP_WM_CLASS)
        except tk.TclError:
            pass

        self._theme_mode = apply_theme(_load_theme_mode())
        self.title("Gestion des dossiers — Étude Notariale")
        self.configure(bg=C["bg"])
        self.minsize(900, 560)
        self._app_icon_imgs: list = _apply_window_icon(self)

        self._dossiers: list[D.Dossier] = D.load()
        self._startup_auto_purge_count = D.purge_corbeille_expired(self._dossiers)
        if self._startup_auto_purge_count:
            D.save(self._dossiers)
        _configure_styles(self)

        sw, sh = self.winfo_screenwidth(), self.winfo_screenheight()
        w, h   = min(1320, sw - 40), min(860, sh - 60)
        self.geometry(f"{w}x{h}+{(sw-w)//2}+{(sh-h)//2}")

        # Sort / filter state
        self._sort_col: str = "date_ouv"
        self._sort_dir: str = "desc"
        self._filter:   str = ""
        self._sort_hdr_lbls: dict[str, tk.Widget] = {}
        self._sort_columns: list[tuple[str, str]] = []
        self._sort_hdr_wrap: tk.Frame | None = None
        # Liste / rail : actifs | signes | surveiller | corbeille
        self._liste_cat: str = "actifs"
        self._rail_rows: dict[str, dict] = {}
        self._settings_win: tk.Toplevel | None = None
        self._theme_mode = current_theme_mode()

        self._build()
        self._rebuild_cards()
        if self._startup_auto_purge_count:
            self._update_status(
                f"{self._startup_auto_purge_count} dossier(s) effacé(s) automatiquement "
                f"(corbeille ≥ {D.CORBEILLE_RETENTION_DAYS} j.).",
            )
        self.after(3_600_000, self._tick_corbeille_auto_purge)

        if sys.platform.startswith("linux") and self._app_icon_imgs:
            # Wayland / certains WM n’appliquent iconphoto qu’après réalisation de la fenêtre.
            self.after(300, self._linux_reapply_window_icon)

    def _linux_reapply_window_icon(self):
        if not self._app_icon_imgs:
            return
        try:
            self.iconphoto(True, *self._app_icon_imgs)
        except tk.TclError:
            pass

    def _tick_corbeille_auto_purge(self):
        try:
            n = D.purge_corbeille_expired(self._dossiers)
            if n:
                D.save(self._dossiers)
                self._rebuild_cards()
                self._update_rail_counts()
                self._update_status(
                    f"{n} dossier(s) effacé(s) (corbeille ≥ {D.CORBEILLE_RETENTION_DAYS} j.).",
                )
        finally:
            self.after(3_600_000, self._tick_corbeille_auto_purge)

    # ── Build UI ──────────────────────────────────────────────────────────────

    def _build(self):
        self._build_header()
        self._build_toolbar()
        self._build_content()
        self._build_statusbar()

    def _build_header(self):
        hdr = tk.Frame(self, bg=C["hdr"], height=100)
        hdr.pack(fill="x")
        hdr.pack_propagate(False)

        # Centre: brand
        brand = tk.Frame(hdr, bg=C["hdr"])
        brand.place(relx=0.5, rely=0.5, anchor="center")
        tk.Label(brand, text="NEONOTAIRES", font=Fs["xl"],
                 bg=C["hdr"], fg=C["acc"]).pack()
        tk.Frame(brand, bg=C["acc_h"], height=1, width=170).pack(pady=(6, 4))
        tk.Label(brand, text="HERSTAL | LIÈGE", font=Fs["sm"],
                 bg=C["hdr"], fg=C["fg_m"]).pack()

        # Left: app title
        left = tk.Frame(hdr, bg=C["hdr"])
        left.pack(side="left", padx=32)
        tk.Label(left, text="Gestion des dossiers",
                 font=Fs["title"], bg=C["hdr"], fg=C["hdr_fg"]).pack(anchor="w")
        tk.Label(left, text="Système de suivi notarial",
                 font=Fs["sm"], bg=C["hdr"], fg=C["fg_m"]).pack(anchor="w")

        # Right: date
        _MOIS = ["", "janvier", "février", "mars", "avril", "mai", "juin",
                 "juillet", "août", "septembre", "octobre", "novembre", "décembre"]
        _JOURS = ["Lundi", "Mardi", "Mercredi", "Jeudi", "Vendredi", "Samedi", "Dimanche"]
        today = __import__("datetime").date.today()
        right = tk.Frame(hdr, bg=C["hdr"])
        right.pack(side="right", padx=32)
        tk.Label(
            right, text="⚙", font=Fs["mbold"], bg=C["hdr"], fg=C["fg_m"], cursor="hand2",
        ).pack(anchor="e", pady=(2, 4))
        right.winfo_children()[-1].bind("<Button-1>", lambda _e: self._open_settings())
        right.winfo_children()[-1].bind("<Enter>", lambda _e, w=right.winfo_children()[-1]: w.configure(fg=C["acc"]))
        right.winfo_children()[-1].bind("<Leave>", lambda _e, w=right.winfo_children()[-1]: w.configure(fg=C["fg_m"]))
        tk.Label(
            right, text=f"{today.day} {_MOIS[today.month]} {today.year}",
            font=Fs["sm"], bg=C["hdr"], fg=C["hdr_fg"]
        ).pack(anchor="e")
        tk.Label(
            right, text=_JOURS[today.weekday()],
            font=Fs["sm"], bg=C["hdr"], fg=C["fg_m"]
        ).pack(anchor="e")

    def _build_toolbar(self):
        from detail import RoundedButton, RoundedEntry
        bar = tk.Frame(self, bg=C["bar"], height=70)
        bar.pack(fill="x")
        bar.pack_propagate(False)
        tk.Frame(bar, bg=C["brd"], height=1).pack(fill="x", side="bottom")

        # Add
        add_btn = RoundedButton(bar, "+ Nouveau dossier", C["acc"], C["btn_on_acc"], self._add_dossier, radius=18, font=Fs["sec"], hpad=24, vpad=12)
        add_btn.pack(side="left", padx=(32, 16), pady=12)

        # Search
        srch_fr = tk.Frame(bar, bg=C["bar"])
        srch_fr.pack(side="right", padx=32, pady=12)
        tk.Label(srch_fr, text="🔍", font=Fs["base"],
                 bg=C["bar"], fg=C["fg_m"]).pack(side="left", padx=(0, 8))
        self._srch_var = tk.StringVar()
        srch_e = RoundedEntry(srch_fr, textvariable=self._srch_var,
                              font=Fs["base"], width=24, radius=16, placeholder="Rechercher…")
        srch_e.pack(side="left", pady=4)

        self._srch_var.trace_add("write", lambda *_: self._on_search())

    def _build_content(self):
        """Main list + right rail (vues / corbeille)."""
        wrap = tk.Frame(self, bg=C["bg"])
        wrap.pack(fill="both", expand=True)

        main = tk.Frame(wrap, bg=C["bg"])
        main.pack(side="left", fill="both", expand=True)

        hdr_card = AppleCardFrame(main, bg=C["bg"], card_bg=C["row_a"], radius=10, outline_color=C["brd"])
        hdr_card.pack(fill="x", padx=12, pady=(8, 0))
        hdr = hdr_card.inner

        columns = [
            ("Parties", "parties"),
            ("Objet", "objet"),
            ("Date limite", "date_limite"),
            ("Date signature", "date_sig"),
            ("Date d'ouverture", "date_ouv"),
        ]
        self._sort_columns = columns
        self._sort_hdr_wrap = tk.Frame(hdr, bg=C["row_a"])
        self._sort_hdr_wrap.pack(fill="x", padx=8, pady=4)

        self._refresh_sort_header()

        self._scroll = ScrollableFrame(main, bg=C["bg"])
        self._scroll.pack(fill="both", expand=True)
        self._cards_body = self._scroll.inner
        self._cards_body.configure(padx=40, pady=24)

        self._build_category_rail(wrap)

    def _build_statusbar(self):
        bar = tk.Frame(self, bg=C["bar"], height=28)
        bar.pack(fill="x", side="bottom")
        tk.Frame(bar, bg=C["brd"], height=1).pack(fill="x", side="top")
        self._status_lbl = tk.Label(bar, text="", font=Fs["sm"],
                                    bg=C["bar"], fg=C["fg_l"])
        self._status_lbl.pack(side="left", padx=16, pady=4)
        tk.Label(bar, text="Made by Arnaud Crucifix (arnaud.cfx@gmail.com)",
                 font=Fs["sm"], bg=C["bar"], fg=C["fg_l"]
                 ).pack(side="right", padx=16, pady=4)

    def _build_category_rail(self, parent: tk.Frame):
        """Panneau droit : vues métier + accès corbeille."""
        sep = tk.Frame(parent, bg=C["brd"], width=1)
        sep.pack(side="right", fill="y")

        rail = tk.Frame(parent, bg=C["hdr"], width=252)
        rail.pack(side="right", fill="y")
        rail.pack_propagate(False)

        inner = tk.Frame(rail, bg=C["hdr"])
        inner.pack(fill="both", expand=True, padx=16, pady=22)

        tk.Label(inner, text="VUES", font=Fs["sec"], bg=C["hdr"], fg=C["acc"]).pack(anchor="w")
        tk.Label(
            inner, text="Filtres et archives",
            font=Fs["sm"], bg=C["hdr"], fg=C["fg_m"],
        ).pack(anchor="w", pady=(2, 18))

        cats = [
            ("actifs", "En cours", "Dossiers actifs (hors corbeille)"),
            ("signes", "Signés", "État « Signé » uniquement"),
            ("surveiller", "À surveiller", "Formalités urgentes ou expirées"),
            ("corbeille", "Corbeille", f"Supprimés — effacement auto après {D.CORBEILLE_RETENTION_DAYS} j."),
        ]
        for key, title, subtitle in cats:
            block = tk.Frame(inner, bg=C["hdr"], cursor="hand2", pady=6)
            block.pack(fill="x", pady=(0, 6))
            row = tk.Frame(block, bg=C["hdr"])
            row.pack(fill="x")
            lbl_t = tk.Label(row, text=title, font=Fs["mbold"], bg=C["hdr"], fg=C["hdr_fg"], anchor="w")
            lbl_t.pack(side="left", fill="x", expand=True)
            badge = tk.Label(
                row, text="0", font=Fs["sm"], bg=C["acc_l"], fg=C["acc"],
                padx=9, pady=3,
            )
            badge.pack(side="right")
            lbl_s = tk.Label(
                block, text=subtitle, font=Fs["sm"], bg=C["hdr"],
                fg=C["fg_m"], anchor="w", justify="left", wraplength=210,
            )
            lbl_s.pack(fill="x", anchor="w", pady=(4, 0))

            refs = {"block": block, "row": row, "title": lbl_t, "badge": badge, "sub": lbl_s}
            self._rail_rows[key] = refs

            def _enter(_e=None, k=key, r=refs):
                if self._liste_cat != k:
                    h = C["row_a"]
                    r["block"].configure(bg=h)
                    r["row"].configure(bg=h)
                    r["title"].configure(bg=h)
                    r["sub"].configure(bg=h)
                    r["badge"].configure(bg=h, fg=C["fg_m"])

            def _leave(_e=None):
                self._refresh_rail_selection()

            for w in (block, row, lbl_t, badge, lbl_s):
                w.bind("<Button-1>", lambda _e, k=key: self._select_liste_cat(k))
                w.bind("<Enter>", _enter)
                w.bind("<Leave>", _leave)

        tk.Frame(inner, bg=C["hdr"], height=12).pack()
        tk.Label(
            inner,
            text=(
                f"L’icône corbeille envoie le dossier ici. "
                f"Effacement définitif automatique après {D.CORBEILLE_RETENTION_DAYS} jours en corbeille."
            ),
            font=Fs["sm"], bg=C["hdr"], fg=C["fg_m"], anchor="w", justify="left", wraplength=220,
        ).pack(fill="x")

        self._refresh_rail_selection()
        self._update_rail_counts()

    def _select_liste_cat(self, key: str):
        if key == self._liste_cat:
            return
        self._liste_cat = key
        self._refresh_rail_selection()
        self._rebuild_cards()

    def _refresh_rail_selection(self):
        for k, refs in self._rail_rows.items():
            sel = k == self._liste_cat
            bg = C["acc_l"] if sel else C["hdr"]
            refs["block"].configure(bg=bg)
            refs["row"].configure(bg=bg)
            refs["title"].configure(bg=bg, fg=C["acc"] if sel else C["hdr_fg"])
            refs["badge"].configure(bg=C["acc_l"] if sel else C["row_a"], fg=C["acc"] if sel else C["fg_m"])
            refs["sub"].configure(bg=bg)

    def _count_for_cat(self, key: str) -> int:
        dlist = self._dossiers
        if key == "actifs":
            return sum(1 for d in dlist if not d.supprime)
        if key == "signes":
            return sum(1 for d in dlist if not d.supprime and d.etat == "Signé")
        if key == "surveiller":
            return sum(
                1 for d in dlist
                if not d.supprime and D.worst_formalite_status(d) in ("warn", "expired")
            )
        if key == "corbeille":
            return sum(1 for d in dlist if d.supprime)
        return 0

    def _update_rail_counts(self):
        for k, refs in self._rail_rows.items():
            refs["badge"].configure(text=str(self._count_for_cat(k)))

    # ── Card list management ──────────────────────────────────────────────────

    def _rebuild_cards(self):
        """Destroy and recreate all cards with current sort/filter."""
        for w in self._cards_body.winfo_children():
            w.destroy()

        rows = self._get_display_dossiers()

        if not rows:
            if self._filter:
                empty_msg = "Aucun résultat pour cette recherche."
            else:
                empty_msg = {
                    "actifs": "Aucun dossier actif.",
                    "signes": "Aucun dossier à l’état « Signé ».",
                    "surveiller": "Aucune formalité à surveiller ou expirée.",
                    "corbeille": "La corbeille est vide.",
                }.get(self._liste_cat, "Aucun dossier.")
            tk.Label(self._cards_body, text=empty_msg, font=Fs["med"], bg=C["bg"], fg=C["fg_l"]).pack(pady=40)
        else:
            in_trash = self._liste_cat == "corbeille"
            for dos in rows:
                if in_trash:
                    card = DossierCard(
                        self._cards_body, dos,
                        on_change=self._on_card_change,
                        on_restore=self._restore_dossier,
                        on_purge=self._purge_dossier_permanent,
                    )
                else:
                    card = DossierCard(
                        self._cards_body, dos,
                        on_change=self._on_card_change,
                        on_delete=self._soft_delete_dossier,
                    )
                card.pack(fill="x", pady=(0, 20))

        self._update_status()
        self._update_rail_counts()

    def _get_display_dossiers(self) -> list:
        rows = list(self._dossiers)
        if self._liste_cat == "actifs":
            rows = [d for d in rows if not d.supprime]
        elif self._liste_cat == "signes":
            rows = [d for d in rows if not d.supprime and d.etat == "Signé"]
        elif self._liste_cat == "surveiller":
            rows = [
                d for d in rows
                if not d.supprime and D.worst_formalite_status(d) in ("warn", "expired")
            ]
        elif self._liste_cat == "corbeille":
            rows = [d for d in rows if d.supprime]

        if self._filter:
            q = self._filter.lower()
            rows = [d for d in rows
                    if q in d.numero.lower()  or q in d.parties.lower()
                    or q in d.objet.lower()   or q in d.etat.lower()]

        key_fns = {
            "date_ouv": lambda d: D.date_to_sort_key(d.date_ouverture),
            "date_sig": lambda d: (D.date_to_sort_key(d.date_signature)
                                   or D.date_to_sort_key(d.date_ouverture)),
            "parties":  lambda d: d.parties.lower(),
            "objet":    lambda d: d.objet.lower(),
            "date_limite": lambda d: D.date_to_sort_key(d.date_limite),
            "numero":   lambda d: d.numero,
        }
        if self._sort_col in key_fns:
            rows.sort(key=key_fns[self._sort_col], reverse=(self._sort_dir == "desc"))

        return rows

    def _on_card_change(self):
        """Called by any card when a field changes. Just saves + refreshes status."""
        D.save(self._dossiers)
        self._update_status()

    # ── CRUD ──────────────────────────────────────────────────────────────────

    def _add_dossier(self):
        def on_save(new_dos: D.Dossier):
            self._dossiers.insert(0, new_dos)
            D.save(self._dossiers)
            self._rebuild_cards()

        CreateDossierDialog(self, on_save)

    def _soft_delete_dossier(self, dos: D.Dossier):
        label = dos.numero or dos.parties or dos.id[:8]
        if messagebox.askyesno(
            "Mettre à la corbeille",
            f"Déplacer le dossier « {label} » vers la corbeille ?\n\n"
            "Il restera récupérable depuis la vue « Corbeille » à droite.",
            icon="question", parent=self,
        ):
            dos.supprime = True
            dos.date_suppression = date.today().strftime("%d/%m/%Y")
            D.save(self._dossiers)
            self._rebuild_cards()
            self._update_status(f"Dossier « {label} » déplacé en corbeille.")

    def _restore_dossier(self, dos: D.Dossier):
        label = dos.numero or dos.parties or dos.id[:8]
        dos.supprime = False
        dos.date_suppression = ""
        D.save(self._dossiers)
        self._rebuild_cards()
        self._update_status(f"Dossier « {label} » restauré.")

    def _purge_dossier_permanent(self, dos: D.Dossier):
        label = dos.numero or dos.parties or dos.id[:8]
        if messagebox.askyesno(
            "Suppression définitive",
            f"Effacer définitivement le dossier « {label} » ?\n\n"
            "Cette action est irréversible (données perdues).",
            icon="warning", parent=self,
        ):
            self._dossiers = [d for d in self._dossiers if d.id != dos.id]
            D.save(self._dossiers)
            self._rebuild_cards()
            self._update_status(f"Dossier « {label} » effacé définitivement.")

    # ── Search ────────────────────────────────────────────────────────────────

    def _on_search(self):
        q = self._srch_var.get()
        self._filter = "" if q == "Rechercher…" else q.strip()
        self._rebuild_cards()

    def _on_sort_click(self, col: str):
        if self._sort_col == col:
            self._sort_dir = "asc" if self._sort_dir == "desc" else "desc"
        else:
            self._sort_col = col
            self._sort_dir = "desc" if col.startswith("date_") else "asc"
        self._refresh_sort_header()
        self._rebuild_cards()

    def _refresh_sort_header(self):
        if self._sort_hdr_wrap is None:
            return
        for w in self._sort_hdr_wrap.winfo_children():
            w.destroy()
        self._sort_hdr_lbls.clear()

        for title, key in self._sort_columns:
            selected = key == self._sort_col
            arrow = (" ↓" if self._sort_dir == "desc" else " ↑") if selected else ""
            if selected:
                w = RoundedChip(
                    self._sort_hdr_wrap,
                    text=f"{title}{arrow}",
                    bg=C["acc_l"],
                    fg=C["acc"],
                    brd=C["acc"],
                    is_sel=True,
                    command=lambda k=key: self._on_sort_click(k),
                    radius=11,
                    font=Fs["bold"],
                )
                w.pack(side="left", padx=(0, 8), pady=2)
            else:
                w = tk.Label(
                    self._sort_hdr_wrap,
                    text=title,
                    font=Fs["sm"],
                    bg=C["row_a"],
                    fg=C["fg_m"],
                    cursor="hand2",
                    padx=8,
                    pady=6,
                )
                w.pack(side="left", padx=(0, 8), pady=2)
                w.bind("<Button-1>", lambda _e, k=key: self._on_sort_click(k))
            self._sort_hdr_lbls[key] = w

    # ── Helpers ───────────────────────────────────────────────────────────────

    def _update_status(self, msg: str = ""):
        actifs = [d for d in self._dossiers if not d.supprime]
        n_act  = len(actifs)
        n_bin  = sum(1 for d in self._dossiers if d.supprime)
        alerts = sum(
            1 for d in actifs
            if D.worst_formalite_status(d) in ("warn", "expired")
        )
        base = f"{n_act} dossier actif{'s' if n_act != 1 else ''}"
        if n_bin:
            base += f"  ·  {n_bin} en corbeille"
        if alerts:
            base += f"  ·  ⚠ {alerts} formalité{'s' if alerts != 1 else ''} à surveiller"
        self._status_lbl.configure(text=base + (f"  ·  {msg}" if msg else ""))

    def _open_settings(self):
        if self._settings_win and self._settings_win.winfo_exists():
            self._settings_win.focus_force()
            return
        win = tk.Toplevel(self)
        self._settings_win = win
        win.title("Paramètres")
        win.transient(self)
        win.resizable(False, False)
        win.configure(bg=C["card"])
        win.geometry("+%d+%d" % (self.winfo_rootx() + 100, self.winfo_rooty() + 120))

        fr = tk.Frame(win, bg=C["card"], padx=16, pady=14)
        fr.pack(fill="both", expand=True)
        tk.Label(fr, text="Paramètres", font=Fs["sec"], bg=C["card"], fg=C["acc"]).pack(anchor="w")
        tk.Label(fr, text="Apparence", font=Fs["bold"], bg=C["card"], fg=C["fg_m"]).pack(anchor="w", pady=(12, 6))

        mode_var = tk.StringVar(value=self._theme_mode)

        def _set_mode():
            self._apply_theme_mode(mode_var.get())
            if win.winfo_exists():
                win.destroy()

        opts = [
            ("dark", "Dark mode"),
            ("light", "Light mode"),
        ]
        for val, txt in opts:
            rb = tk.Radiobutton(
                fr, text=txt, value=val, variable=mode_var,
                bg=C["card"], fg=C["fg"], selectcolor=C["acc_l"],
                activebackground=C["card"], activeforeground=C["fg"],
                anchor="w", relief="flat", highlightthickness=0,
            )
            rb.pack(fill="x", anchor="w", pady=2)

        tk.Button(
            fr, text="Appliquer", command=_set_mode, cursor="hand2",
            bg=C["acc"], fg=C["btn_on_acc"], activebackground=C["acc_h"], activeforeground=C["btn_on_acc"],
            relief="flat", padx=12, pady=6,
        ).pack(anchor="e", pady=(12, 0))

    def _apply_theme_mode(self, mode: str):
        if mode not in ("dark", "light"):
            return
        if mode == self._theme_mode:
            _save_theme_mode(mode)
            return
        self._theme_mode = apply_theme(mode)
        _save_theme_mode(self._theme_mode)
        _configure_styles(self)
        for child in self.winfo_children():
            child.destroy()
        self.configure(bg=C["bg"])
        self._sort_hdr_lbls = {}
        self._rail_rows = {}
        self._build()
        self._rebuild_cards()

# ── Entry point ───────────────────────────────────────────────────────────────

if __name__ == "__main__":
    App().mainloop()
