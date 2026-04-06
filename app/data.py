"""Data model, persistence and business logic."""
import json
import os
import sys
import uuid
from dataclasses import asdict, dataclass, field
from datetime import date, timedelta
from typing import List, Optional


# ── Storage path ──────────────────────────────────────────────────────────────
def _data_dir() -> str:
    if getattr(sys, "frozen", False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))

DATA_FILE = os.path.join(_data_dir(), "dossiers.json")
CUSTOM_FORMALITES_FILE = os.path.join(_data_dir(), "formalites_custom.json")


# ── Reference data ────────────────────────────────────────────────────────────
OBJETS: List[str] = [
    "Achat",
    "Acte de base",
    "Autre",
    "Bail commercial",
    "Bail à ferme",
    "Bail emphytéotique",
    "Cession de droit indivis",
    "Divorce consentement mutuel",
    "Déclaration d'insaisissabilité du domicile de l'indépendant",
    "Donation",
    "Échange",
    "Mainlevée",
    "Mandat hypothécaire",
    "Mandat et mandat extrajudiciaire",
    "Modification du régime matrimonial",
    "Ouverture de crédit",
    "Pacte successoral",
    "Procuration",
    "Constitution de société",
    "Modification des statuts",
    "Dissolution de société",
    "Fusion",
    "Scission",
    "Succession",
    "Superficie",
    "Testament authentique",
    "Testament olographe",
    "Vente",
]

ETATS: List[str] = [
    "Ouvert",
    "En dormance",
    "Fixé avec formalité à remplir",
    "Fixé sans formalité à remplir",
    "Signé",
]

# key → (display_label, date_column_label, expiry_days)
FORMALITES = {
    "notifications_fiscales":       ("Notifications fiscales",       "Date de réalisation", 61),
    "bdes":                         ("BDES",                         "Date de réalisation", 335),
    "etat_hypothecaire":            ("État hypothécaire",            "Date de réalisation", 46),
    "renseignements_urbanistiques": ("Renseignements urbanistiques", "Date de réception",   153),
    "registre_des_gages":           ("Registre des gages",           "Date de réalisation", 7),
    "syndic_avant_compromis":       ("Renseignement syndic avant compromis",   "Date de réalisation", 180),
    "syndic_apres_compromis":       ("Renseignement syndic après compromis",     "Date de réalisation", 180),
    "syndic_apres_acte":            ("Renseignement syndic après acte",        "Date de réalisation", 365),
}

_schema_cache: Optional[dict] = None


def _load_custom_formalites_raw() -> dict:
    if not os.path.exists(CUSTOM_FORMALITES_FILE):
        return {}
    try:
        with open(CUSTOM_FORMALITES_FILE, "r", encoding="utf-8") as fh:
            return json.load(fh)
    except Exception:
        return {}


def _custom_tuple_from_entry(entry: dict) -> tuple:
    label = (entry.get("label") or "").strip() or "Formalité"
    date_col = entry.get("date_column") or "Date de réalisation"
    try:
        expiry = int(entry.get("expiry_days", 365))
    except (TypeError, ValueError):
        expiry = 365
    return (label, date_col, max(1, expiry))


def formalites_schema() -> dict:
    """Built-in + custom formalités (cached)."""
    global _schema_cache
    if _schema_cache is None:
        merged = dict(FORMALITES)
        raw = _load_custom_formalites_raw()
        for key, entry in raw.items():
            if isinstance(entry, dict):
                merged[key] = _custom_tuple_from_entry(entry)
        _schema_cache = merged
    return _schema_cache


def invalidate_formalites_schema_cache() -> None:
    global _schema_cache
    _schema_cache = None


def add_custom_formalite(label: str, expiry_days: int = 365) -> str:
    """Persist a new formalité type; new dossiers and _fix_formalites will include it."""
    label = (label or "").strip()
    if not label:
        raise ValueError("empty label")
    key = "f_" + str(uuid.uuid4()).replace("-", "")[:12]
    raw = _load_custom_formalites_raw()
    raw[key] = {
        "label": label,
        "date_column": "Date de réalisation",
        "expiry_days": max(1, int(expiry_days)),
    }
    with open(CUSTOM_FORMALITES_FILE, "w", encoding="utf-8") as fh:
        json.dump(raw, fh, ensure_ascii=False, indent=2)
    invalidate_formalites_schema_cache()
    return key


def is_custom_formalite(key: str) -> bool:
    return key not in FORMALITES and key in _load_custom_formalites_raw()


def remove_custom_formalite(key: str) -> bool:
    """Remove a custom formalité definition. Returns True if removed."""
    if key in FORMALITES:
        return False
    raw = _load_custom_formalites_raw()
    if key not in raw:
        return False
    raw.pop(key, None)
    with open(CUSTOM_FORMALITES_FILE, "w", encoding="utf-8") as fh:
        json.dump(raw, fh, ensure_ascii=False, indent=2)
    invalidate_formalites_schema_cache()
    return True


# ── Helper: empty formalités dict ─────────────────────────────────────────────
def _empty_formalites() -> dict:
    return {k: {"date": "", "renouvellement": ""} for k in formalites_schema()}


def _fix_formalites(raw: dict) -> dict:
    if not isinstance(raw, dict):
        raw = {}
    out: dict = {}
    for k in formalites_schema():
        if k in raw and isinstance(raw[k], dict):
            out[k] = {
                "date": raw[k].get("date", "") or "",
                "renouvellement": raw[k].get("renouvellement", "") or "",
            }
        else:
            out[k] = {"date": "", "renouvellement": ""}
    return out


# ── Data model ────────────────────────────────────────────────────────────────
@dataclass
class Dossier:
    id:               str  = field(default_factory=lambda: str(uuid.uuid4()))
    numero:           str  = ""
    date_ouverture:   str  = field(default_factory=lambda: date.today().strftime("%d/%m/%Y"))
    etat:             str  = "Ouvert"
    parties:          str  = ""
    objet:            str  = ""
    operation_immo:   bool = False
    formalites:       dict = field(default_factory=_empty_formalites)
    date_limite:      str  = ""
    date_signature:   str  = ""
    taches:           list = field(default_factory=list)   # list[dict]
    commentaires:     str  = ""
    supprime:         bool = False  # corbeille (soft delete)
    date_suppression: str  = ""     # DD/MM/YYYY quand mis en corbeille


# ── Persistence ───────────────────────────────────────────────────────────────
def load() -> List[Dossier]:
    if not os.path.exists(DATA_FILE):
        return []
    try:
        with open(DATA_FILE, "r", encoding="utf-8") as fh:
            raw = json.load(fh)
        result: List[Dossier] = []
        for d in raw.get("dossiers", []):
            obj = Dossier(
                id=d.get("id", str(uuid.uuid4())),
                numero=d.get("numero", ""),
                date_ouverture=d.get("date_ouverture", date.today().strftime("%d/%m/%Y")),
                etat=d.get("etat", "Ouvert"),
                parties=d.get("parties", ""),
                objet=d.get("objet", ""),
                operation_immo=d.get("operation_immo", False),
                formalites=_fix_formalites(d.get("formalites", {})),
                date_limite=d.get("date_limite", ""),
                date_signature=d.get("date_signature", ""),
                taches=d.get("taches", []),
                commentaires=d.get("commentaires", ""),
                supprime=bool(d.get("supprime", False)),
                date_suppression=d.get("date_suppression", "") or "",
            )
            result.append(obj)
        return result
    except Exception:
        return []


def save(dossiers: List[Dossier]) -> None:
    payload = {"dossiers": [asdict(d) for d in dossiers]}
    with open(DATA_FILE, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, ensure_ascii=False, indent=2)


# ── Date helpers ──────────────────────────────────────────────────────────────
def parse_date(s: str) -> Optional[date]:
    """Parse DD/MM/YYYY → date, or None."""
    if not s or len(s) < 10:
        return None
    try:
        return date(int(s[6:10]), int(s[3:5]), int(s[:2]))
    except (ValueError, IndexError):
        return None


def date_to_sort_key(s: str) -> str:
    """Convert DD/MM/YYYY to YYYY-MM-DD for lexicographic sort."""
    d = parse_date(s)
    return d.isoformat() if d else "0000-00-00"


# ── Formalité status ──────────────────────────────────────────────────────────
_STATUS_ORDER = ["none", "ok", "warn", "expired"]


def formalite_status(key: str, form_data: dict) -> str:
    """Returns 'ok', 'warn', 'expired', or 'none'."""
    schema = formalites_schema()
    if key not in schema:
        return "none"
    _, _, expiry_days = schema[key]
    ref = form_data.get("renouvellement") or form_data.get("date") or ""
    d = parse_date(ref)
    if d is None:
        return "none"
    expiry = d + timedelta(days=expiry_days)
    today = date.today()
    if today > expiry:
        return "expired"
    delta = (expiry - today).days
    grace = max(7, expiry_days // 10)
    if delta <= grace:
        return "warn"
    return "ok"


def worst_formalite_status(dossier: Dossier) -> str:
    """Returns the worst formalité status across all formalités."""
    if not dossier.operation_immo:
        return "none"
    worst = "none"
    for key in formalites_schema():
        s = formalite_status(key, dossier.formalites.get(key, {}))
        if _STATUS_ORDER.index(s) > _STATUS_ORDER.index(worst):
            worst = s
    return worst
