from __future__ import annotations

from dataclasses import dataclass
from io import StringIO

import pandas as pd
import requests


@dataclass
class BudgetResult:
    df: pd.DataFrame
    missing_values: int


def fetch_budget_csv(budget_url: str, timeout_s: int, user_agent: str) -> str:
    headers = {"User-Agent": user_agent}
    r = requests.get(budget_url, headers=headers, timeout=timeout_s)
    r.raise_for_status()
    return r.text


def parse_and_clean_budget(csv_text: str) -> BudgetResult:
    # Lecture tolérante : on ignore les lignes mal formées
    df = pd.read_csv(
        StringIO(csv_text),
        sep=";",              # séparateur probable
        engine="python",
        on_bad_lines="skip",  # ignore les lignes cassées
        quotechar='"',
    )

    # Si le parsing donne 1 seule colonne, on retente avec virgule
    if df.shape[1] == 1:
        df = pd.read_csv(
            StringIO(csv_text),
            sep=",",
            engine="python",
            on_bad_lines="skip",
            quotechar='"',
        )

    # Normaliser les noms de colonnes
    df.columns = [str(c).strip().lower().replace(" ", "_") for c in df.columns]

    # Convertir colonnes montant si présentes
    for col in ["montant", "amount", "valeur", "value"]:
        if col in df.columns:
            df[col] = (
                df[col]
                .astype(str)
                .str.replace("\u00a0", "", regex=False)
                .str.replace(" ", "", regex=False)
                .str.replace(",", ".", regex=False)
            )
            df[col] = pd.to_numeric(df[col], errors="coerce")

    missing_values = int(df.isna().sum().sum())
    df = df.dropna(how="all")

    return BudgetResult(df=df, missing_values=missing_values)
