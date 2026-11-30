"""Thin adapter for the official AgentX output contract."""


def commit(product_id):
    if not isinstance(product_id, str) or not product_id.strip():
        return None
    return {"commit": product_id}


def final_product(product_id):
    return product_id if isinstance(product_id, str) and product_id.strip() else None
