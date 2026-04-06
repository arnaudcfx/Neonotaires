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

# Dossiers en corbeille : effacement définitif automatique après ce nombre de jours (date de mise en corbeille).
CORBEILLE_RETENTION_DAYS = 30
CUSTOM_FORMALITES_FILE = os.path.join(_data_dir(), "formalites_custom.json")
DISABLED_FORMALITES_FILE = os.path.join(_data_dir(), "formalites_disabled.json")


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


def _load_disabled_formalites() -> dict:
    if not os.path.exists(DISABLED_FORMALITES_FILE):
        return {}
    try:
        with open(DISABLED_FORMALITES_FILE, "r", encoding="utf-8") as fh:
            raw = json.load(fh)
        if isinstance(raw, dict):
            out = {}
            for key, entry in raw.items():
                if isinstance(entry, dict):
                    out[str(key)] = entry
            return out
        if isinstance(raw, list):
            # Legacy format: list of keys
            return {str(x): {} for x in raw if str(x).strip()}
    except Exception:
        pass
    return {}


def _save_disabled_formalites(defs: dict) -> None:
    with open(DISABLED_FORMALITES_FILE, "w", encoding="utf-8") as fh:
        json.dump(defs, fh, ensure_ascii=False, indent=2)


def _custom_tuple_from_entry(entry: dict) -> tuple:
    label = (entry.get("label") or "").strip() or "Formalité"
    date_col = entry.get("date_column") or "Date de réalisation"
    try:
        expiry = int(entry.get("expiry_days", 365))
    except (TypeError, ValueError):
        expiry = 365
    return (label, date_col, max(1, expiry))


def _definition_for_key(key: str) -> Optional[tuple]:
    if key in FORMALITES:
        return FORMALITES[key]
    raw = _load_custom_formalites_raw()
    if key in raw and isinstance(raw[key], dict):
        return _custom_tuple_from_entry(raw[key])
    disabled = _load_disabled_formalites()
    entry = disabled.get(key)
    if isinstance(entry, dict) and entry:
        return _custom_tuple_from_entry(entry)
    return None


def formalites_schema() -> dict:
    """Built-in + custom formalités (cached)."""
    global _schema_cache
    if _schema_cache is None:
        merged = dict(FORMALITES)
        raw = _load_custom_formalites_raw()
        for key, entry in raw.items():
            if isinstance(entry, dict):
                merged[key] = _custom_tuple_from_entry(entry)
        for key in _load_disabled_formalites().keys():
            merged.pop(key, None)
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
    disabled = _load_disabled_formalites()
    if key in disabled:
        disabled.pop(key, None)
        _save_disabled_formalites(disabled)
    invalidate_formalites_schema_cache()
    return key


def is_custom_formalite(key: str) -> bool:
    return key not in FORMALITES and key in _load_custom_formalites_raw()


def remove_custom_formalite(key: str) -> bool:
    """Backward-compatible alias for removing any formalité."""
    return remove_formalite(key)


def remove_formalite(key: str) -> bool:
    """Disable built-ins or remove custom formalités from active schema."""
    if not key:
        return False
    changed = False
    raw = _load_custom_formalites_raw()
    disabled = _load_disabled_formalites()
    existing_def = _definition_for_key(key)
    if key in raw:
        entry = raw.pop(key, None)
        with open(CUSTOM_FORMALITES_FILE, "w", encoding="utf-8") as fh:
            json.dump(raw, fh, ensure_ascii=False, indent=2)
        if isinstance(entry, dict):
            disabled[key] = entry
        changed = True
    if key in FORMALITES and key not in disabled:
        label, date_col, expiry_days = FORMALITES[key]
        disabled[key] = {
            "label": label,
            "date_column": date_col,
            "expiry_days": expiry_days,
        }
        changed = True
    if key not in FORMALITES and key in disabled and key not in raw:
        # keep disabled metadata for legacy dossiers when key is unknown now
        if existing_def is None:
            disabled.pop(key, None)
        changed = True
    if changed:
        _save_disabled_formalites(disabled)
        invalidate_formalites_schema_cache()
    return changed


# ── Helper: empty formalités dict ─────────────────────────────────────────────
def _empty_formalites() -> dict:
    return {k: {"date": "", "renouvellement": ""} for k in formalites_schema()}


def _fix_formalites(raw: dict) -> dict:
    if not isinstance(raw, dict):
        raw = {}
    out: dict = {}
    active = formalites_schema()
    for k in active:
        if k in raw and isinstance(raw[k], dict):
            out[k] = {
                "date": raw[k].get("date", "") or "",
                "renouvellement": raw[k].get("renouvellement", "") or "",
            }
        else:
            out[k] = {"date": "", "renouvellement": ""}
    # Preserve legacy/disabled formalités for existing dossiers.
    for k, val in raw.items():
        if k not in out and isinstance(val, dict):
            out[k] = {
                "date": val.get("date", "") or "",
                "renouvellement": val.get("renouvellement", "") or "",
            }
    return out


def formalites_schema_for_dossier(formalites: dict) -> dict:
    """Schema for a dossier: active formalités + legacy disabled keys present."""
    schema = dict(formalites_schema())
    if not isinstance(formalites, dict):
        return schema
    for key in formalites.keys():
        if key in schema:
            continue
        definition = _definition_for_key(key)
        if definition is not None:
            schema[key] = definition
    return schema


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


def _trash_ready_for_auto_purge(d: Dossier, today: date) -> bool:
    if not d.supprime:
        return False
    ds = parse_date(d.date_suppression)
    if ds is None:
        return False
    return (today - ds).days >= CORBEILLE_RETENTION_DAYS


def purge_corbeille_expired(dossiers: List[Dossier]) -> int:
    """Supprime définitivement les dossiers en corbeille depuis au moins CORBEILLE_RETENTION_DAYS. Modifie la liste sur place."""
    today = date.today()
    n_before = len(dossiers)
    dossiers[:] = [d for d in dossiers if not _trash_ready_for_auto_purge(d, today)]
    return n_before - len(dossiers)


def corbeille_days_remaining(d: Dossier, today: Optional[date] = None) -> Optional[int]:
    """Jours restants avant effacement auto (0 = dernier jour). None si pas en corbeille ou date invalide."""
    if not d.supprime:
        return None
    ds = parse_date(d.date_suppression)
    if ds is None:
        return None
    today = today or date.today()
    return max(0, CORBEILLE_RETENTION_DAYS - (today - ds).days)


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
    definition = _definition_for_key(key)
    if definition is None:
        return "none"
    _, _, expiry_days = definition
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
    for key in formalites_schema_for_dossier(dossier.formalites):
        s = formalite_status(key, dossier.formalites.get(key, {}))
        if _STATUS_ORDER.index(s) > _STATUS_ORDER.index(worst):
            worst = s
    return worst
