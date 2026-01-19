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
        football_url=_env("FOOTBALL_URL", "https://redscores.com/league/mauritania/super-d1/1524"),
        inpc_page_url=_env("INPC_PAGE_URL", "https://ansade.mr/"),
        http_timeout_seconds=int(_env("HTTP_TIMEOUT_SECONDS", "30")),
        output_dir=_env("OUTPUT_DIR", "/out"),
        user_agent=_env(
            "USER_AGENT",
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/144.0.0.0 Safari/537.36 Edg/144.0.0.0",
        ),
    )
