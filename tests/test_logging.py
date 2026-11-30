"""日志格式统一性用例。"""

import logging
import re
from pathlib import Path

from rru_testkit.logging import LOG_FORMAT, get_logger, setup_logging


def test_log_line_format(capsys) -> None:
    setup_logging(level=logging.INFO, force=True)
    get_logger("demo").info("case start")
    captured = capsys.readouterr()
    text = captured.out + captured.err
    assert re.search(r"^\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2} \| INFO", text, re.MULTILINE)
    assert "rru_testkit.demo" in text
    assert "case start" in text


def test_log_format_matches_constant() -> None:
    logger = setup_logging(force=True)
    handlers = logger.handlers
    assert handlers
    assert all(getattr(h.formatter, "_fmt", None) == LOG_FORMAT for h in handlers)


def test_log_file_written(tmp_path: Path) -> None:
    log_file = tmp_path / "logs" / "run.log"
    setup_logging(level=logging.DEBUG, log_file=log_file, force=True)
    get_logger("file").debug("written to file")
    assert log_file.exists()
    assert "written to file" in log_file.read_text(encoding="utf-8")


def test_setup_logging_idempotent() -> None:
    setup_logging(force=True)
    logger = setup_logging()
    assert len(logger.handlers) == 1
