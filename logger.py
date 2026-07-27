import logging
import sys
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path


@dataclass
class LogConfig:
    """Настройки логирования."""

    log_dir: Path = Path("output")
    verbose: bool = False  # True = DEBUG в консоль, False = INFO


class Logger:
    """Настройка и управление логированием приложения.

    Два обработчика:
    - Консоль: INFO (или DEBUG при verbose=True), цветной
    - Файл: DEBUG, полная детализация с именами модулей

    Использование:
        logger = Logger(LogConfig(log_dir=Path("output")))
        logger.setup()
        log = logger.get(__name__)
        log.info("сообщение")
    """

    _ROOT_NAME: str = "saucedemo"
    _CONSOLE_FORMAT: str = "%(asctime)s  %(levelname)-7s  %(message)s"
    _FILE_FORMAT: str = "%(asctime)s  %(levelname)-7s  [%(name)s] %(message)s"
    _DATE_FORMAT_CONSOLE: str = "%H:%M:%S"
    _DATE_FORMAT_FILE: str = "%Y-%m-%d %H:%M:%S"

    def __init__(self, config: LogConfig) -> None:
        self._config = config

    def setup(self) -> None:
        """Создать и настроить корневой логгер. Безопасен для повторных вызовов."""
        self._config.log_dir.mkdir(parents=True, exist_ok=True)

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        log_path = self._config.log_dir / f"scenario_{timestamp}.log"

        root = logging.getLogger(self._ROOT_NAME)
        root.setLevel(logging.DEBUG)
        root.handlers.clear()

        # Консольный обработчик
        console_handler = logging.StreamHandler(sys.stdout)
        console_level = logging.DEBUG if self._config.verbose else logging.INFO
        console_handler.setLevel(console_level)
        console_handler.setFormatter(
            logging.Formatter(fmt=self._CONSOLE_FORMAT, datefmt=self._DATE_FORMAT_CONSOLE)
        )
        root.addHandler(console_handler)

        # Файловый обработчик
        file_handler = logging.FileHandler(str(log_path), encoding="utf-8")
        file_handler.setLevel(logging.DEBUG)
        file_handler.setFormatter(
            logging.Formatter(fmt=self._FILE_FORMAT, datefmt=self._DATE_FORMAT_FILE)
        )
        root.addHandler(file_handler)

        root.debug("Logger setup: file=%s", log_path)

    @classmethod
    def get(cls, name: str) -> logging.Logger:
        """Получить дочерний логгер в иерархии 'saucedemo.<name>'."""
        return logging.getLogger(f"{cls._ROOT_NAME}.{name}")
