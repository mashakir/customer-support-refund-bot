import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path

LOG_FILE = Path(__file__).resolve().parent / "logs" / "bot.log"


def setup_logging() -> None:
    """Log routing decisions, refunds and errors to logs/bot.log.

    Customer message text is not logged; only IDs and decisions are.
    """
    LOG_FILE.parent.mkdir(exist_ok=True)

    handler = RotatingFileHandler(
        LOG_FILE, maxBytes=1_000_000, backupCount=3, encoding="utf-8"
    )
    handler.setFormatter(
        logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s")
    )

    logger = logging.getLogger("refund_bot")
    logger.setLevel(logging.INFO)

    if not logger.handlers:
        logger.addHandler(handler)
