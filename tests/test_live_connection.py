import asyncio
import unittest
from unittest.mock import AsyncMock, Mock
from contextlib import asynccontextmanager
from core.live_connection import connect_session, error_detail

class LiveConnectionTests(unittest.IsolatedAsyncioTestCase):
    async def test_setup_timeout_closes_transport(self):
        @asynccontextmanager
        async def stalled(**kwargs):
            await asyncio.sleep(10)
            yield object()
        client = Mock()
        client.aio.live.connect = stalled
        client.aio.aclose = AsyncMock()
        with self.assertRaises(TimeoutError):
            async with connect_session(client, "models/gemini-4-live", {}, timeout=.01):
                self.fail("stalled setup must not yield")
        client.aio.aclose.assert_awaited_once()

    async def test_setup_limit_does_not_limit_conversation(self):
        session = object()
        closed = []
        @asynccontextmanager
        async def immediate(**kwargs):
            try:
                yield session
            finally:
                closed.append(True)
        client = Mock()
        client.aio.live.connect = immediate
        client.aio.aclose = AsyncMock()
        async with connect_session(client, "models/gemini-4-live", {}, timeout=.01) as active:
            self.assertIs(active, session)
            await asyncio.sleep(.03)
        self.assertEqual(closed, [True])
        client.aio.aclose.assert_awaited_once()

    def test_nested_error_and_key_redaction(self):
        exc = ExceptionGroup("TaskGroup", [ValueError("403 permission denied, key=AIzaSecretSecret"), TimeoutError()])
        detail = error_detail(exc)
        self.assertIn("403 permission denied", detail)
        self.assertIn("TimeoutError", detail)
        self.assertNotIn("AIzaSecretSecret", detail)
        self.assertNotIn("private-token", error_detail(ValueError("wss://host/?key=private-token")))
