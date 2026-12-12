from shop.catalog import Product

BULK_QUANTITY = 10


def line_total(product: Product, quantity: int) -> int:
    total = product.unit_price * quantity
    if quantity >= BULK_QUANTITY:
        total -= total // 10
    return total
