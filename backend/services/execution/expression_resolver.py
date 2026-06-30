"""ExpressionResolver - pure expression parser.

RESPONSIBILITIES (and ONLY these):
    * parse expressions of the form `{{namespace.a.b.c}}`
    * validate them
    * extract namespaces used
    * extract lookup paths

IT MUST NEVER:
    * retrieve data
    * communicate with providers
    * touch the database / network / runtime state

The resolver only produces structured LookupRequest objects. The ContextEngine
turns those into actual values.
"""
from __future__ import annotations
import re
from dataclasses import dataclass
from typing import Any, Iterator

# Match `{{ ... }}` with optional inner whitespace; non-greedy inner.
_EXPRESSION_PATTERN = re.compile(r"\{\{\s*([^{}]+?)\s*\}\}")


@dataclass(frozen=True)
class LookupRequest:
    """A structured request to retrieve a value from the Context Engine."""
    namespace: str
    path: tuple[str, ...]
    raw_inner: str           # the inner text between the {{ and }}
    raw_match: str           # the full `{{ ... }}` match
    span: tuple[int, int]    # (start, end) in the source text

    def as_dict(self) -> dict:
        return {
            "namespace": self.namespace,
            "path": list(self.path),
            "raw": self.raw_match,
        }


class ExpressionResolver:
    """Pure parser. Stateless."""

    pattern: re.Pattern = _EXPRESSION_PATTERN

    # ------------------------------------------------------------------
    # Detection
    # ------------------------------------------------------------------
    def has_expressions(self, value: Any) -> bool:
        if isinstance(value, str):
            return bool(self.pattern.search(value))
        if isinstance(value, dict):
            return any(self.has_expressions(v) for v in value.values())
        if isinstance(value, list):
            return any(self.has_expressions(v) for v in value)
        return False

    # ------------------------------------------------------------------
    # Parsing
    # ------------------------------------------------------------------
    def parse_inner(self, inner: str, raw_match: str = "", span: tuple[int, int] = (0, 0)) -> LookupRequest:
        """Parse a single `namespace.a.b.c` inner expression."""
        inner = inner.strip()
        if not inner:
            return LookupRequest(namespace="", path=(), raw_inner=inner,
                                 raw_match=raw_match, span=span)
        # Support both `.` and `["x"]` syntax minimally - we split on `.`
        # plus strip surrounding quotes from each segment for robustness.
        parts = [p.strip().strip('"').strip("'") for p in inner.split(".") if p.strip()]
        if not parts:
            return LookupRequest(namespace="", path=(), raw_inner=inner,
                                 raw_match=raw_match, span=span)
        namespace = parts[0]
        path = tuple(parts[1:])
        return LookupRequest(namespace=namespace, path=path, raw_inner=inner,
                             raw_match=raw_match or "{{" + inner + "}}", span=span)

    def iter_lookups(self, text: str) -> Iterator[LookupRequest]:
        """Yield each LookupRequest found in `text`, in order."""
        if not isinstance(text, str):
            return
        for m in self.pattern.finditer(text):
            yield self.parse_inner(m.group(1), raw_match=m.group(0), span=m.span())

    def extract_lookups(self, text: str) -> list[LookupRequest]:
        return list(self.iter_lookups(text))

    def extract_namespaces(self, value: Any) -> set[str]:
        """Recursively collect all namespaces referenced inside `value`."""
        found: set[str] = set()
        if isinstance(value, str):
            for lr in self.iter_lookups(value):
                if lr.namespace:
                    found.add(lr.namespace)
        elif isinstance(value, dict):
            for v in value.values():
                found |= self.extract_namespaces(v)
        elif isinstance(value, list):
            for v in value:
                found |= self.extract_namespaces(v)
        return found

    # ------------------------------------------------------------------
    # Validation
    # ------------------------------------------------------------------
    def validate_text(self, text: str) -> tuple[bool, str | None]:
        """Best-effort validation of every `{{...}}` in `text`."""
        if not isinstance(text, str):
            return True, None
        for lr in self.iter_lookups(text):
            if not lr.namespace:
                return False, f"Empty expression: '{lr.raw_match}'"
            if not all(seg.replace("_", "").replace("-", "").isalnum() or seg.isdigit() for seg in (lr.namespace, *lr.path)):
                # Soft validation - keep permissive for legacy expressions
                continue
        return True, None

    def validate(self, value: Any) -> tuple[bool, str | None]:
        if isinstance(value, str):
            return self.validate_text(value)
        if isinstance(value, dict):
            for v in value.values():
                ok, err = self.validate(v)
                if not ok:
                    return ok, err
        if isinstance(value, list):
            for v in value:
                ok, err = self.validate(v)
                if not ok:
                    return ok, err
        return True, None
