"""Exact catalogue bitset filtering for offline development and verification."""


class CatalogueIndex:
    def __init__(self, products):
        self.products = [dict(p) for p in products]
        self.by_id = {p["product_id"]: i for i, p in enumerate(self.products)}
        self.all_mask = (1 << len(self.products)) - 1
        self.bitmaps = {}
        for i, product in enumerate(self.products):
            bit = 1 << i
            for key in ("category", "colour", "size", "brand"):
                value = str(product.get(key, "")).casefold()
                self.bitmaps.setdefault((key, value), 0)
                self.bitmaps[(key, value)] |= bit

    def filter(self, filters):
        mask = self.all_mask
        for key, value in filters.items():
            if value is None:
                continue
            if key == "max_price":
                price_mask = 0
                for i, product in enumerate(self.products):
                    if int(product["price"]) <= value:
                        price_mask |= 1 << i
                mask &= price_mask
            elif key in {"category", "colour", "size", "brand"}:
                mask &= self.bitmaps.get((key, str(value).casefold()), 0)
            else:
                raise ValueError(f"Unsupported hard constraint: {key}")
            if not mask:
                break
        return [self.products[i] for i in range(len(self.products)) if mask & (1 << i)]
