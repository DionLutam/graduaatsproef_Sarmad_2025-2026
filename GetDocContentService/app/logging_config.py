import sys
from pathlib import Path
from loguru import logger

from app.config import get_settings

def setup_logging():
    #wordt opgeroepen bij start-up worker
    
    settings = get_settings()

    logger.remove() #verwijdert default loguru logger

    #console_logger

    logger.add(
        sys.stdout,
        format=(
            "<green>{time:YYYY-MM-DD HH:mm:ss}</green> | "
            "<level>{level: <8}</level> | "
            "<cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> | "
            "<level>{message}</level>"
        ),
        level=settings.log_level,
        colorize=True,
    )


    #folder aanmaken
    log_path = Path(settings.log_file_path)
    log_path.parent.mkdir(parents=True, exist_ok=True) #maakt logs folder aan als niet bestaat, indien al bestaat, gooi geen error

    #logger file aanmaken

    logger.add(
        settings.log_file_path,
        format=(
            "{time:YYYY-MM-DD HH:mm:ss} | "
            "{level: <8} | "
            "{name}:{function}:{line} | "
            "{message}"
        ),
        level=settings.log_level,
        rotation=settings.log_rotation,
        retention=settings.log_retention,
        compression="zip",
        enqueue=True, #gebruik van main thread vermijden, queue gebruiken om te loggen in achtergrond
    )

    #startup bericht 
    logger.info("=" * 80)
    logger.info(f"GetDocContentService Worker gestart")
    logger.info(f"Worker naam: {settings.worker_name}")
    logger.info(f"Log level: {settings.log_level}")
    logger.info(f"Log file: {settings.log_file_path}")
    logger.info("=" * 80)

def get_logger():
    return logger
