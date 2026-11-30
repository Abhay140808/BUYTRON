"""Transparent state-aware product score; feasibility is handled elsewhere."""


DEFAULT_WEIGHTS = {"query": 1.0, "soft_preference": 1.5, "price": 0.0}


def score(product, intent, weights=None):
    weights = weights or DEFAULT_WEIGHTS
    query_terms = set(str(intent.get("query", "")).casefold().split())
    product_text = " ".join(str(product.get(k, "")) for k in
                             ("title", "brand", "category", "colour", "size", "description"))
    product_terms = set(product_text.casefold().split())
    value = weights["query"] * len(query_terms & product_terms)
    for key, wanted in intent.get("soft_preferences", {}).items():
        actual = str(product.get(key, "")).casefold()
        options = wanted if isinstance(wanted, (list, tuple, set)) else [wanted]
        if actual in {str(option).casefold() for option in options}:
            value += weights["soft_preference"]
    return value


def rank(products, intent, weights=None):
    return sorted(products, key=lambda p: (-score(p, intent, weights),
                                           int(p.get("price", 0)),
                                           str(p.get("product_id", ""))))
