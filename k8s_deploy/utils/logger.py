"""Rich-powered logger with coloured console output."""

from __future__ import annotations

import logging
from typing import Optional

from rich.console import Console
from rich.logging import RichHandler

_console = Console(stderr=True)


def get_logger(name: Optional[str] = None, level: int = logging.INFO) -> logging.Logger:
    """Return a logger configured with Rich output.

    Args:
        name: Logger name (usually ``__name__``).
        level: Minimum log level.

    Returns:
        A configured :class:`logging.Logger`.
    """
    logger = logging.getLogger(name or "k8s_deploy")

    if not logger.handlers:
        handler = RichHandler(
            console=_console,
            show_time=True,
            show_path=False,
            markup=True,
            rich_tracebacks=True,
        )
        handler.setFormatter(logging.Formatter("%(message)s"))
        logger.addHandler(handler)

    logger.setLevel(level)
    return logger
