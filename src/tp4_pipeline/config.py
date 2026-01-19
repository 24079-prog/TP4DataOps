from dataclasses import dataclass
import os


def _env(name: str, default: str) -> str:
    v = os.getenv(name)
    return v.strip() if v and v.strip() else default


@dataclass(frozen=True)
class Settings:
    budget_url: str
    football_url: str
    inpc_page_url: str
    http_timeout_seconds: int
    output_dir: str
    user_agent: str


def load_settings() -> Settings:
    return Settings(
        budget_url=_env("BUDGET_URL", "https://services.tresor.mr/budget"),
        football_url=_env(
            "FOOTBALL_URL",
            "https://www.tntsports.co.uk/football/mauritanian-league/calendar-results.shtml",
        ),
        inpc_page_url=_env(
            "INPC_PAGE_URL",
            "https://ansade.mr/fr/note-mensuelle-de-lindice-national-des-prix-a-la-consommation-inpc-decembre-2025/",
        ),
        http_timeout_seconds=int(_env("HTTP_TIMEOUT_SECONDS", "20")),
        output_dir=_env("OUTPUT_DIR", "/out"),
        user_agent=_env("USER_AGENT", "TP4-DataOps-Scraper/1.0"),
    )
