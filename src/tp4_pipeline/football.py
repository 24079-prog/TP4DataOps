from __future__ import annotations

import re
from io import StringIO
from typing import Optional, Tuple

import pandas as pd
import requests


def fetch_football_html(url: str, user_agent: str, timeout: int = 45) -> str:
    headers = {"User-Agent": user_agent}
    r = requests.get(url, headers=headers, timeout=timeout)
    r.raise_for_status()
    return r.text


def _parse_score(s: str) -> Tuple[Optional[int], Optional[int]]:
    s = str(s).strip()
    m = re.search(r"(\d+)\s*[–-]\s*(\d+)", s)  # en-dash ou tiret
    if not m:
        return None, None
    return int(m.group(1)), int(m.group(2))


def parse_and_clean_football(html: str) -> pd.DataFrame:
    tables = pd.read_html(StringIO(html))
    if not tables:
        raise ValueError("Aucune table trouvée sur la page Wikipedia.")

    # Choisir une table qui contient des scores "2–1"
    best = None
    for t in tables:
        txt = t.astype(str)
        has_score = txt.apply(
            lambda col: col.str.contains(r"\d+\s*[–-]\s*\d+", regex=True, na=False).any()
        ).any()
        if has_score:
            best = t
            break

    if best is None:
        raise ValueError("Aucune table avec scores détectée sur Wikipedia (page différente).")

    df = best.copy()
    df.columns = [str(c).strip().lower().replace(" ", "_") for c in df.columns]

    # Trouver la colonne score + équipes autour
    cols = list(df.columns)
    score_col = None
    for c in cols:
        if df[c].astype(str).str.contains(r"\d+\s*[–-]\s*\d+", regex=True, na=False).any():
            score_col = c
            break
    if score_col is None:
        raise ValueError("Colonne score introuvable.")

    i = cols.index(score_col)
    home_col = cols[i - 1] if i - 1 >= 0 else None
    away_col = cols[i + 1] if i + 1 < len(cols) else None
    if home_col is None or away_col is None:
        raise ValueError("Colonnes équipes introuvables autour du score.")

    out = pd.DataFrame()
    out["date"] = ""  # Wikipedia ne donne pas toujours la date match
    out["home"] = df[home_col].astype(str).str.strip()
    out["away"] = df[away_col].astype(str).str.strip()

    hs_as = df[score_col].apply(_parse_score)
    out["home_score"] = [x[0] for x in hs_as]
    out["away_score"] = [x[1] for x in hs_as]

    out = out.dropna(subset=["home_score", "away_score"])
    out = out[out["home"].ne("") & out["away"].ne("")]

    if out.empty:
        raise ValueError("Aucun match extrait après nettoyage.")

    return out
