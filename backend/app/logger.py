import json
import logging
import sys
import time
from typing import Any, Dict

from app.config import settings

class JSONFormatter(logging.Formatter):
    """
    Custom formatter to output logs in structured JSON format.
    """
    def format(self, record: logging.LogRecord) -> str:
        log_data: Dict[str, Any] = {
            "timestamp": self.formatTime(record, self.datefmt),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "module": record.module,
            "line": record.lineno,
        }
        
        # Include exception information if present
        if record.exc_info:
            log_data["exception"] = self.formatException(record.exc_info)
            
        # Add extra custom fields passed in record.__dict__ (via extra parameter)
        # Avoid standard fields of LogRecord
        standard_fields = {
            'name', 'msg', 'args', 'levelname', 'levelno', 'pathname', 'filename',
            'module', 'exc_info', 'exc_text', 'stack_info', 'lineno', 'funcName',
            'created', 'msecs', 'relativeCreated', 'thread', 'threadName',
            'processName', 'process', 'message'
        }
        extra_data = {k: v for k, v in record.__dict__.items() if k not in standard_fields}
        if extra_data:
            log_data["extra"] = extra_data
            
        return json.dumps(log_data)

def setup_logger() -> logging.Logger:
    logger = logging.getLogger("purplle_analytics")
    
    # Avoid duplicate handlers if setup_logger is called multiple times
    if logger.handlers:
        return logger
        
    logger.setLevel(getattr(logging, settings.LOG_LEVEL.upper(), logging.INFO))
    
    # Output to stdout
    handler = logging.StreamHandler(sys.stdout)
    
    if not settings.DEBUG:
        # JSON formatting for production / non-debug environments
        handler.setFormatter(JSONFormatter(datefmt="%Y-%m-%dT%H:%M:%SZ"))
    else:
        # Readable plain text format for development
        formatter = logging.Formatter(
            fmt="%(asctime)s [%(levelname)s] %(name)s (%(filename)s:%(lineno)d) - %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S"
        )
        handler.setFormatter(formatter)
        
    logger.addHandler(handler)
    logger.propagate = False
    return logger

# Single instance for the application to import
logger = setup_logger()
