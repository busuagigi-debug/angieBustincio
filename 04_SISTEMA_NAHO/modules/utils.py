"""Utilidades comunes del proyecto NAHO."""
from __future__ import annotations

import hashlib
import json
import math
import re
import unicodedata
from datetime import datetime
from typing import Any, Iterable

import numpy as np
import pandas as pd


# --------------------------------------------------------------------------
# Texto
# --------------------------------------------------------------------------
def strip_accents(s: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFKD", str(s))
                   if not unicodedata.combining(c))


def norm_text(s: Any) -> str:
    """Mayusculas, sin tildes, sin caracteres de reemplazo, espacios colapsados."""
    if s is None or (isinstance(s, float) and math.isnan(s)):
        return ""
    t = str(s)
    t = t.replace("\ufffd", "")          # caracter de reemplazo (mojibake)
    t = t.replace("�", "")
    t = strip_accents(t)
    t = re.sub(r"[^A-Za-z0-9 ]+", " ", t)
    t = re.sub(r"\s+", " ", t).strip().upper()
    return t


def slug(s: str, maxlen: int = 60) -> str:
    t = norm_text(s).lower().replace(" ", "_")
    t = re.sub(r"_+", "_", t).strip("_")
    return t[:maxlen]


def truncate(s: str, n: int = 60) -> str:
    s = str(s)
    return s if len(s) <= n else s[: n - 1] + "…"


# --------------------------------------------------------------------------
# Numeros
# --------------------------------------------------------------------------
def r2(x: Any, nd: int = 2) -> float | None:
    try:
        v = float(x)
        return round(v, nd) if math.isfinite(v) else None
    except Exception:
        return None


def fmt_soles(x: Any) -> str:
    """Formato monetario peruano: S/ 1 234 567,89."""
    try:
        v = float(x)
    except Exception:
        return "S/ —"
    s = f"{v:,.2f}"
    s = s.replace(",", "X").replace(".", ",").replace("X", " ")
    return f"S/ {s}"


def fmt_int(x: Any) -> str:
    try:
        return f"{int(round(float(x))):,}".replace(",", " ")
    except Exception:
        return "—"


def fmt_pct(x: Any, nd: int = 1) -> str:
    try:
        return f"{float(x):.{nd}f}%"
    except Exception:
        return "—"


def safe_div(a: float, b: float) -> float:
    return float(a) / float(b) if b else 0.0


# --------------------------------------------------------------------------
# JSON
# --------------------------------------------------------------------------
class NumpyJSONEncoder(json.JSONEncoder):
    def default(self, o: Any):
        if isinstance(o, (np.integer,)):
            return int(o)
        if isinstance(o, (np.floating,)):
            return float(o)
        if isinstance(o, (np.bool_,)):
            return bool(o)
        if isinstance(o, (pd.Timestamp, datetime)):
            return o.isoformat()
        if isinstance(o, np.ndarray):
            return o.tolist()
        if isinstance(o, PathLikeTypes):
            return str(o)
        return super().default(o)


PathLikeTypes = (type(None),)


def to_jsonable(obj: Any) -> Any:
    if isinstance(obj, dict):
        return {str(k): to_jsonable(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple, set)):
        return [to_jsonable(v) for v in obj]
    if isinstance(obj, (np.integer,)):
        return int(obj)
    if isinstance(obj, (np.floating,)):
        return float(obj)
    if isinstance(obj, (np.bool_,)):
        return bool(obj)
    if isinstance(obj, np.ndarray):
        return obj.tolist()
    if isinstance(obj, (pd.Timestamp, datetime)):
        return obj.isoformat()
    if obj is pd.NaT:
        return None
    if isinstance(obj, float) and (math.isnan(obj) or math.isinf(obj)):
        return None
    return obj


def save_json(obj: Any, path) -> None:
    with open(path, "w", encoding="utf-8") as f:
        json.dump(to_jsonable(obj), f, ensure_ascii=False, indent=2,
                  cls=NumpyJSONEncoder)


def load_json(path, default: Any = None) -> Any:
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return default


# --------------------------------------------------------------------------
# Otros
# --------------------------------------------------------------------------
def now_iso() -> str:
    return datetime.now().replace(microsecond=0).isoformat()


def sha1_row(values: Iterable[Any]) -> str:
    h = hashlib.sha1()
    for v in values:
        h.update(str(v).encode("utf-8", "replace"))
        h.update(b"|")
    return h.hexdigest()


def sha1_file(path) -> str:
    h = hashlib.sha1()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def human_bytes(n: float) -> str:
    for unit in ["B", "KB", "MB", "GB"]:
        if n < 1024:
            return f"{n:.1f} {unit}"
        n /= 1024
    return f"{n:.1f} TB"


def confidence_label(x: float) -> str:
    """Etiqueta cualitativa simple para un puntaje 0-100."""
    if x >= 75:
        return "Muy alto"
    if x >= 60:
        return "Alto"
    if x >= 40:
        return "Medio"
    if x >= 25:
        return "Bajo"
    return "Muy bajo"


def configure_matplotlib():
    """Configura un estilo academico y determinista para matplotlib."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from .settings import PALETA

    plt.rcParams.update({
        "figure.dpi": 110,
        "savefig.dpi": 300,
        "savefig.bbox": "tight",
        "savefig.facecolor": "white",
        "figure.facecolor": "white",
        "axes.facecolor": "white",
        "font.family": "DejaVu Sans",
        "font.size": 10,
        "axes.titlesize": 12,
        "axes.titleweight": "bold",
        "axes.labelsize": 10,
        "axes.edgecolor": "#4d4d4d",
        "axes.linewidth": 0.8,
        "axes.grid": True,
        "grid.color": "#e3e3e3",
        "grid.linewidth": 0.7,
        "axes.axisbelow": True,
        "legend.frameon": False,
        "xtick.labelsize": 9,
        "ytick.labelsize": 9,
        "figure.autolayout": False,
        "axes.prop_cycle": matplotlib.cycler(color=PALETA),
    })
    return plt


def footer_fuente(fig, texto: str, y: float = 0.005):
    """Aniade la fuente de datos al pie de una figura."""
    fig.text(0.01, y, texto, fontsize=7.2, color="#666666", ha="left", va="bottom")


def add_note(ax, texto: str, loc: str = "lower right"):
    ax.annotate(texto, xy=(0.99, 0.01), xycoords="axes fraction",
                ha="right", va="bottom", fontsize=7.2, color="#555555",
                style="italic")
