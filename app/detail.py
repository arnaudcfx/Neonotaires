"""
detail.py — UI components:

  NumeroEntry / DateEntry   : auto-formatted entries
  ScrollableFrame           : canvas-based scrollable container
  FormalitesWidget          : 5-row real-estate table with colour indicators
  TachesWidget              : dynamic checklist with auto-date on check
  CreateDossierDialog       : small creation modal (basic fields only)
  DossierCard               : fully inline editable card (no click needed)
"""
import tkinter as tk
from tkinter import ttk, messagebox
from datetime import date

import data as D
from theme import C, Fs, STATUS, current_theme_mode


# ═══════════════════════════════════════════════════════════════════════════════
# État picker (popup liste — noir & or)
# ═══════════════════════════════════════════════════════════════════════════════

class EtatPickerPopup(tk.Toplevel):
    """Liste d’états sous la puce courante ; grab modal léger."""

    def __init__(self, parent, anchor, current: str, on_select):
        super().__init__(parent)
        self._on_select = on_select
        self._closed = False
        self.overrideredirect(True)
        self.configure(
            bg=C["pop_bg"],
            highlightbackground=C["pop_brd"],
            highlightthickness=1,
        )
        try:
            self.transient(parent.winfo_toplevel())
        except tk.TclError:
            pass

        fr = tk.Frame(self, bg=C["pop_bg"], padx=10, pady=10)
        fr.pack(fill="both", expand=True)

        tk.Label(
            fr, text="Choisir l’état", font=Fs["sec"],
            bg=C["pop_bg"], fg=C["acc"],
        ).pack(anchor="w", pady=(0, 8))

        for et in D.ETATS:
            st = STATUS.get(et, {})
            row_bg = st.get("bg", C["row_a"])
            row_fg = st.get("fg", C["fg"])
            if et == current:
                row_bg = C["acc_l"]
                row_fg = C["acc"]
            row = tk.Frame(fr, bg=C["pop_bg"])
            row.pack(fill="x", pady=2)
            lb = tk.Label(
                row,
                text=("●  " if et == current else "    ") + et,
                font=Fs["base"],
                bg=row_bg,
                fg=row_fg,
                anchor="w",
                padx=12,
                pady=8,
                cursor="hand2",
            )
            lb.pack(fill="x")

            lb.bind("<Button-1>", lambda _e, e=et: self._choose(e))
            lb.bind("<Enter>", lambda _e, l=lb, b=row_bg: l.configure(bg=_hover_color(b)))
            lb.bind("<Leave>", lambda _e, l=lb, b=row_bg: l.configure(bg=b))

        self.update_idletasks()
        w = max(340, self.winfo_reqwidth())
        h = self.winfo_reqheight()
        ax = anchor.winfo_rootx()
        ay = anchor.winfo_rooty() + anchor.winfo_height() + 4
        sw = self.winfo_screenwidth()
        sh = self.winfo_screenheight()
        if ax + w > sw - 12:
            ax = max(8, sw - w - 12)
        if ay + h > sh - 12:
            ay = max(8, anchor.winfo_rooty() - h - 6)
        self.geometry(f"{w}x{h}+{max(0, ax)}+{max(0, ay)}")

        self.grab_set()
        self.bind("<Escape>", lambda _: self._close())
        self.protocol("WM_DELETE_WINDOW", self._close)
        self.after(30, self.focus_force)

    def _choose(self, etat: str):
        if self._closed:
            return
        self._closed = True
        try:
            self.grab_release()
        except tk.TclError:
            pass
        self._on_select(etat)
        self.destroy()

    def _close(self):
        if self._closed:
            return
        self._closed = True
        try:
            self.grab_release()
        except tk.TclError:
            pass
        self.destroy()


# ═══════════════════════════════════════════════════════════════════════════════
# Apple-Style Components
# ═══════════════════════════════════════════════════════════════════════════════

def _hover_color(hex_color: str) -> str:
    try:
        r, g, b = int(hex_color[1:3], 16), int(hex_color[3:5], 16), int(hex_color[5:7], 16)
        if (r*0.299 + g*0.587 + b*0.114) > 186:
            r, g, b = max(0, r - 15), max(0, g - 15), max(0, b - 15)
        else:
            r, g, b = min(255, r + 20), min(255, g + 20), min(255, b + 20)
        return f"#{r:02x}{g:02x}{b:02x}"
    except Exception:
        return hex_color

class RoundedButton(tk.Canvas):
    def __init__(self, parent, text, bg, fg, command, radius=16, font=None, hpad=16, vpad=8, **kw):
        tk.Canvas.__init__(self, parent, highlightthickness=0, **kw)
        self.bg_color = bg
        self.fg_color = fg
        self.hl_color = _hover_color(bg)
        self.command = command
        self.radius = radius
        self.font = font or Fs["bold"]
        self.text_val = text
        
        self.configure(bg=parent.cget("bg"))
        
        self.text_id = self.create_text(0, 0, text=self.text_val, font=self.font, fill=self.fg_color, anchor="center")
        bbox = self.bbox(self.text_id)
        tw = bbox[2] - bbox[0] if bbox else 50
        th = bbox[3] - bbox[1] if bbox else 15
        
        cw, ch = tw + hpad * 2, th + vpad * 2
        self.configure(width=cw, height=ch)
        
        self.rect = self._create_rounded_rect(1, 1, cw-1, ch-1, radius=self.radius, fill=self.bg_color, outline="")
        self.tag_lower(self.rect)
        self.coords(self.text_id, cw/2, ch/2)
        
        for item in (self.rect, self.text_id):
            self.tag_bind(item, "<Button-1>", lambda _: self.command())
            self.tag_bind(item, "<Enter>", lambda _: self.itemconfig(self.rect, fill=self.hl_color))
            self.tag_bind(item, "<Leave>", lambda _: self.itemconfig(self.rect, fill=self.bg_color))
            self.tag_bind(item, "<ButtonRelease-1>", lambda _: self.itemconfig(self.rect, fill=self.hl_color))

    def _create_rounded_rect(self, x1, y1, x2, y2, radius=25, **kwargs):
        points = [x1+radius, y1, x1+radius, y1, x2-radius, y1, x2-radius, y1,
                  x2, y1, x2, y1+radius, x2, y1+radius, x2, y2-radius, x2, y2-radius,
                  x2, y2, x2-radius, y2, x2-radius, y2, x1+radius, y2, x1+radius, y2,
                  x1, y2, x1, y2-radius, x1, y2-radius, x1, y1+radius, x1, y1+radius, x1, y1]
        return self.create_polygon(points, **kwargs, smooth=True)


def _trash_round_rect(cv: tk.Canvas, x1, y1, x2, y2, radius, **kwargs):
    points = [
        x1 + radius, y1, x1 + radius, y1, x2 - radius, y1, x2 - radius, y1,
        x2, y1, x2, y1 + radius, x2, y1 + radius, x2, y2 - radius, x2, y2 - radius,
        x2, y2, x2 - radius, y2, x2 - radius, y2, x1 + radius, y2, x1 + radius, y2,
        x1, y2, x1, y2 - radius, x1, y2 - radius, x1, y1 + radius, x1, y1 + radius, x1, y1,
    ]
    return cv.create_polygon(points, **kwargs, smooth=True)


class TrashIconButton(tk.Canvas):
    """Corbeille blanche sur fond discret (remplace le libellé Supprimer)."""

    def __init__(self, parent, command, size=40, **kw):
        bg = parent.cget("bg")
        tk.Canvas.__init__(self, parent, width=size, height=size, bg=bg, highlightthickness=0, cursor="hand2", **kw)
        self.command = command
        cx, cy = size // 2, size // 2
        self._icon = self.create_text(
            cx, cy, text="\U0001F5D1", anchor="center",
            font=("Segoe UI Emoji", 15), fill="#FFFFFF",
        )
        self.tag_bind(self._icon, "<Button-1>", lambda _e: self.command())
        self.bind("<Button-1>", lambda _e: self.command())


class RoundedChip(tk.Canvas):
    def __init__(self, parent, text, bg, fg, brd, is_sel, command, radius=14, font=None, **kw):
        tk.Canvas.__init__(self, parent, highlightthickness=0, **kw)
        self.bg_color = bg
        self.fg_color = fg
        self.brd_color = brd
        self.is_sel = is_sel
        self.command = command
        self.radius = radius
        self.font = font or Fs["sm"]
        self.text_val = text
        
        self.configure(bg=parent.cget("bg"))
        
        self.text_id = self.create_text(0, 0, text=self.text_val, font=self.font, fill=self.fg_color, anchor="center")
        bbox = self.bbox(self.text_id)
        tw = bbox[2] - bbox[0] if bbox else 30
        th = bbox[3] - bbox[1] if bbox else 15
        
        cw, ch = tw + 24, th + 12
        self.configure(width=cw, height=ch)
        
        outl = self.brd_color if not is_sel else ""
        width = 1 if not is_sel else 0
        self.rect = self._create_rounded_rect(1, 1, cw-1, ch-1, radius=self.radius, fill=self.bg_color, outline=outl, width=width)
        self.tag_lower(self.rect)
        self.coords(self.text_id, cw/2, ch/2)
        
        for item in (self.rect, self.text_id):
            self.tag_bind(item, "<Button-1>", lambda _: self.command())
            self.tag_bind(item, "<Enter>", lambda _: self.itemconfig(self.rect, fill=_hover_color(self.bg_color)))
            self.tag_bind(item, "<Leave>", lambda _: self.itemconfig(self.rect, fill=self.bg_color))

    def _create_rounded_rect(self, x1, y1, x2, y2, radius=25, **kwargs):
        points = [x1+radius, y1, x1+radius, y1, x2-radius, y1, x2-radius, y1,
                  x2, y1, x2, y1+radius, x2, y1+radius, x2, y2-radius, x2, y2-radius,
                  x2, y2, x2-radius, y2, x2-radius, y2, x1+radius, y2, x1+radius, y2,
                  x1, y2, x1, y2-radius, x1, y2-radius, x1, y1+radius, x1, y1+radius, x1, y1]
        return self.create_polygon(points, **kwargs, smooth=True)

class AppleCardFrame(tk.Frame):
    def __init__(self, parent, bg=None, card_bg=None, radius=20, outline_color="#E2E8F0", **kw):
        bg = bg or parent.cget("bg")
        card_bg = card_bg or C["card"]
        super().__init__(parent, bg=bg, **kw)
        self.radius = radius
        self.card_bg = card_bg
        self.outline_color = outline_color
        
        self.canvas = tk.Canvas(self, bg=bg, highlightthickness=0)
        self.canvas.place(x=0, y=0, relwidth=1, relheight=1)
        
        self.inner = tk.Frame(self, bg=card_bg)
        self.inner.pack(fill="both", expand=True, padx=max(2, radius//2), pady=max(2, radius//2))
        self.bind("<Configure>", self._on_resize)
        
    def _on_resize(self, e):
        self.canvas.delete("all")
        self._create_rounded_rect(1, 1, e.width-2, e.height-2, radius=self.radius, fill=self.card_bg, outline=self.outline_color, width=1)
        
    def _create_rounded_rect(self, x1, y1, x2, y2, radius=25, **kwargs):
        points = [x1+radius, y1, x1+radius, y1, x2-radius, y1, x2-radius, y1,
                  x2, y1, x2, y1+radius, x2, y1+radius, x2, y2-radius, x2, y2-radius,
                  x2, y2, x2-radius, y2, x2-radius, y2, x1+radius, y2, x1+radius, y2,
                  x1, y2, x1, y2-radius, x1, y2-radius, x1, y1+radius, x1, y1+radius, x1, y1]
        return self.canvas.create_polygon(points, **kwargs, smooth=True)

class RoundedEntry(tk.Frame):
    def __init__(self, parent, textvariable=None, font=None, width=24, bg=None, fg=None, radius=16, placeholder=""):
        tk.Frame.__init__(self, parent, bg=parent.cget("bg"))
        bg = C["inp_bg"] if bg is None else bg
        fg = C["fg"] if fg is None else fg
        self.canvas = tk.Canvas(self, bg=parent.cget("bg"), highlightthickness=0, height=36)
        self.canvas.pack(fill="x", expand=True)
        self.canvas.bind("<Configure>", self._on_resize)
        
        self.entry = tk.Entry(self, textvariable=textvariable, font=font, bg=bg, fg=fg, bd=0, highlightthickness=0, insertbackground=C["fg"], width=width)
        self.win_id = self.canvas.create_window(radius, 18, window=self.entry, anchor="w")
        self.radius = radius
        self.bg_color = bg
        self.fg_color = fg
        self.placeholder = placeholder
        self.is_placeholder = False
        
        if placeholder:
            self.entry.insert(0, placeholder)
            self.entry.configure(fg=C["fg_l"])
            self.is_placeholder = True
            
        self.entry.bind("<FocusIn>", self._on_focus_in)
        self.entry.bind("<FocusOut>", self._on_focus_out)
        
    def _on_focus_in(self, _=None):
        if self.is_placeholder:
            self.entry.delete(0, tk.END)
            self.entry.configure(fg=self.fg_color)
            self.is_placeholder = False
            
    def _on_focus_out(self, _=None):
        if not self.entry.get().strip() and self.placeholder:
            self.entry.delete(0, tk.END)
            self.entry.insert(0, self.placeholder)
            self.entry.configure(fg=C["fg_l"])
            self.is_placeholder = True

    def _on_resize(self, e):
        self.canvas.delete("bg")
        self._create_rounded_rect(1, 1, e.width-2, e.height-2, radius=self.radius, fill=self.bg_color, outline=C["inp_brd"], width=1, tags="bg")
        self.canvas.tag_lower("bg")
        self.canvas.coords(self.win_id, self.radius, e.height/2)
        self.canvas.itemconfig(self.win_id, width=e.width - self.radius*2 - 4)

    def _create_rounded_rect(self, x1, y1, x2, y2, radius=25, **kwargs):
        points = [x1+radius, y1, x1+radius, y1, x2-radius, y1, x2-radius, y1,
                  x2, y1, x2, y1+radius, x2, y1+radius, x2, y2-radius, x2, y2-radius,
                  x2, y2, x2-radius, y2, x2-radius, y2, x1+radius, y2, x1+radius, y2,
                  x1, y2, x1, y2-radius, x1, y2-radius, x1, y1+radius, x1, y1+radius, x1, y1]
        return self.canvas.create_polygon(points, **kwargs, smooth=True)

# ═══════════════════════════════════════════════════════════════════════════════
# Auto-format entry widgets
# ═══════════════════════════════════════════════════════════════════════════════

class _AutoFormatEntry(tk.Entry):
    SEP_MAP:    dict = {}
    MAX_DIGITS: int  = 10

    def __init__(self, parent, width=18, **kw):
        self._var  = tk.StringVar()
        self._busy = False
        super().__init__(
            parent,
            textvariable=self._var,
            width=width,
            font=Fs["mono"],
            bg=C["inp_bg"],
            fg=C["fg"],
            relief="flat",
            highlightthickness=1,
            highlightbackground=C["inp_brd"],
            highlightcolor=C["inp_foc"],
            insertbackground=C["fg"],
            **kw,
        )
        self._var.trace_add("write", self._on_change)

    def _on_change(self, *_):
        if self._busy:
            return
        raw    = self._var.get()
        digits = "".join(c for c in raw if c.isdigit())[: self.MAX_DIGITS]
        fmt    = self._apply_fmt(digits)
        n_digs = sum(1 for c in raw[: self.index(tk.INSERT)] if c.isdigit())
        self._busy = True
        self._var.set(fmt)
        self.icursor(self._digits_to_pos(n_digs, fmt))
        self._busy = False

    def _apply_fmt(self, digits: str) -> str:
        out = ""
        for i, c in enumerate(digits):
            sep = self.SEP_MAP.get(i)
            if sep:
                out += sep
            out += c
        return out

    @staticmethod
    def _digits_to_pos(n: int, fmt: str) -> int:
        if n <= 0:
            return 0
        count = 0
        for i, ch in enumerate(fmt):
            if ch.isdigit():
                count += 1
                if count == n:
                    return i + 1
        return len(fmt)

    def get_value(self) -> str:
        return self._var.get()

    def set_value(self, v: str) -> None:
        self._var.set(v or "")


class NumeroEntry(_AutoFormatEntry):
    """XX-XX-XXXX/XXX"""
    SEP_MAP    = {2: "-", 4: "-", 8: "/"}
    MAX_DIGITS = 11
    def __init__(self, parent, **kw):
        width = kw.pop("width", 16)
        super().__init__(parent, width=width, **kw)


class DateEntry(_AutoFormatEntry):
    """DD/MM/YYYY"""
    SEP_MAP    = {2: "/", 4: "/"}
    MAX_DIGITS = 8
    def __init__(self, parent, **kw):
        width = kw.pop("width", 11)
        super().__init__(parent, width=width, **kw)


# ═══════════════════════════════════════════════════════════════════════════════
# Scrollable frame
# ═══════════════════════════════════════════════════════════════════════════════

class ScrollableFrame(tk.Frame):
    def __init__(self, parent, bg=None, **kw):
        bg = bg or C["bg"]
        super().__init__(parent, bg=bg, **kw)
        self._canvas = tk.Canvas(self, bg=bg, highlightthickness=0, bd=0)
        self._vsb    = ttk.Scrollbar(self, orient="vertical", command=self._canvas.yview)
        self._canvas.configure(yscrollcommand=self._vsb.set)
        self._vsb.pack(side="right", fill="y")
        self._canvas.pack(side="left", fill="both", expand=True)
        self.inner  = tk.Frame(self._canvas, bg=bg)
        self._win   = self._canvas.create_window((0, 0), window=self.inner, anchor="nw")
        self.inner.bind("<Configure>", lambda _: self._canvas.configure(
            scrollregion=self._canvas.bbox("all")))
        self._canvas.bind("<Configure>", lambda e: self._canvas.itemconfig(
            self._win, width=e.width))
        self._canvas.bind_all("<MouseWheel>", self._mw)
        self._canvas.bind_all("<Button-4>",   lambda _: self._canvas.yview_scroll(-1, "units"))
        self._canvas.bind_all("<Button-5>",   lambda _: self._canvas.yview_scroll( 1, "units"))

    def _mw(self, e):
        self._canvas.yview_scroll(int(-1 * (e.delta / 120)), "units")

    def scroll_top(self):
        self._canvas.yview_moveto(0)


# ═══════════════════════════════════════════════════════════════════════════════
# Shared UI helpers
# ═══════════════════════════════════════════════════════════════════════════════

def _entry(parent, width=28) -> tk.Entry:
    return tk.Entry(
        parent, font=Fs["base"], width=width,
        bg=C["inp_bg"], fg=C["fg"], relief="flat",
        highlightthickness=1, highlightbackground=C["inp_brd"],
        highlightcolor=C["inp_foc"], insertbackground=C["fg"],
    )


def _combo(parent, values, width=22) -> ttk.Combobox:
    return ttk.Combobox(parent, values=values, state="readonly",
                        font=Fs["base"], width=width)


def _field(parent, label: str, bg=None):
    """Returns a frame with a small grey label on top. Pack your widget inside."""
    bg = bg or C["card"]
    fr = tk.Frame(parent, bg=bg)
    tk.Label(fr, text=label, font=Fs["sm"], bg=bg, fg=C["fg_m"], anchor="w").pack(anchor="w")
    return fr


# ═══════════════════════════════════════════════════════════════════════════════
# Formalité bubble shell (mode lecture) — cercle ou pilule
# ═══════════════════════════════════════════════════════════════════════════════

class FormaliteBubbleCard(tk.Frame):
    """Mode lecture : fond circulaire (circular=True) ou pilule. Sans contour si outline_color est None."""

    def __init__(
        self,
        parent,
        card_bg: str,
        outline_color: str | None = None,
        inner_pad: tuple[int, int] = (16, 14),
        circular: bool = False,
        **kw,
    ):
        bg = parent.cget("bg")
        super().__init__(parent, bg=bg, **kw)
        self.card_bg = card_bg
        self.outline_color = outline_color if outline_color is not None else ""
        self._inner_pad = inner_pad
        self._circular = circular
        self._measure_target: tk.Widget | None = None
        self.canvas = tk.Canvas(self, bg=bg, highlightthickness=0)
        self.canvas.place(x=0, y=0, relwidth=1, relheight=1)
        self.inner = tk.Frame(self, bg=card_bg)
        px, py = inner_pad
        if circular:
            # Pas de fill : inner ne couvre que le contenu centré, pas le carré entier (sinon carré coloré ou masque du disque).
            self.inner.place(relx=0.5, rely=0.5, anchor="center")
        else:
            self.inner.pack(fill="both", expand=True, padx=px, pady=py)
        self.bind("<Configure>", self._on_resize)
        if circular:
            self.pack_propagate(False)
            self.configure(width=96, height=96)

    def set_measure_target(self, w: tk.Widget) -> None:
        """Widget dont la taille requise définit le diamètre du cercle (ex. colonne de textes)."""
        self._measure_target = w

    def snap_circle(self) -> None:
        if not self._circular:
            return
        self.update_idletasks()
        px, py = self._inner_pad
        tgt = self._measure_target
        if tgt is not None:
            iw = max(tgt.winfo_reqwidth(), 1)
            ih = max(tgt.winfo_reqheight(), 1)
        else:
            iw = max(self.inner.winfo_reqwidth(), 1)
            ih = max(self.inner.winfo_reqheight(), 1)
        side = max(iw + 2 * px + 28, ih + 2 * py + 28, 88)
        side = min(int(side), 240)
        self.configure(width=side, height=side)
        self._on_resize(type("_E", (), {"width": side, "height": side})())

    def _rounded_poly(self, x1, y1, x2, y2, radius: int):
        r = min(radius, (y2 - y1) // 2, (x2 - x1) // 2)
        r = max(4, r)
        return [
            x1 + r, y1, x1 + r, y1, x2 - r, y1, x2 - r, y1,
            x2, y1, x2, y1 + r, x2, y1 + r, x2, y2 - r, x2, y2 - r,
            x2, y2, x2 - r, y2, x2 - r, y2, x1 + r, y2, x1 + r, y2,
            x1, y2, x1, y2 - r, x1, y2 - r, x1, y1 + r, x1, y1 + r, x1, y1,
        ]

    def _on_resize(self, e):
        w, h = e.width, e.height
        if w < 12 or h < 12:
            return
        self.canvas.delete("all")
        oc = self.outline_color
        ow = 1 if oc else 0
        if self._circular:
            m = min(w - 4, h - 4)
            x0 = 2 + (w - 4 - m) // 2
            y0 = 2 + (h - 4 - m) // 2
            self.canvas.create_oval(x0, y0, x0 + m, y0 + m, fill=self.card_bg, outline=oc, width=ow)
        else:
            ih = h - 4
            r = max(8, min(ih // 2, (w - 4) // 2))
            pts = self._rounded_poly(1, 1, w - 2, h - 2, r)
            self.canvas.create_polygon(pts, fill=self.card_bg, outline=oc, width=ow, smooth=True)

    def set_style(self, fill: str, outline: str):
        self.card_bg = fill
        self.outline_color = outline
        self.inner.configure(bg=fill)
        self._on_resize(type("_E", (), {"width": self.winfo_width(), "height": self.winfo_height()})())


# ═══════════════════════════════════════════════════════════════════════════════
# FormalitesWidget (édition — tableau classique)
# ═══════════════════════════════════════════════════════════════════════════════

class FormalitesWidget(tk.Frame):
    """Édition des formalités en grille (dates + suppression). La lecture utilise des bulles."""

    _DOT = {
        "none":    ("#9CA3AF", "—"),
        "ok":      ("#15803D", "●"),
        "warn":    ("#D97706", "●"),
        "expired": ("#B91C1C", "●"),
    }
    _ROW_STYLE = {
        "none":    {"bg": None,         "fg": C["fg"], "brd": C["inp_brd"]},
        "ok":      {"bg": C["ok_bg"],   "fg": C["ok"], "brd": C["ok"]},
        "warn":    {"bg": C["warn_bg"], "fg": C["warn"], "brd": C["warn"]},
        "expired": {"bg": C["err_bg"],  "fg": C["err"], "brd": C["err"]},
    }

    def __init__(self, parent, formalites: dict, on_change=None, on_schema_change=None, bg=None, **kw):
        bg = bg or C["card"]
        super().__init__(parent, bg=bg, **kw)
        self._data             = formalites
        self._on_change          = on_change or (lambda: None)
        self._on_schema_change   = on_schema_change
        self._entries            = {}
        self._build(bg)

    def _apply_row_style(self, status, base_bg, label_w, date_w, ren_w, dot_w):
        style = self._ROW_STYLE.get(status, self._ROW_STYLE["none"])
        row_bg = style["bg"] or base_bg
        date_w.configure(
            bg=row_bg,
            highlightbackground=style["brd"],
            highlightcolor=style["brd"],
        )
        ren_w.configure(
            bg=row_bg,
            highlightbackground=style["brd"],
            highlightcolor=style["brd"],
        )
        label_w.configure(bg=row_bg, fg=style["fg"])
        dot_w.configure(bg=row_bg, fg=self._DOT[status][0], text=self._DOT[status][1])

    def _build(self, bg):
        hp, vp = 14, 9
        for col, txt in enumerate(["Formalité", "Date réal./réception", "", "Renouvellement", ""]):
            tk.Label(self, text=txt, font=Fs["bold"],
                     bg=C["row_h"], fg=C["fg_m"], anchor="w",
                     padx=hp, pady=vp,
                     ).grid(row=0, column=col, sticky="ew",
                            padx=(0, 2) if col < 4 else 0)
        self.columnconfigure(0, weight=2)
        self.columnconfigure(1, weight=1)
        self.columnconfigure(2, minsize=28)
        self.columnconfigure(3, weight=1)
        self.columnconfigure(4, minsize=32)

        schema = D.formalites_schema_for_dossier(self._data)
        last_row = 0
        for r, (key, (label, _, _)) in enumerate(schema.items(), start=1):
            last_row = r
            rbg = C["card"] if r % 2 else C["row_a"]
            lbl = tk.Label(self, text=label, font=Fs["base"], bg=rbg, fg=C["fg"],
                           anchor="w", padx=hp)
            lbl.grid(row=r, column=0, sticky="ew", pady=4, padx=(0, 2))

            de = DateEntry(self); de.configure(bg=rbg)
            de.grid(row=r, column=1, sticky="ew", pady=4, padx=(0, 8))
            de.set_value(self._data.get(key, {}).get("date", ""))

            status = D.formalite_status(key, self._data.get(key, {}))
            dot_fg, dot_ch = self._DOT[status]
            dot = tk.Label(self, text=dot_ch, font=Fs["med"],
                           bg=rbg, fg=dot_fg, width=2, anchor="center")
            dot.grid(row=r, column=2, sticky="ew", pady=4)

            re = DateEntry(self); re.configure(bg=rbg)
            re.grid(row=r, column=3, sticky="ew", pady=4, padx=(8, 0))
            re.set_value(self._data.get(key, {}).get("renouvellement", ""))
            self._apply_row_style(status, rbg, lbl, de, re, dot)

            del_lbl = tk.Label(
                self, text="✕", font=Fs["sm"], bg=rbg, fg=C["fg_l"],
                cursor="hand2", padx=6, pady=2,
            )
            del_lbl.grid(row=r, column=4, sticky="e", padx=(8, 2), pady=4)
            del_lbl.bind("<Enter>", lambda _e, w=del_lbl: w.configure(fg=C["err"]))
            del_lbl.bind("<Leave>", lambda _e, w=del_lbl: w.configure(fg=C["fg_l"]))

            def _remove(k=key):
                ok = messagebox.askyesno(
                    "Supprimer la formalité",
                    "Supprimer cette formalité ?\n\n"
                    "Elle sera retirée de tous les nouveaux dossiers.",
                    parent=self.winfo_toplevel(),
                )
                if not ok:
                    return
                if D.remove_formalite(k) and self._on_schema_change:
                    self._on_schema_change()

            del_lbl.bind("<Button-1>", lambda _e, fn=_remove: fn())

            def _make_upd(k, d_e, r_e, dot_lbl, label_lbl, base):
                def _upd(*_):
                    fd = {"date": d_e.get_value(), "renouvellement": r_e.get_value()}
                    s  = D.formalite_status(k, fd)
                    self._apply_row_style(s, base, label_lbl, d_e, r_e, dot_lbl)
                    self._on_change()
                return _upd

            upd = _make_upd(key, de, re, dot, lbl, rbg)
            de._var.trace_add("write", upd)
            re._var.trace_add("write", upd)
            self._entries[key] = {"date": de, "ren": re}

        add_row = last_row + 1
        add_fr = tk.Frame(self, bg=bg)
        add_fr.grid(row=add_row, column=0, columnspan=5, sticky="ew", pady=(18, 4), padx=2)
        tk.Label(add_fr, text="Ajouter une formalité", font=Fs["sm"],
                 bg=bg, fg=C["fg_m"], anchor="w").pack(anchor="w", pady=(0, 6))
        row_in = tk.Frame(add_fr, bg=bg)
        row_in.pack(fill="x")
        self._new_custom_e = tk.Entry(
            row_in, font=Fs["base"], bg=C["inp_bg"], fg=C["fg"],
            relief="flat", highlightthickness=1,
            highlightbackground=C["inp_brd"], highlightcolor=C["inp_foc"],
            insertbackground=C["fg"],
        )
        self._new_custom_e.pack(side="left", fill="x", expand=True, ipady=6, padx=(0, 10))
        self._new_custom_e.insert(0, "Libellé de la formalité…")

        def _clear_ph(_):
            if self._new_custom_e.get() == "Libellé de la formalité…":
                self._new_custom_e.delete(0, tk.END)
                self._new_custom_e.configure(fg=C["fg"])

        def _restore_ph(_):
            if not self._new_custom_e.get().strip():
                self._new_custom_e.delete(0, tk.END)
                self._new_custom_e.insert(0, "Libellé de la formalité…")
                self._new_custom_e.configure(fg=C["fg_l"])

        self._new_custom_e.bind("<FocusIn>", _clear_ph)
        self._new_custom_e.bind("<FocusOut>", _restore_ph)

        def _do_add():
            t = self._new_custom_e.get().strip()
            if not t or t == "Libellé de la formalité…":
                messagebox.showinfo("Formalité", "Saisissez un libellé.", parent=self.winfo_toplevel())
                return
            try:
                D.add_custom_formalite(t)
            except (ValueError, OSError) as e:
                messagebox.showerror("Formalité", str(e), parent=self.winfo_toplevel())
                return
            self._new_custom_e.delete(0, tk.END)
            self._new_custom_e.insert(0, "Libellé de la formalité…")
            self._new_custom_e.configure(fg=C["fg_l"])
            if self._on_schema_change:
                self._on_schema_change()

        add_btn = RoundedButton(row_in, "Ajouter", C["acc"], C["btn_on_acc"], _do_add, radius=14, font=Fs["bold"], hpad=14, vpad=8)
        add_btn.pack(side="right")
        self._new_custom_e.bind("<Return>", lambda _e: _do_add())

    def collect(self) -> dict:
        return {k: {"date": w["date"].get_value(), "renouvellement": w["ren"].get_value()}
                for k, w in self._entries.items()}


# ═══════════════════════════════════════════════════════════════════════════════
# TachesWidget
# ═══════════════════════════════════════════════════════════════════════════════

class TachesWidget(tk.Frame):

    def __init__(self, parent, taches: list, on_change=None, bg=None, **kw):
        bg = bg or C["card"]
        super().__init__(parent, bg=bg, **kw)
        self._tasks     = [dict(t) for t in taches]
        self._on_change = on_change or (lambda: None)
        self._bg        = bg
        self._rows_fr   = tk.Frame(self, bg=bg)
        self._rows_fr.pack(fill="x", expand=True)
        self._render()
        self._build_add_row()

    def _render(self):
        for w in self._rows_fr.winfo_children():
            w.destroy()
        for i, t in enumerate(self._tasks):
            self._make_row(i, t)

    def _make_row(self, idx: int, t: dict):
        rbg = C["row"] if idx % 2 == 0 else C["row_a"]
        row = tk.Frame(
            self._rows_fr, bg=rbg,
            highlightthickness=1, highlightbackground=C["brd"]
        )
        row.pack(fill="x", pady=1)

        var = tk.BooleanVar(value=t.get("cochee", False))
        tk.Checkbutton(
            row, variable=var, bg=rbg, activebackground=rbg,
            selectcolor=C["acc_l"], activeforeground=C["fg"],
            cursor="hand2", relief="flat", bd=0
        ).pack(side="left", padx=(6, 4))

        font = Fs["strike"] if t.get("cochee") else Fs["base"]
        fg   = C["fg_l"]   if t.get("cochee") else C["fg"]
        tk.Label(row, text=t.get("texte", ""), font=font, bg=rbg, fg=fg,
                 anchor="w").pack(side="left", fill="x", expand=True, padx=2)

        if t.get("cochee"):
            tk.Label(row, text="réalisé le", font=Fs["sm"],
                     bg=rbg, fg=C["fg_m"]).pack(side="left", padx=(6, 2))
            de = DateEntry(row, width=10)
            de.set_value(t.get("date_cochee", ""))
            de.pack(side="left")

            def _sd(_, i=idx, de=de):
                self._tasks[i]["date_cochee"] = de.get_value()
                self._on_change()

            de.bind("<FocusOut>", _sd)
            de.bind("<Return>",   _sd)

        del_lbl = tk.Label(row, text="✕", font=Fs["sm"], bg=rbg,
                           fg=C["fg_l"], cursor="hand2", padx=6)
        del_lbl.pack(side="right")
        del_lbl.bind("<Enter>", lambda _: del_lbl.configure(fg=C["err"]))
        del_lbl.bind("<Leave>", lambda _: del_lbl.configure(fg=C["fg_l"]))
        del_lbl.bind("<Button-1>", lambda _, i=idx: self._delete(i))

        def _on_check(i=idx, v=var):
            self._tasks[i]["cochee"] = v.get()
            self._tasks[i]["date_cochee"] = date.today().strftime("%d/%m/%Y") if v.get() else ""
            self._render()
            self._on_change()

        var.trace_add("write", lambda *_: _on_check())

    def _build_add_row(self):
        add = tk.Frame(self, bg=self._bg)
        add.pack(fill="x", pady=(4, 0))
        tk.Label(add, text="+", font=Fs["bold"],
                 bg=self._bg, fg=C["acc"], width=2).pack(side="left", padx=(6, 2))
        self._new_e = tk.Entry(
            add, font=Fs["base"], bg=C["inp_bg"], fg=C["fg_l"],
            relief="flat", highlightthickness=2,
            highlightbackground=C["inp_brd"], highlightcolor=C["inp_foc"],
            insertbackground=C["fg"],
        )
        self._new_e.pack(side="left", fill="x", expand=True, ipady=3)
        self._new_e.insert(0, "Nouvelle tâche…")
        self._new_e.bind("<FocusIn>",  self._ph_clear)
        self._new_e.bind("<FocusOut>", self._ph_restore)
        self._new_e.bind("<Return>",   self._add)

    def _ph_clear(self, _):
        if self._new_e.get() == "Nouvelle tâche…":
            self._new_e.delete(0, tk.END)
            self._new_e.configure(fg=C["fg"])

    def _ph_restore(self, _):
        if not self._new_e.get().strip():
            self._new_e.delete(0, tk.END)
            self._new_e.insert(0, "Nouvelle tâche…")
            self._new_e.configure(fg=C["fg_l"])

    def _add(self, _):
        t = self._new_e.get().strip()
        if t and t != "Nouvelle tâche…":
            self._tasks.append({"texte": t, "cochee": False, "date_cochee": ""})
            self._new_e.delete(0, tk.END)
            self._render()
            self._on_change()

    def _delete(self, idx: int):
        self._tasks.pop(idx)
        self._render()
        self._on_change()

    def collect(self) -> list:
        return list(self._tasks)


# ═══════════════════════════════════════════════════════════════════════════════
# CreateDossierDialog — small modal for new dossier creation
# ═══════════════════════════════════════════════════════════════════════════════

class CreateDossierDialog(tk.Toplevel):

    def __init__(self, parent, on_save):
        super().__init__(parent)
        self._on_save = on_save
        self.title("Nouveau dossier")
        self.configure(bg=C["bg"])
        self.resizable(False, False)
        w, h = 680, 430
        self.geometry(f"{w}x{h}")
        self.update_idletasks()
        x = parent.winfo_rootx() + (parent.winfo_width()  - w) // 2
        y = parent.winfo_rooty() + (parent.winfo_height() - h) // 2
        self.geometry(f"+{max(0,x)}+{max(0,y)}")
        self.grab_set()
        self.focus_set()
        self.bind("<Escape>", lambda _: self.destroy())
        self._build()

    def _build(self):
        # Header
        hdr = tk.Frame(self, bg=C["hdr"], height=80)
        hdr.pack(fill="x"); hdr.pack_propagate(False)
        htxt = tk.Frame(hdr, bg=C["hdr"])
        htxt.pack(side="left", padx=32, pady=12, fill="x", expand=True)

        self._etat_var = tk.StringVar(value=D.ETATS[0])
        row_title = tk.Frame(htxt, bg=C["hdr"])
        row_title.pack(anchor="w", fill="x")
        tk.Label(row_title, text="Nouveau dossier", font=Fs["title"],
                 bg=C["hdr"], fg=C["hdr_fg"]).pack(side="left")
        self._etat_anchor = tk.Frame(row_title, bg=C["hdr"])
        self._etat_anchor.pack(side="left", padx=(20, 0))
        self._build_dialog_etat_chip()

        tk.Label(htxt, text="Création rapide (informations générales)",
                 font=Fs["sm"], bg=C["hdr"], fg=C["fg_m"]).pack(anchor="w")

        # Body
        body = tk.Frame(self, bg=C["bg"], padx=40, pady=32)
        body.pack(fill="both", expand=True)
        body.columnconfigure(0, weight=1, minsize=10)
        body.columnconfigure(1, minsize=20)
        body.columnconfigure(2, weight=1, minsize=10)

        def lbl(r, c, text):
            tk.Label(body, text=text, font=Fs["bold"],
                     bg=C["bg"], fg=C["fg_m"], anchor="w"
                     ).grid(row=r, column=c, sticky="w", pady=(0, 1))

        lbl(0, 0, "N° de dossier");       lbl(0, 2, "Parties")
        self._numero  = NumeroEntry(body); self._numero.grid(row=1, column=0, sticky="w", pady=(0, 10))
        self._parties = _entry(body, 26);  self._parties.grid(row=1, column=2, sticky="ew", pady=(0, 10))

        lbl(2, 0, "Objet")
        self._objet = _combo(body, D.OBJETS, 26)
        self._objet.grid(row=3, column=0, columnspan=3, sticky="ew", pady=(0, 10))

        lbl(4, 0, "Date limite");         lbl(4, 2, "Date de signature")
        self._date_lim = DateEntry(body); self._date_lim.grid(row=5, column=0, sticky="w", pady=(0, 10))
        self._date_sig = DateEntry(body); self._date_sig.grid(row=5, column=2, sticky="w", pady=(0, 10))

        lbl(6, 0, "Date d'ouverture");    lbl(6, 2, "Opération immobilière ?")
        self._date_ouv = DateEntry(body)
        self._date_ouv.set_value(date.today().strftime("%d/%m/%Y"))
        self._date_ouv.grid(row=7, column=0, sticky="w")

        immo_fr = tk.Frame(body, bg=C["bg"]); immo_fr.grid(row=7, column=2, sticky="w")
        self._immo_var = tk.BooleanVar(value=False)
        for txt, val in [("Non", False), ("Oui", True)]:
            tk.Radiobutton(immo_fr, text=txt, variable=self._immo_var, value=val,
                           bg=C["bg"], activebackground=C["bg"],
                           font=Fs["base"], fg=C["fg"]).pack(side="left", padx=(0, 12))

        # Footer
        foot = tk.Frame(self, bg=C["bar"], height=80)
        foot.pack(fill="x", side="bottom"); foot.pack_propagate(False)
        tk.Frame(foot, bg=C["brd"], height=1).pack(fill="x")

        cancel = RoundedButton(foot, "Annuler", bg=C["row_a"], fg=C["fg_m"], command=self.destroy, radius=18, font=Fs["bold"], hpad=24, vpad=10)
        cancel.pack(side="left", padx=32, pady=16)
        self.bind("<Escape>", lambda _: self.destroy())

        btn = RoundedButton(foot, "Créer le dossier", bg=C["acc"], fg=C["btn_on_acc"], command=self._submit, radius=18, font=Fs["bold"], hpad=24, vpad=10)
        btn.pack(side="right", padx=32, pady=16)
        self.bind("<Return>",  lambda _: self._submit())

    def _build_dialog_etat_chip(self):
        for w in self._etat_anchor.winfo_children():
            w.destroy()
        e = self._etat_var.get()
        sb = STATUS.get(e, {})
        chip = RoundedChip(
            self._etat_anchor, text=e,
            bg=sb.get("bg", C["nil_bg"]),
            fg=sb.get("fg", C["nil_fg"]),
            brd=C["acc"],
            is_sel=True,
            command=self._open_dialog_etat_picker,
            radius=12,
        )
        chip.pack(side="left")

    def _open_dialog_etat_picker(self):
        wlist = self._etat_anchor.winfo_children()
        if not wlist:
            return
        anchor = wlist[0]

        def on_pick(etat: str):
            self._etat_var.set(etat)
            self._build_dialog_etat_chip()

        EtatPickerPopup(self, anchor, self._etat_var.get(), on_pick)

    def _submit(self):
        if not self._numero.get_value():
            messagebox.showwarning("Champ requis",
                                   "Le numéro de dossier est obligatoire.", parent=self)
            return
        dos = D.Dossier(
            numero         = self._numero.get_value(),
            date_ouverture = self._date_ouv.get_value(),
            etat           = self._etat_var.get(),
            parties        = self._parties.get().strip(),
            objet          = self._objet.get(),
            operation_immo = self._immo_var.get(),
            date_limite    = self._date_lim.get_value(),
            date_signature = self._date_sig.get_value(),
        )
        self._on_save(dos)
        self.destroy()


# ═══════════════════════════════════════════════════════════════════════════════
# DossierCard — fully inline editable card, no click needed
# ═══════════════════════════════════════════════════════════════════════════════

class DossierCard(AppleCardFrame):
    """
    One card per dossier.
    - Lecture mode (default): pro, clean, Apple style
    - Edition mode (on demand): shows editable controls
    """

    def __init__(
        self,
        parent,
        dossier: D.Dossier,
        on_change,
        on_delete=None,
        on_restore=None,
        on_purge=None,
        **kw,
    ):
        super().__init__(parent, bg=parent.cget("bg"), card_bg=C["card"], radius=24, outline_color=C["brd"], **kw)
        self._dossier    = dossier
        self._on_change  = on_change
        self._on_delete  = on_delete
        self._on_restore = on_restore
        self._on_purge   = on_purge
        self._editing    = False
        self._fw: FormalitesWidget | None = None
        self._content:   tk.Frame | None = None
        self._build()

    # ── Full build ────────────────────────────────────────────────────────────

    def _build(self):
        self._content = tk.Frame(self.inner, bg=C["card"])
        self._content.pack(fill="both", expand=True, padx=12, pady=12)
        self._render()

    def _clear_content(self):
        for w in self._content.winfo_children():
            w.destroy()
        self._fw = None

    def _render(self):
        self._clear_content()
        self._render_topbar()
        if self._editing:
            self._fill_content_edit()
        else:
            self._fill_content_view()
        self._bind_double_click_to_edit(self._content)

    def _get_total_dossiers(self) -> int:
        try:
            return sum(1 for w in self.master.winfo_children() if isinstance(w, DossierCard))
        except Exception:
            return 1

    def _render_topbar(self):
        d = self._dossier
        state_bg = STATUS.get(d.etat, {}).get("bg", C["nil_bg"])
        state_fg = STATUS.get(d.etat, {}).get("fg", C["nil_fg"])
        top = tk.Frame(self._content, bg=C["card"])
        top.pack(fill="x", pady=(0, 24))

        if self._editing:
            done_btn = RoundedButton(top, "Terminer", bg=C["acc"], fg=C["btn_on_acc"], command=self._toggle_edit, radius=16, font=Fs["bold"], hpad=16, vpad=8)
            done_btn.pack(side="right", padx=(0, 0))

        if self._on_restore and self._on_purge:
            RoundedButton(
                top, "Restaurer", bg=C["acc_l"], fg=C["acc"], command=lambda: self._on_restore(self._dossier),
                radius=14, font=Fs["bold"], hpad=14, vpad=8,
            ).pack(side="right", padx=(0, 8))
            RoundedButton(
                top, "Effacer définitivement", bg=C["err_bg"], fg=C["err"],
                command=lambda: self._on_purge(self._dossier),
                radius=14, font=Fs["sm"], hpad=12, vpad=8,
            ).pack(side="right", padx=(0, 12))
        elif self._on_delete:
            TrashIconButton(top, command=lambda: self._on_delete(self._dossier)).pack(side="right", padx=(0, 12))
        left = tk.Frame(top, bg=C["card"])
        left.pack(side="left", fill="x", expand=True)

        title_row = tk.Frame(left, bg=C["card"])
        title_row.pack(fill="x", anchor="w")
        tk.Label(title_row, text=f"Dossier {d.numero or '—'}", font=Fs["lg"],
                 bg=C["card"], fg=C["fg"]).pack(side="left")

        st_chip = RoundedChip(
            title_row, text=d.etat, bg=state_bg, fg=state_fg, brd=C["acc"],
            is_sel=True,
            command=lambda: self._open_etat_picker_from_topbar(st_chip),
            radius=12,
        )
        st_chip.pack(side="left", padx=(16, 0))

        meta_parts = [
            f"Parties : {d.parties or '—'}",
            f"Objet : {d.objet or '—'}",
            f"Limite : {d.date_limite or '—'}",
            f"Signature : {d.date_signature or '—'}",
            f"Ouverture : {d.date_ouverture or '—'}",
        ]
        if d.supprime and (d.date_suppression or "").strip():
            meta_parts.append(f"Corbeille depuis le {d.date_suppression}")
            rem = D.corbeille_days_remaining(d)
            if rem is not None:
                if rem <= 0:
                    meta_parts.append("Effacement automatique imminent")
                elif rem == 1:
                    meta_parts.append("Effacement automatique dans 1 jour")
                else:
                    meta_parts.append(f"Effacement automatique dans {rem} jours")
        meta_text = "  |  ".join(meta_parts)
        if len(meta_text) > 240:
            meta_text = meta_text[:237] + "…"
        tk.Label(
            left, text=meta_text, font=Fs["sm"], bg=C["card"], fg=C["fg_m"],
            anchor="w", justify="left", wraplength=760,
        ).pack(fill="x", anchor="w", pady=(6, 0))

    def _remove_formality_from_view(self, key: str):
        ok = messagebox.askyesno(
            "Supprimer la formalité",
            "Supprimer cette formalité ?\n\n"
            "Elle sera retirée de tous les nouveaux dossiers.",
            parent=self.winfo_toplevel(),
        )
        if not ok:
            return
        if D.remove_formalite(key):
            self._dossier.formalites = D._fix_formalites(self._dossier.formalites)
            self._on_change()
            self._render()

    def _fill_content_view(self):
        d = self._dossier
        view_bg = C["card"]

        op_line = tk.Frame(self._content, bg=view_bg)
        op_line.pack(fill="x", pady=(12, 0))
        tk.Label(op_line, text="Opération immobilière :", font=Fs["sm"], bg=view_bg, fg=C["fg_m"]).pack(side="left")
        tk.Label(op_line, text=" Oui" if d.operation_immo else " Non", font=Fs["sec"], bg=view_bg, fg=C["fg"]).pack(side="left")

        # Formalités | Commentaires (deux colonnes)
        split = tk.Frame(self._content, bg=view_bg)
        split.pack(fill="both", expand=True, pady=(20, 0))
        split.columnconfigure(0, weight=1, uniform="view_fc")
        split.columnconfigure(1, weight=1, uniform="view_fc")

        left = tk.Frame(split, bg=view_bg)
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 14))
        right = tk.Frame(split, bg=view_bg)
        right.grid(row=0, column=1, sticky="nsew", padx=(14, 0))

        tk.Label(left, text="FORMALITÉS", font=Fs["bold"], bg=view_bg, fg=C["acc"]).pack(anchor="w", pady=(0, 6))
        formalites_view_box = AppleCardFrame(
            left, bg=view_bg, card_bg=C["card"], radius=12, outline_color=C["brd"],
        )
        formalites_view_box.pack(fill="both", expand=True, anchor="nw")
        fvi = formalites_view_box.inner

        top_f = tk.Frame(fvi, bg=C["row_h"], height=34)
        top_f.pack(fill="x")
        top_f.pack_propagate(False)
        tk.Label(
            top_f, text="Synthèse des formalités", font=Fs["sm"],
            bg=C["row_h"], fg=C["fg_m"],
        ).pack(side="left", padx=12)

        if d.operation_immo:
            row_style = {
                "ok":      {"bg": C["ok_bg"],   "fg": C["ok"],   "status": "OK"},
                "warn":    {"bg": C["warn_bg"], "fg": C["warn"], "status": "À surveiller"},
                "expired": {"bg": C["err_bg"],  "fg": C["err"],  "status": "Expiré"},
                "none":    {"bg": C["row_a"],   "fg": C["fg_l"], "status": "—"},
            }

            def _bind_hover_bubble(root, show_fn, hide_fn):
                def _walk(w):
                    w.bind("<Enter>", show_fn, add="+")
                    w.bind("<Leave>", hide_fn, add="+")
                    for ch in w.winfo_children():
                        _walk(ch)

                _walk(root)

            bubbles_fr = tk.Frame(fvi, bg=C["card"])
            bubbles_fr.pack(fill="both", expand=True, anchor="nw", padx=8, pady=(0, 8))
            ncols = 4
            for col in range(ncols):
                bubbles_fr.columnconfigure(col, weight=0)

            for idx, (key, (label, _, _)) in enumerate(D.formalites_schema_for_dossier(d.formalites).items()):
                form = d.formalites.get(key, {})
                ref = form.get("renouvellement") or form.get("date") or "—"
                st = D.formalite_status(key, form)
                style = row_style.get(st, row_style["none"])
                bubble_bg = style["bg"]
                short_lbl = label if len(label) <= 22 else label[:19] + "…"
                ref_disp = ref if len(ref) <= 14 else ref[:11] + "…"

                row_i, col_i = divmod(idx, ncols)
                bubble = FormaliteBubbleCard(
                    bubbles_fr,
                    card_bg=bubble_bg,
                    outline_color=None,
                    inner_pad=(10, 10),
                    circular=True,
                )
                bubble.grid(row=row_i, column=col_i, sticky="nw", padx=(0, 8), pady=(0, 8))

                del_lbl = tk.Label(
                    bubble, text="✕", font=Fs["sm"], bg=C["card"], fg=C["fg_l"],
                    cursor="hand2", padx=2, pady=0,
                )
                del_lbl.place_forget()
                del_lbl.bind("<Enter>", lambda _e, w=del_lbl: w.configure(fg=C["err"]))
                del_lbl.bind("<Leave>", lambda _e, w=del_lbl: w.configure(fg=C["fg_l"]))
                del_lbl.bind("<Button-1>", lambda _e, k=key: self._remove_formality_from_view(k))

                _hide_tid = [None]

                def _show_x(_e=None, x=del_lbl, tref=_hide_tid, b=bubble):
                    if tref[0] is not None:
                        try:
                            b.after_cancel(tref[0])
                        except tk.TclError:
                            pass
                        tref[0] = None
                    x.place(relx=1.0, rely=0.0, x=-4, y=2, anchor="ne")

                def _hide_x(_e=None, x=del_lbl, tref=_hide_tid, b=bubble):
                    if tref[0] is not None:
                        try:
                            b.after_cancel(tref[0])
                        except tk.TclError:
                            pass

                    def _do_hide():
                        tref[0] = None
                        x.place_forget()

                    tref[0] = b.after(100, _do_hide)

                _bind_hover_bubble(bubble, _show_x, _hide_x)

                dot_fg, dot_ch = FormalitesWidget._DOT.get(st, FormalitesWidget._DOT["none"])
                col = tk.Frame(bubble.inner, bg=bubble_bg)
                col.pack(anchor="center")
                tk.Label(col, text=dot_ch, font=Fs["med"], bg=bubble_bg, fg=dot_fg).pack()
                tk.Label(
                    col,
                    text=short_lbl,
                    font=Fs["sm"],
                    bg=bubble_bg,
                    fg=C["fg"],
                    justify="center",
                    wraplength=108,
                ).pack(pady=(2, 0))
                tk.Label(
                    col, text=ref_disp, font=Fs["sm"], bg=bubble_bg, fg=C["fg_m"], justify="center",
                ).pack(pady=(2, 0))
                tk.Label(
                    col,
                    text=style["status"],
                    font=Fs["sm"],
                    bg=bubble_bg,
                    fg=style["fg"],
                    justify="center",
                ).pack(pady=(2, 0))
                bubble.set_measure_target(col)
                bubble.snap_circle()
        else:
            tk.Label(
                fvi, text="Pas d’opération immobilière.", font=Fs["sm"],
                bg=C["card"], fg=C["fg_l"],
            ).pack(anchor="w", padx=12, pady=12)

        tk.Label(right, text="COMMENTAIRES", font=Fs["bold"], bg=view_bg, fg=C["acc"]).pack(anchor="w", pady=(0, 8))
        box = AppleCardFrame(right, bg=view_bg, card_bg=C["card"], radius=12, outline_color=C["brd"])
        box.pack(fill="both", expand=True, anchor="nw")
        box_inner = box.inner
        top = tk.Frame(box_inner, bg=C["row_h"], height=34)
        top.pack(fill="x")
        top.pack_propagate(False)
        tk.Label(top, text="Notes du dossier", font=Fs["sm"], bg=C["row_h"], fg=C["fg_m"]).pack(side="left", padx=12)
        tk.Label(
            box_inner, text=d.commentaires or "—", font=Fs["base"],
            bg=C["card"], fg=(C["fg"] if d.commentaires else C["fg_l"]),
            justify="left", anchor="nw", wraplength=520, padx=12, pady=12,
        ).pack(fill="both", expand=True, anchor="nw")

    def _fill_content_edit(self):
        """Build editable sections inside self._content."""
        d = self._dossier
        c = C["card"]

        # ── Row 1: N° + Parties / Objet / Dates (aligned) ─────────────────────
        r1 = tk.Frame(self._content, bg=c)
        r1.pack(fill="x")
        for i in range(6):
            r1.columnconfigure(i, weight=1)

        def fld(parent, label, pack_side="left", pack_kw=None):
            """Return a labelled frame; caller packs their widget inside."""
            fr = tk.Frame(parent, bg=c)
            fr.pack(side=pack_side, **(pack_kw or {"padx": (0, 14)}))
            tk.Label(fr, text=label, font=Fs["sm"], bg=c, fg=C["fg_m"]).pack(anchor="w")
            return fr

        # N° dossier
        f = tk.Frame(r1, bg=c); f.grid(row=0, column=0, sticky="ew", padx=(0, 4))
        tk.Label(f, text="N° dossier", font=Fs["sm"], bg=c, fg=C["fg_m"]).pack(anchor="w")
        self._f_num = NumeroEntry(f)
        self._f_num.set_value(d.numero)
        self._f_num.pack(fill="x", pady=(1, 0))
        self._f_num.bind("<FocusOut>", self._autosave)

        # Parties
        f = tk.Frame(r1, bg=c); f.grid(row=0, column=1, sticky="ew", padx=4)
        tk.Label(f, text="Parties", font=Fs["sm"], bg=c, fg=C["fg_m"]).pack(anchor="w")
        self._f_parties = _entry(f, 24)
        self._f_parties.insert(0, d.parties)
        self._f_parties.pack(fill="x", pady=(1, 0))
        self._f_parties.bind("<FocusOut>", self._autosave)

        # Objet
        f = tk.Frame(r1, bg=c); f.grid(row=0, column=2, sticky="ew", padx=4)
        tk.Label(f, text="Objet", font=Fs["sm"], bg=c, fg=C["fg_m"]).pack(anchor="w")
        self._f_objet = _combo(f, D.OBJETS, 22)
        if d.objet in D.OBJETS:
            self._f_objet.set(d.objet)
        self._f_objet.pack(fill="x", pady=(1, 0))
        self._f_objet.bind("<<ComboboxSelected>>", self._autosave)

        # Date limite
        f = tk.Frame(r1, bg=c); f.grid(row=0, column=3, sticky="ew", padx=4)
        tk.Label(f, text="Date limite", font=Fs["sm"], bg=c, fg=C["fg_m"]).pack(anchor="w")
        self._f_date_lim = DateEntry(f)
        self._f_date_lim.set_value(d.date_limite)
        self._f_date_lim.pack(fill="x", pady=(1, 0))
        self._f_date_lim.bind("<FocusOut>", self._autosave)

        # Date signature
        f = tk.Frame(r1, bg=c); f.grid(row=0, column=4, sticky="ew", padx=4)
        tk.Label(f, text="Date signature", font=Fs["sm"], bg=c, fg=C["fg_m"]).pack(anchor="w")
        self._f_date_sig = DateEntry(f)
        self._f_date_sig.set_value(d.date_signature)
        self._f_date_sig.pack(fill="x", pady=(1, 0))
        self._f_date_sig.bind("<FocusOut>", self._autosave)

        # Date d'ouverture
        f = tk.Frame(r1, bg=c); f.grid(row=0, column=5, sticky="ew", padx=(4, 0))
        tk.Label(f, text="Date d'ouverture", font=Fs["sm"], bg=c, fg=C["fg_m"]).pack(anchor="w")
        self._f_date_ouv = DateEntry(f)
        self._f_date_ouv.set_value(d.date_ouverture)
        self._f_date_ouv.pack(fill="x", pady=(1, 0))
        self._f_date_ouv.bind("<FocusOut>", self._autosave)
        tk.Label(
            f,
            text=f"Total dossiers : {self._get_total_dossiers()}",
            font=Fs["sm"],
            bg=c,
            fg=C["fg_m"],
            anchor="e",
        ).pack(fill="x", pady=(4, 0))

        # ── Row 2: Opération immo (état = puce dans l’en-tête) ─────────────────
        r2 = tk.Frame(self._content, bg=c)
        r2.pack(fill="x", pady=(6, 0))

        f = fld(r2, "Opération immobilière")
        immo_fr = tk.Frame(f, bg=c)
        immo_fr.pack(anchor="w", pady=(8, 0))
        self._f_immo = tk.BooleanVar(value=d.operation_immo)

        for txt, val in [("Non", False), ("Oui", True)]:
            is_sel = self._f_immo.get() == val
            bg = C["acc"] if is_sel else C["row_a"]
            fg = C["btn_on_acc"] if is_sel else C["fg_m"]

            def make_immo_cmd(v):
                return lambda: (self._f_immo.set(v), self._on_immo_toggle())

            chip = RoundedChip(immo_fr, text=txt, bg=bg, fg=fg, brd=C["brd"], is_sel=is_sel, command=make_immo_cmd(val), radius=14)
            chip.pack(side="left", padx=(0, 8))

        # ── Formalités | Commentaires ─────────────────────────────────────────
        tk.Frame(self._content, bg=C["brd_l"], height=1).pack(fill="x", pady=(20, 12))

        split = tk.Frame(self._content, bg=c)
        split.pack(fill="both", expand=True)
        split.columnconfigure(0, weight=1, uniform="edit_fc")
        split.columnconfigure(1, weight=1, uniform="edit_fc")

        left = tk.Frame(split, bg=c)
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 14))
        right = tk.Frame(split, bg=c)
        right.grid(row=0, column=1, sticky="nsew", padx=(14, 0))

        tk.Label(left, text="FORMALITÉS", font=Fs["bold"], bg=c, fg=C["acc"]).pack(anchor="w", pady=(0, 6))
        formalites_edit_box = AppleCardFrame(left, bg=c, card_bg=C["card"], radius=12, outline_color=C["brd"])
        formalites_edit_box.pack(fill="both", expand=True)
        formalites_edit_inner = formalites_edit_box.inner
        if d.operation_immo:
            tk.Label(
                formalites_edit_inner,
                text="● vert : dans les délais  ● orange : bientôt  ● rouge : expiré",
                font=Fs["sm"], bg=C["row_h"], fg=C["fg_m"],
            ).pack(anchor="w", fill="x", padx=12, pady=(8, 6))
            self._fw = FormalitesWidget(
                formalites_edit_inner, d.formalites,
                on_change=self._autosave,
                on_schema_change=self._on_formalites_schema_changed,
            )
            self._fw.pack(fill="both", expand=True, padx=8, pady=(0, 8))
        else:
            tk.Label(formalites_edit_inner, text="Non applicable sans opération immobilière.", font=Fs["sm"], bg=C["card"], fg=C["fg_l"]).pack(anchor="w", padx=12, pady=12)
            self._fw = None

        tk.Label(right, text="COMMENTAIRES", font=Fs["bold"], bg=c, fg=C["acc"]).pack(anchor="w", pady=(0, 6))
        comments_box = AppleCardFrame(right, bg=c, card_bg=C["card"], radius=12, outline_color=C["brd"])
        comments_box.pack(fill="both", expand=True)
        comments_inner = comments_box.inner
        top = tk.Frame(comments_inner, bg=C["row_h"], height=34)
        top.pack(fill="x")
        top.pack_propagate(False)
        tk.Label(top, text="Édition des notes", font=Fs["sm"], bg=C["row_h"], fg=C["fg_m"]).pack(side="left", padx=12)
        self._f_comments = tk.Text(
            comments_inner, font=Fs["base"],
            bg=C["inp_bg"], fg=C["fg"],
            relief="flat", bd=10, height=14, wrap="word",
            insertbackground=C["fg"],
            highlightthickness=1,
            highlightbackground=C["inp_brd"],
            highlightcolor=C["inp_foc"],
        )
        self._f_comments.pack(fill="both", expand=True)
        self._f_comments.insert("1.0", d.commentaires)
        self._f_comments.bind("<FocusOut>", self._autosave)

    # ── Collect & auto-save ───────────────────────────────────────────────────

    def _collect_to_dossier(self):
        d = self._dossier
        try:
            d.numero         = self._f_num.get_value()
            d.date_ouverture = self._f_date_ouv.get_value()
            d.parties        = self._f_parties.get().strip()
            d.objet          = self._f_objet.get()
            d.operation_immo = self._f_immo.get()
            d.formalites     = self._fw.collect() if self._fw else D._empty_formalites()
            d.date_limite    = self._f_date_lim.get_value()
            d.date_signature = self._f_date_sig.get_value()
            d.commentaires   = self._f_comments.get("1.0", tk.END).strip()
        except Exception:
            pass

    def _autosave(self, *_):
        self._collect_to_dossier()
        self._on_change()

    def _on_formalites_schema_changed(self):
        if self._editing:
            self._collect_to_dossier()
        self._dossier.formalites = D._fix_formalites(self._dossier.formalites)
        self._on_change()
        self._render()

    def _open_etat_picker_from_topbar(self, anchor):
        EtatPickerPopup(
            self.winfo_toplevel(),
            anchor,
            self._dossier.etat,
            self._apply_etat_from_picker,
        )

    def _apply_etat_from_picker(self, etat: str):
        if etat not in D.ETATS:
            return
        if etat != self._dossier.etat:
            self._dossier.etat = etat
            self._on_change()
        self._render()

    def _on_immo_toggle(self):
        self._collect_to_dossier()
        self._render()
        self._on_change()

    def _toggle_edit(self):
        if self._editing:
            self._collect_to_dossier()
            self._on_change()
        self._editing = not self._editing
        self._render()

    def _bind_double_click_to_edit(self, root):
        for w in root.winfo_children():
            w.bind("<Double-Button-1>", lambda _e: self._toggle_edit())
            self._bind_double_click_to_edit(w)
