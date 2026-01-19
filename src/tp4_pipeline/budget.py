from __future__ import annotations

from dataclasses import dataclass
from io import StringIO
from typing import Optional

import pandas as pd
import requests


@dataclass
class BudgetResult:
    df: pd.DataFrame
    missing_values: int


def _looks_like_spa_shell(text: str) -> bool:
    t = text.lower()
    return "<app" in t and "loading" in t


def _looks_like_html(text: str) -> bool:
    t = text.lstrip().lower()
    return t.startswith("<!doctype") or t.startswith("<html") or "<table" in t or "<body" in t


def _to_number_series(s: pd.Series) -> pd.Series:
    x = (
        s.astype(str)
        .str.replace("\u00a0", "", regex=False)
        .str.replace(" ", "", regex=False)
        .str.replace("%", "", regex=False)
        .str.replace(",", "", regex=False)  # séparateur milliers
    )
    return pd.to_numeric(x, errors="coerce")


def _get(url: str, timeout_s: int, user_agent: str) -> str:
    headers = {
        "User-Agent": user_agent,
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "fr,en;q=0.8",
    }
    r = requests.get(url, headers=headers, timeout=timeout_s)
    r.raise_for_status()
    return r.text


def fetch_budget_raw(budget_url: str, timeout_s: int, user_agent: str) -> str:
    return _get(budget_url, timeout_s, user_agent)


def _fetch_with_bot_ua(budget_url: str, timeout_s: int) -> str:
    bot_ua = "Mozilla/5.0 (compatible; Googlebot/2.1; +http://www.google.com/bot.html)"
    return _get(budget_url, timeout_s, bot_ua)


def _extract_table_from_html(html: str) -> pd.DataFrame:
    tables = pd.read_html(StringIO(html))
    if not tables:
        raise ValueError("Aucune table HTML détectée sur la page budget")

    def score(df: pd.DataFrame) -> int:
        cols = " ".join(str(c).lower() for c in df.columns)
        s = 0
        if "titre" in cols or "title" in cols or "العنوان" in cols:
            s += 3
        if "montant" in cols or "amount" in cols or "المبلغ" in cols:
            s += 2
        if df.shape[1] >= 4:
            s += 1
        return s

    df = max(tables, key=score).copy()
    df.columns = [str(c).strip().lower().replace(" ", "_") for c in df.columns]

    # Renommage vers schéma stable
    rename = {}
    for c in df.columns:
        if c in ("titre", "title", "العنوان"):
            rename[c] = "title"
        elif "initial" in c or ("montant" in c and "initial" in c) or "الأصلي" in c:
            rename[c] = "initial_amount"
        elif "dépens" in c or "depens" in c or "spent" in c or "المنفق" in c:
            rename[c] = "spent_amount"
        elif c in ("%", "pct", "pourcentage") or "٪" in c:
            rename[c] = "pct"
        elif "disponible" in c or "remaining" in c or "المتبقي" in c:
            rename[c] = "available_amount"

    df = df.rename(columns=rename)

    keep = [c for c in ["title", "initial_amount", "spent_amount", "pct", "available_amount"] if c in df.columns]
    if keep:
        df = df[keep]

    for c in ["initial_amount", "spent_amount", "available_amount", "pct"]:
        if c in df.columns:
            df[c] = _to_number_series(df[c])

    df = df.dropna(how="all")
    return df


def _extract_from_csv_like(text: str) -> pd.DataFrame:
    # Tentatives tolérantes ; puis ,
    df = pd.read_csv(StringIO(text), sep=";", engine="python", on_bad_lines="skip", quotechar='"')
    if df.shape[1] == 1:
        df = pd.read_csv(StringIO(text), sep=",", engine="python", on_bad_lines="skip", quotechar='"')
    df.columns = [str(c).strip().lower().replace(" ", "_") for c in df.columns]
    return df.dropna(how="all")


def parse_and_clean_budget(raw_text: str, budget_url: str, timeout_s: int, user_agent: str) -> BudgetResult:
    text = raw_text

    # Si SPA shell -> retente bot UA
    if _looks_like_spa_shell(text):
        text = _fetch_with_bot_ua(budget_url, timeout_s)

    # Si HTML -> extraire table
    if _looks_like_html(text):
        df = _extract_table_from_html(text)
    else:
        # Sinon on tente CSV-like
        df = _extract_from_csv_like(text)

    # Garde-fou: si df vide => erreur (évite un "budget_execution.csv" vide/foireux)
    if df is None or df.empty:
        raise ValueError("Budget vide après extraction (source non exploitable)")

    missing_values = int(df.isna().sum().sum())
    return BudgetResult(df=df, missing_values=missing_values)
