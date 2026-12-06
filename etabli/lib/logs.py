#!/usr/bin/env python
"""Logging setup for a daemon whose standard streams are only used for logs.

Usage:

    from logs import setup_logging, log_exceptions
    logger = setup_logging("mydaemon", level="DEBUG")

and, in every other module:

    import logging
    logger = logging.getLogger(__name__)
"""

import functools
import logging
import logging.handlers
import os
import signal
import sys
from pathlib import Path


# !SECTION! Formatters

# used when stderr goes to a terminal or a plain file
PLAIN_FORMAT = "%(asctime)s %(levelname)-8s [%(name)s] %(message)s"
DATE_FORMAT = "%Y-%m-%d %H:%M:%S"

# used under systemd: journald adds timestamp and pid itself, and
# understands a "<N>" syslog priority prefix at the start of each line
JOURNAL_FORMAT = "%(syslog_prefix)s[%(name)s] %(message)s"

SYSLOG_PRIORITY = {
    logging.DEBUG:    7,
    logging.INFO:     6,
    logging.WARNING:  4,
    logging.ERROR:    3,
    logging.CRITICAL: 2,
}


class JournalFormatter(logging.Formatter):
    def format(self, record):
        prio = SYSLOG_PRIORITY.get(record.levelno, 6)
        record.syslog_prefix = "<{}>".format(prio)
        # multi-line messages (tracebacks) need the prefix on every line
        text = super().format(record)
        return "\n".join(record.syslog_prefix + line if i else line
                         for i, line in enumerate(text.splitlines()))


def running_under_journald():
    return "JOURNAL_STREAM" in os.environ


# # !SECTION! Redirecting stray prints

# class StreamToLogger:
#     """File-like object sending everything written to it to a logger,
#     so that a forgotten print() still ends up in the logs."""

#     def __init__(self, logger, level):
#         self.logger = logger
#         self.level = level
#         self.buffer = ""

#     def write(self, text):
#         self.buffer += text
#         while "\n" in self.buffer:
#             line, self.buffer = self.buffer.split("\n", 1)
#             if line.strip():
#                 self.logger.log(self.level, line)

#     def flush(self):
#         if self.buffer.strip():
#             self.logger.log(self.level, self.buffer)
#         self.buffer = ""

#     def isatty(self):
#         return False


# !SECTION! Main setup function

def setup_logging(name,
                  level=None,
                  log_file=None,
                  capture_stdout=False,
                  max_bytes=1_000_000,
                  backup_count=3):
    """Configures the root logger and returns the logger `name`.

    level:          int or string; defaults to $LOG_LEVEL, then INFO
    log_file:       optional path of a rotating log file (in addition to stderr)
    capture_stdout: redirect print() output to the logger at INFO level
    """
    if level is None:
        level = os.environ.get("LOG_LEVEL", "INFO")
    if isinstance(level, str):
        level = logging.getLevelName(level.upper())
        if not isinstance(level, int):
            level = logging.INFO

    root = logging.getLogger()
    root.setLevel(level)
    for h in list(root.handlers):  # idempotent if called twice
        root.removeHandler(h)

    # stderr handler, always present. We bind to the real stderr, in
    # case stdout/stderr get redirected afterwards.
    stderr_handler = logging.StreamHandler(sys.__stderr__)
    if running_under_journald():
        stderr_handler.setFormatter(JournalFormatter(JOURNAL_FORMAT))
    else:
        stderr_handler.setFormatter(logging.Formatter(PLAIN_FORMAT, DATE_FORMAT))
    root.addHandler(stderr_handler)

    # optional file handler
    if log_file is not None:
        log_file = Path(log_file).expanduser()
        log_file.parent.mkdir(parents=True, exist_ok=True)
        file_handler = logging.handlers.RotatingFileHandler(
            log_file, maxBytes=max_bytes, backupCount=backup_count,
            encoding="utf-8",
        )
        file_handler.setFormatter(logging.Formatter(PLAIN_FORMAT, DATE_FORMAT))
        root.addHandler(file_handler)

    logging.captureWarnings(True)
    logger = logging.getLogger(name)

    # if capture_stdout:
    #     sys.stdout = StreamToLogger(logging.getLogger(name + ".stdout"),
    #                                 logging.INFO)

    # uncaught exceptions are logged with their traceback
    def excepthook(exc_type, exc_value, exc_tb):
        if issubclass(exc_type, KeyboardInterrupt):
            logger.info("interrupted")
            return
        logger.critical("uncaught exception",
                        exc_info=(exc_type, exc_value, exc_tb))
    sys.excepthook = excepthook

    # clean exit on SIGTERM/SIGHUP: sys.exit runs atexit hooks, which
    # include logging.shutdown() (flushes and closes all handlers)
    def on_signal(signum, frame):
        logger.info("received %s, exiting", signal.Signals(signum).name)
        sys.exit(0)
    for sig in (signal.SIGTERM, signal.SIGHUP):
        signal.signal(sig, on_signal)

    logger.info("logging started (level=%s%s)",
                logging.getLevelName(level),
                ", file={}".format(log_file) if log_file else "")
    return logger


# !SECTION! Decorator for event callbacks

def log_exceptions(func):
    """Logs (and swallows) any exception raised by `func`. Meant for
    event-loop callbacks, so a single failing event doesn't bring the
    whole daemon down."""
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        try:
            return func(*args, **kwargs)
        except Exception:
            logging.getLogger(func.__module__).exception(
                "error in callback %s", func.__name__)
    return wrapper
