"""RuntimeProvider - resolves `runtime.*` namespace.

Supported paths:
    runtime.now            -> ISO timestamp (UTC)
    runtime.timestamp      -> Unix epoch seconds (float)
    runtime.iso_now        -> alias of runtime.now
    runtime.utc            -> ISO timestamp (UTC, alias)
    runtime.uuid           -> a fresh UUID4 hex

This provider deliberately exposes ONLY safe runtime introspection - it must
never expose process environment variables (that is the future
EnvironmentProvider's job, with its own allowlist).
"""
from __future__ import annotations
import time
import uuid
from datetime import datetime, timezone
from typing import Any
from services.execution.providers.base import ContextProviderBase, MISSING


class RuntimeProvider(ContextProviderBase):
    namespace = "runtime"

    async def lookup(self, path: tuple[str, ...], ctx) -> Any:
        if not path:
            return {"now": datetime.now(timezone.utc).isoformat()}
        head = path[0]
        if head in ("now", "iso_now", "utc"):
            return datetime.now(timezone.utc).isoformat()
        if head == "timestamp":
            return time.time()
        if head == "uuid":
            return uuid.uuid4().hex
        if head == "elapsed_ms":
            return int((time.time() - ctx._t0) * 1000)
        return MISSING
