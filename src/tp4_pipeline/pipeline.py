import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict

from .config import Settings
from .football import fetch_football_html, parse_and_clean_football
from .inpc import extract_table2_from_pdf

# Budget peut rester en FAIL pour l’instant (site JS)
try:
    from .budget import fetch_budget_raw, parse_and_clean_budget
except Exception:  # pragma: no cover
    fetch_budget_raw = None
    parse_and_clean_budget = None


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def run_pipeline(settings: Settings, logger) -> Dict[str, Any]:
    out_dir = Path(settings.output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    kpi: Dict[str, Any] = {
        "scraped_at": _utc_now_iso(),
        "sources": {
            "budget": {"status": "FAIL", "rows": 0, "missing_values": 0, "error": "not implemented"},
            "football": {"status": "FAIL", "rows": 0, "missing_values": 0, "error": ""},
            "inpc": {"status": "FAIL", "rows": 0, "missing_values": 0, "error": "not implemented"},
        },
        "output_dir": str(out_dir),
    }

    # ---------------- Budget (on ne bloque pas) ----------------
    if fetch_budget_raw and parse_and_clean_budget:
        try:
            logger.info("Récupération des données budget...")
            raw_text = fetch_budget_raw(
                budget_url=settings.budget_url,
                timeout_s=settings.http_timeout_seconds,
                user_agent=settings.user_agent,
            )
            res = parse_and_clean_budget(
                raw_text,
                budget_url=settings.budget_url,
                timeout_s=settings.http_timeout_seconds,
                user_agent=settings.user_agent,
            )
            res.df.to_csv(out_dir / "budget_execution.csv", index=False, encoding="utf-8")
            kpi["sources"]["budget"] = {
                "status": "SUCCESS",
                "rows": int(len(res.df)),
                "missing_values": int(res.missing_values),
                "error": "",
            }
            logger.info("Budget OK -> budget_execution.csv")
        except Exception as e:
            kpi["sources"]["budget"] = {"status": "FAIL", "rows": 0, "missing_values": 0, "error": str(e)}
            logger.exception("Échec budget")

    # ---------------- Football ----------------
    try:
        logger.info("Récupération des données football...")
        html = fetch_football_html(
            url=settings.football_url,
            user_agent=settings.user_agent,
            timeout=settings.http_timeout_seconds,
        )
        df = parse_and_clean_football(html)

        # si ton TP attend un nom spécifique, garde celui-là
        df.to_csv(out_dir / "rim_championnat_results.csv", index=False, encoding="utf-8")

        kpi["sources"]["football"] = {
            "status": "SUCCESS",
            "rows": int(len(df)),
            "missing_values": int(df.isna().sum().sum()),
            "error": "",
        }
        logger.info("Football OK -> rim_championnat_results.csv")
    except Exception as e:
        kpi["sources"]["football"] = {"status": "FAIL", "rows": 0, "missing_values": 0, "error": str(e)}
        logger.exception("Échec football")

    # ---------------- INPC (PDF local) ----------------
    try:
        logger.info("Récupération des données INPC (PDF local) ...")
        pdf_path = Path("/app/data/inpc/inpc_dec_2025.pdf")
        df_inpc = extract_table2_from_pdf(pdf_path)
        df_inpc.to_csv(out_dir / "inpc_table2.csv", index=False, encoding="utf-8")

        kpi["sources"]["inpc"] = {
            "status": "SUCCESS",
            "rows": int(len(df_inpc)),
            "missing_values": int(df_inpc.isna().sum().sum()),
            "error": "",
        }
        logger.info("INPC OK -> inpc_table2.csv")
    except Exception as e:
        kpi["sources"]["inpc"] = {"status": "FAIL", "rows": 0, "missing_values": 0, "error": str(e)}
        logger.exception("Échec INPC")

    # ---------------- Rapport + KPI ----------------
    report_lines = [
        "# TP4 run report",
        f"- scraped_at: {kpi['scraped_at']}",
        f"- output_dir: {kpi['output_dir']}",
        "",
        "## Status",
    ]
    for src, info in kpi["sources"].items():
        report_lines.append(
            f"- {src}: {info['status']} rows={info['rows']} missing={info['missing_values']} err={info.get('error','')}"
        )

    (out_dir / "run_report.md").write_text("\n".join(report_lines) + "\n", encoding="utf-8")

    tmp_kpi = out_dir / "kpi.json.tmp"
    tmp_kpi.write_text(json.dumps(kpi, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    tmp_kpi.replace(out_dir / "kpi.json")

    logger.info("Pipeline terminé.")
    return kpi
