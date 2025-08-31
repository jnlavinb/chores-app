# backend/app/logging_config.py

import logging
import sys
from pythonjsonlogger import jsonlogger

def setup_logging():
    """
    Configures structured JSON logging for the application.
    """
    logger = logging.getLogger()
    logger.setLevel(logging.INFO)

    # Use a handler that outputs to the console (standard output)
    log_handler = logging.StreamHandler(sys.stdout)

    # Use our custom JSON formatter
    formatter = jsonlogger.JsonFormatter(
        '%(asctime)s %(name)s %(levelname)s %(message)s'
    )

    log_handler.setFormatter(formatter)
    logger.addHandler(log_handler)