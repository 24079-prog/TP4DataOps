import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict

from .config import Settings


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def run_pipeline(settings: Settings, logger) -> Dict[str, Any]:
    out_dir = Path(settings.output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    kpi: Dict[str, Any] = {
        "scraped_at": _utc_now_iso(),
        "sources": {
            "budget": {"status": "FAIL", "rows": 0, "missing_values": 0, "error": "not implemented"},
            "football": {"status": "FAIL", "rows": 0, "missing_values": 0, "error": "not implemented"},
            "inpc": {"status": "FAIL", "rows": 0, "missing_values": 0, "error": "not implemented"},
        },
        "output_dir": str(out_dir),
    }

    report_lines = []
    report_lines.append("# TP4 run report")
    report_lines.append(f"- scraped_at: {kpi['scraped_at']}")
    report_lines.append(f"- output_dir: {kpi['output_dir']}")
    report_lines.append("")
    report_lines.append("## Status")
    for src, info in kpi["sources"].items():
        report_lines.append(f"- {src}: {info['status']} ({info.get('error','')})")

    (out_dir / "run_report.md").write_text("\n".join(report_lines) + "\n", encoding="utf-8")

    tmp_kpi = out_dir / "kpi.json.tmp"
    tmp_kpi.write_text(json.dumps(kpi, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    tmp_kpi.replace(out_dir / "kpi.json")

    logger.info("Pipeline finished (skeleton). Outputs: kpi.json, run_report.md")
    return kpi
