"""Bounded asynchronous batch execution with per-item failure isolation."""

from __future__ import annotations

import asyncio
from dataclasses import dataclass
from typing import Awaitable, Callable, Generic, Sequence, TypeVar


T = TypeVar("T")
R = TypeVar("R")


@dataclass(frozen=True)
class BatchItem(Generic[R]):
    """A successful value or isolated exception for one input item."""

    value: R | None = None
    error: Exception | None = None


async def run_batch(
    items: Sequence[T], worker: Callable[[T], Awaitable[R]], *, concurrency: int
) -> list[BatchItem[R]]:
    """Run work concurrently, preserving order and allowing later items to finish."""
    if concurrency < 1:
        raise ValueError("concurrency must be at least 1.")
    semaphore = asyncio.Semaphore(concurrency)

    async def one(item: T) -> BatchItem[R]:
        async with semaphore:
            try:
                return BatchItem(value=await worker(item))
            except Exception as error:  # Per-item failures are returned to callers.
                return BatchItem(error=error)

    return list(await asyncio.gather(*(one(item) for item in items)))
