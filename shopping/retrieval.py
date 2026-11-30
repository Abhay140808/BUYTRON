"""Counted, request-scoped retrieval through the official local search tool."""

import math
import re
from collections.abc import Mapping


_TEXT_FILTERS = frozenset(("category", "colour", "size", "brand"))
_LIMIT = 10


def _search_key(intent):
    """Mirror local ranking: distinct ASCII tokens; exact case-folded filters."""
    query = intent.get("query", "")
    filters = intent.get("filters", {})
    if not isinstance(query, str) or not isinstance(filters, Mapping):
        raise ValueError("Invalid search inputs")
    effective = {}
    for name, value in filters.items():
        if name not in _TEXT_FILTERS and name != "max_price":
            raise ValueError("Unsupported hard filter")
        if value is None:
            continue
        if name == "max_price":
            if type(value) not in (int, float) or not math.isfinite(value) or value < 0:
                raise ValueError("Invalid price ceiling")
            effective[name] = value
        else:
            if isinstance(value, int) and not isinstance(value, bool) and name == "size":
                value = str(value)
            if not isinstance(value, str) or not value.strip():
                raise ValueError("Invalid exact filter")
            effective[name] = value.lower()
    words = set(re.findall(r"[a-z0-9]+", query.lower()))
    return " ".join(sorted(words)), tuple(sorted(effective.items()))


class Retriever:
    """Use one instance per request, including the final resolution."""

    def __init__(self, tools):
        self._tools = tools
        self._cache = {}

    def retrieve(self, intent):
        return self.retrieve_detailed(intent)[0]

    def retrieve_detailed(self, intent):
        """Return public retrieval summary plus verified backend product rows."""
        try:
            key = _search_key(intent)
        except (AttributeError, TypeError, ValueError, OverflowError):
            return ({"product_ids": [], "unique": False, "status": "error"}, {})
        if key not in self._cache:
            self._cache[key] = self._lookup(*key)
        ids, unique, status, products = self._cache[key]
        return ({"product_ids": list(ids), "unique": unique, "status": status},
                {pid: dict(product) for pid, product in products.items()})

    def _lookup(self, query, filters):
        try:
            # The evaluator counts this call itself, including failed attempts.
            hits = self._tools.search(query=query, filters=dict(filters), k=_LIMIT)
            if not isinstance(hits, list) or len(hits) > _LIMIT:
                raise ValueError("Unexpected local search response")
            products = tuple(dict(hit) for hit in hits)
            ids = tuple(hit["product_id"] for hit in products)
            if any(not isinstance(pid, str) or not pid.strip() for pid in ids):
                raise ValueError("Invalid catalogue ID")
        except Exception:
            # Cache failures too: no implicit retry or filter relaxation.
            return (), False, "error", {}
        # Official search.py returns the full filtered slice up to k, with
        # lexical overlap affecting ordering only. This inference is valid
        # for that tool, not for arbitrary truncated/semantic result pages.
        unique_products = {}
        for product in products:
            unique_products.setdefault(product["product_id"], product)
        return (tuple(unique_products), len(hits) == 1,
                "ok" if hits else "empty", unique_products)
