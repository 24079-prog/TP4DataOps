from __future__ import annotations

import re
from pathlib import Path
from typing import Optional

import camelot
import pandas as pd


def _to_num(x) -> Optional[float]:
    s = str(x).strip()
    s = s.replace("\u00a0", " ").replace(" ", "")
    s = s.replace(",", ".")
    s = s.replace("%", "")
    s = s.replace("+", "")
    if s in {"", "-", "—", "None", "nan"}:
        return None
    try:
        return float(s)
    except Exception:
        return None


def extract_table2_from_pdf(pdf_path: Path) -> pd.DataFrame:
    # Tableau 2 est sur la page 3 du PDF (1-indexed => "3")
    tables = camelot.read_pdf(str(pdf_path), pages="3", flavor="lattice")
    if tables.n == 0:
        # fallback
        tables = camelot.read_pdf(str(pdf_path), pages="3", flavor="stream")
    if tables.n == 0:
        raise ValueError("INPC: aucune table détectée sur la page 3 du PDF.")

    # on prend la table la plus "grande"
    best = max(tables, key=lambda t: (t.df.shape[0] * t.df.shape[1]))
    df = best.df.copy()

    # Camelot renvoie souvent header sur 2 lignes -> on force un header propre
    # On cherche la ligne qui contient "Fonctions" et "Pondérations"
    header_row = None
    for i in range(min(5, len(df))):
        row_txt = " ".join(df.iloc[i].astype(str).tolist()).lower()
        if "fonctions" in row_txt and "pond" in row_txt:
            header_row = i
            break

    if header_row is not None and header_row + 1 < len(df):
        # ligne suivante = sous-entêtes (déc-24, sept-25, ...)
        h1 = df.iloc[header_row].astype(str).tolist()
        h2 = df.iloc[header_row + 1].astype(str).tolist()
        cols = []
        for a, b in zip(h1, h2):
            name = (a + " " + b).strip()
            name = re.sub(r"\s+", " ", name)
            cols.append(name)
        df = df.iloc[header_row + 2 :].copy()
        df.columns = cols
    else:
        # fallback simple
        df.columns = [f"col_{i}" for i in range(df.shape[1])]

    # Nettoyage colonnes -> on standardise les noms attendus
    # On garde seulement les colonnes utiles
    # (Fonctions / Pondérations / indices déc-24..déc-25 / variations)
    colmap = {}
    for c in df.columns:
        lc = str(c).lower()
        if "fonctions" in lc or "sous-groupes" in lc:
            colmap[c] = "fonction"
        elif "pond" in lc:
            colmap[c] = "ponderation"
        elif "déc-24" in lc or "dec-24" in lc:
            colmap[c] = "dec_24"
        elif "sept" in lc:
            colmap[c] = "sept_25"
        elif "oct" in lc:
            colmap[c] = "oct_25"
        elif "nov" in lc:
            colmap[c] = "nov_25"
        elif "déc-25" in lc or "dec-25" in lc:
            colmap[c] = "dec_25"
        elif "1mois" in lc or "1 mois" in lc:
            colmap[c] = "var_1_mois"
        elif "3mois" in lc or "3 mois" in lc:
            colmap[c] = "var_3_mois"
        elif "1 an" in lc:
            colmap[c] = "var_1_an"
        elif "12mois" in lc or "12 mois" in lc:
            colmap[c] = "var_12_mois"

    df = df.rename(columns=colmap)

    wanted = [
        "fonction",
        "ponderation",
        "dec_24",
        "sept_25",
        "oct_25",
        "nov_25",
        "dec_25",
        "var_1_mois",
        "var_3_mois",
        "var_1_an",
        "var_12_mois",
    ]
    df = df[[c for c in wanted if c in df.columns]].copy()

    # Nettoyage cellules
    df["fonction"] = df["fonction"].astype(str).str.replace(r"\s+", " ", regex=True).str.strip()
    df = df[df["fonction"].ne("")]

    # conversions numériques
    for c in df.columns:
        if c != "fonction":
            df[c] = df[c].apply(_to_num)

    # enlever lignes parasites éventuelles
    df = df[df["fonction"].str.lower().ne("indice général") | df["ponderation"].notna()]

    if df.empty:
        raise ValueError("INPC: tableau 2 vide après nettoyage.")

    return df.reset_index(drop=True)

