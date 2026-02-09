import logging
import sys

from loguru import logger


class InterceptHandler(logging.Handler):
    def emit(self, record):
        try:
            level = logger.level(record.levelname).name
        except ValueError:
            level = record.levelno

        frame, depth = logging.currentframe(), 2
        while frame.f_code.co_filename == logging.__file__:
            frame = frame.f_back
            depth += 1

        logger.opt(depth=depth, exception=record.exc_info).log(
            level, record.getMessage())


def log_config():
    logger.remove()

    format = "{time:YYYY-MM-DD HH:mm:ss} | {level} | {name}:{function} | {message}"  # noqa
    logger.add(sys.stderr, level="INFO", format=format)
    logger.add(
        "logs/app.log",
        level="DEBUG",
        rotation="10 MB",
        retention="1 month",
        serialize=True,
        enqueue=True,
        format=format,
    )
    logging.basicConfig(handlers=[InterceptHandler()], level=0, force=True)
