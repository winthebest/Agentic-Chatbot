"""Centralized logging system that writes to logs.txt."""
import logging
import sys
from datetime import datetime
from pathlib import Path


class FileLogger:
    """Logger that writes all logs to logs.txt file."""

    def __init__(self, log_file: str = "logs.txt"):
        """
        Initialize file logger.

        Args:
            log_file: Path to log file
        """
        self.log_file = Path(log_file)
        self.log_file.parent.mkdir(parents=True, exist_ok=True)

        # Configure root logger
        self.logger = logging.getLogger()
        self.logger.setLevel(logging.DEBUG)

        # Remove existing handlers
        self.logger.handlers.clear()

        # File handler - write to logs.txt
        file_handler = logging.FileHandler(
            self.log_file, mode="a", encoding="utf-8"
        )
        file_handler.setLevel(logging.DEBUG)
        file_formatter = logging.Formatter(
            "%(asctime)s - %(name)s - %(levelname)s - %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
        )
        file_handler.setFormatter(file_formatter)
        self.logger.addHandler(file_handler)

        # Console handler - also print to console
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(logging.INFO)
        console_formatter = logging.Formatter(
            "%(asctime)s - %(levelname)s - %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
        )
        console_handler.setFormatter(console_formatter)
        self.logger.addHandler(console_handler)

    def get_logger(self, name: str = None) -> logging.Logger:
        """
        Get logger instance.

        Args:
            name: Logger name (default: root logger)

        Returns:
            Logger instance
        """
        if name:
            return logging.getLogger(name)
        return self.logger

    def get_logs(self, lines: int = 100) -> str:
        """
        Read last N lines from log file.

        Args:
            lines: Number of lines to read

        Returns:
            Log content as string
        """
        try:
            if not self.log_file.exists():
                return "No logs found."

            with open(self.log_file, "r", encoding="utf-8") as f:
                all_lines = f.readlines()
                return "".join(all_lines[-lines:])
        except Exception as e:
            return f"Error reading logs: {str(e)}"

    def clear_logs(self) -> bool:
        """
        Clear log file.

        Returns:
            True if successful
        """
        try:
            if self.log_file.exists():
                self.log_file.unlink()
            return True
        except Exception:
            return False


# Global logger instance
_logger_instance: FileLogger | None = None


def get_logger(name: str = None) -> logging.Logger:
    """
    Get logger instance (singleton).

    Args:
        name: Logger name

    Returns:
        Logger instance
    """
    global _logger_instance
    if _logger_instance is None:
        _logger_instance = FileLogger()
    return _logger_instance.get_logger(name)


def get_logs(lines: int = 100) -> str:
    """
    Get recent logs.

    Args:
        lines: Number of lines to read

    Returns:
        Log content
    """
    global _logger_instance
    if _logger_instance is None:
        _logger_instance = FileLogger()
    return _logger_instance.get_logs(lines)


def clear_logs() -> bool:
    """
    Clear log file.

    Returns:
        True if successful
    """
    global _logger_instance
    if _logger_instance is None:
        _logger_instance = FileLogger()
    return _logger_instance.clear_logs()

