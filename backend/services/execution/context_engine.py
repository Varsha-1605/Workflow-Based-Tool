"""ContextEngine - the single entry point for value resolution.

RESPONSIBILITIES (and ONLY these):
    * register providers
    * route a (namespace, path) lookup to the right provider
    * cache resolved values for a single execution frame
    * substitute `{{...}}` expressions in arbitrary values (strings, dicts,
      lists) by orchestrating ExpressionResolver + Providers

IT MUST NEVER:
    * parse expressions itself (delegate to ExpressionResolver)
    * know how providers obtain their data
    * touch the executor contract
"""
from __future__ import annotations
from typing import Any, TYPE_CHECKING

from services.execution.expression_resolver import ExpressionResolver, LookupRequest
from services.execution.providers.base import (
    ContextProviderBase,
    MISSING,
    ProviderLookupError,
)

if TYPE_CHECKING:
    from services.execution.context import ExecutionContext


class ContextEngine:
    """Namespace-based lookup API + value substitution."""

    def __init__(self, resolver: ExpressionResolver | None = None):
        self.resolver: ExpressionResolver = resolver or ExpressionResolver()
        self._providers: dict[str, ContextProviderBase] = {}
        self._cache: dict[tuple[str, tuple[str, ...]], Any] = {}

    # ------------------------------------------------------------------
    # Provider registration
    # ------------------------------------------------------------------
    def register(self, provider: ContextProviderBase) -> "ContextEngine":
        if not provider.namespace:
            raise ValueError("Provider must declare a non-empty `namespace`.")
        self._providers[provider.namespace] = provider
        return self

    def get_provider(self, namespace: str) -> ContextProviderBase | None:
        return self._providers.get(namespace)

    def namespaces(self) -> list[str]:
        return sorted(self._providers.keys())

    # ------------------------------------------------------------------
    # Cache control
    # ------------------------------------------------------------------
    def invalidate_cache(self) -> None:
        self._cache.clear()

    # ------------------------------------------------------------------
    # Lookups
    # ------------------------------------------------------------------
    async def lookup(
        self,
        namespace: str,
        path: tuple[str, ...] | list[str],
        ctx: "ExecutionContext",
    ) -> Any:
        path_tuple = tuple(path)
        key = (namespace, path_tuple)
        if key in self._cache:
            return self._cache[key]
        provider = self._providers.get(namespace)
        if provider is None:
            return MISSING
        try:
            value = await provider.lookup(path_tuple, ctx)
        except (KeyError, AttributeError):
            value = MISSING
        except ProviderLookupError:
            value = MISSING
        self._cache[key] = value
        return value

    async def lookup_request(self, lr: LookupRequest, ctx: "ExecutionContext") -> Any:
        return await self.lookup(lr.namespace, lr.path, ctx)

    # ------------------------------------------------------------------
    # Expression substitution
    # ------------------------------------------------------------------
    async def resolve_value(self, value: Any, ctx: "ExecutionContext") -> Any:
        """Recursively expand `{{namespace.a.b.c}}` tokens inside `value`.

        Strings are substituted in place. Dicts and lists are walked. Other
        types are returned unchanged. Tokens whose provider is missing or
        whose lookup returns MISSING are left exactly as they were in the
        source (preserves legacy behavior).
        """
        if isinstance(value, str):
            return await self._resolve_string(value, ctx)
        if isinstance(value, dict):
            return {k: await self.resolve_value(v, ctx) for k, v in value.items()}
        if isinstance(value, list):
            return [await self.resolve_value(v, ctx) for v in value]
        return value

    async def _resolve_string(self, text: str, ctx: "ExecutionContext") -> Any:
        # Fast path: nothing to expand.
        if not self.resolver.has_expressions(text):
            return text

        matches = self.resolver.extract_lookups(text)
        if not matches:
            return text

        # If the entire string is exactly one expression, return the raw
        # resolved value (preserve types - bool, int, dict, etc.).
        stripped = text.strip()
        if len(matches) == 1 and matches[0].raw_match == stripped:
            resolved = await self.lookup_request(matches[0], ctx)
            if resolved is MISSING:
                return text  # leave unchanged
            return resolved

        # Otherwise interpolate as strings.
        out_parts: list[str] = []
        cursor = 0
        for lr in matches:
            start, end = lr.span
            out_parts.append(text[cursor:start])
            resolved = await self.lookup_request(lr, ctx)
            if resolved is MISSING:
                out_parts.append(text[start:end])  # leave token unchanged
            else:
                out_parts.append(str(resolved))
            cursor = end
        out_parts.append(text[cursor:])
        return "".join(out_parts)
