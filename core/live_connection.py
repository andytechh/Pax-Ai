"""Bounded Gemini Live setup, with credential-safe error reporting."""
from __future__ import annotations
import asyncio
import re
from contextlib import AsyncExitStack, asynccontextmanager

CONNECT_TIMEOUT_SECONDS = 20


def error_detail(exc: BaseException, key: str = "") -> str:
    """Extract nested errors without leaking the API key or endpoint query."""
    if isinstance(exc, BaseExceptionGroup):
        text = "; ".join(error_detail(child, key) for child in exc.exceptions)
    else:
        text = f"{type(exc).__name__}: {exc}"
    if key:
        text = text.replace(key, "[REDACTED]")
    text = re.sub(r"AIza[\w-]+", "[REDACTED]", text)
    text = re.sub(r"(?i)([?&](?:key|api_key|token)=)[^&\s'\";]+", r"\1[REDACTED]", text)
    return " ".join(text.split())[:550]


@asynccontextmanager
async def connect_session(client, model, config, timeout=CONNECT_TIMEOUT_SECONDS):
    """Limit the entire SDK setup handshake, not the conversation lifetime."""
    async with AsyncExitStack() as stack:
        # Close client transports even if setup fails or is cancelled.
        aclose = getattr(client.aio, "aclose", None)
        if aclose is not None:
            stack.push_async_callback(aclose)
        async with asyncio.timeout(timeout):
            session = await stack.enter_async_context(
                client.aio.live.connect(model=model, config=config))
        yield session
