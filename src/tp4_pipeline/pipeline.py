import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict

from .budget import fetch_budget_csv, parse_and_clean_budget
from .config import Settings


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def run_pipeline(settings: Settings, logger) -> Dict[str, Any]:
    out_dir = Path(settings.output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    kpi: Dict[str, Any] = {
        "scraped_at": _utc_now_iso(),
        "sources": {
            "budget": {"status": "FAIL", "rows": 0, "missing_values": 0, "error": ""},
            "football": {"status": "FAIL", "rows": 0, "missing_values": 0, "error": "non implémenté"},
            "inpc": {"status": "FAIL", "rows": 0, "missing_values": 0, "error": "non implémenté"},
        },
        "output_dir": str(out_dir),
    }

    # ---- Budget ----
    try:
        logger.info("Récupération des données budget...")
        csv_text = fetch_budget_csv(
            budget_url=settings.budget_url,
            timeout_s=settings.http_timeout_seconds,
            user_agent=settings.user_agent,
        )
        res = parse_and_clean_budget(csv_text)

        (out_dir / "budget_execution.csv").write_text(
            res.df.to_csv(index=False),
            encoding="utf-8",
        )

        kpi["sources"]["budget"] = {
            "status": "SUCCESS",
            "rows": int(len(res.df)),
            "missing_values": int(res.missing_values),
            "error": "",
        }
        logger.info("Budget OK -> budget_execution.csv")
    except Exception as e:
        kpi["sources"]["budget"] = {
            "status": "FAIL",
            "rows": 0,
            "missing_values": 0,
            "error": str(e),
        }
        logger.exception("Échec budget")

    # ---- Rapport + KPI ----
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
