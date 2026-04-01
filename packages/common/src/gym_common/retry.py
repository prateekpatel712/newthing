"""Retry helpers for side-effecting operations."""

from __future__ import annotations

import asyncio
import logging
from collections.abc import Awaitable, Callable
from typing import TypeVar

T = TypeVar("T")


def retry_sync[T](
    operation_name: str,
    func: Callable[[], T],
    *,
    logger: logging.Logger,
    attempts: int = 3,
    retry_exceptions: tuple[type[Exception], ...] = (Exception,),
) -> T:
    """Run a synchronous operation with logged retries."""

    last_error: Exception | None = None
    for attempt in range(1, attempts + 1):
        try:
            return func()
        except retry_exceptions as error:
            last_error = error
            logger.warning(
                "retry_sync operation=%s attempt=%s/%s error=%s",
                operation_name,
                attempt,
                attempts,
                error,
            )
            if attempt == attempts:
                raise
    if last_error is None:
        raise RuntimeError("retry_sync failed without an exception")
    raise last_error


async def retry_async[T](
    operation_name: str,
    func: Callable[[], Awaitable[T]],
    *,
    logger: logging.Logger,
    attempts: int = 3,
    retry_exceptions: tuple[type[Exception], ...] = (Exception,),
) -> T:
    """Run an asynchronous operation with logged retries."""

    last_error: Exception | None = None
    for attempt in range(1, attempts + 1):
        try:
            return await func()
        except retry_exceptions as error:
            last_error = error
            logger.warning(
                "retry_async operation=%s attempt=%s/%s error=%s",
                operation_name,
                attempt,
                attempts,
                error,
            )
            if attempt == attempts:
                raise
            await asyncio.sleep(0)
    if last_error is None:
        raise RuntimeError("retry_async failed without an exception")
    raise last_error

