from collections.abc import Callable
from functools import partial
from typing import ParamSpec, TypeVar

from anyio.to_thread import run_sync

Parameters = ParamSpec("Parameters")
Result = TypeVar("Result")


async def run_blocking(
    operation: Callable[Parameters, Result],
    /,
    *args: Parameters.args,
    **kwargs: Parameters.kwargs,
) -> Result:
    return await run_sync(partial(operation, *args, **kwargs))
