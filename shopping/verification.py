"""Deterministic final product verifier independent of ranking confidence."""


def satisfies(product, filters):
    if not isinstance(product, dict) or not isinstance(filters, dict):
        return False
    for key, value in filters.items():
        if value is None:
            continue
        if key == "max_price":
            try:
                if int(product["price"]) > value:
                    return False
            except (KeyError, TypeError, ValueError):
                return False
        elif key in {"category", "colour", "size", "brand"}:
            if str(product.get(key, "")).casefold() != str(value).casefold():
                return False
        else:
            return False
    return True


def verify(product_id, catalogue, filters):
    product = catalogue.get(product_id)
    return product if product is not None and satisfies(product, filters) else None
