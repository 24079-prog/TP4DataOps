from dotenv import load_dotenv

from src.tp4_pipeline.config import load_settings
from src.tp4_pipeline.logger import setup_logger
from src.tp4_pipeline.pipeline import run_pipeline


def main() -> int:
    load_dotenv()  # charge .env si présent
    logger = setup_logger()
    settings = load_settings()
    logger.info("Starting TP4 pipeline")
    run_pipeline(settings, logger)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
