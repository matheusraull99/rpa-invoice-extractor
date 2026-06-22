"""Configuração de logging estruturado com Loguru."""

from __future__ import annotations

import sys

from loguru import logger


def setup_logging(level: str = "INFO") -> None:
    """Configura o Loguru com um sink colorido no stderr.

    Remove o handler padrão para evitar logs duplicados quando chamado mais de
    uma vez (ex.: em testes).
    """
    logger.remove()
    logger.add(
        sys.stderr,
        level=level.upper(),
        format=(
            "<green>{time:HH:mm:ss}</green> | "
            "<level>{level: <8}</level> | "
            "<cyan>{name}</cyan> - <level>{message}</level>"
        ),
        colorize=True,
    )
